# v2 Admin API: content-level edits with vector sync (verified 2026-08-05)

The legacy endpoints the Hermes plugin uses (`/recall`, `/capture`, `/search/memories`,
`/search/conversations`, `/session/end`, `/seed`) are capture/query only. For **deletes,
scene-block rewrites, and persona edits**, use the v2 admin router, it maintains
vectors.db consistently (deletes remove vectors, writes re-embed and refresh the scene index).

## Auth (both layers)

- `Authorization: Bearer <TDAI_GATEWAY_API_KEY>` (from `~/.hermes/.env`)
- `x-tdai-service-id: <anything non-empty>` in standalone mode (single data dir,
  `TDAI_GATEWAY_CONFIG` set) the VALUE IS IGNORED; the 401 fires only on a missing
  header. In service mode it selects the instance store. `"hermes-default"` works.

## Store layout (data dir, e.g. `~/.memory-tencentdb/memory-tdai/`)

- `persona.md` L3 persona synthesis. Ends with a `## 🗺️ Scene Navigation` footer
  (auto-rebuilt). Edit via `/v2/core/write`.
- `scene_blocks/*.md` L2 scene blocks, each with a `-----META-START-----` header
  (created/updated/summary/heat) that the write handler manages. Edit via `/v2/scenario/write`.
- `records/<date>.jsonl` L1 structured memories (one JSON per line).
- `conversations/<date>.jsonl` L0 raw messages. **Append-only mirror**: the v2
  conversation/delete removes from DB + vectors but DOES NOT scrub these files,
  remove lines manually after an API delete.

## Endpoints (all POST, `/v2/` prefix, JSON body)

- `conversation/delete` `{"message_ids": [...]}` (max 100) XOR `{"session_id": "..."}`
  (mutually exclusive; 400 otherwise). Deletes L0 + vectors. Does NOT touch the jsonl mirror.
- `atomic/delete` record-level L1 delete (schema in `src/gateway/generated/schemas.js`).
- `scenario/write` `{"path": "file.md", "content": "...", "summary": "..."}`.
  - Path is relative to `scene_blocks/` and **must already exist** (404 otherwise; no upsert).
  - Pass content WITHOUT the META block: the handler rebuilds META, preserving
    `created`/`heat`, updating `updated`, and setting `summary` only if provided.
  - Syncs L2 to VDB (re-embed) + refreshes the scene index.
- `scenario/rm` `{"path": "file.md"}` (or `dir/` to remove all under it); removes VDB profiles too.
- `core/read` returns `{content, created_at, updated_at}`.
- `core/write` `{"content": "..."}` only (no path). `stripSceneNavigation` runs server-side,
  so pass the persona body WITHOUT the Scene Navigation footer. Syncs L3 to VDB.

Response envelope: `{code: 0, message: "ok", request_id, data}` HTTP 200 with `code=0`
means success; a 200 with `code!=0` or an HTTP error carries the real failure.

## The purge workflow (proven on the default store, 2026-08-05)

To remove a content class (e.g. campaign material) from a store:

1. Map where it lives: grep the four layers, persona, scene_blocks, records, conversations,
   plus built-in `~/.hermes/memories/MEMORY.md` / `USER.md` (separate stores, same purge intent).
2. Records first: if L1 has matching records, delete via `atomic/delete` (or supersede).
3. L0 messages: collect `id` fields of matching lines from the jsonl mirrors, call
   `conversation/delete`, then rewrite the jsonl files dropping those ids (they're not
   scrubbed by the API). Verify with a second pass.
4. Scene blocks: rewrite via `scenario/write` with the cleaned body (content WITHOUT
   META; pass cleaned `summary`). Preserve all non-target content, surgical replacements
   beat wholesale rewrites.
5. Persona: `core/write` with cleaned body (no nav footer).
6. Verify: `grep -c -i "<terms>"` across persona.md, scene_blocks/*, records/*, conversations/*
   → expect 0. Remember: new talk in the profile keeps re-entering L0 until it moves elsewhere.

Keep deliberately: messages that merely *mention* the target topic inside infra
diagnostics; the target's own profile name (infra vocabulary, unavoidable).

## Multi-profile instances (separation pattern)

- Per-profile `.env` keys: `MEMORY_TENCENTDB_GATEWAY_HOST/PORT` (the port actually in
  force is the store's own `.gateway-port` record, which wins when it is free: 8420 for
  the default, a port from 8430 up for each named profile),
  `TDAI_DATA_DIR` (per-instance store), `MEMORY_TENCENTDB_GATEWAY_CMD` (spawn command the
  plugin runs on demand if the port is down).
- A profile whose gateway is NOT running = dormant: port refuses connections, its cron
  never fires (check `profiles/<name>/cron/executions.db` empty table = never ran),
  its store stays untouched. The launchd wrapper sources ONLY the default profile's `.env`,
  so only the default instance is always-on.
- Profile-scoped cron: jobs in `profiles/<name>/cron/jobs.json` fire only while that
  profile's gateway process runs (scheduler is per-profile).
- Isolation boundary is the profile, not the process: both profiles share the filesystem
  (campaign artifacts on disk are readable by either), so "separate memory" means the
  stores, not the disk.

## A dormant port is NOT a fault: never report it as breakage

Ports, data dir, and spawn command live in each profile's `.env`
(`MEMORY_TENCENTDB_GATEWAY_PORT`, `TDAI_DATA_DIR`,
`MEMORY_TENCENTDB_GATEWAY_CMD`); the agent plugin's `GatewaySupervisor`
starts that profile's gateway ON DEMAND when the profile runs a turn, and only
the DEFAULT store is supervised by launchd
(`com.hermes.tencentdb-gateway`). So `curl` to a profile's port from outside returns
nothing whenever the profile is idle, that is normal, not an outage. Verify a
profile's memory by exercising the profile (one-shot turn) and reading its
gateway/store, not by probing its port from the default profile's session.

## v2 atomic/query shape mismatch

The `POST /v2/atomic/query` endpoint may return records in a non-standard
shape (e.g., results nested under unexpected keys, or missing metadata fields).
When the API returns unexpected shapes, fall back to direct SQLite writes for
metadata-only updates:

```python
# Safe fallback: write metadata_json directly to SQLite
conn = sqlite3.connect(str(db_path))
conn.execute(
    "UPDATE l1_records SET metadata_json = ?, updated_time = ? WHERE record_id = ?",
    (json.dumps(metadata), timestamp, record_id),
)
conn.commit()
```

The gateway's own capture pipeline writes `metadata_json` through this path,
so direct SQLite writes are safe for metadata-only changes, they won't
conflict with the running gateway as long as you're only touching metadata_json
and not content fields during active extraction.
