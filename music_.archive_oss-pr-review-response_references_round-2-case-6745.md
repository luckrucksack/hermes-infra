# Worked Example: PR #6745 Review Cycle (compression-snapshot fix)

Round 1 shipped a fix whose regression test **enshrined an unsafe fallthrough**; the
maintainer's CHANGES_REQUESTED review caught it. This is the full anatomy of round 2.

## The context

Bug class: after context compression, a client holding a stale bookmark to the sealed
pre-compression snapshot could no longer append. The webui resolved snapshots on the
READ path but not the chat/send path — so the agent ran a full paid turn, then the
gateway refused to persist it (`response_len=0`).

Round 1 fix: canonicalize snapshot → continuation at `/api/chat/start`. Reviewer
confirmed the approach sound, requested changes on two findings.

## The findings (verbatim substance)

1. **(CORE) Fail-open on missing/ambiguous continuation.** When the snapshot had no
   uniquely loadable continuation, both a `None` resolver result and a `KeyError`
   fell through to `_start_run` — the turn still started on the sealed snapshot.
   Worse: the round-1 test at line 155 *asserted that unsafe fallthrough as correct*.
2. **(CORE) Read-only continuation → 500 instead of 403.** The resolved-continuation
   load could raise `PermissionError`, but only the initial load caught it; the
   exception escaped and became a 500. Direct-id path returns 403.

## Verification before implementing

- Read the cited lines (routes.py:22145-22163) — both findings confirmed word for word.
- **Reviewer-suggested discriminator checked against real data**: reviewer said the
  resolver should exclude forks and reject ambiguity; a natural field,
  `compression_recovery_source_session_id`, was null on ALL real gateway-created
  continuations (dumped the live sidecar JSON) — filtering on it would strand every
  real recovery. The field that IS populated is `session_source` (`"fork"` on forks,
  `None` on continuations — fork creation code sets `session_source="fork"`).
- **Existing predicate checked for field availability**: `_is_continuation_session`
  requires `end_reason`/`ended_at` on rows; webui sidecars lack both — unusable there.
  Documented both in the reply so the maintainer can see the deviation was evidence-
  based, not lazy.

## The fix

- Resolver: skip `session_source == "fork"` children; require EXACTLY ONE candidate;
  dropped the `max()` "newest" heuristic (ambiguity → None, fail closed).
- chat/start: no continuation → 409; `KeyError` → 409 (both ids in the message);
  `PermissionError` → 403 (same contract as direct-id path). `_start_run` unreachable
  on any snapshot path.

## The tests (8)

Kept: single-hop canonicalization, multi-hop chain. Inverted: no-continuation (was
"falls through" → now asserts 409 + no run). New: KeyError → 409 + no run,
PermissionError → 403 + no run, ambiguous (two children) → 409, fork-exclusion,
fork-only → 409.

Proof: green 8/8 with fix; stash `api/routes.py` → red 6 failed / 2 passed; adjacent
compression suites 23/23. Reported both counts in the reply.

## Harness pitfalls (both real, both fixed mid-cycle)

1. **Error responses bypass the mocked json seam.** Success path used a stubbed `j()`
   helper; `bad()` writes status via `handler.send_response` — error tests crashed
   `AttributeError: 'SimpleNamespace' object has no attribute 'send_response'`. Fix: a
   `_FakeHandler` with `send_response/send_header/end_headers` + `wfile`, assert on
   `handler.response_status`.
2. **Fixture passed for the wrong reason.** The fork-exclusion test passed against the
   OLD code because the model silently ignored the `updated_at` kwarg — "newest" was
   seed order, and the continuation happened to be saved last. A probe (print resolver
   output, index entries, model attribute persistence) revealed it. Reseeded: fork
   saved AFTER the continuation, so the old newest-wins resolver genuinely picks the
   fork and the test discriminates.

## The reply

Structure used (posted via `gh pr comment N --body-file`): thanks + confirmation of
both findings → per-finding fix + test → the discriminator deviation with the real-data
evidence → red/green counts (6/2 red, 8/8 green) + adjacent 23/23 → harness note.

## Attribution footnote

The commit showed `chriscoon@Chriss-MacBook-Air.local` (auto-configured local
identity) — GitHub renders it "unverified" even though the PR is under the right
account, because attribution keys off the commit EMAIL. Fix if it matters:
`git config user.email <github-noreply>` before committing.
