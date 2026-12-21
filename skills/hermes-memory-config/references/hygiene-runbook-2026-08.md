# Hygiene runbook — learned 2026-08-03 (main store)

Facts about the store that are NOT obvious and cost real debugging:

## 1. FTS5 keeps its own text copies
`l1_fts` and `l0_fts` are REGULAR fts5 tables (no external content) — they hold
`content` (searchable) and `content_original` (display) copies of the text.
Search returns `content_original`. Direct `UPDATE l1_records` / `l0_conversations`
does NOT touch FTS → old content (including secrets) keeps leaking via search.
**After any direct content mutation, rebuild both indexes:**

    DELETE FROM l1_fts;
    INSERT INTO l1_fts (content, content_original, record_id, type, priority, scene_name,
      session_key, session_id, timestamp_str, timestamp_start, timestamp_end, metadata_json)
    SELECT content, content, record_id, type, priority, scene_name, session_key, session_id,
      timestamp_str, timestamp_start, timestamp_end, metadata_json FROM l1_records;
    -- same pattern for l0_fts (message_text, message_text_original, ... FROM l0_conversations)

Rebuild also cleans FTS orphans (l1_fts had 150 rows vs 140 records).

## 2. Secrets must be scrubbed from BOTH L1 and L0
Raw conversation messages (`l0_conversations.message_text`) are where tokens/keys
were originally pasted. Scrub l1_records + l0_conversations, then rebuild FTS
(above). Regex: `ak_[A-Za-z0-9_]{10,}` (note: `{10,}` alone misses keys with
underscores in the middle — `ak_bEiYGm95C_5rsycC` needs the `_` in the class).

## 3. Supersede markers are provenance-only in the main store
The gateway search (vector = pure `distance`, FTS = pure `bm25`) does NOT filter
or rank by `metadata_json.superseded_by`, and priority is not consulted in
ranking either. So: supersedes are provenance-only — they preserve history,
but do NOT change recall. Ensure the CORRECT current fact exists as its own
record (it outranks by recency/scene when both are relevant). Plugin search
results do not surface metadata_json.

## 4. needsReindex is computed, never consumed
`VectorStore.init()` returns `needsReindex` on embedding-config change (drops
vector tables!) but NOTHING in the gateway calls `reindexAll()`. Changing the
embedding config = vectors wiped with no rebuild. Manual path (official API):

    cd ~/.memory-tencentdb/memory-tdai
    set -a; source ~/.hermes/.env; set +a
    ~/.memory-tencentdb/node_modules/.bin/tsx ~/.hermes/scripts/reindex-memory-store.ts

Script uses `new VectorStore(dbPath, 2048)` + `init(providerInfo)` +
`reindexAll(embedFn)` (per-record delete+insert transactions — safe while the
gateway runs; WAL). `tsx` lives at the PARENT node_modules
(`~/.memory-tencentdb/node_modules/.bin/tsx`), not memory-tdai's.

## 5. Store layout
- Records/vectors live in SQLite: `~/.memory-tencentdb/memory-tdai/vectors.db`
  (NOT json files in records/ — those are L0 session logs)
- `embedding_meta.embedding_provider_info` = provider/model/dims hash; init
  compares against it — matching config → `needsReindex: false`
- L2/L3 files are UTF-8 markdown (read_file may flag them binary — read via
  python or grep; write back as UTF-8)
- WAL-safe backups: `sqlite3 vectors.db ".backup '<file>'"` (NOT `cp`)

## 6. Verification
After hygiene: search via the plugin (`memory_tencentdb_memory_search`) for
queries targeting scrubbed content — confirm `[REDACTED]` appears and no raw
secret strings remain in results. Also check `l0_conversations` count of
`[REDACTED]` hits (12 were scrubbed on 2026-08-03).

## 7. Querying vectors (sqlite-vec gotchas) — learned the hard way

- **Plain `sqlite3` CLI fails SILENTLY on vec0 tables.** Any query touching
  `l1_vec` / `l0_vec_rowids` errors ("no such module: vec0") — with `2>/dev/null`
  it looks like a legit `0`/empty result. You WILL draw wrong conclusions
  (a false "0 orphans" cost real time). Always use the extension-loaded probe
  (`memory-store-tool.ts coverage`) for vector-table queries.
- **node:sqlite options:** the store opens with `new DatabaseSync(path, { allowExtension: true })`.
  `enableExtensionLoading` is NOT the option name, and `readOnly: true`
  blocks extension loading entirely ("extension loading is not allowed").
- **tsx (cjs output): no top-level await** — wrap everything in `async function main()`
  including dynamic imports, or esbuild fails with "Top-level await is not
  supported with the cjs output format".
- **True orphan vectors:** `l1_vec` rows whose `record_id` is not in
  `l1_records` (leftovers from deleted records / dead-key era). The gateway
  logs `[L1-search] ... has vector but NO metadata (orphan)` for each one on
  every search. `reindexAll()` does NOT clean them (delete+insert only touches
  existing records). Cleanup:
  `DELETE FROM l1_vec WHERE record_id NOT IN (SELECT record_id FROM l1_records);`
  (5 orphans existed on 2026-08-03; verify with the probe after deleting.)
- **Coverage probe:** `memory-store-tool.ts coverage` prints
  `L1: records/vectors/orphans` and `L0: conversations/vectors` (run via
  `~/.memory-tencentdb/node_modules/.bin/tsx ~/.hermes/scripts/memory-store-tool.ts <cmd>`).

## 8. Junk sweeps (purge-junk) + jsonl archives

- **purge-junk**: classified hard-delete in `memory-store-tool.ts` — deletes
  records + vectors + FTS rows in ONE transaction (python/sqlite3 CLI cannot
  touch vec0 — must go through the extension-loaded tool). Backup first
  (`.backup`). The 2026-08-03 sweep removed 91 records (DM/PAL/research/
  resolved/stale/dup/obsolete), leaving 51. Hard-delete replaces supersede
  when the user calls content junk — user's call wins.
- **jsonl archives** (`records/` L1 fallback + `conversations/` L0 mirror):
  written on capture, REGENERATE on next write — but never rewritten
  retroactively. After a hygiene pass they still hold pre-hygiene content
  (unredacted secrets, deleted junk). Clearing them is safe: SQLite is
  authoritative and the gateway never re-imports them into SQLite
  (l1-reader.ts uses them only when VectorStore is degraded).

## 9. Single source of truth for keys

- The gateway yaml supports `${ENV_VAR}` expansion (verified 2026-08-03 —
  `apiKey: ${OPENROUTER_API_KEY}` works; the gateway inherits its parent
  process env). Never store literal keys in the yaml — reference the env var.
- Bridge scripts must read keys from env, not hardcode (see
  `composio_drive.py` pattern: env → dotenv fallback → clear error).
- Duplicate-named env vars (MEMORY_TENCENTDB_LLM_API_KEY / TDAI_LLM_API_KEY)
  are the gateway's own config surface (consumed by the gateway process), not
  junk — they carry the same DeepSeek key and must stay.
- The `dashboard.basic_auth.password` in config.yaml was a dead weak default
  ('2222', consumed by nothing in the active codebase) — removed.

## 10. L0 session purge (purge-sessions) — 2026-08-03

When raw conversation rows (`l0_conversations`) for dead sessions are junk and
the user wants them gone (they only surface via explicit conversation_search):

- **Keep-set check FIRST:** a session must NOT be purged if any KEPT L1 record
  anchors to it. `l1_records.session_key` is the join (source_message_ids is
  NOT stored in metadata_json — don't go looking for it). Only purge sessions
  whose records were ALL deleted (e.g. PAL-era fragments). Real example: the
  Jul 5 session anchored 10 kept records and was retained despite being
  PAL-era; 7 zero-record sessions (41 messages) were purged.
- **3-table sync in one transaction:** `l0_vec_rowids` (id = record_id),
  `l0_fts` (record_id column), `l0_conversations`. `memory-store-tool.ts
  purge-sessions <key…>` does exactly this — do not hand-roll via sqlite3 CLI
  (vec0 tables fail silently).
- **jsonl mirrors:** the daily `conversations/<date>.jsonl` files for purged
  days were already cleared (§8); if they still exist, they regenerate on next
  capture — no re-import into SQLite.
- **Verify:** coverage (L0 conversations/vectors must match, 0 orphans) +
  `memory_tencentdb_conversation_search` for a phrase from the purged sessions
  — results may still legitimately surface from KEPT sessions that mention the
  same topics; check the session_key of hits, not just the keyword.
- **Credential-consolidation corollary:** during any API-key single-source
  pass, sweep `~/.hermes/scripts/*.py|*.sh` for hardcoded keys (found the live
  Composio key hardcoded in composio_drive.py) — same env → dotenv fallback →
  clear-error pattern as the gateway yaml (§9).

## 11. memory-store-tool commands

`~/.hermes/scripts/memory-store-tool.ts` is the unified CLI:

- `coverage` — L1/L0 vector counts + orphans + FTS sync.
- `verify` — dims, distinctness, embedding_meta.
- `delete-orphans`
- `reindex` — full L1+L0 re-embed via the official `VectorStore.reindexAll`.
- `semantic-test <query>` — vector-only search proof.
- `purge-junk` — classified junk sweep.

Targets the default store unless `MEMORY_STORE_DB=<path>/vectors.db` is set — use
that to work on any profile's store. Run:
`~/.memory-tencentdb/node_modules/.bin/tsx ~/.hermes/scripts/memory-store-tool.ts <cmd>`
(needs `OPENROUTER_API_KEY` in env for reindex/semantic-test).
