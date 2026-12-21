# Update-safety contract

Owner requirement (2026-12-05): whenever Hermes, the `memory_tencentdb` plugin,
or the TencentDB sidecar is updated, nothing here breaks — and if it does, the
break is loud and named, not silent.

Re-verify everything below in one command:

```
~/.hermes/skills/memory-dream/scripts/verify-contract.sh          # ~10 s, read-only
~/.hermes/skills/memory-dream/scripts/verify-contract.sh --strict # embeddings too
```

Exit 0 = every dependency intact (warnings are the known embedding gap).
Exit 1 = a hard dependency moved; fix it before running a dream pass.
Exit 3 = the store or sidecar is unreachable.

## What we depend on

| Dependency | Where it comes from | Used by |
| --- | --- | --- |
| `~/.memory-tencentdb/memory-tdai/vectors.db` | sidecar data dir; `$MEMORY_STORE_DB` overrides (profile stores: `~/.memory-tencentdb/{case-support,ttrpg}-memory/`) | every script |
| `l1_records(record_id, content, type, priority, scene_name, metadata_json, timestamp_start)` | sidecar schema | supersede, live_rows, eval |
| `l1_fts(record_id, …, metadata_json UNINDEXED)` | sidecar FTS5 index | live_rows search, keyword recall |
| `l1_vec` / `l0_vec` + `*_rowids` (sqlite-vec, 2048-dim float32) | sidecar vector index | recall (currently dead, see embedding-health) |
| `l0_conversations(record_id, session_key, role, message_text, recorded_at)` | sidecar schema | grounding, coverage |
| `embedding_meta(key, value)` — `{"provider","model","dimensions"}` | sidecar | embedding probe, reembed guard |
| the embedding **model** itself (`gemini-embedding-001`, 2048 dims, Google OpenAI-compatible `/embeddings`) | `memory.embedding` in `tdai-gateway.yaml` | recall, reembed |
| metadata keys `superseded_by`, `superseded_reason`, `invalidated_at`, `superseded_date`, `supersedes` | ours, inside the free-form `metadata_json` | supersede, live_rows |
| `POST /search/memories {query, limit} -> {results, total, strategy}` | sidecar `127.0.0.1:8420`, Bearer `TDAI_GATEWAY_API_KEY` | eval, probe |
| `GET /health` (unauthenticated) | sidecar | verify-contract |
| `memory.embedding.{provider, model, dimensions, sendDimensions}` | `~/.memory-tencentdb/memory-tdai/tdai-gateway.yaml` | embedding probe |
| `~/.hermes/memory-dream/supersession/` | ours: row backups, store snapshots | `--undo` |
| `~/.memory-tencentdb/node_modules/sqlite-vec-darwin-arm64/vec0.dylib` | sidecar install | `reembed.py` (writes vectors), `selftest` |

Nothing in this skill imports the sidecar's TypeScript, patches
`node_modules/`, or lives inside `~/.hermes/hermes-agent/`. An update can
replace all three and only the *contract* above has to hold.

## Why the metadata route survives updates

`metadata_json` is a free-form TEXT column the sidecar already uses for
`activity_start_time`, `decayed_from`, `merged_from`, `hygiene` and two
hand-written `superseded_by` pairs. It is not in any schema the provider
validates, it is not indexed, and it is not rewritten by the provider's own
writes. Invalidation is therefore additive: if a future sidecar drops support
for the keys, the rows are still readable and the edges are still in the store
for a human to see — no migration, no data loss.

## The embedding path (the one that failed silently for 19 days)

Two failure modes, both invisible unless something looks:

1. **The model endpoint disappears.** OpenRouter removed every embedding model
   from its catalog; the configured `nvidia/llama-nemotron-embed-vl-1b-v2:free`
   began returning HTTP 404 while `/health` still reported
   `embeddingService: true`. Recall silently degraded to keyword-only.
2. **New rows stop being vectorized.** The sidecar writes the record anyway and
   logs `will write metadata only` at DEBUG level.

The check that catches both, and the one the dream pass runs first:

```
python3 ~/.hermes/skills/memory-dream/scripts/embedding_probe.py   # exit 1 = dead
```

It fails on either signal — `/search/memories` answering `strategy=fts` (no
vector leg) or the newest L1 record having no vector row — and prints
`EMBEDDER DEAD` with the reason. Do not treat `embeddingService: true` in
`/health` as evidence; it reports configuration, not function.

Repair order after an embedding change:

1. Point `memory.embedding` at a model that exists, with `dimensions` matching
   the store (2048) and `sendDimensions: true` when the model supports
   truncation.
2. Restart the sidecar. It detects the config change and **drops**
   `l1_vec`/`l0_vec` itself — old vectors are a different space and cannot be
   reused.
3. `python3 scripts/reembed.py` — nothing in the package calls `reindexAll`, so
   this is what refills the tables. Batched, resumable, token-cost printed,
   paced for free-tier quotas (`--rpm`, `--tpm`).
4. `embedding_probe.py` must say `verdict: live`, then `memory_eval.py` for the
   score.

## If a dependency changed

1. `verify-contract.sh` names the broken item (missing table/column, unparsable
   `metadata_json`, unreachable sidecar, ungrounded corpus).
2. Read the new schema: `sqlite3 <db> "pragma table_info(l1_records)"` — do not
   guess. If a column was renamed, update `REQUIRED` in `scripts/live_rows.py`
   and the `need` map in `scripts/verify-contract.sh`; both fail loudly by
   design rather than doing nothing.
3. If `metadata_json` is gone, stop. Supersession cannot be expressed without
   it — report to the owner, do not invent a column.
4. If the sidecar route or port changed, fix `DEFAULT_URL` in
   `scripts/memory_eval.py` / `scripts/embedding_probe.py` and the `URL` line in
   `verify-contract.sh`; the plugin's client (`~/.hermes/plugins/memory_tencentdb/client.py`)
   names the new port in `base_url`.
5. If the eval corpus drifted from the store (`--verify-grounding` fails), the
   *corpus* is stale, not the code: fix the item's `source_record`/`expect`, or
   drop it, and note the change in `references/eval-baseline.md`.
6. Re-run `verify-contract.sh` until it exits 0 (a dead embedder is a warning,
   not a hard failure — it is a separate migration, see embedding-health.md).

## Write discipline (unchanged by updates)

- Analysis and reporting open the store `mode=ro`. Only `supersede.py` writes,
  and it backs up the exact rows it touches before writing (`--undo` restores
  the bytes) plus an optional whole-store snapshot (`--full-backup`).
- `supersede.py` refuses a row that already points at a different successor,
  so a re-run cannot fork an edge.
- No cron, no daemon, no resident process: the eval and the verification are
  steps the dream pass runs, per the owner's "cron is a last resort" rule.
