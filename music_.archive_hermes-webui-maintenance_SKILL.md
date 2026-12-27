---
name: hermes-webui-maintenance
description: "WebUI stack: Hermex failures, compression, tests, upstream."
version: 1.0.0
metadata:
  hermes:
    tags: [hermes-webui, hermes, sessions, compression, troubleshooting, upstream]
---

# Hermes WebUI Maintenance

Troubleshooting and development for the user's Hermes WebUI installation (repo `~/hermes-webui`, upstream `https://github.com/nesquena/hermes-webui`, launchd `ai.hermes.webui` on :8787, accessed from the Hermex iPhone app over Tailscale).

## Triggers

- Hermex send failures; messages that "run" but never deliver; cryptic phone-side errors ("disk is full", "permissions")
- Gateway log lines `Session DB append_message failed: Session 'X' is closed by compression` or `Turn ended: reason=session_persistence_failed ... response_len=0`
- Token-usage spikes traced to one session lineage
- Any webui work: running its tests, updating, upstreaming a fix
- "I see X in one client but not another" (Hermex phone app vs Hermes desktop vs the webui server), or "does app Y need updating?"

## Key paths & services

- Repo: `~/hermes-webui` (git). Local master drifts — can be hundreds of commits behind origin/master. Always `git fetch origin` before judging "is this fixed upstream?"
- Webui state: `~/.hermes/webui/` — `sessions/<id>.json` sidecars, `sessions/_index.json`, `settings.json`
- Canonical session store: `~/.hermes/state.db` (SQLite, `sessions` table — the gateway's source of truth)
- Logs: `~/.hermes/logs/hermes-webui.log` (UTC timestamps), `agent.log` / `gateway.log` (local time)
- Restart webui: `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui` — launchd-safe, does NOT touch the gateway. Never restart the gateway from inside a gateway session (the lifecycle guard blocks it).
- **Updating the deployed webui:** the RUNNING webui executes this repo's
  working tree via `start.sh`. Update = `git fetch origin` → verify
  `git branch --show-current` is `master` BEFORE merging (the repo can be
  sitting on a feature branch — merging upstream into one pollutes the PR
  branch; if the feature is already merged upstream, `git checkout master &&
  git reset --hard origin/master` is the clean path) → `git merge
  origin/master --no-edit` → kickstart the webui. Verify freshness: webui
  PID start time must be AFTER the agent HEAD commit time (satisfies the
  stale guard).
- **Updating with UNCOMMITTED local WIP in the working tree:** first check whether
  the feature reached upstream — `git grep <symbol> origin/master -- api/`; if
  absent, `git stash push` BEFORE the merge, merge, `git stash pop`, syntax-check
  the popped files, then re-run that WIP's tests
  (`./scripts/test.sh tests/<wip-test>.py`) plus a sanity slice before kickstart.
  Merging 3,000+ commits with dirty WIP conflates your patch with upstream
  changes; an unpushed local feature is exactly what the earlier
  "local patches die on the next git pull" pitfall warns about — stash is the
  stopgap until it gets upstreamed.

## Client surfaces: which app owns which feature

Three distinct things, routinely confused — keep them straight:

- **hermes-webui** — the SERVER: `~/hermes-webui` (upstream `nesquena/hermes-webui`), launchd `ai.hermes.webui`, :8787. Owns sessions, projects, workspaces, kanban, cron views, terminal.
- **Hermex** — the user's iPhone app: a THIRD-PARTY native SwiftUI client (`github.com/uzairansaruzi/hermex`, App Store id 6767006319) pointed at his self-hosted server. It is NOT the webui PWA (that manifest's name is "Hermes") and NOT the desktop app. When he says "Hermex", answer from this identity — hunting the filesystem or the web for what Hermex is reads to him as not knowing your own setup.
- **Hermes desktop** — `~/.hermes/hermes-agent/apps/desktop` (`Hermes.app`, Electron). Home of Bot Mode and other desktop-only panes; a separate build artifact from the CLI/agent.

For "I see feature A here but not B there" questions:

- **Name the layer before calling anything a bug.** A client shows only what its build ships AND what the server exposes. Projects = server-side session filing (`/api/projects*` in `api/routes.py`) surfaced by webui, Hermex, and the desktop sidebar. Bot Mode = a DESKTOP plugin over profiles (`apps/desktop/src/plugins/hermes-bots/`). Grep both `static/` and `api/` for the endpoint before promising a browser-side Bots tab — the webui upstream ships none.
- **Date a client feature against release tags, not main.** `git describe --tags` returning `<tag>-<N>-g<sha>` means the feature is N commits past the last release — i.e. in NO shipped build. Clone/tree/release/App-Store probes: `references/client-surface-feature-triage.md`.
- **Kanban is server-owned AND ships in Hermex natively.** The board lives in `~/.hermes/kanban.db`, served via `api/kanban_bridge.py` (`/api/kanban/*`); the webui renders it as a panel and **Hermex renders it as its own native client** (repo `HermesMobile/Features/Kanban/`, shipped v1.5.0; entry: Sessions list → "Kanban" sidebar button, columns icon). Never infer "the app lacks feature X" from Hermex's README feature list or its issues — the README lags the shipped app; check the app repo's `Features/` tree + release notes (feature dirs: `git trees` API; release notes name what each version added). Client-requested feature = "can I see X on my phone": the answer is a *presence* question across layers, not a build request. Verify server compatibility with the app's documented handshake (cookie-auth) before blaming anything; endpoint list + recipe: `references/client-surface-feature-triage.md`.
- **"Behind upstream" ≠ "unsupported".** Clients pin the revision they were tested against (Hermex: `UPSTREAM_TESTED_SHA`, `HERMES_AGENT_TESTED_SHA`). `git merge-base --is-ancestor <pin> origin/master` plus `git rev-list --count HEAD..<pin>`: a pin inside your history means you are AHEAD of the tested baseline — tolerated, not a defect. Only drift BELOW the pin is unsupported. Answer update questions from the pin, never from a raw commit count.
- **Answer "does X need updating?" per layer** — phone-app build, client repo, server repo, agent install — and say plainly when an update would change nothing he asked about.
- When he says you sound disoriented: read `~/.hermes/memories/MEMORY.md`, the governing skill, then the tails of `agent.log` / `gateway.log` / `hermes-webui.log`, before answering anything.

## Architecture: two session stores, one lineage

- The gateway owns the canonical record in state.db; the webui keeps per-session JSON sidecars (display cache) plus an index. Both carry `parent_session_id` and `pre_compression_snapshot` — when they disagree, sidecars are stale; state.db wins.
- Compression: when a session crosses `threshold_tokens` (webui default 300K; deepseek-v4-flash context = 1,048,576), the session ends (`end_reason='compression'`) and a continuation child is created. The old session becomes a pre-compression snapshot (hidden from the sidebar).
- Resolver: `_pre_compression_continuation_session_id(session)` in `api/routes.py` — BFS through the snapshot chain (snapshot→snapshot→live) over in-memory SESSIONS, the index, or sidecar scan. GET /api/session surfaces `continuation_session_id`.
- Known gap: chat/start did NOT canonicalize stale snapshot ids — full agent
  turns ran, then failed to persist. **MERGED UPSTREAM 2026-08-06**
  (origin/master contains the continuation resolution in `api/routes.py`;
  local branch `fix/chat-start-continuation` retired). Behavior: resolve the
  continuation and swap before `_start_run`; no resolvable continuation →
  retryable 409; read-only continuation → 403; resolver requires EXACTLY ONE
  candidate (no `max()` guessing), excludes `session_source="fork"` children;
  never starts a run on a sealed snapshot.

## Session continuity triage: which chat to reopen, and resume vs compress

Asked "which conversation should I get back into" or "should I compress and start
fresh?", answer from the stores, not from the session's age:

- **Enumerate candidates from the profile that owns the work.** Sessions are
  per-profile in `state.db` (`~/.hermes/profiles/<name>/state.db`; the default
  profile's at the root). The sidecars in `~/.hermes/webui/sessions/` are the one
  directory where ALL profiles meet — filter on each sidecar's `profile` field.
  In the DB, exclude `source IN ('subagent','oneshot')`: real rows, not
  conversations the user resumes.
- **Headroom decides.** `threshold_tokens - last_prompt_tokens` from the sidecar;
  under roughly half used → resume in place. Auto-compaction fires at the
  threshold, so a manual compaction only spends the working context early, and in
  a narrative/advisory chat the transcript IS the working state. Start new only
  when the tail is unrelated noise, when the user asks, or when the UI is already
  prompting to compact.
- **The live tip is the later of the twins.** A compacted chat leaves an ancestor
  with `pre_compression_snapshot: true` and a token count at/above the threshold,
  plus a continuation with `parent_session_id` set and a count far below. Same
  title on both; listings sort by last activity, so "the top entry" is a workable
  tiebreaker when a client shows both.
- **Titles mislead in both directions.** They are LLM-generated from the opening
  prompt, so they inherit its typos and arrive run-together; and in a profile that
  mixes a project with its own maintenance, the maintenance sessions read like the
  project. Identify by content (a distinctive substring, `session_search`) and
  confirm by reading each candidate's first user message and last assistant
  message — the session whose tail IS the activity is the keeper.
- **Recap without the tool noise.** To reconstruct "what has happened so far":
  drop `role == "tool"` rows, drop assistant rows that carry `tool_calls` (those
  are preambles), and drop any message in the tens of thousands of characters
  (replayed prior-context dumps). What remains is the chronology.

## Session cleanup: deleting stale fork sessions

Stale fork sessions are compression continuations that look like workspace forks: a parent session ended via compression (`pre_compression_snapshot: true`), and a child with the same title points at the parent via `parent_session_id`. Both appear in the sidebar. Both are old with no recent activity. Safe to delete when the user asks for cleanup.

**Identifying fork candidates:**
- API: `GET /api/sessions` — filter for sessions with `parent_session_id` set and `source='webui'`
- DB: `SELECT id, parent_session_id, title FROM sessions WHERE parent_session_id IS NOT NULL AND parent_session_id != '' ORDER BY started_at DESC`
- Sidecar check: child's `parent_session_id` points to a parent with `pre_compression_snapshot: true`. Same title on both confirms it's a compression continuation, not a user-initiated fork.
- Exclude the current/active Discord session (its `parent_session_id` is a session_reset chain link, not a fork).
- Confirm staleness: no `last_activity_at` in the sidecar, session weeks old, parent already compressed/hidden.

**Deleting:**
1. Authenticate: `curl -c /tmp/wc.txt -X POST <url>/api/auth/login -H 'Content-Type: application/json' -d '{"password":"..."}'`
2. `POST /api/session/delete` with `{"session_id": "<id>"}` — cookie auth required.
3. Optionally delete the parent (pre_compression_snapshot) too — already hidden, but cleaning it fully removes the orphan.
4. Verify: re-query the sessions API — the deleted session no longer appears.

## Diagnosing Hermex failures

0. **Right after an agent update, check who owns :8787 BEFORE anything else.**
   The update regenerates the `ai.hermes.dashboard` launchd job (`hermes dashboard
   --port 8787`), which races the webui for the port and usually wins — Hermex then
   hits a dead webui and reports "offline" while every log looks clean (the webui
   failed to bind and exited). `lsof -iTCP:8787 -sTCP:LISTEN`: the listener's
   command line names `webui` or `dashboard`. If dashboard: `launchctl disable
   gui/$(id -u)/ai.hermes.dashboard` + `launchctl kill SIGTERM
   gui/$(id -u)/ai.hermes.dashboard`, then kickstart the webui
   (`launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`) and confirm the webui PID
   is the :8787 listener again. `bootout`/`bootstrap` are blocked inside the
   gateway; the permanent dashboard-port change needs a real shell (see
   `hermes-maintenance`: Dashboard Recovery).
1. Believe the gateway log, not the surface error. Hermex renders HTTP-200-with-in-stream-error as cryptic text; the real error is in `agent.log`/`gateway.log` at the same minute as the user's attempt.
2. Check disk/file-permissions only if logs show write errors — they are usually red herrings here.
3. Trace the lineage and find the live continuation (`ended_at IS NULL`): `scripts/trace-session-lineage.sh`.

## Hermex 2.0 Bots tab: "Could not load messages — open this bot's chat in Hermes Desktop"

Hermex 2.0's Bots tab (a bot = profile with `ui_meta.hermes-bots` in its `profile.yaml`) loads the bot's canonical chat over the dashboard/gateway RPC protocol, NOT the webui. Its attach path calls `session.list(profile:)` and REQUIRES **exactly one row** named by title (`rows.count == 1`, else `BotFailure.missingChat` → the "Open this bot's chat in Hermes Desktop, then refresh" error). The row's `id`/`resolved_id` contract is the canonical **"Bot Chat"** session — a real installed-version registry resolved by exact title, unique per profile (desktop `canonical-chat.ts`: "one bot, one forever-chat, identified by NAME, never by pointer"); legacy stored-id pins in `ui_meta.hermes-bots.chat` are ignored.

Host-side fix without the desktop app — mint the registry row the same way the desktop plugin does (RPC `session.create` with `title` in the launch policy; the desktop also passes `hidden:true, follow_profile_config:true`, which the CLI path simply omits — visibility/flag semantics only, not existence):

```bash
hermes -p <profile> chat -c "Bot Chat" --create-if-missing -q "Introduce yourself in two sentences."
```

Then verify the contract the phone checks: exactly ONE `title='Bot Chat'` row in that profile's `state.db` (a second row breaks `count==1`), with `id` + `resolved_id` resolvable rows. Diagnostics: `sqlite3 ~/.hermes/profiles/<p>/state.db "SELECT id,title FROM sessions WHERE title='Bot Chat'"`. Prune any stray extra "Bot Chat" rows via `hermes -p <p> sessions delete` before the phone re-attaches.

Pitfall: a bare `session.new`/webui chat/start does NOT materialize the row — `session.create` is lazy ("the stored row does not exist until something writes to it"), and the desktop's eager `session.title` write or an actual first prompt is what persists it. A CLI run with `-q` gives it a real first turn, which also proves the chat loads.
4. A client holding a stale snapshot id gets redirected only by the patched webui; unpatched versions fail with `session_persistence_failed`.

## 409s on chat/start (Hermex send fails, session looks healthy)

- A 409 on a HEALTHY, live session is NOT the compression block — the fail-closed block only fires for `pre_compression_snapshot` sessions. Prime suspect instead: the `agent_runtime_stale` guard. The webui captures the agent runtime version at boot; if the agent was updated/restarted while the webui kept running (gateway kickstart, `hermes update`), dispatch endpoints (chat/start, git commit-message, …) return 409 `{"error": "Hermes Agent was updated while Hermes WebUI was running…", "type": "agent_runtime_stale", "retryable": true}`. The gateway itself is usually fine.
- Fix: restart the WEBUI only — `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`. Do not touch the gateway.
- Verify without touching a real session: login fresh, then replay chat/start with a bogus session id — a stale webui 409s (guard runs before session validation); a healthy one returns 404 "Session not found".
- Reproduce webui API calls from the shell: auth is COOKIE-based (`api.auth`), NOT bearer. Login with the password from `~/.hermes/.env` (`HERMES_WEBUI_PASSWORD` hex), save cookies with `curl -c`, replay with `-b`.
- Log-freshness trap: `hermes-webui.log` `ts` fields are UTC; the FILE mtime can look stale after a kickstart. Check `launchctl list` PID + `ps -p PID -o lstart` before trusting log age.
- **This recurs after EVERY agent update — expected, not a fault.** A watchdog cron auto-heals it within 10 minutes: script `~/.hermes/scripts/webui-stale-watchdog.sh` (job `95705c502bf8`, every 10 min) compares the agent HEAD commit time against the webui process start time and kickstarts the webui when stale. Safe by construction (while stale, the guard refuses every turn, so the kick never drops an in-flight turn). The manual kickstart is only for immediate recovery; silent when healthy, prints one line when it acts.

## 403s on chat/start: gateway messaging sessions are read-only (and session_reset corpses)

- Hermex sends failing with 403 `"Read-only imported sessions cannot be continued from WebUI"` (distinct from the 409 stale-runtime case above) mean chat/start hit a GATEWAY-owned messaging session (Discord/Telegram/BlueBubbles). This is **by design**: the webui refuses chat/start on ALL messaging sessions, even live ones — Hermex can only run turns in webui-native sessions (`session_source=webui`).
- The confusing sub-case: a session auto-reset by the gateway's `session_reset` policy (config.yaml `session_reset:` block — `mode: both`, `idle_minutes: 1440`, `at_hour: 4`; gateway log line `Session expiry: N sessions to finalize (<platform>:N)` at 04:00). `end_reason` in state.db = `session_reset` — NOT `compression`, NOT anything the user did (closing the app is irrelevant).
- History is preserved (messages stay in state.db); the chat moves to a NEW session id, linked via `prev_session_id` in the `gateway_routing` table. The app can still open the corpse (GET /api/session works from state.db) → sends 403 → user reports "Hermex is down". The webui's stale-hiding (`_STALE_MESSAGING_END_REASONS = {"session_reset","session_switch"}`, ~routes.py:270/8579) only kicks in once the gateway has an ACTIVE successor session, so the corpse can be listed-but-dead for a long time.
- Diagnosis path: 1) webui log shows 403 on POST /api/chat/start; 2) reproduce with cookie auth (login via HERMES_WEBUI_PASSWORD from ~/.hermes/.env) and read the error body; 3) confirm end_reason in state.db; 4) gateway log `Session expiry` line; 5) config `session_reset:` block. `scripts/chat-start-probe.sh` automates step 2.
- state.db schema gotchas for forensics: sessions PK is `id` (not `session_id`); messages timestamp col is `timestamp` (not `created_at`); `gateway_routing` maps session_key → live session_id + prev_session_id + reset flags.
- Webui-native sessions are NOT swept by the gateway's 04:00 expiry (not in gateway_routing) — they persist across the daily reset. For long-lived conversations (e.g. the daily quiz), a Hermex-native chat survives; gateway (Discord) chats reset per policy (or tune the config).
- UX gap (upstream candidate, NOT yet fixed): for end_reason ∈ {session_reset, session_switch}, chat/start should return a typed error with the successor session id (resolvable via gateway_routing prev_session_id) instead of the misleading "Read-only imported sessions" message. Refusal site: chat/start's `_get_or_materialize_session` PermissionError path (~routes.py:22778, raise at 5245–5246 via `_is_messaging_session_record`).
- Full incident writeup: `references/session-reset-403-2026-08.md`.

## Token-spike forensics

- Daily totals: `SELECT date(started_at,'unixepoch','localtime'), COUNT(*), SUM(input_tokens), SUM(output_tokens), SUM(cache_read_tokens) FROM sessions GROUP BY 1 ORDER BY 1` on state.db.
- A double-compacted lineage shows giant `cache_read_tokens` (full context re-read per call). Cache hits bill ~10% on DeepSeek; the expensive waste is fresh input on turns that never persist. 85% of a day's 41.5M tokens traced to one broken lineage in the reference incident.

## Test harness (house rules)

- Run via `./scripts/test.sh` (creates repo `.venv`, pins Python 3.11–3.13; passes args to pytest). The Hermes runtime venv lacks pytest; the webui test venv is the one that has it.
- Fixture pitfall (cost a full red/green cycle): `_seed_session_dir` must monkeypatch BOTH `api.models.SESSION_DIR`/`SESSION_INDEX_FILE` AND `api.routes.SESSION_DIR`/`SESSION_INDEX_FILE` — routes.py imports them from `api.config` as its own module attributes; patching only models gives false reds.
- Observation seam: stub `routes._start_run` to capture which session the turn would start on; stub `j`, `_agent_runtime_barrier_response`, `_resolve_chat_workspace_with_recovery`, `_resolve_compatible_session_model_state`, `_repair_foreign_session_model_provider`.
- Red/green discipline: regression test must fail on unpatched code, pass with the fix, and exercise the PRODUCTION call shape (a test that omits a parameter production always passes is a false green).
- Upstream PRs: branch from `origin/master` (not the drifted local master), commit only fix + test, then `gh` CLI (install via brew; `gh auth login --web` device flow — the user enters the one-time code; send URL and code in separate bubbles, his rule).

## Adding a model to the WebUI model dropdown

The model picker in Hermex draws from two sources: a hardcoded HTML `<select>` for the
composer (initial render) and a dynamic dropdown populated by `/api/models`. To make a
new model appear in both, update three things, then restart:

1. **Config alias** — `hermes config set model.aliases.<name> <provider/model-slug>`.
   The backend `/api/models` endpoint reads aliases from config and serves them as
   dropdown options.
2. **Hardcoded composer select** — add an `<option>` to `<select id="modelSelect">`
   in `static/index.html`, nested under the appropriate `<optgroup>`.
3. **Label map** — add the slug→label pair to `STATIC_LABELS` in the `getModelLabel()`
   function in `static/ui.js`. Without this, the dynamic dropdown shows the raw slug
   instead of a clean name.
4. **Restart the WebUI** — `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`
   (or kill + re-launch the server process outside launchd).

## Pitfalls

- **A stray sidecar may be a JSON list, not an object.** Iterating `sessions/*.json`
  and calling `.get()` on every file raises `AttributeError: 'list' object has no
  attribute 'get'`; type-check each load and skip the odd shape rather than
  abandoning the scan.
- Sidecar edits require a webui restart to take effect (in-memory SESSIONS LRU); JSON round-trip preserves structure.
- Webui AGENTS.md governs contribution style: fix the class not the instance, tests via test.sh, no speculative changes.
- Local patches die on the next `git pull` — that is a stopgap, not a fix. "Fixed once and for all" = upstream PR with proven red/green. Never submit unproven changes ("vibe coding slop"); if you can't prove it, file a precise issue upstream.
- If terminal commands start failing with `ValueError: embedded null byte` from the lifecycle guard: the guard scans referenced scripts and a binary decoded as text can crash it. Fix lives in `~/.hermes/hermes-agent`: `cron/lifecycle_guard.py` (`_read_referenced_script` must catch ValueError like OSError) and `tools/terminal_tool.py` (`_read_script_in_env` must skip NUL-byte content in local AND remote branches). Workaround while broken: invoke interpreters by PATH without a slash token (guard only scans `/`-containing executables). Diagnose immediately — a broken guard is the task, not a detour.
- **Launchd restarts can fail bootstrap with "cannot import both WebUI dependencies and Hermes Agent"**: under launchd the job's PATH is minimal and the repo `.venv` python shim cannot import `yaml` there. Fix (the error message's own remedy): `~/.hermes/tools/python-*+*/bin/python3 -m pip install -r ~/hermes-webui/requirements.txt`, then pin it in `~/hermes-webui/.env`: `HERMES_WEBUI_PYTHON=<that python>` (start.sh sources this file with `set -a`; keep it mode 600). Bootstrap validates `import yaml; from run_agent import AIAgent` (PYTHONPATH=agent dir) — reproduce the launchd case with `env -i PATH=/usr/bin:/bin HOME=$HOME <python> -c "..."` before declaring it fixed.
- **Webui-hosted sessions resolve MCP `${env:...}` refs from the WEBUI process env**, not the profile `.env` — e.g. the ttrpg foundry MCP shows 0 tools in Hermex until `MCP_FOUNDRY_PASSWORD` lives in `~/hermes-webui/.env`. Verify presence with `ps eww -p <webui pid> | tr ' ' '\n' | grep -c '^VAR='` (count only; never print the value).
- **After any weird shutdown, `git status --short` the repo**: a crash-loop can coincide with deleted tracked files (`` D api/config.py` — routes import `api.config`, so the next start dies). Restore with `git checkout -- <paths>`.
- **A compression continuation written while the webui is running can be absent from its runtime catalog**: the sealed parent stays visible in `/api/sessions` and the live continuation appears in NEITHER the list NOR `/api/session?session_id=` (empty/404) even though both exist in the on-disk `_index.json` and state.db. Symptom: user stuck in the sealed snapshot's 409 loop (`session_rotated`, "Open its continuation") with no continuation to open. Because a restart is what repopulates the catalog, this is often indistinguishable from the WIP-collapse logic being wrong — check the runtime catalog against the index BEFORE editing sidebar code. Fix: `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`, re-login, re-probe the list (continuation back at top, snapshot gone) and the detail route (note: detail uses `/api/session?session_id=<id>`, NOT a path segment).
- **When `browser_snapshot` fails to show visible sidebar elements (session list collapsed or omitted from the accessibility tree), query the DOM directly via `browser_console`.** The accessibility tree compresses/summarizes the page and may skip scrollable sidebars. Use `document.querySelectorAll('[class*=\"session-item\"]')` to enumerate items, or `getBoundingClientRect()` on candidate buttons to distinguish visible-from-offscreen (positive rect coordinates vs `0,0-0,0`). This is faster than looping through navigation clicks trying to re-open a collapsed panel.

## Support files

- `references/session-compression-2026-08.md` — the full incident: timeline, root cause, fix, sidecar repairs, token math.
- `references/chat-start-409-stale-runtime.md` — the agent_runtime_stale 409 incident: evidence trail, auth reproduction, guard mechanics, and the compression data-model field-writer map (state.db schema, session_source writers, fork detachment) that refuted the Greptile bot's fork-inheritance claim.
- `scripts/trace-session-lineage.sh` — trace a session's compression chain in state.db and show open (live) sessions.
- `references/session-reset-403-2026-08.md` — the 403-on-chat/start / session_reset incident: evidence chain, reproduction, code path, upstream candidate.
- `scripts/chat-start-probe.sh` — cookie-auth probe of chat/start for one session id; distinguishes 403 messaging-session vs 409 stale-runtime vs 404 missing.
- `references/client-surface-feature-triage.md` — which surface owns which feature: proving presence/absence per layer, dating a client feature against its release tags, reading tested-pin files, and diagnosing a missing desktop pane.
- `references/session-continuity-triage.md` — read-only recipes for "which chat do I reopen / should I compress": per-profile `state.db` candidate lists, the sidecar headroom scan, the live-tip-vs-snapshot read, and the transcript filter for recaps.
