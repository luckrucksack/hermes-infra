---
name: hermes-webui-maintenance
description: "WebUI stack: Hermex failures, compression, tests, upstream."
author: Hermes Agent
license: MIT
version: 1.0.0
metadata:
  hermes:
    tags: [hermes-webui, hermes, sessions, compression, troubleshooting, upstream]
---

# Hermes WebUI Maintenance

Troubleshooting and development for the user's Hermes WebUI installation (repo `~/hermes-webui`, upstream `https://github.com/nesquena/hermes-webui`, launchd `ai.hermes.webui` on :8787, accessed from the Hermex iPhone app over Tailscale).

## When to Use
- Hermex send failures; messages that "run" but never deliver; cryptic phone-side errors ("disk is full", "permissions")
- Gateway log lines `Session DB append_message failed: Session 'X' is closed by compression` or `Turn ended: reason=session_persistence_failed ... response_len=0`
- Token-usage spikes traced to one session lineage
- Any webui work: running its tests, updating, upstreaming a fix
- "I see X in one client but not another" (Hermex phone app vs Hermes desktop vs the webui server), or "does app Y need updating?"

## Key paths & services

- Repo: `~/hermes-webui` (git). Local master drifts: can be hundreds of commits behind origin/master. Always `git fetch origin` before judging "is this fixed upstream?"
- Webui state: `~/.hermes/webui/` `sessions/<id>.json` sidecars, `sessions/_index.json`, `settings.json`
- Canonical session store: `~/.hermes/state.db` (SQLite, `sessions` table: the gateway's source of truth)
- Logs: `~/.hermes/logs/hermes-webui.log` (UTC timestamps), `agent.log` / `gateway.log` (local time)
- Restart webui: `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui` launchd-safe, does NOT touch the gateway. Never restart the gateway from inside a gateway session (the lifecycle guard blocks it).
- **Updating the deployed webui:** the RUNNING webui executes this repo's working tree via `start.sh`. `git fetch origin` → confirm `git branch --show-current` is `master` BEFORE merging (a feature branch gets polluted; if already merged upstream, `git checkout master && git reset --hard origin/master`) → `git merge origin/master --no-edit` → kickstart. Verify the webui PID start time is AFTER the agent HEAD commit time. Full sequence + dirty-WIP variant: `references/deployment-and-upstream-sync.md`.

## Architecture: two session stores, one lineage

- Gateway owns the canonical record in state.db; the webui keeps per-session JSON sidecars (display cache) plus an index. When they disagree, sidecars are stale; state.db wins.
- Compression: crossing `threshold_tokens` (webui default 300K; deepseek-v4-flash context 1,048,576) ends the session (`end_reason='compression'`) and creates a continuation child; the old session becomes a hidden pre-compression snapshot.
- Resolver: `_pre_compression_continuation_session_id(session)` in `api/routes.py` BFSes the snapshot chain; GET /api/session surfaces `continuation_session_id`.
- chat/start canonicalization merged upstream 2026-08-06: resolve the continuation and swap before `_start_run`; no resolvable continuation → retryable 409; read-only continuation → 403; exactly ONE candidate; excludes `session_source="fork"` children; never start a run on a sealed snapshot. Details and the runtime-catalog gap: `references/session-store-architecture.md`.

## Client surfaces: which app owns which feature

Three distinct things, routinely confused, keep them straight:

- hermes-webui: the SERVER: `~/hermes-webui` (upstream `nesquena/hermes-webui`), launchd `ai.hermes.webui`, :8787. Owns sessions, projects, workspaces, kanban, cron views, terminal.
- Hermex: the user's iPhone app: a THIRD-PARTY native SwiftUI client (`github.com/uzairansaruzi/hermex`, App Store id 6767006319) pointed at his self-hosted server. It is NOT the webui PWA (manifest name "Hermes") and NOT the desktop app. When he says "Hermex", answer from this identity: hunting the filesystem or the web for what Hermex is reads to him as not knowing your own setup.
- Hermes desktop: `~/.hermes/hermes-agent/apps/desktop` (`Hermes.app`, Electron). Home of Bot Mode and other desktop-only panes; a separate build artifact from the CLI/agent.

For "I see feature A here but not B there" questions:

- **Name the layer before calling anything a bug.** A client shows only what its build ships AND what the server exposes. Projects = server-side session filing (`/api/projects*` in `api/routes.py`) surfaced by webui, Hermex, and the desktop sidebar. Bot Mode = a DESKTOP plugin over profiles (`apps/desktop/src/plugins/hermes-bots/`). Grep both `static/` and `api/` for the endpoint before promising a browser-side Bots tab: the webui upstream ships none.
- **Date a client feature against release tags, not main.** `git describe --tags` returning `<tag>-<N>-g<sha>` means the feature is N commits past the last release: i.e. in NO shipped build.
- **Kanban is server-owned AND ships in Hermex natively.** The board lives in `~/.hermes/kanban.db`, served via `api/kanban_bridge.py` (`/api/kanban/*`); the webui renders it as a panel and Hermex renders it as its own native client (`HermesMobile/Features/Kanban/`, shipped v1.5.0). Never infer "the app lacks feature X" from Hermex's README feature list or its issues: the README lags the shipped app; check the app repo's `Features/` tree + release notes.
- **"Behind upstream" ≠ "unsupported".** Clients pin the revision they were tested against (Hermex: `UPSTREAM_TESTED_SHA`, `HERMES_AGENT_TESTED_SHA`). `git merge-base --is-ancestor <pin> origin/master` plus `git rev-list --count HEAD..<pin>`: a pin inside your history means you are AHEAD of the tested baseline: tolerated, not a defect. Only drift BELOW the pin is unsupported. Answer update questions from the pin, never from a raw commit count.
- Answer "does X need updating?" per layer: phone-app build, client repo, server repo, agent install, and say plainly when an update would change nothing he asked about.
- When he says you sound disoriented: read `~/.hermes/memories/MEMORY.md`, the governing skill, then the tails of `agent.log` / `gateway.log` / `hermes-webui.log`, before answering anything.

Probes, endpoint lists, tested-pin commands, desktop-staleness recipe: `references/client-surface-feature-triage.md`.

## Hermex shows "reconnect" / phone gets 401

`hermes-webui.log` shows the phone's Tailscale IP hitting `GET /api/profiles` with `401` and the app sits on a reconnect screen. The server is usually fine, auth is cookie-only (`hermes_session`), so a dead cookie is indistinguishable from a wrong password on the phone side.

Probe in this order, then stop guessing: `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8787/` (302 = up) → `/api/auth/status` (`password_auth_enabled: true`) → `POST /api/auth/login` with the `HERMES_WEBUI_PASSWORD` from `~/.hermes/.env` (200 = password path works, so the phone's cookie is dead and only a re-login in the app fixes it; 401 = env var wrong). There is no bearer token or `?token=` handoff to mint.

Prevention: `HERMES_WEBUI_SESSION_TTL` (seconds, clamped to 1 year) in `~/hermes-webui/.env`; default is 30 days, so an app that never re-auths drops out monthly. Set `31536000`, kickstart, verify a fresh login lands at ~365 days in `~/.hermes/webui/.sessions.json`. Full walkthrough + cookie-auth replay: `references/hermes-auth-and-reconnect.md`.

## Diagnosing Hermex failures

0. **Right after an agent update, check who owns :8787 BEFORE anything else.** The update regenerates the `ai.hermes.dashboard` launchd job (`hermes dashboard --port 8787`), which races the webui for the port and usually wins: Hermex reports "offline" while every log looks clean. `lsof -iTCP:8787 -sTCP:LISTEN`: the listener names `webui` or `dashboard`. If dashboard: disable+kill that job, kickstart the webui, confirm the webui PID owns the port. `bootout`/`bootstrap` are blocked inside the gateway; the permanent port change needs a real shell (`hermes-maintenance`: Dashboard Recovery). Commands: `references/hermes-failure-triage.md`.
1. Believe the gateway log, not the surface error. Hermex renders HTTP-200-with-in-stream-error as cryptic text; the real error is in `agent.log`/`gateway.log` at the same minute as the user's attempt.
2. Check disk/file-permissions only if logs show write errors: they are usually red herrings here.
3. Trace the lineage and find the live continuation (`ended_at IS NULL`): `scripts/trace-session-lineage.sh`.

## 409s on chat/start (Hermex send fails, session looks healthy)

- A 409 on a HEALTHY, live session is NOT the compression block, that only fires for `pre_compression_snapshot` sessions. Prime suspect: the `agent_runtime_stale` guard. The webui captured the agent runtime version at boot; if the agent was updated/restarted while the webui kept running (gateway kickstart, `hermes update`), every dispatch endpoint 409s `{"type": "agent_runtime_stale", "retryable": true}`. The gateway itself is usually fine.
- Fix: restart the WEBUI only: `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`. Do not touch the gateway. Verify without touching a real session: login fresh, replay chat/start with a bogus session id: stale webui 409s (guard runs before session validation), healthy one returns 404 "Session not found".
- **Recurs after EVERY agent update: expected, not a fault, and auto-healed in two layers.** `hermes update` moves the agent checkout and touches no launchd service; the webui captured the old HEAD at boot. **Layer 1**: launchd `WatchPaths` job `com.hermes.webui-watchpaths` watches `hermes-agent/.git/HEAD`, `refs/heads/main`, `packed-refs` and runs `~/.hermes/scripts/services/webui-stale-watchdog.sh` within about a second of the ref moving (measured: runs 81→82 in 1s). The script compares agent HEAD commit time to webui process start, catches backward/sideways moves through a state file, and kickstarts when stale; silent when healthy. **Layer 2**: the update path itself (`~/.hermes/scripts/update/update-watch.sh`, step 4b) runs the same watchdog after every update and proves the new process is up and `:8787` answering, so a stale webui is still caught when the WatchPaths job is not loaded. The old 10-min cron backstop is retired; the WatchPaths job replaces it. Safe by construction (while stale, the guard refuses every turn). Manual kickstart is for immediate recovery only.
- Log-freshness trap: `hermes-webui.log` `ts` is UTC and the file mtime can look stale after a kickstart: check `launchctl list` PID + `ps -p PID -o lstart` before trusting log age.
- Incident trail, guard sites, auth reproduction: `references/chat-start-409-stale-runtime.md`.

## 403s on chat/start: gateway messaging sessions are read-only

- 403 `"Read-only imported sessions cannot be continued from WebUI"` (distinct from the 409 stale-runtime case) means chat/start hit a GATEWAY-owned messaging session (Discord/Telegram/BlueBubbles). **By design**: the webui refuses chat/start on ALL messaging sessions, even live ones: Hermex can only run turns in webui-native sessions (`session_source=webui`).
- Confusing sub-case: a session auto-reset by the gateway's `session_reset` policy (`config.yaml` `session_reset:`; gateway log line `Session expiry: N sessions to finalize (<platform>:N)` at 04:00). `end_reason='session_reset'` not compression, not anything the user did. History is preserved; the chat moves to a NEW id linked via `prev_session_id` in `gateway_routing`. The app can still open the corpse → sends 403 → user reports "Hermex is down".
- Diagnosis: webui log 403 on POST /api/chat/start → reproduce with cookie auth and read the body (`scripts/chat-start-probe.sh`) → confirm `end_reason` in state.db → gateway `Session expiry` line → config `session_reset:` block.
- Webui-native sessions are NOT swept by the 04:00 expiry (not in gateway_routing): they persist across the daily reset. For a long-lived daily chat, use a Hermex-native session or tune the config.
- UX gap (upstream candidate, NOT fixed): for `session_reset`/`session_switch`, chat/start should return a typed error carrying the successor id instead of the misleading message. Refusal site, schema gotchas, full incident: `references/session-reset-403-2026-08.md`.

## Session continuity triage: which chat to reopen, resume vs compress

Answer from the stores, not the session's age: enumerate candidates from the profile that owns the work (sidecars carry a `profile` field; exclude `source IN ('subagent','oneshot')`), let headroom decide (`threshold_tokens - last_prompt_tokens`; under roughly half used → resume in place), treat the later of two same-title twins as the live tip, and identify by content rather than title. Recipes: `references/session-continuity-triage.md`.

## Session cleanup: deleting stale fork sessions

Compression continuations look like workspace forks: a compressed parent (`pre_compression_snapshot: true`) plus a same-title child pointing at it via `parent_session_id`, both old, both in the sidebar. Safe to delete when the user asks. Identify via `GET /api/sessions` (`parent_session_id` set, `source='webui'`) or the DB, exclude the active Discord session (its parent link is a `session_reset` chain), then `POST /api/session/delete` with cookie auth and re-query to verify. Queries and steps: `references/session-cleanup-fork-deletion.md`.

## Hermex 2.0 Bots tab: "Could not load messages"

The Bots tab loads a bot's canonical chat over the dashboard/gateway RPC, NOT the webui, and requires EXACTLY ONE session titled **"Bot Chat"** per profile (`rows.count == 1`, else `BotFailure.missingChat`). Fix host-side without the desktop app:

```bash
hermes -p <profile> chat -c "Bot Chat" --create-if-missing -q "Introduce yourself in two sentences."
```

Then verify exactly one `title='Bot Chat'` row exists (a second breaks `count==1`) and prune strays. A bare `session.new`/chat/start does NOT materialize the row: `session.create` is lazy. Mechanics: `references/hermex-bots-tab.md`.

## Token-spike forensics

Daily totals: `SELECT date(started_at,'unixepoch','localtime'), COUNT(*), SUM(input_tokens), SUM(output_tokens), SUM(cache_read_tokens) FROM sessions GROUP BY 1 ORDER BY 1` on state.db. A double-compacted lineage shows giant `cache_read_tokens`; the expensive waste is fresh input on turns that never persist (85% of a 41.5M-token day traced to one broken lineage). Reading the numbers: `references/session-compression-2026-08.md`.

## Test harness (house rules)

- Run via `./scripts/test.sh` (creates repo `.venv`, pins Python 3.11–3.13; passes args to pytest). The Hermes runtime venv lacks pytest; the webui test venv is the one that has it.
- Fixture pitfall: `_seed_session_dir` must monkeypatch BOTH `api.models.SESSION_DIR`/`SESSION_INDEX_FILE` AND `api.routes.*` routes.py imports them from `api.config` as its own module attributes; patching only models gives false reds.
- Observation seam: stub `routes._start_run` to capture which session the turn would start on; stub `j`, `_agent_runtime_barrier_response`, `_resolve_chat_workspace_with_recovery`, `_resolve_compatible_session_model_state`, `_repair_foreign_session_model_provider`.
- Red/green discipline: the regression test must fail on unpatched code, pass with the fix, and exercise the PRODUCTION call shape (a test that omits a parameter production always passes is a false green).
- Upstream PRs: branch from `origin/master` (not the drifted local master), commit only fix + test, then `gh` CLI (brew; `gh auth login --web` device flow: the user enters the one-time code; send URL and code in separate bubbles, his rule).

## Adding a model to the WebUI model dropdown

Three edits, then restart: (1) `hermes config set model.aliases.<name> <provider/model-slug>` (feeds `/api/models`); (2) an `<option>` under the right `<optgroup>` in `<select id="modelSelect">` in `static/index.html`; (3) the slug→label pair in `STATIC_LABELS` inside `getModelLabel()` in `static/ui.js`, or the dynamic dropdown shows the raw slug. Then `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`. Detail: `references/model-picker.md`.

## Pitfalls

- A stray sidecar may be a JSON list, not an object: calling `.get()` on every file raises `AttributeError`; type-check each load and skip the odd shape rather than abandoning the scan.
- Sidecar edits require a webui restart to take effect (in-memory SESSIONS LRU); JSON round-trip preserves structure.
- Webui AGENTS.md governs contribution style: fix the class not the instance, tests via test.sh, no speculative changes.
- Local patches die on the next `git pull` a stopgap, not a fix. "Fixed once and for all" = upstream PR with proven red/green. Never submit unproven changes ("vibe coding slop"); if you can't prove it, file a precise issue upstream.
- `ValueError: embedded null byte` from the lifecycle guard: a binary decoded as text crashes it. Fix in `~/.hermes/hermes-agent` (`cron/lifecycle_guard.py`, `tools/terminal_tool.py`); workaround, invoke interpreters by PATH without a slash token. Diagnose immediately, a broken guard is the task, not a detour.
- Launchd restart fails bootstrap with "cannot import both WebUI dependencies and Hermes Agent": minimal PATH + repo `.venv` shim can't import `yaml`. Install requirements with `~/.hermes/tools/python-*+*/bin/python3`, then pin `HERMES_WEBUI_PYTHON=<that python>` in `~/hermes-webui/.env` (sourced with `set -a`; keep mode 600). Reproduce with `env -i PATH=/usr/bin:/bin HOME=$HOME <python> -c "..."`. Detail: `references/deployment-and-upstream-sync.md`.
- **Webui-hosted sessions resolve MCP `${env:...}` refs from the WEBUI process env**, not the profile `.env` e.g. the ttrpg foundry MCP shows 0 tools in Hermex until `MCP_FOUNDRY_PASSWORD` lives in `~/hermes-webui/.env`. Verify with `ps eww -p <webui pid> | tr ' ' '\n' | grep -c '^VAR='` (count only; never print the value).
- After any weird shutdown, `git status --short` the repo: a crash loop can coincide with deleted tracked files (`D api/config.py`); restore with `git checkout -- <paths>`.
- A compression continuation written while the webui runs can be absent from its runtime catalog: sealed parent still listed, live continuation in neither `/api/sessions` nor `/api/session?session_id=`. Kickstart, re-login, re-probe; check the runtime catalog against `_index.json` BEFORE editing sidebar code.
- When `browser_snapshot` omits visible sidebar elements, query the DOM via `browser_console`: `document.querySelectorAll('[class*="session-item"]')`, or `getBoundingClientRect()` to separate visible from offscreen (`0,0-0,0`). Faster than clicking around a collapsed panel.

## Support files

- `references/session-compression-2026-08.md` compression incident: timeline, root cause, fix, sidecar repairs, token math, guard fix, token-spike query.
- `references/chat-start-409-stale-runtime.md` agent_runtime_stale 409 incident, standing rules, and the compression data-model field-writer map.
- `references/session-reset-403-2026-08.md` 403 / session_reset incident: evidence chain, reproduction, code path, standing rules, upstream candidate.
- `references/client-surface-feature-triage.md` proving presence/absence per layer, dating features against release tags, tested pins, desktop staleness, DOM fallback.
- `references/session-continuity-triage.md` read-only recipes for "which chat do I reopen / should I compress", plus judgement rules.
- `references/session-store-architecture.md` stores, compression state machine, canonicalization fix, runtime-catalog gap, sidecar pitfalls.
- `references/session-cleanup-fork-deletion.md` identifying and deleting stale fork/continuation sessions.
- `references/hermes-auth-and-reconnect.md` 401/reconnect diagnosis, cookie-auth replay, session TTL.
- `references/hermes-failure-triage.md` :8787 ownership conflict, log-first diagnosis, lineage tracing.
- `references/hermex-bots-tab.md` "Could not load messages" and the Bot Chat registry contract.
- `references/model-picker.md` adding a model to the dropdown.
- `references/deployment-and-upstream-sync.md` updating the deployed webui, dirty WIP, launchd python pin, upstream PR mechanics.
- `scripts/trace-session-lineage.sh` trace a session's compression chain in state.db and show open (live) sessions.
- `scripts/chat-start-probe.sh` cookie-auth probe of chat/start for one session id; distinguishes 403 messaging-session vs 409 stale-runtime vs 404 missing.
