---
name: oss-pr-review-response
description: "Use when a maintainer requests changes on your PR."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [github, pull-request, review, opensource, contribution]
    related_skills: [github-pr-workflow, github-code-review, fix-class-auditing]
---

# OSS PR Review Response (Round 2)

## When to Use

A maintainer (or review bot) submits CHANGES_REQUESTED — or any substantive review — on
your PR. The email notification is just a trigger; **the thread, not the email, is the
spec.**

## Workflow

### 1. Read the full thread

```bash
curl -s https://api.github.com/repos/OWNER/REPO/pulls/N/reviews      # review bodies
curl -s https://api.github.com/repos/OWNER/REPO/issues/N/comments   # thread comments
curl -s https://api.github.com/repos/OWNER/REPO/pulls/N/comments    # inline comments
```

Issue comments and the formal review can carry different detail; the formal review is
usually the stricter spec. A good review states the fix contract explicitly ("return 409
before _start_run whenever X") — treat that as the requirement.

### 2. Verify findings against code AND real data

- **Read the cited lines.** Confirm each defect as described before implementing.
- **A reviewer-suggested discriminator may not exist in production data.** Dump real
  records (sidecar JSON, DB rows) first. Worked case: reviewer suggested excluding forks
  via `compression_recovery_source_session_id` — real gateway-created continuations
  carried `None` for it; filtering on it would strand every real recovery. The field
  that IS populated was `session_source="fork"`. Use the field the data actually has.
- **Check for existing predicates** for the concept (e.g. `_is_continuation_session`) —
  and confirm their required fields exist on the data YOUR code path sees. A predicate
  needing `end_reason`/`ended_at` is unusable on rows that lack them.

### 3. Fail-closed is the default

When the reviewer flags fail-open behavior, the highest-severity finding is usually that
your own test **enshrined** the permissive branch. Invert it: assert the error status AND
that the expensive operation (`_start_run`, the paid turn) never executes.

### 4. Prove it (red/green via stash)

```bash
git stash push api/routes.py          # remove ONLY the fix
./scripts/test.sh tests/... -q        # expect new/rewritten tests to FAIL (red)
git stash pop                         # restore
./scripts/test.sh tests/... -q        # green; then adjacent suites
```

Report both counts in the reply.

### 5. Reply structure

Thank + confirm findings → per finding: the fix and its test → evidence-based deviations
from the reviewer's suggestion (with the data that forced them) → red/green counts +
adjacent suite totals → harness notes.

```bash
gh pr comment N --body-file /tmp/reply.md
```

### 6. Attribution

Commits pushed via `gh` are attributed by the commit EMAIL, not the gh account. A local
auto-configured identity (`user@host.local`) renders as "unverified" even when the PR is
under the right account. Set `git config user.email` to the GitHub noreply address before
committing if credit matters.

## Harness pitfalls (both hit in the worked example)

- **Error responses may bypass the mocked json seam.** Success paths route through the
  stubbed `j()` helper, but error responders write status via `handler.send_response` —
  error-path tests crash with `AttributeError: ... no attribute 'send_response'`. Use a
  minimal BaseHTTPRequestHandler-shaped fake (send_response/send_header/end_headers +
  wfile) and assert on its `response_status`.
- **A fixture can pass for the wrong reason.** A "fork must be excluded" test passed
  against the OLD code because the model silently ignored the `updated_at` kwarg —
  "newest" was seed order, and the continuation happened to be saved last. Probe the
  fixture (print resolver output, index entries, model attribute persistence) and reseed
  so the old behavior genuinely picks the wrong target.

## Worked Example

`references/round-2-case-6745.md` — full review cycle on a compression-snapshot PR:
findings, data verification, the discriminator deviation, harness fixes, and the reply.
