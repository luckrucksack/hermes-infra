# 0005 — the session total counts auxiliary usage, and the ledger's cost column is a type lie

Applies to: `persistence/sqlite/conversation/_store/usage.py` (update-managed core).
Not yet submitted upstream. Verified locally against the live store, not merged.

## What the coordinator asked for, and what the code actually does

The report was that `sessions.estimated_cost_usd` omits compression rows. That is true, and it
is not a bug in a write: it is the documented design of `record_auxiliary_usage`, which writes
aux calls to `session_model_usage` and deliberately leaves the `sessions` summary row alone so
that an aux call on a different model does not get attributed to the session's main model.

The cost of that design is that a session's true total is *the counters plus the aux rows*, and
every reader reporting a total has to add them. Four readers do (`oneshot.py` as
`total_including_auxiliary`, `agent/insights.py`, `web_server_profiles._merge_aux_into_by_model`,
`web_routers/analytics._merge_aux_into_rows`), two tests assert the reconciliation, and
`usage_totals` — the reader behind the sidebar total — did not.

So the fix is not in the write path. Moving aux into the `sessions` row would require deleting
the compensation from those four readers and rewriting the two tests, and it would destroy the
per-model breakdown the split exists to preserve. `usage_totals` was the reader that lied.

## What this patch changes

1. `usage_totals` adds the aux rows for the same session set, so the sidebar total counts them.
   Tokens and cost are both summed; the session filter is shared through a small `_where(alias)`.
2. `record_auxiliary_usage`'s docstring now states the invariant, names the four readers that
   honour it, and names the two traps below.

## The trap found while verifying this, which is the more expensive defect

`session_model_usage.actual_cost_usd` is declared `REAL NOT NULL DEFAULT 0`, while
`sessions.actual_cost_usd` is nullable. `_record_model_usage` therefore writes
`float(actual_cost_usd or 0.0)`, and a row with no billed figure stores **0.0 instead of NULL**.

Consequence: the store's own billed-over-estimate idiom,
`COALESCE(actual_cost_usd, estimated_cost_usd, 0)`, is inert on that table. Measured fleet-wide:
1,756 rows holding **$110.29** of `estimated_cost_usd` all read **$0.00** through it.

This cannot be fixed at the write path. The column is NOT NULL, so a writer that preserves NULL
fails with `NOT NULL constraint failed: session_model_usage.actual_cost_usd` (confirmed by
running exactly that). The fix is a schema migration dropping NOT NULL from that column, after
which `_record_model_usage` can preserve NULL and the idiom starts working. The two lines that
must change:

    persistence/sqlite/conversation/_store/usage.py:235
        float(estimated_cost_usd or 0.0), float(actual_cost_usd or 0.0), cost_status, ...

    the migration adding session_model_usage, declared as:
        actual_cost_usd REAL NOT NULL DEFAULT 0

Until then, read `estimated_cost_usd` directly, or sum the two columns separately as
`call_usage_by_route` already does. Do not use the COALESCE idiom on this table.

## Interim reader repair (applied, live, verified)

Because the write path cannot be fixed without the migration, the reader is fixed instead:
`usage_totals` now reads the ledger side as
`COALESCE(NULLIF(u.actual_cost_usd, 0), u.estimated_cost_usd, 0)`, with the sessions side left on a
plain `COALESCE` because that column is genuinely nullable. The two expressions are named locals in
the function so the asymmetry is visible rather than accidental.

Measured, fleet-wide, the rows the coordinator named:

    affected rows (actual = 0, status != 'actual')   1,755
    their estimated_cost_usd                        $109.7215
    read through a plain COALESCE                   $0.0000
    read through the interim expression             $109.7215
    whole ledger, plain COALESCE -> interim         $0.0000 -> $111.0365

Measured on the live default store by calling the patched function through
`persistence_assembly.open_persistence_reader`: `usage_totals.cost_usd` moved from **$38.1842** to
**$42.3672**, and its aux component from $0.0000 to $4.1830.

NULLIF cannot distinguish a row with no billed figure from a genuinely free call that really cost
$0.00. Today those coincide, because the free leg's estimate is also zero, so the interim expression
is correct on this data. It is not correct in principle, which is why it must be reverted to a plain
COALESCE when the migration lands: see `0006-nullable-actual-cost.MIGRATION-PLAN.md`.

## Verification (live, not synthetic)

Probe: open the real store through `persistence_assembly.open_persistence_reader`, call the
patched `usage_totals()`, and compare against the old sessions-only formula. A genuine aux write
landed at 10:11:51 during the window (a real compression/aux call, not a fabricated row).

    window 10:11:40 -> 10:15:01, default profile store
      OLD (sessions counters only):  tokens +0        cost +$0.0000
      NEW (patched usage_totals):    tokens +51,506   cost moved by the aux estimate
      aux rows in the store:         tokens +51,506   cost +$0.0119 (estimated)

The patched delta equals the aux delta exactly. The old reader moved by zero.

Tests: 69 passing across the files that touch these readers —
`test_aux_usage_accounting.py` (13), `test_worker_verbs.py` (49),
`test_oneshot_usage_file.py` (4), `test_models_analytics_dedup.py` (3).
`test_aux_usage_rows_and_merge` and `test_overview_totals_include_aux_usage` both still pass,
which is the check that the sessions-row invariant is intact.

## Numbers for session 20261205_224539_a62def

    main                  2,111 calls  44,365,512 tok  $7.6661   in the sessions row
    cache_warm              118 calls       7,245 tok  $0.1116   in the sessions row
    conduit_reply_check       2 calls       2,219 tok  $0.0002   in the sessions row
    compression             167 calls   8,475,159 tok  $3.0904   MISSING
    title_generation         35 calls      19,422 tok  $0.0039   MISSING
    vision                    1 calls       1,878 tok  $0.0005   MISSING

    column says  $7.7777        true total  $10.8727        understated by 28.5%

## Compression cost by model, all profiles (the independent check)

    gemini-3.6-flash                  48 calls   2,013,776 tok  $5.0662
    deepseek/deepseek-v4.1-flash     286 calls  12,417,508 tok  $2.7947
    gemini-3.5-flash-lite            128 calls   5,940,452 tok  $2.6056
    z-ai/glm-5.3-flash               279 calls  13,481,401 tok  $1.9927
    (four more deepseek variants)                              $0.6802
    upstage/solar-mini-4-5:free        2 calls     103,669 tok  $0.0000

Compression has cost about $13.14 to date, all of it on paid models. The two calls already
served by the free leg cost nothing for 103,669 tokens. The aux move is a real saving, but note
the premise: compression was moved to `nous/upstage/solar-mini-4-5:free`, not to
`openai-codex/gpt-5.6-terra`; gpt-5.6-terra does not appear in the compression split at all.

Going forward the omission this patch fixes is worth **tokens**, not cost: aux is 10.9M of the
default store's 107.7M tokens (10.1%) and $0.00 of its cost, because the free leg is free. The
$3.09-per-session cost gap is historical.
