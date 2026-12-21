# Schema, Extension Points, and Diagnostic Commands

## Schema & Extension Points

The gateway's internal SQLite schema (`vectors.db`) has two columns that are natural
hooks for tagging and tiering without any schema migration:

- **`metadata_json`** (TEXT, default `'{}'`): Currently empty on most records.
  Intended for structured tags. Store entity/campaign metadata here:
  `{"entity_type": "NPC", "entity_name": "Lord Alistair", "campaign": "curse-of-strahd", "session": 5}`
  The FTS index includes this column, so tagged metadata is searchable.

- **`priority`** (INTEGER, default 50): Currently static per record. Can be used
  for hot/cold tiering — boost recent records, decay stale ones — without adding
  new columns or tables.

To inspect the schema directly:

```bash
sqlite3 ~/.memory-tencentdb/memory-tdai/vectors.db ".schema l1_records"
```

## Diagnostic Commands

```bash
# Memory search test (through Hermes tools)
# Use memory_tencentdb_memory_search tool with a query

# Check gateway logs
# Logs go to stdout of the gateway process

# Check if gateway data dir is healthy
ls ~/.memory-tencentdb/memory-tdai/
# Expected: conversations/ records/ scene_blocks/ vectors.db
```
