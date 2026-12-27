---
name: hermes-trace-purge
description: "Use when the user wants a project's traces fully purged."
---

# Hermes Trace Purge (full manual scrub)

## When to use
User asks to delete ALL traces of a project, app, experiment, or conversation —
"delete all trace of it", "full manual purge", "scrub". Covers Hermes-native
stores (sessions, memory, skills, logs, browser state). External services
(e.g. an LLM provider's usage logs) CANNOT be purged from here — state that
explicitly in the final report.

## Golden rule: MAP BEFORE DELETE
A thorough purge is a search job first. For the project's distinctive tokens
(project name, port, session ids):
1. Grep EVERY store below and READ the context of each match (false positives are common).
2. Delete, in dependency order (FTS before content, mirrors after DB).
3. Re-grep until zero real hits. Verification is not optional.

## Trace map (inspection order)
1. **Project files** — workspace dir, `/tmp` artifacts. `ls`/grep workspace and /tmp.
2. **Hermes session DB** `~/.hermes/state.db` — tables: `sessions`, `messages`,
   `session_model_usage` (session_id), `delivery_obligations` (session_key),
   `gateway_routing` (session_key), `async_delegations`
   (origin_session / origin_ui_session_id / origin_session_id), `compression_locks`.
   FTS: `messages_fts` + `messages_fts_trigram` are **contentless** — deleting
   messages does NOT cascade. Capture message ids, `DELETE FROM messages_fts
   WHERE rowid IN (...)` FIRST, then `messages`, then the rest.
3. **WebUI sessions** — `~/.hermes/webui/sessions/<id>.json` + `_index.json`.
   CRITICAL: one conversation can exist under MULTIPLE session ids (rotation) —
   grep every session file for project tokens, never just the current session id.
4. **Verification evidence** `~/.hermes/verification_evidence.db` —
   `verification_state` (keyed session_id+root; `changed_paths_json` holds the
   file list written by write_file), `verification_events` (cwd/command).
5. **TencentDB memory store** — `~/.memory-tencentdb/memory-tdai/vectors.db`:
   `l0_conversations` (column is `message_text`, not `content`), `l1_records`;
   `l0_fts`/`l1_fts` are external-content (delete by rowid matching content rowids).
   jsonl mirrors `conversations/<date>.jsonl` + `records/<date>.jsonl` are
   APPEND-ONLY and NOT scrubbed by DB/API deletes — rewrite them manually
   (keep lines whose session_id/id isn't targeted). Also check `scene_blocks/`,
   `persona.md`, and `instances/<service>/vectors.db` (a per-instance store that
   may or may not be the live one — check BOTH). After content deletes, run
   `memory-store-tool reindex` + `delete-orphans` to rebuild vectors cleanly.
   Deep store detail: see `hermes-memory-config` skill (v2-admin-api.md, hygiene runbook).
6. **Skills** — the harness may have auto-captured the work as a skill mid-session
   (check `~/.hermes/skills/**` mtimes around the build time) + scrub the entry
   in `~/.hermes/skills/.hub/index-cache/hermes-index.json`.
7. **Logs** — `~/.hermes/logs/{agent,errors,camofox,tencentdb-gateway,hermes-webui}.log`
   all carry session ids / URLs. Python line-filter (case-insensitive tokens:
   project name + session ids + `127.0.0.1:<port>`), rewrite in place.
8. **Browser state** — `~/.camofox/profiles/*/storage-state.json`: localStorage
   is stored per origin; remove the project's origin entry (surgical — keep other origins).
9. **Built-in memory** — `~/.hermes/memories/MEMORY.md` + `USER.md`: grep, remove matching lines.
10. **Cron outputs** `~/.hermes/cron/output/`, launchd plists, state snapshots /
    backups — check timestamps; skip anything dated BEFORE the project started.

## Pitfalls
- **PORT-NUMBER FALSE POSITIVES**: grepping a 4-digit port like 8788 matches
  Unix epoch timestamps (`1785878800`) and microsecond fractions (`4798788`) in
  unrelated session files, logs, and base64 blobs. Use session ids + distinctive
  project names as primary tokens; if grepping a port, always read match context.
- Deleting the LIVE session's transcript is fine: the UI keeps rendering from
  memory; history is gone after reload. Do the live session LAST so the final
  report still renders.
- The conversation keeps re-entering L0/jsonl while it continues — purge near the end.
- SQLite edits while gateway/WebUI run: WAL tolerates it; run
  `PRAGMA integrity_check` after state.db surgery. Do NOT stash a backup inside
  `~/.hermes/backups` — the backup itself would be a trace.
- Verify `_index.json` is still valid JSON after scrubbing entries.

## Verification (mandatory)
Run `scripts/verify-purge.sh <token>...` (project name, session ids, port) for
the sweep below; or do it by hand:
1. `grep -ri "<project-token>|<session-ids>"` over `~/.hermes` (exclude venv/
   node_modules/upstream data dirs), `~/.memory-tencentdb`, `~/.camofox`, `/tmp`,
   `~/Library/LaunchAgents` → zero real hits.
2. `strings <db>` on binary DBs for the same tokens.
3. FTS check: `SELECT COUNT(*) FROM messages_fts WHERE messages_fts MATCH '<token>'` → 0.
4. `PRAGMA integrity_check` on state.db.
5. Report: what was purged (each store + counts), what was verified, and what
   cannot be purged (external services).

## Proven example (verified end-to-end)
A FastAPI app experiment left traces in: state.db (381 messages + 2 contentless
FTS tables + 6 auxiliary tables), TWO webui session jsons + index entries,
verification_state (written-file list), 2 L1 memory records + l1_fts + jsonl
lines, an auto-created skill dir, 5 log files (~1100 lines), camofox
storage-state origin, and one MEMORY.md line. All reached zero; integrity ok.
The only un-purgeable residue was the LLM provider's own usage logs and the
chat platform's server-side copies — stated plainly to the user.
