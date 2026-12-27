# Bot review evaluation: Greptile P1 on webui PR #6745 (2026-08-04)

## The claim

Two minutes after the round-2 reply, `greptile-apps[bot]` commented a P1:
"Compression preserves a fork session's source tag … the changed resolver
unconditionally rejects any child with session_source='fork', so a user-created
fork that subsequently undergoes compression has its live continuation
discarded — GET omits the hint and chat/start returns 409 for an otherwise
valid lineage."

Plausible-sounding. If true, the fork-exclusion filter (added per maintainer
request) would strand real lineages. Evaluation needed the actual data model,
not an argument.

## The verification chain (3 evidence points + 1 structural fact)

1. **No source column**: `sqlite3 ~/.hermes/state.db ".schema sessions"` —
   columns are `id, source, user_id, model, parent_session_id, started_at,
   ended_at, end_reason, message_count, …`; NO `session_source`. Real lineage
   rows (db6f → 023130 → 031616): sealed parents get `end_reason='compression'`,
   continuations get `parent_session_id` + `source='webui'` (the surface). The
   gateway cannot inherit a field it has no column for.
2. **Materializer reads only gateway metadata**: `s.session_source =
   cli_meta.get("session_source")` at routes.py ~5076, 16000, 16025 — always
   None from gateway rows.
3. **Sole writer**: grep `session_source\s*=\s*["']` → only `/api/session/branch`
   (routes.py ~15225, "which /api/session/branch stamps session_source='fork'").
   The webui never sets it anywhere else; the gateway has no such concept
   (`pre_compression_snapshot` also absent from hermes-agent — 0 grep hits).
4. **Structural detach**: the branch handler clears `parent_session_id` when the
   parent is a compression snapshot (routes.py ~15043-15047), so a fork of a
   snapshot is never even a resolver child.

## Response pattern (what worked)

- Refuted in-thread with the evidence chain, point by point, citing paths/line
  anchors. Maintainers read bot threads — the reply keeps the PR conversation
  honest without a maintainer round-trip.
- Added a regression test pinning the bot's exact scenario:
  `test_chat_start_compressed_fork_lineage_still_resolves` — a fork sidecar
  sealed as a snapshot (`session_source="fork"`, `pre_compression_snapshot=True`)
  with a materialized continuation resolves to the continuation. 9/9 green.
- Framed the test as the tripwire: "if the gateway ever grows a session_source
  column and starts copying it, this test goes red and the filter gets
  revisited" — converts a refutation into a monitored guarantee.

## False-green fixture case (the fork-fixture vacuum)

Separate issue the same day: the fork-exclusion test PASSED on old code, which
should have been impossible (old resolver picked the newest child). Root cause:
the fixture passed `updated_at=9999999999.0` to the `Session` constructor, but
the model IGNORES that kwarg — both children got save-time stamps, so the old
`max()` heuristic picked the continuation only because it was saved LAST (seed
order). The test passed for the wrong reason; it was not a discriminator.

Fix: probe what the model actually persists (getattr on the created object),
drop the dead kwarg, and reorder the seed so the DECOY is saved last — then the
old code selects the decoy and the test goes properly red (6 failed / 2 passed
without the fix, 8/8 with it).

## Rules distilled

- A test that can't go red on old code proves nothing; find out WHY it passed
  before trusting it.
- Bot claims: verify the mechanism (field writers, schema, real rows), then
  refute or concede with evidence; pin the conclusion with a test.
