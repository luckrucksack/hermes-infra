---
name: fix-class-auditing
description: "Use when a fixed bug recurs: audit siblings + test shape."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [debugging, incomplete-fix, regression, crash-class, security]
    related_skills: [systematic-debugging, test-driven-development, oss-pr-review-response]
---

# Fix-Class Auditing

## Overview

When a bug class was "fixed" once and the symptom still appears — or you are about to
trust a fix that cites an issue number (#12345 in comments, CHANGELOG, or test names) —
the previous fix is suspect until audited. Two failure modes repeat relentlessly:

- **Incomplete fix:** the patch covered the call site the reporter hit and missed its
  siblings.
- **Test-shape gap:** the regression test doesn't exercise the production call shape, so
  it went green while production kept crashing.

## When to Use

- A crash/error recurs after a fix that cites an issue number
- A security guard, parser, or validator raises instead of deciding on malformed input
- A regression test passes but the production symptom persists
- A review comment says "the previous fix didn't cover X"

## The Audit (3 checks)

### 1. Sibling call sites

Find every call that uses the same raising primitive in the same function family:
`os.open`, `Path.resolve`, `expanduser`/`abspath`, `.exists()`, `stat`, `read_bytes`.
Wrap/catch at ALL of them, with the same exception tuple. Real example: a NUL-byte path
crash was fixed at `resolve()` — but `os.open` and the `expanduser` inside a directory
resolver were still bare, so the crash survived.

### 2. Test call shape vs production call shape

Read the regression test's invocation and diff it against the real caller. The classic
gap: the test omits a parameter the production caller ALWAYS passes (a fallback reader,
a callback, an optional hook). The green test and the crashing production are both real —
they just ran different code paths. Fix the test to match production, then re-run it;
it will go red, proving the gap.

### 3. Totality of guards (security/validation code)

A security guard must be a **total function**: every input maps to a decision, none
raises. Audit for:

- Uncaught exceptions from malformed input: embedded NUL bytes in paths, non-UTF8
  content, hostile fallback callbacks that return garbage. Catch `ValueError` alongside
  `OSError` at every path-touching call.
- Unbounded work: an oversized input (e.g. a 20 MB decoded binary) can hang the guard.
  Bound the input and fail CLOSED on oversized, mirroring the local reader's contract.
- Binary content reaching a pattern matcher: decoding binary bytes as text preserves NULs
  and can contain the literal trigger string (a Python binary may hold "hermes gateway
  restart" in a docstring) → false-positive BLOCKING of innocent input. Binary (NUL in
  first chunk) must be "nothing to scan" at EVERY reader — including fallbacks that
  resurrect it (e.g. a `cat`-based remote reader succeeding on binaries).

## Techniques

- **Instrument, don't stare.** When static analysis can't locate the crash path,
  monkeypatch the reader/validator to log every input it touches, then call it with the
  production call shape. The log IS the map.
- **Compare call shapes to find the switch.** The same command passed with cwd=A and
  crashed with cwd=B — the difference (file present vs absent) revealed which fallback
  path fed the garbage. Vary the environment, not the theory.
- **`???` traceback frames + `<frozen module>` = display artifact**, not stale bytecode.
  linecache can't render frozen-module source. Test staleness with the decisive
  experiment (delete `__pycache__`, rerun) instead of theorizing about it.
- **Red/green without branch juggling:** `git stash push <file>` removes the fix,
  `git stash pop` restores it. Run the suite in between.

## Worked Example

`references/security-guard-crash-case.md` — a gateway terminal guard crash-loop
(`ValueError: embedded null byte`): the full 5-why chain, the three bare sibling sites,
the test-shape gap, the false-positive consequence, and the total-function fix shape.

## Related

`systematic-debugging` (bundled — process), `test-driven-development` (bundled —
red/green), `oss-pr-review-response` (review rounds that surface these gaps).
