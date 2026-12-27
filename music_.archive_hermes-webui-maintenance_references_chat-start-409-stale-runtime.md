# chat/start 409 — agent_runtime_stale (2026-08-04 incident)

## Symptom

Hermex (iPhone, Tailscale 100.80.156.74) sends a message → webui returns 409 on
`POST /api/chat/start`. User asked "do I just need to wait before restarting Hermex?"

## Why the obvious explanations were wrong (evidence trail)

1. Session `89e5729e51e2` sidecar: `pre_compression_snapshot: False`, no parent,
   no session_source, 32 messages, live. So the fail-closed compression block
   (which only fires for sealed snapshots) was NOT the cause. Check the sidecar
   BEFORE assuming compression.
2. Gateway looked dead (`launchctl list` PID with `ps: Invalid process id`) but
   was actually fine — it had restarted 01:29:04 and was processing the user's
   Discord message at 01:35:42. `launchctl list`'s PID can be stale mid-restart;
   the gateway.log is the arbiter.
3. Reproduced the exact call from the shell: cookie auth via
   `POST /api/auth/login` with `HERMES_WEBUI_PASSWORD` (hex, from `~/.hermes/.env`),
   `curl -c` cookies, replay with `-b`. Got the real body:

```json
{"error": "Hermes Agent was updated while Hermes WebUI was running. Restart Hermes WebUI before retrying this action.",
 "type": "agent_runtime_stale", "retryable": true}
```

## Root cause

The webui captures the agent runtime version at boot. The gateway restarted
(agent runtime changed) at 01:29 while the webui (started 00:44) kept running.
Dispatch endpoints raise `AgentRuntimeChangedError` → 409 retryable. Guard sites
found: routes.py ~21136, 23171, 23208 (multiple dispatch paths). Deliberate
fail-closed design: running an old driver against a new runtime risks state
corruption.

## Fix

`launchctl kickstart -k gui/$(id -u)/ai.hermes.webui` — webui only, gateway
untouched. Verification WITHOUT injecting a message into a real session: fresh
login, `chat/start` with `session_id=bogus_session_xyz` → stale webui 409s
(guard precedes session validation), healthy webui returns 404 "Session not found".

## Lesson for the user's stack

After any `hermes update` or gateway restart, the webui service needs its own
kickstart before Hermex sends will work again. Symptom signature: 409
`agent_runtime_stale` on EVERY session, healthy or not.

---

# Compression data-model field-writer map (evidence for PR #6745 round 2)

Gathered to evaluate the Greptile bot's P1 claim that a compressed fork's
continuation "inherits session_source='fork'" and would be wrongly excluded by
the resolver's fork filter. The claim's mechanism does not exist in this data model:

- **Gateway `sessions` table (state.db)**: columns `id, source, user_id, model,
  parent_session_id, started_at, ended_at, end_reason, message_count,
  tool_call_count, input/output/cache tokens, …` — NO `session_source` column.
  Real lineage rows: sealed parents get `end_reason='compression'`; continuations
  get `parent_session_id` + `source='webui'` (the surface).
- **Webui sidecar fields** `pre_compression_snapshot`, `compression_recovery`,
  `session_source` are webui-only concepts — the gateway has no `pre_compression_snapshot`
  anywhere (grep hermes-agent: 0 hits) and cannot write what it doesn't have.
- **Sole writer of `session_source="fork"`**: `/api/session/branch` (routes.py
  ~15225). Materializers set `s.session_source = cli_meta.get("session_source")`
  (routes.py ~5076, 16000, 16025) — always None from gateway rows (no column).
- **Forks of compression snapshots are detached**: the branch handler clears
  `parent_session_id` when the parent is a snapshot (routes.py ~15043-15047), so
  a fork-of-snapshot is never even a resolver child.
- Consequence: a compressed fork's continuation can never carry
  `session_source="fork"` → the fork-exclusion filter cannot strand a real
  lineage. Pinned by regression test `test_chat_start_compressed_fork_lineage_still_resolves`
  (9/9 green). If the gateway ever grows a session_source column, that test goes
  red and the filter must be revisited.

## Greptile-response pattern

Bot review comments are hypotheses. Verify the claimed mechanism against: (1)
every writer of the field (grep assignments), (2) the real schema (state.db
`.schema`), (3) real rows (sqlite SELECT on the lineage). Reply in-thread with
the evidence chain — maintainers read bot threads. Add a regression test that
would go red if the mechanism ever became possible.
