# Deleting stale fork (compression-continuation) sessions

Detail behind the cleanup section of SKILL.md.

Stale fork sessions are compression continuations that look like workspace forks: a parent session ended via compression (`pre_compression_snapshot: true`), and a child with the same title points at the parent via `parent_session_id`. Both appear in the sidebar. Both are old with no recent activity. Safe to delete when the user asks for cleanup.

## Identifying fork candidates

- API: `GET /api/sessions` — filter for sessions with `parent_session_id` set and `source='webui'`
- DB: `SELECT id, parent_session_id, title FROM sessions WHERE parent_session_id IS NOT NULL AND parent_session_id != '' ORDER BY started_at DESC`
- Sidecar check: child's `parent_session_id` points to a parent with `pre_compression_snapshot: true`. Same title on both confirms it's a compression continuation, not a user-initiated fork.
- Exclude the current/active Discord session (its `parent_session_id` is a session_reset chain link, not a fork).
- Confirm staleness: no `last_activity_at` in the sidecar, session weeks old, parent already compressed/hidden.

## Deleting

1. Authenticate: `curl -c /tmp/wc.txt -X POST <url>/api/auth/login -H 'Content-Type: application/json' -d '{"password":"..."}'`
2. `POST /api/session/delete` with `{"session_id": "<id>"}` — cookie auth required.
3. Optionally delete the parent (`pre_compression_snapshot`) too — already hidden, but cleaning it fully removes the orphan.
4. Verify: re-query the sessions API — the deleted session no longer appears.
