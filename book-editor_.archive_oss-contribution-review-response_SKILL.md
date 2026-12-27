---
name: oss-contribution-review-response
description: "Respond to upstream PR reviews with evidence and proof."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [github, pull-requests, open-source, code-review, upstream]
    related_skills: [github-pr-workflow, requesting-code-review, systematic-debugging]
---

# OSS Contribution: Review Response Round-Trip

Use when an upstream PR gets a maintainer review (`CHANGES_REQUESTED`), an
automated bot review (Greptile, CodeRabbit), or any "fix this before merge"
feedback — and when preparing a contribution that must survive one.

## Before submitting

- Read the project's `AGENTS.md` / `CONTRIBUTING.md` / `GUIDELINES.md` first.
  Maintainer reviews enforce those exact rules (fail closed on uncertainty,
  fix the whole class, test must fail before the fix). A fallthrough you chose
  "for compatibility" WILL be flagged.
- The regression test must assert the SAFE behavior, not your chosen behavior.
  A test asserting the fallthrough as correct enshrines the bug — the
  maintainer will quote it back at you.

## When the maintainer requests changes

Treat the review as a spec. Verify every claim against the code before
disagreeing — most findings are real. Then:

1. Read the cited lines AND the contract docstrings they reference (e.g. a
   function's documented `Raises:` clauses). The reviewer's line numbers are
   usually accurate; the contract tells you which failure modes matter.
2. For each finding: state the fix, the test that proves it, the red/green
   numbers. Reply point-by-point after pushing.
3. If you deviate from a suggested mechanism (e.g. their suggested
   discriminator field), explain WHY with evidence from the real data model,
   and pin your choice with a regression test so it can be revisited.

## Verify suggested mechanisms against REAL data before implementing

Reviewers propose fixes from code reading; the mechanism may not hold on the
deployed system. Before building on any suggested field:

- Query the real store (DB rows, sidecars, config) for the field's actual
  values on real records. A field can exist in the schema yet be `None` on
  every real record — filtering on it would strand real recoveries.
- Grep the codebase for every WRITER of the field. If the only writer is the
  creation endpoint, derived records can never carry it.
- Then choose the discriminator the codebase actually writes on real data.

## Red/green traps (tests that pass for the wrong reason)

- **Vacuous pass**: the test passes on old code because the fixture input
  never reached the changed logic (id rejected by a safe-id filter; a kwarg
  the model silently ignores). Make the scenario real: seed state so the OLD
  code would pick the WRONG answer — then confirm red before green.
- **Kwargs models ignore**: constructors may drop kwargs (e.g. `updated_at`).
  Probe the object's persisted attrs before relying on them in fixtures.
- **Error-path tests**: error responders often bypass the success-path `j`
  seam — assert the real status via a handler-shaped fake whose
  `send_response` records it. Monkeypatch the materializer selectively (raise
  only for the target id) so the initial happy-path load still works.

## Automated bot reviews (Greptile, CodeRabbit, ...)

- Treat claims as hypotheses. Bots reason from general assumptions
  ("compression preserves source tags") that may not hold in the actual data
  model. Verify each link of the claimed mechanism against code + real data.
- Reply with a numbered evidence chain (schema, writer greps, real rows) —
  never argumentation.
- Add a regression test pinning the disputed scenario. That converts the
  disagreement into a permanent contract and makes the bot's claim testable
  on any future change.
- Wrong bot → say so plainly with evidence. Right bot → fix it. Same bar.

## Commit attribution

- Set `git config --global user.name` to the GitHub handle and `user.email`
  to the account's noreply address (`<user-id>+<login>@users.noreply.github.com`;
  id via `gh api user --jq .id`) BEFORE committing — otherwise commits carry
  the machine's local identity and show as unverified on GitHub.
- Fix retroactively on a PR branch (safe — no one else pulls it):
  `git rebase <merge-base> --exec 'git commit --amend --reset-author --no-edit'`
  then `git push --force-with-lease fork <branch>`.
- Rebase/force-push changes SHAs; post the response comment AFTER the push so
  the thread reads in order.

## After the PR updates

- Keep the local deployment in sync: restart the local service running the
  changed code (if it's a sidecar app, that's separate from the gateway), then
  health-check it. "The fix is in" means the running process, not the files.
