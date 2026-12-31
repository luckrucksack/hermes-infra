# WebUI `agent_runtime_stale` 409 — root-cause analysis & durable fix (2026-08-06)

Status: **Layers 1 + 2 implemented and verified (2026-12-31)**; Layer 3 (client-side
recovery) not started. See "Implementation record" at the bottom.

## What the error is

After the Hermes Agent checkout moves to a new git revision while the WebUI
process is alive, every `/api/chat/start` returns:

```
409 {"error": "Hermes Agent was updated while Hermes WebUI was running.
     Restart Hermes WebUI before retrying this action.",
     "type": "agent_runtime_stale", "retryable": true}
```

Mechanics (`~/hermes-webui/api/agent_runtime.py`):
- On first AI-agent load, the WebUI captures the git HEAD of the checkout
  that supplied the in-process `run_agent` module (`_capture_loaded_agent_revision`).
- On every chat/start it re-reads HEAD (`ensure_agent_runtime_current`).
  Hash differs from the captured revision → `AgentRuntimeChangedError` → 409.
- Guard shipped in the July 18 release merge (c428452), reached this machine
  via the Aug 3 `hermes update`. The update moved the checkout; the WebUI
  process (started before the update) became permanently "stale" → every
  turn refused until the WebUI restarted.
- Current state (verified): WebUI pid 36709 started AFTER the latest agent
  commit → green. Watchdog cron `95705c502bf8` (every 10 min) live and
  healthy; last check 22:50, no kick needed.

## Why did it happen? — compelling reason, with orchestration weaknesses

**The guard itself has a compelling reason.** Its docstring says it plainly:
the WebUI imports `run_agent.AIAgent` into its long-lived process; if the
checkout changes while that process lives, Python can combine already-cached
modules with newly-read source — half-old, half-new runtime, undefined
behavior. Refusing to run mixed code is the correct, fail-closed call. This
is the same reason gunicorn/uvicorn workers restart on code change instead of
serving mixed modules. Verdict: the guard is good engineering. Not a weakness.

**The weaknesses are the three things AROUND it:**

1. **The update path never restarts its dependents.** `hermes update` does
   checkout + pip install and — by design — does not touch launchd services.
   The most common way the checkout changes is exactly the path that leaves
   the WebUI stale. Guard fires on the first action after an update, i.e. the
   worst moment. (Same discipline gap applies to the gateway service, which
   also runs old code after an update — it just has no guard to complain.)

2. **Check-on-use, not notify-on-change.** Nothing tells the WebUI "you are
   now stale" until a user tries to start a turn. No proactive signal, no
   fast restart — just a landmine at first use.

3. **The client can't render the signal.** The 409 carries `retryable: true`
   and a clear message, but the frontend (`web/src/`) has zero handling for
   it — it renders as a generic error, and on Hermex it surfaced as the scary
   "disk full/permissions" style message. The user never learns "restart the
   WebUI"; they learn "my phone is broken".

## How is this normally fixed? (the standard wheels — no reinvention)

- **Restart-on-deploy orchestration** — the oldest convention: deployment =
  checkout + restart dependents (Heroku dynos, k8s pods, Capistrano).
  `hermes update` should restart (or mark) the services it invalidates.
- **File-watch supervisors** — `systemd PathChanged=` units, launchd
  `WatchPaths`, `pm2 --watch`, nodemon, uvicorn/gunicorn `--reload`. The
  supervisor watches the code and restarts the worker the moment files move.
  Our 10-min polling cron is the crude version of this wheel; the native
  macOS version is a launchd `WatchPaths` job (event-driven, ~instant).
- **Liveness-probe pattern** (k8s): an external prober restarts a worker that
  fails readiness. Our watchdog is exactly this — it just polls too slowly.
- **Retryable error + client backoff** (HTTP convention): 503/409 with
  `retryable: true` + Retry-After; the client shows "updating…" and
  auto-retries after backoff. The guard already emits the flag; the client
  side is what's missing.

## Durable fix proposal (layered; each layer is a standard wheel)

**Layer 1 — event-driven watchdog (near-zero staleness window).**
launchd `WatchPaths` job watching the git ref files the commit actually
touches: `.git/HEAD`, `.git/refs/heads/main`, `.git/packed-refs`.
Caveat handled: watch FILES, not the directory — a directory's mtime does not
change when a file inside is rewritten (same caveat systemd documents for
PathChanged). On change → run the existing `webui-stale-watchdog.sh`
(unchanged, already stateful and handles backward moves) → kickstart the
WebUI within seconds instead of ≤10 minutes. Keep the 10-min cron as a
backstop. Result: the stale window shrinks from "until someone notices" to
"seconds after the update lands".

**Layer 2 — fix the update path (root cause).** `hermes update` should
restart the services it invalidates (the deploy convention). Local: a thin
`hermes update` wrapper or post-update hook that kicks webui + gateway.
Upstream: PR making `hermes update` detect running launchd dependents and
restart or stamp them (matches the user's existing upstream-contribution
pattern; the guard's `retryable` semantics stay as the backstop).

**Layer 3 — client-side recovery (turn never lost, never scary).**
- WebUI frontend: handle `agent_runtime_stale` (and retryable 409s generally)
  with an "updating, retrying…" state + auto-retry after backoff. The watchdog
  restarts the WebUI within seconds; the client just re-submits the turn.
- Hermex: map `agent_runtime_stale` to the same friendly retry path instead of
  a generic scary error (upstream Hermex change; local draft possible).
- Optional server tweak: return 503 + `Retry-After` instead of 409 — the
  conventional "temporarily unavailable" semantic.

**Not doing:** in-process self-reload of the WebUI (uvicorn-style). It would
drop in-flight turns; the guard's refuse-and-restart is the right shape — it
just needs the fast external restart + client retry around it.

## Recommendation

Layers 1 + 3 are the durable core: seconds-wide stale window, no scary
message, no lost turns — and they work regardless of HOW the checkout moves
(update, manual git, revert). Layer 2 closes the root cause but only covers
the one path `hermes update` owns. Do 1 + 2 locally now; draft 3 as the
upstream contribution.

## Verification plan (after implementation)

1. `launchctl list | grep webui` — WatchPaths job registered.
2. Plant a stale state: `git -C ~/.hermes/hermes-agent commit --allow-empty`
   (or checkout-move) → WebUI should kickstart within ~5s (log line in
   watchdog output / new pid after old start time).
3. Confirm cron backstop still silent when healthy.
4. Frontend: start a turn during a forced update → auto-retry banner, turn
   lands after restart.

## Implementation record (2026-12-31)

**Layer 1 — built, verified.**
- `~/Library/LaunchAgents/com.hermes.webui-watchpaths.plist` (WatchPaths on
  `hermes-agent/.git/HEAD`, `refs/heads/main`, `packed-refs`; ThrottleInterval 10s;
  RunAtLoad; logs to `~/.hermes/logs/webui-watchpaths.log`). Loaded, last exit 0.
- `~/.hermes/scripts/webui-stale-watchdog.sh` is the single staleness predicate:
  agent HEAD commit time vs webui process start, plus a state file so backward and
  sideways moves (checkout, reset, revert) also restart. Silent when healthy.
  It was mode 644 — only ever run as `/bin/bash script`, so a direct invocation
  failed; made executable 2026-12-31.
- The 10-min cron backstop (`95705c502bf8`) is **retired**; the WatchPaths job is
  the event-driven replacement and `hermes cron list` no longer carries it.
- Measured: touching `.git/HEAD` moved the job's `runs` counter 81 → 82 in ~1s and
  rewrote the state file; the watchdog log shows six real restarts (Dec 17 → Dec 24).
- Stale branch exercised end-to-end with an isolated `STATE_DIR` (hash-mismatch
  trigger): the watchdog restarted the webui, new pid, `:8787` 302, and a replay of
  `POST /api/chat/start` with a bogus session id returned 404 "Session not found"
  (stale would be 409 agent_runtime_stale).

**Layer 2 — built, verified (step 4b of `~/.hermes/scripts/update-watch.sh`).**
- `update-watch.sh` is the local update path: a WatchPaths job on the checkout's
  version markers that already ran `post-update-check`, regenerated ARCHITECTURE.md
  and delegated the stale-gateway restart to `post-update-land.sh`.
- Step 4b makes the update path restart the webui it invalidated: it runs the same
  watchdog (one predicate, two triggers; a no-op when Layer 1 already restarted),
  then polls until the webui process started at or after the agent HEAD commit AND
  `scripts/port-up 8787` answers (a fresh process takes ~10s to bind), and writes the
  verdict into the update notification. `UPDATE_WATCH_NO_RESTART=1` rehearses it as a
  dry-run. A webui left stale, or the watchdog missing, notifies on its own line
  before any gateway branch can exit.
- Verified end-to-end against a scratch `HOME` holding a fake agent checkout whose
  HEAD commit was newer than the live webui's start: the hook detected staleness,
  kickstarted the real `ai.hermes.webui`, and logged
  `webui: restarted on the new code, :8787 answering` (pid 19529 → 21762, http 302).
  The rehearsal path logged `would kickstart` and left the pid untouched.
- Not done: the upstream half (a PR making `hermes update` itself restart its
  launchd dependents). This machine's update path is covered by update-watch.sh.

**Layer 3 — open.** Client-side handling of `agent_runtime_stale` (webui frontend
"updating, retrying…" + auto-retry; Hermex mapping) is untouched.
