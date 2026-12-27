---
name: upstream-fix-contributions
description: "Fix upstream OSS bugs: diagnose, prove, PR, survive review."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [open-source, pull-requests, debugging, code-review, contribution]
    related_skills: [github-pr-workflow, systematic-debugging, test-driven-development, requesting-code-review]
---

# Upstream Fix Contributions

Use when fixing a bug in a repo you do not own (an upstream OSS project cloned locally, a fork under the user's identity) — from diagnosis through merged PR. The bundled `github-pr-workflow` and `systematic-debugging` skills cover mechanics; this skill carries the lessons that only survive an actual review cycle.

## The contribution loop

1. **Diagnose with a tight loop** — follow systematic-debugging: reproduce deterministically BEFORE reading code to theorize. When the reproduction depends on a call shape (parameters, cwd, environment), reconstruct the EXACT production call — a reconstruction that passes cleanly is evidence your reconstruction is wrong, not that the bug is gone. Instrument the module under test (monkeypatch the boundary function to log inputs) rather than guessing.
2. **Prove red/green before anything else** — regression test fails without the fix, passes with it, same command. Run the adjacent test suites too. This is the user's "no slop" gate: if proof fails, stop and re-assess (file an issue instead of a PR rather than submitting unproven work).
3. **Fix the class, not the instance** — see the incomplete-fix pattern below.
4. **Base the PR branch on current upstream master** (not your stale local copy); keep the diff minimal and mirror the project's own existing helpers where they exist.
5. **Survive review** — see the review round-trip section below.

## The incomplete-fix pattern (previously "fixed" bugs)

When the failure class carries a prior-fix marker (issue number, a comment like "a guarded path must never crash the guard", or an old regression test), assume the prior fix covered ONE call site, not the class:

- Enumerate every sibling call site touching the same failure mode — path resolution, file open, stat, directory resolution, subprocess spawn, decode. Fix the whole class.
- **Check the prior regression test's call shape against the PRODUCTION call shape.** A test that omits a parameter production always passes (e.g. a fallback reader passed as `None` in the test but always provided in production) is a false guarantee — the bug lives exactly in the shape the test never exercises.
- Malformed-input classes (NUL bytes, unbounded text, hostile fallback values) demand three properties: **total functions** (no exception escapes a guard), **bounded work** (size caps), **fail-closed decisions** on ambiguity.

## The two classic review findings on bug-fix PRs

1. **Fail-open on uncertainty.** Your fallback chose "compatibility" (continue anyway) where the subsystem's contract says the state is terminal — sealed snapshot, read-only session. When a contract says a state is closed, never fall through to the permissive branch: fail closed (409/403/404) before doing expensive work. "Unknown" is not "allowed".
2. **Incomplete error-path coverage.** If a function's docstring documents N failure modes and your change handles fewer than N, the unhandled ones escape as 500s or silent wrong behavior. Handle ALL documented exceptions with the same status/contract the rest of the codebase uses for them.

## The enshrined-test anti-pattern

A regression test that asserts YOUR chosen fallback behavior as correct cannot catch the bug it exists to guard — it blesses the bug. Write the test to assert the SAFE/contractual behavior ("no run starts", "409 returned") rather than the implementation choice ("turn proceeds"). If the safe behavior is what's under test, the test goes red when the code is wrong. A reviewer will call this out — the test that "proved" the fix is the test that enshrined the bug.

## Review round-trip etiquette

- **CHANGES_REQUESTED is an invitation, not a rejection.** The review text is the most precise spec you will get — maintainers enumerate exact failure modes and expected responses. Treat it as the task description.
- Verify each finding against the cited source lines before implementing — findings are usually accurate, but verification tells you the exact shape of the fix.
- Respond per-finding with what changed and test evidence; push; re-request review.
- Maintainers increasingly gate with automated review agents (e.g. Codex): expect error-path probing, not just happy-path checks.
- **Automated review bots (Greptile, CodeRabbit, …) comment independently of the maintainer.** Treat bot findings as HYPOTHESES, not findings. Verify the claimed MECHANISM against the actual data model before agreeing or refuting: enumerate every writer of the field in question (grep assignments), check the real schema (`.schema` on the live DB) and real rows, and confirm the claimed "inheritance" path even has a source column. If the mechanism is impossible, say so with the evidence chain IN THREAD (maintainers read bot threads) and pin the behavior with a regression test that would go red if the mechanism ever became possible. Bots are occasionally right — the verification is the point, not the dismissal. Full case: `references/bot-review-greptile-2026-08.md`.
- After you push new commits, a standing CHANGES_REQUESTED review is STALE (it reviewed code that no longer exists on the branch); `review_decision` may read null until the maintainer re-reviews. Report status as "awaiting re-review", not "still failing review".
- PRs go out under the user's identity — submission is the user's call, not yours. Verify push access exists (`gh auth status`) before promising to push.

## A test that passes on old code may be passing for the wrong reason

When red/green validation shows a NEW test passing on UNPATCHED code, do not accept it as "already covered" — find out why it passed. Common cause: the fixture's discriminating attribute never took effect (e.g. the model IGNORES a kwarg the fixture passed, so the old code's ordering heuristic picked the "right" answer by seed-order coincidence). Verify the fixture actually realizes the property it claims (probe `getattr`/repr on the created object), then reshape the fixture so the OLD code is forced to fail (e.g. save the decoy LAST so the old heuristic selects it) and rerun the red cycle. A test that cannot go red on old code is not a regression test. Case: `references/bot-review-greptile-2026-08.md`.

## Push blockers: missing `workflow` scope

Symptom: pushing a PR branch (based on FRESH upstream main) to a fork whose
default branch is stale is rejected with:

```
! [remote rejected] ... (refusing to allow an OAuth App to create or update
  workflow `.github/workflows/ci.yml` without `workflow` scope)
```

Cause: the branch's tree differs from the fork's default branch in any
`.github/workflows/*` file (inevitable when basing on fresh upstream while the
fork main is behind). GitHub gates ANY workflow-file delta on the token's
`workflow` scope — a plain repo-scope OAuth token fails, even though you never
touched a workflow file.

Dead ends (don't burn time):
- `gh repo sync <fork> --source <upstream>` hits the same wall ("Upstream
  commits contain workflow changes, which require the `workflow` scope...").
- Creating the branch ref via the REST API (`POST /repos/<fork>/git/refs`)
  returns 404 on a repo-scope token — the scope gate applies there too.

Remedy (GitHub-prescribed, one-time, interactive): the USER runs
`gh auth refresh -s workflow` in a terminal (browser OAuth flow) — then the
plain `git push fork <branch>` goes through. Until then the branch can be
fully prepared locally: commit, tests green, PR description drafted — the
scope refresh is the only remaining blocker, and it is the user's step, not
yours (same rule as submission itself: pushing is the user's call).

Mitigate next time: before starting, check `gh auth status` for scopes. If the
fork's default branch is stale, sync it FIRST via the GitHub **web UI** "Sync
fork" button — CLI-side sync (git push of the branch AND `gh repo sync`) is
gated by the same `workflow` scope, so it is blocked until the scope lands. A
branch based on a current fork main carries no workflow delta and pushes
cleanly.

## PR bodies: use --body-file, not heredocs

`gh pr create --body "$(cat <<'EOF' ...)"` breaks on nested quotes, backticks,
or `$` inside the body ("unexpected EOF while looking for matching `'`"). The
body is content, not shell — write it with the file tool and pass
`--body-file PR_BODY.md`. Always. (Same for `--body-file` on `gh pr update`.)

## Re-attributing commits on a PR branch (wrong git identity)

Commits made with a machine-local git identity (e.g. `chriscoon@Chriss-MacBook-Air.local`) show unverified on GitHub and don't link to the user's account. Fix attribution without touching unrelated history:

1. `gh api user --jq .id` → noreply email `{id}+{login}@users.noreply.github.com` (GitHub-recognized; links commits to the account).
2. `git config --global user.name "<login>"` and `user.email "<noreply>"` — future commits inherit it.
3. Rebase ONLY the PR commits: `git rebase <parent-of-first-pr-commit> --exec 'git commit --amend --reset-author --no-edit'` (plain rebase preserves authors; `--reset-author` fixes them).
4. `git push --force-with-lease <fork> <branch>` — own PR branch, safe; the lease guards against concurrent pushes.

## Support files

- `references/webui-compression-pr-review.md` — full review cycle case study: the two findings verbatim, the fix spec, and the discriminator-discovery pattern (find the field that distinguishes the real continuation from forks).
- `references/lifecycle-guard-incomplete-fix.md` — the NUL-byte guard crash case: reproduction with instrumentation, the three sibling sites, the remote-fallback binary-resurrection chain, and the stale-bytecode red herring.
- `references/bot-review-greptile-2026-08.md` — Greptile P1 evaluation: refuting a bot's inheritance claim with the field-writer map, the false-green fixture case (seed-order coincidence), and the evidence-thread reply pattern.
