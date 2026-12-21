# Incident: 403 "Read-only imported sessions" on chat/start — session_reset corpse (2026-08-16)

## Report

User: "Hermex is down" (Discord DM, 08-15 19:53 PDT / 08-16 02:53 UTC). First response said the infra was fine and pointed at a dead session; user pushed back ("it shouldn't disappear immediately after I close it, so something is wrong. The compaction rules or something?"). Pushback was correct in spirit — there IS a UX gap — but the mechanism was neither app-close nor compaction.

## Evidence chain (in order established)

1. **Infra healthy**: launchctl shows `ai.hermes.webui` (PID) and `ai.hermes.gateway` (PID) running. Webui root returns 302 (login redirect — normal, NOT down); gateway :8420 returns 401 (alive, bearer auth).
2. **The failing calls**: `~/.hermes/logs/hermes-webui.log` (UTC) — 4× `POST /api/chat/start` → **403** at 02:49–02:52 UTC, right before the Discord report. At 02:36 the app had loaded `/api/session?session_id=20260813_224455_0f8d38ca` (the quiz/Discord session).
3. **state.db** (`sessions` table): `20260813_224455_0f8d38ca` ended `2026-08-15 04:00:05`, `end_reason='session_reset'`, 146 messages. Last message 08-14 20:09:54 local (`messages.timestamp`).
4. **Config** (`~/.hermes/config.yaml`, `session_reset:` block): `mode: both`, `idle_minutes: 1440`, `at_hour: 4`.
5. **Gateway log**: `2026-08-15 04:00:05,866 INFO gateway.run: Session expiry: 1 sessions to finalize (discord:1)` — the 04:00 sweep finalized the session. (Same line shape on 08-11 04:04 — the sweep is not strictly every day in the logs; at_hour is the trigger shape, exact cadence unconfirmed.)
6. **gateway_routing table**: successor `20260815_195338_7cfb14f8` carries `prev_session_id: "20260813_224455_0f8d38ca"`, `reset_had_activity: true` — the gateway explicitly links old → new.

## Reproduction (the decisive step)

Cookie auth (not bearer), password from `~/.hermes/.env` `HERMES_WEBUI_PASSWORD`:

- `POST /api/chat/start` on the DEAD session → 403 `{"error": "Read-only imported sessions cannot be continued from WebUI"}`.
- Same call on the LIVE Discord session (`20260815_195338_7cfb14f8`) → **same 403** — proves messaging sessions are read-only in the webui ALWAYS, not just after reset.
- Same call on a live webui-native session (`1b7d77992d96`, session_source=webui) → 200, real stream started. (CAUTION: this kicks off a genuine agent turn with your probe message — use a bogus session id when the goal is just the 403-vs-404 distinction.)

## Code path

- chat/start (`routes.py` ~22715): `_get_or_materialize_session` → no sidecar → KeyError → materialize-from-state.db fallback → `_is_messaging_session_record(cli_meta)` True → **raise PermissionError("read-only imported session")** at ~5245–5246 → caught at ~22778 → 403 with the misleading message.
- Stale-hiding exists separately: `_STALE_MESSAGING_END_REASONS = {"session_reset", "session_switch"}` (~270), used in the sidebar-hiding logic (~8579) which only hides when the gateway advertises an ACTIVE successor for the same source. Between the 04:00 reset and the user's next gateway message, the corpse stays listed (and openable) — hence "listed but dead".
- Repo was 0 commits behind origin/master at diagnosis time — this behavior is current upstream, not a local drift.

## Resolution & user-facing answer

- Nothing to restart; no data lost (146 messages intact). Unblock = use the live session: the new Discord session, or a fresh Hermex-native chat. Note webui-native sessions are NOT in gateway_routing → immune to the 04:00 sweep; gateway (Discord/Telegram) chats reset per policy.
- Options offered: quiz via Discord (fresh context each reset), quiz via Hermex-native chat (persists), or tune `session_reset` config (mode/idle_minutes/at_hour).

## Upstream candidate (proposed, not yet implemented)

For end_reason ∈ {session_reset, session_switch}, chat/start should return a typed, actionable error (e.g. `type: session_reset`, carrying the successor session id resolved via gateway_routing prev_session_id) instead of "Read-only imported sessions cannot be continued from WebUI" — the app could then hop to the live session. Fix would touch the PermissionError path at ~22778 + resolver. Needs red/green tests per house rules before any PR.

## Standing rules (from SKILL.md)

- 403 `"Read-only imported sessions cannot be continued from WebUI"` (distinct from
  the 409 stale-runtime case) means chat/start hit a GATEWAY-owned messaging session
  (Discord/Telegram/BlueBubbles). This is **by design**: the webui refuses chat/start
  on ALL messaging sessions, even live ones — Hermex can only run turns in
  webui-native sessions (`session_source=webui`).
- The confusing sub-case: a session auto-reset by the gateway's `session_reset`
  policy (config.yaml `session_reset:` block — `mode: both`, `idle_minutes: 1440`,
  `at_hour: 4`; gateway log line `Session expiry: N sessions to finalize
  (<platform>:N)` at 04:00). `end_reason` in state.db = `session_reset` — NOT
  `compression`, NOT anything the user did (closing the app is irrelevant).
- History is preserved (messages stay in state.db); the chat moves to a NEW session
  id, linked via `prev_session_id` in the `gateway_routing` table. The app can still
  open the corpse (GET /api/session works from state.db) → sends 403 → user reports
  "Hermex is down". The webui's stale-hiding (`_STALE_MESSAGING_END_REASONS =
  {"session_reset","session_switch"}`, ~routes.py:270/8579) only kicks in once the
  gateway has an ACTIVE successor session, so the corpse can be listed-but-dead for
  a long time.
- Diagnosis path: 1) webui log shows 403 on POST /api/chat/start; 2) reproduce with
  cookie auth (login via HERMES_WEBUI_PASSWORD from ~/.hermes/.env) and read the
  error body; 3) confirm end_reason in state.db; 4) gateway log `Session expiry`
  line; 5) config `session_reset:` block. `scripts/chat-start-probe.sh` automates
  step 2.
- state.db schema gotchas for forensics: sessions PK is `id` (not `session_id`);
  messages timestamp col is `timestamp` (not `created_at`); `gateway_routing` maps
  session_key → live session_id + prev_session_id + reset flags.
- Webui-native sessions are NOT swept by the gateway's 04:00 expiry (not in
  gateway_routing) — they persist across the daily reset. For long-lived
  conversations (e.g. the daily quiz), a Hermex-native chat survives; gateway
  (Discord) chats reset per policy (or tune the config).
- UX gap (upstream candidate, NOT yet fixed): for end_reason ∈ {session_reset,
  session_switch}, chat/start should return a typed error with the successor session
  id (resolvable via gateway_routing prev_session_id) instead of the misleading
  "Read-only imported sessions" message. Refusal site: chat/start's
  `_get_or_materialize_session` PermissionError path (~routes.py:22778, raise at
  5245–5246 via `_is_messaging_session_record`).
