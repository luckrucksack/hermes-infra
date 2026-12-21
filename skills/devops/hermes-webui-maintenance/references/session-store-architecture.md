# Session store architecture: two stores, one lineage

Detail behind the architecture section of SKILL.md. Incident narrative: `session-compression-2026-08.md`.

## Two stores

- The gateway owns the canonical record in `state.db`; the webui keeps per-session JSON sidecars (display cache) plus an index. Both carry `parent_session_id` and `pre_compression_snapshot` — when they disagree, sidecars are stale; state.db wins.

## Compression

When a session crosses `threshold_tokens` (webui default 300K; deepseek-v4-flash context = 1,048,576), the session ends (`end_reason='compression'`) and a continuation child is created. The old session becomes a pre-compression snapshot (hidden from the sidebar).

## Resolver

`_pre_compression_continuation_session_id(session)` in `api/routes.py` — BFS through the snapshot chain (snapshot→snapshot→live) over in-memory SESSIONS, the index, or sidecar scan. `GET /api/session` surfaces `continuation_session_id`.

## Known gap and the upstream fix

chat/start did NOT canonicalize stale snapshot ids — full agent turns ran, then failed to persist. **MERGED UPSTREAM 2026-08-06** (origin/master contains the continuation resolution in `api/routes.py`; local branch `fix/chat-start-continuation` retired). Behavior: resolve the continuation and swap before `_start_run`; no resolvable continuation → retryable 409; read-only continuation → 403; resolver requires EXACTLY ONE candidate (no `max()` guessing), excludes `session_source="fork"` children; never starts a run on a sealed snapshot.

A client holding a stale snapshot id gets redirected only by the patched webui; unpatched versions fail with `session_persistence_failed`.

## Runtime catalog gap

**A compression continuation written while the webui is running can be absent from its runtime catalog**: the sealed parent stays visible in `/api/sessions` and the live continuation appears in NEITHER the list NOR `/api/session?session_id=` (empty/404) even though both exist in the on-disk `_index.json` and state.db. Symptom: user stuck in the sealed snapshot's 409 loop (`session_rotated`, "Open its continuation") with no continuation to open. Because a restart is what repopulates the catalog, this is often indistinguishable from the WIP-collapse logic being wrong — check the runtime catalog against the index BEFORE editing sidebar code. Fix: `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`, re-login, re-probe the list (continuation back at top, snapshot gone) and the detail route (note: detail uses `/api/session?session_id=<id>`, NOT a path segment).

## Sidecar pitfalls

- **A stray sidecar may be a JSON list, not an object.** Iterating `sessions/*.json` and calling `.get()` on every file raises `AttributeError: 'list' object has no attribute 'get'`; type-check each load and skip the odd shape rather than abandoning the scan.
- Sidecar edits require a webui restart to take effect (in-memory SESSIONS LRU); JSON round-trip preserves structure.
