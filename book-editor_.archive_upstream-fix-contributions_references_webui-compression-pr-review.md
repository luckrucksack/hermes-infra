# Case study: webui compression PR review cycle (#6745, nesquena/hermes-webui)

## The bug class

After a session is archived by context compression, the gateway seals the
pre-compression snapshot and rejects appends: `Session '<id>' is closed by
compression; adopt its live continuation before appending messages`. Mobile
clients (Hermex) holding the stale snapshot id render the resulting
`session_persistence_failed` as a generic "disk is full"/permissions error.

Round-1 fix: resolve the snapshot → live continuation at `/api/chat/start`,
mirroring the existing `_pre_compression_continuation_session_id` resolver used
on the read path (GET /api/session). Red/green proven (3 tests: 2 fail without
fix), adjacent suites clean, PR opened.

## The review (CHANGES_REQUESTED, two core findings)

**Finding 1 — fail-open on missing/ambiguous continuation.** When the snapshot
had no uniquely loadable continuation, BOTH a `None` result and a `KeyError`
fell through to `_start_run`, so the append still started on the sealed
snapshot — the exact bug relocated. Worse, the new regression test at
`test_chat_start_resolves_pre_compression_snapshot.py:155` asserted the unsafe
fallthrough as correct ("a run starts on the snapshot"), so it could not catch
the bug: it enshrined it. The reviewer's spec: return a clear **409** before
`_start_run` whenever a snapshot lacks exactly one loadable continuation;
rewrite the test to assert **no run starts**; the resolver must exclude
fork/child sessions and reject ambiguous candidates (no guessing when >1
continuation exists).

**Finding 2 — read-only continuation → 500 instead of 403.** The load
function's own docstring (`_get_or_materialize_session`, routes.py:4996-5014)
documents exactly two failure modes: `KeyError` (not found) and
`PermissionError` (read-only imported / subagent child session). Round 1
caught only `KeyError`; the `PermissionError` escaped and the server's global
handler turned it into a 500. Direct-id loads return the documented 403 — the
resolved-continuation load must match.

## The fix spec (from the review — treat review text as the task)

- snapshot + no continuation → 409 (retryable, carrying stale id + resolved id)
- snapshot + continuation `KeyError` → 409, never run the turn
- snapshot + continuation `PermissionError` → 403 (same contract as direct path)
- resolver: exactly one genuine continuation, else None
- tests: no-continuation → 409 + `_start_run` NOT called; KeyError → 409 + no
  run; PermissionError → 403 + no run; fork-excluded; ambiguous → 409

## Discriminator-discovery pattern

The reviewer asked the resolver to exclude forks. Forks and continuations both
set `parent_session_id`, so the naive BFS-over-children picks the `max()`
candidate and can be hijacked by a fork. The distinguishing field: real
compression continuations carry `compression_recovery_source_session_id`
pointing back to their source snapshot (written at materialization time);
forks do not. Pattern: when a reviewer asks you to distinguish two kinds of
lineage children, grep the model/creation code for fields written at
continuation-creation time — the gateway already records the relationship.
BEFORE trusting the filter, verify the field is actually populated on real
data (inspect on-disk sidecars); a filter keyed on a field the gateway never
writes strands every real recovery (fail-closed, but broken for everyone).

## Process notes

- Reviewer was `nesquena-hermes` gating with Codex; error paths were probed
  systematically, happy-path tests were not enough.
- Verifying each finding against the cited line numbers took minutes and
  confirmed both findings exactly as written — do this before implementing.
- The project's own contribution guidelines (AGENTS.md/GUIDELINES.md) state
  the same rules the reviewer applied: "never take the permissive branch on
  uncertainty", "fix the class, not the instance", "a test must fail before
  your fix and pass after it". When a review and the project's guidelines
  agree, the fix direction is settled.
