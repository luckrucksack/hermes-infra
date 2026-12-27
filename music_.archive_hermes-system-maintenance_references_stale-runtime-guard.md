# WebUI stale-runtime guard (`agent_runtime_stale`) — mechanics & durable fix

Learned 2026-08-06 from the Aug 3 update incident (WebUI refused every
chat/start after `hermes update`; surfaced in Hermex as a scary generic
"disk full/permissions"-style error).

## The error

After the Hermes Agent checkout moves to a new git revision while the WebUI
process is alive, every `/api/chat/start` returns:

```
409 {"error": "Hermes Agent was updated while Hermes WebUI was running.
     Restart Hermes WebUI before retrying this action.",
     "type": "agent_runtime_stale", "retryable": true}
```

## Mechanics (where the guard lives)

- The guard is in the **WEBUI repo**, NOT the agent repo:
  `~/hermes-webui/api/agent_runtime.py` (introduced in the July 2026 release
  merge c428452; find it with `git -C ~/hermes-webui log -S agent_runtime_stale`).
- On first AI-agent load the WebUI captures the git HEAD of the checkout that
  supplied the in-process `run_agent` module (`_capture_loaded_agent_revision`).
- On every chat/start it re-reads HEAD (`ensure_agent_runtime_current`).
  Hash differs from the captured revision → `AgentRuntimeChangedError` → 409.
- A FRESH WebUI boot is never stale (it captures the current HEAD); only a
  process started BEFORE the checkout move is refused.

## Why it happens — compelling reason + three orchestration weaknesses

**Compelling:** the WebUI imports the agent's Python modules into its
long-lived process; a git pull under a live process means Python can combine
cached old modules with newly-read source — half-old/half-new runtime,
undefined behavior. Fail-closed is correct (same reason gunicorn/uvicorn
workers restart on code change). The guard is good engineering.

**Weaknesses around it:**
1. `hermes update` moves the checkout and by design does NOT restart
   dependent services — the most common trigger is the one path with no
   cleanup. (The gateway service also runs old code after an update; it has
   no guard, it just keeps serving stale code.)
2. Check-on-use, not notify-on-change — nothing knows it's stale until a
   user tries to start a turn.
3. The 409 says `retryable: true` but neither the webui frontend
   (`web/src/`) nor Hermex handles it — renders as a generic scary error.

## Standard fix wheels (don't reinvent)

- **Restart-on-deploy** (Heroku dynos, k8s pods, Capistrano): deployment =
  checkout + restart dependents.
- **File-watch supervisors**: systemd `PathChanged=`, launchd `WatchPaths`,
  `pm2 --watch`, nodemon, `--reload` servers.
- **Retryable error + client backoff**: 503/409 + Retry-After; client shows
  "updating…" and auto-retries. Guard already emits the flag.

## Durable fix recipe

**Layer 1 — event-driven watchdog (near-zero stale window).** launchd
`WatchPaths` job watching the git ref FILES the commit actually touches:
`<agent_dir>/.git/HEAD`, `<agent_dir>/.git/refs/heads/main`,
`<agent_dir>/.git/packed-refs`.
- CRITICAL CAVEAT: watch FILES, not the directory. A directory's mtime does
  not change when a file inside is rewritten (git pull updates ref files, not
  the top-level dir) — same caveat systemd documents for PathChanged.
- On change → run the existing stateful watchdog script
  (`~/.hermes/scripts/webui-stale-watchdog.sh`: compares agent HEAD hash /
  commit-time against the webui process start; handles forward AND
  backward/sideways moves via a state file) → `launchctl kickstart -k
  gui/$(id -u)/ai.hermes.webui`.
- Keep the 10-min Hermes cron (`webui-stale-watchdog`, in
  `~/.hermes/cron/jobs.json` — the watchdog is a HERMES CRON job, not a
  launchd agent; check jobs.json, not LaunchAgents) as backstop.
- WatchPaths jobs need NO KeepAlive (launchd runs them on change; the script
  exits; next change re-runs).

**Layer 2 — fix the update path (root cause).** `hermes update` should
restart the services it invalidates (deploy convention). Local: thin wrapper
or post-update hook kicking webui + gateway. Upstream: PR to make `hermes
update` detect running launchd dependents and restart them.

**Layer 3 — client-side recovery (turn never lost, never scary).**
- WebUI frontend: handle `retryable: true` 409s with "updating, retrying…"
  + auto-retry after backoff (watchdog restarts in seconds; turn just lands).
- Hermex: map `agent_runtime_stale` to the friendly retry path (upstream).
- Optional: return 503 + `Retry-After` instead of 409 (conventional
  "temporarily unavailable" semantics).

**Deliberately NOT doing:** in-process self-reload of the WebUI — it drops
in-flight turns; refuse-and-fast-restart is the right shape.

## Diagnostic quick-check (is the system currently stale?)

```bash
# webui process start vs agent HEAD commit time:
ps -p $(launchctl list | awk '$3=="ai.hermes.webui"{print $1}') -o lstart=
git -C ~/.hermes/hermes-agent log -1 --format="%ct %h"
# webui start epoch > HEAD ts  →  green (fresh boot after the commit)
# watchdog state file: ~/.hermes/state/webui-watchdog.state (PREV_PID/START/HASH)
```
