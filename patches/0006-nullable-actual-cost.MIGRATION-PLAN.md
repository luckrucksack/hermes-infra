# 0006 — Migration plan: make `session_model_usage.actual_cost_usd` nullable

**Status: PREPARED, NOT EXECUTED.** Nothing in this document has been run. The 12 live stores
are untouched by it. Companion to `0005-session-cost-includes-aux.patch`, which carries the
interim reader fix.

## 1 · What this fixes, and what it does not

`session_model_usage.actual_cost_usd` is declared `REAL NOT NULL DEFAULT 0` in all 12 stores,
while `sessions.actual_cost_usd` is nullable. Because the column cannot be NULL, a row with no
billed figure stores `0.0`, and the store's own billed-over-estimate idiom,
`COALESCE(actual_cost_usd, estimated_cost_usd, 0)`, prefers that 0.0 and hides the estimate.

Measured fleet-wide on 2026-12-21:

- 1,755 rows carry `actual_cost_usd = 0` with a cost status that is not `actual`
- those rows hold **$109.7215** of `estimated_cost_usd` and sum to **$0.00** through the idiom
- the whole ledger through the idiom: **$0.0000**, against **$111.0365** with the distinction restored
- only 8 rows in the fleet carry a real billed figure, so the ambiguity is not theoretical, it is
  the overwhelming majority of the table

This migration is the durable fix. The 0005 patch is the interim one and is already live; this
plan exists so the interim repair can be retired rather than becoming permanent.

## 2 · Scope and the constraint that shapes it

| store | usage rows | affected rows | estimate hidden | db size |
|---|---|---|---|---|
| default | 1,069 | 1,061 | $71.0481 | 1,802.5 MB |
| ai-study-research-and-tutoring | 13 | 13 | $1.3323 | 11.3 MB |
| book-editor | 55 | 55 | $7.4812 | 126.6 MB |
| bosgame-b1 | 13 | 13 | $0.3578 | 6.3 MB |
| daily-briefing | 64 | 64 | $0.2406 | 23.0 MB |
| eberron-campaign | 7 | 7 | $0.1019 | 2.8 MB |
| extremophilia-actual-play | 79 | 79 | $4.8418 | 77.2 MB |
| machinery-2 | 0 | 0 | $0.0000 | 0.5 MB |
| machinery | 10 | 10 | $0.0434 | 1.3 MB |
| music | 308 | 308 | $10.7257 | 268.9 MB |
| case-support | 41 | 41 | $3.6620 | 30.9 MB |
| ttrpg | 104 | 104 | $9.8868 | 151.3 MB |
| **fleet** | **1,763** | **1,755** | **$109.7215** | **2,502.4 MB** |

Free space at the time of writing is 11 GiB on `/dev/disk3s5`, and `disk-guard` targets 8 GB with
a PANIC rung at 5 GB. **Do not back up all 12 stores at once**: 2.5 GB of copies would put free
space at the 8 GB target line. Per-store sequential backup (back up, migrate, verify, delete the
copy, next store) holds peak usage at one store, 1.8 GB worst case.

The table itself is **360 KB across all 12 stores** (0.4 MB of 2.5 GB). So the backup that matters
is a table-scoped dump, not a database copy. The database copy is the belt-and-braces option and
is only worth its space for the default store, if at all.

SQLite is 3.54.0. The 12-step rebuild below is still required: SQLite cannot drop a NOT NULL
constraint in place, and `ALTER TABLE ... DROP COLUMN` removes a whole column, not a constraint.

## 3 · Preconditions, per store

1. No writer for that store for the duration. The rebuild holds an exclusive lock and, more to the
   point, `DROP TABLE` + `RENAME` changes the table identity under any concurrent prepared
   statement. Stop the gateway that owns the store (`hermes gateway stop`, and for a profile store
   the profile's gateway) before touching it. Do not run this while a session is active.
2. Free space at or above 8 GB before starting each store, checked with `df -h /System/Volumes/Data`.
3. The store's `schema_version` recorded before the change, so a later startup does not
   re-interpret the store as older than it is.

## 4 · Backup, per store

Table-scoped, which is the one that gets restored in a rollback:

    sqlite3 "<store>" ".dump session_model_usage" > "<backup-dir>/<store-name>.session_model_usage.sql"

Verified on the default store: this writes 277,603 bytes, captures the `CREATE TABLE` and all
1,069 rows, and **does not capture the two indexes**. The restore path must recreate them itself,
which is why they are listed in §7. A restore was round-tripped into an empty database during
preparation: 1,069 rows, no errors, schema intact.

Full-copy option, for the default store only if it is wanted:

    sqlite3 "<store>" ".backup '<backup-dir>/<store-name>.state.db.pre-0006'"

`df -h` before and after this line, per the disk rule. 1.8 GB for the default store.

## 5 · The exact statements, per store

Run against one store, inside one transaction. `PRAGMA foreign_keys` cannot be changed inside a
transaction, so the OFF is outside it and the `foreign_key_check` is inside.

    PRAGMA foreign_keys=OFF;
    BEGIN IMMEDIATE;

    CREATE TABLE session_model_usage_new (
        session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
        model TEXT NOT NULL,
        billing_provider TEXT NOT NULL DEFAULT '',
        billing_base_url TEXT NOT NULL DEFAULT '',
        billing_mode TEXT NOT NULL DEFAULT '',
        task TEXT NOT NULL DEFAULT '',
        api_call_count INTEGER NOT NULL DEFAULT 0,
        input_tokens INTEGER NOT NULL DEFAULT 0,
        output_tokens INTEGER NOT NULL DEFAULT 0,
        cache_read_tokens INTEGER NOT NULL DEFAULT 0,
        cache_write_tokens INTEGER NOT NULL DEFAULT 0,
        reasoning_tokens INTEGER NOT NULL DEFAULT 0,
        estimated_cost_usd REAL NOT NULL DEFAULT 0,
        actual_cost_usd REAL,
        cost_status TEXT,
        cost_source TEXT,
        first_seen REAL,
        last_seen REAL,
        PRIMARY KEY (session_id, model, billing_provider, billing_base_url, billing_mode, task)
    );

    INSERT INTO session_model_usage_new SELECT * FROM session_model_usage;

    DROP TABLE session_model_usage;
    ALTER TABLE session_model_usage_new RENAME TO session_model_usage;

    CREATE INDEX idx_session_model_usage_model ON session_model_usage(model);
    CREATE INDEX idx_session_model_usage_session ON session_model_usage(session_id);

    PRAGMA foreign_key_check;
    COMMIT;
    PRAGMA foreign_keys=ON;

Two things about this block are load-bearing and neither is cosmetic.

**`actual_cost_usd REAL` with no `DEFAULT 0`.** Matching `sessions` is the point: no default means
an omitted column writes NULL, which is what "no billed figure arrived" should mean.

**The PRIMARY KEY must stay the full six columns** (`session_id, model, billing_provider,
billing_base_url, billing_mode, task`). `_heal_session_model_usage_pk` (`_schema.py:1099`) rebuilds
this table on every startup *if the PK lacks `task`*, and it rebuilds it from
`_SESSION_MODEL_USAGE_HEAL_DDL` — which still carries the NOT NULL form unless §6 has landed. A PK
that loses a column does not just break the index, it hands the table back to the heal path that
reverts this migration. `SELECT *` in the INSERT is safe because the column order above is
identical to the live table's; do not reorder it.

## 6 · The code changes that must land with it

The migration alone is undone or made wrong by three other files.

1. `persistence/sqlite/_schema.py:143` — `actual_cost_usd REAL NOT NULL DEFAULT 0` inside
   `_SESSION_MODEL_USAGE_HEAL_DDL` (`:129`). `_SESSION_MODEL_USAGE_V22_DDL` (`:151-155`) is derived
   from it and follows automatically.
2. `persistence/sqlite/_schema_ddl.py:318` — the same line in the second DDL source. A store
   created fresh would otherwise get NOT NULL while existing ones do not, and the two DDL sources
   must not disagree.
3. `persistence/sqlite/conversation/_store/usage.py:235` — `float(actual_cost_usd or 0.0)`. Becomes
   `None if actual_cost_usd is None else float(actual_cost_usd)`. **This cannot land before the
   migration**: with the column NOT NULL it fails every write with `NOT NULL constraint failed:
   session_model_usage.actual_cost_usd`, which is how the constraint was confirmed.
   The upsert at `:67` then needs `actual_cost_usd + COALESCE(excluded.actual_cost_usd, 0)`, because
   once NULL is storable, `NULL + anything` would wipe a previously recorded billed figure.
4. The 0005 interim reader must be **reverted in the same change**: `ledger_cost` in `usage_totals`
   goes from `COALESCE(NULLIF(u.actual_cost_usd, 0), u.estimated_cost_usd, 0)` back to a plain
   `COALESCE(u.actual_cost_usd, u.estimated_cost_usd, 0)`. NULLIF cannot tell a row with no billed
   figure from a genuinely free call, and after this migration those are different things. Leaving
   it in place converts a correct interim repair into a permanent overstatement of free-leg calls.

Recommended shape: land it as an idempotent startup heal in `_init_schema`, beside
`_heal_session_model_usage_pk`, checking `PRAGMA table_info(session_model_usage)` for
`notnull = 1` on `actual_cost_usd` and rebuilding only when it finds it. The codebase already does
exactly this for a drifted column: the comment at `_schema.py:1106` records that a
reconciler-added `active` column could arrive without its `NOT NULL DEFAULT 1` (PRAGMA showed
`(17,'active','INTEGER',0,None,0)`), and the fix was an idempotent repair running unconditionally
on every startup. A one-off script has to be remembered and re-run per store; a heal is
self-applying and testable. This also removes the need for §7 to be run by hand at all.

## 7 · Backfill, after the rebuild

Once the column is nullable, the rows that never had a billed figure have to stop claiming 0.0:

    UPDATE session_model_usage
       SET actual_cost_usd = NULL
     WHERE actual_cost_usd = 0
       AND COALESCE(cost_status, '') != 'actual';

`cost_status` is the discriminator and it is the only one available: a row written as `actual` has a
real billed figure that may legitimately be 0.00 (the free leg is genuinely free), so only rows
whose status is not `actual` are reset. Expected counts, from §2: 1,755 rows across the fleet,
$109.7215 of estimate becoming visible. The statement is idempotent; re-running it changes nothing.

If §6 is landed as a startup heal, the backfill belongs inside it, in the same transaction as the
rebuild, so a store can never be half-migrated.

## 8 · Verification, per store

Run each of these against every store and record the numbers before and after. The counts are the
assertion; a plan with no expected values cannot fail.

    -- 1. the shape changed
    sqlite3 "<store>" "PRAGMA table_info(session_model_usage);" | grep actual_cost_usd
    --   before: ...|actual_cost_usd|REAL|1|0|0     (notnull=1)
    --   after:  ...|actual_cost_usd|REAL|0|None|0  (notnull=0, no default)

    -- 2. nothing was lost: row count must equal §2's "usage rows"
    sqlite3 "<store>" "SELECT COUNT(*) FROM session_model_usage;"

    -- 3. the PK still has all six columns, or the heal path reverts this
    sqlite3 "<store>" "PRAGMA index_list(session_model_usage);"
    --   the pk index must still be unique over 6 columns; sqlite_autoindex_session_model_usage_1

    -- 4. the indexes came back
    sqlite3 "<store>" "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='session_model_usage';"
    --   idx_session_model_usage_model, idx_session_model_usage_session, sqlite_autoindex_session_model_usage_1

    -- 5. structural integrity and no broken FK
    sqlite3 "<store>" "PRAGMA integrity_check; PRAGMA foreign_key_check;"
    --   "ok" and no rows

    -- 6. the backfill landed: must be 0
    sqlite3 "<store>" "SELECT COUNT(*) FROM session_model_usage WHERE actual_cost_usd = 0 AND COALESCE(cost_status,'') != 'actual';"

    -- 7. THE POINT: the idiom now reads the money. Must equal §2's estimate column, +0.0000
    sqlite3 "<store>" "SELECT ROUND(SUM(COALESCE(actual_cost_usd, estimated_cost_usd, 0)), 4) FROM session_model_usage;"

Fleet totals to assert: 1,763 rows preserved, $109.7215 recovered through the idiom, 8 rows still
carrying a real billed figure, 0 rows left in the ambiguous state.

Then, on one store, the behavioural check: call the real reader and confirm the interim NULLIF and
the post-migration plain COALESCE agree, which is what licenses reverting §6.4.

## 9 · Rollback, per store

Rollback is a table restore, and it is cheap because the dump is table-scoped:

    PRAGMA foreign_keys=OFF;
    BEGIN IMMEDIATE;
    DROP TABLE session_model_usage;
    -- then the backup, then the two indexes it does not contain:
    --   .read "<backup-dir>/<store-name>.session_model_usage.sql"
    CREATE INDEX idx_session_model_usage_model ON session_model_usage(model);
    CREATE INDEX idx_session_model_usage_session ON session_model_usage(session_id);
    COMMIT;
    PRAGMA foreign_keys=ON;
    PRAGMA foreign_key_check;

The dump restores the NOT NULL form, so rollback must also revert §6.3 and §6.4 (the writer's NULL
handling and the reader's NULLIF) or the writer starts failing again. Roll back the code and the
schema together, or neither.

Rollback loses nothing written between the migration and the restore: the dump is a point-in-time
snapshot, so any usage row written in that window is dropped by it. Keep the window short.

## 10 · Risks, honestly

- **The one that silently undoes it**: a rebuilt table whose PK has lost a column is handed back to
  `_heal_session_model_usage_pk`, which rebuilds from a DDL that still says NOT NULL unless §6.1
  lands first. Order matters: DDL sources first, then the migration.
- **The writer fix is not inert**: landing §6.3 before the schema change fails every ledger write.
  Confirmed, not theorised.
- **`_reconcile_columns` will not do this for us**: read at `_schema.py:843`, it only issues
  `ALTER TABLE ... ADD COLUMN` for columns that are missing entirely and never compares `notnull`.
  So the change survives startup, and equally, nothing applies it for us.
- **A concurrent writer during the rebuild**: brief lock, but a `DROP`/`RENAME` under a prepared
  statement is not a lock problem, it is a correctness one. Stop the writer.
- **Not the `writable_schema` trick**: editing `sqlite_master` directly would avoid the rebuild, and
  it is a documented way to do this. Rejected: on a 360 KB table the rebuild is milliseconds, and
  the trick leaves the file in a state that depends on a later `PRAGMA integrity_check` to catch a
  mistake. Not worth it here.

## 11 · What was not done

Nothing in this document has been executed. The 12 stores still carry `REAL NOT NULL DEFAULT 0`. The
only change applied so far is the interim reader fix in `0005-session-cost-includes-aux.patch`,
which needs no migration and is live and verified.
