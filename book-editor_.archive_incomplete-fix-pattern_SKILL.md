---
name: incomplete-fix-pattern
description: "Use when a fix for one crash site leaves siblings broken."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [debugging, root-cause, regression, security-guards, stale-code]
    related_skills: [systematic-debugging, test-driven-development, oss-contribution-review-response]
---

# Incomplete-Fix Pattern and Stale-Code Pitfalls

Use when a bug persists despite an existing fix, when a crash's input can't be
traced by reading, when a long-lived process behaves differently from tests,
or when hardening a guard/validator.

## 1. The incomplete-fix pattern

A fix that claims to close an error class ("a guarded path must never crash
the guard", "handle NUL bytes in paths") often covers ONE call site while its
siblings keep raising the same exception. When you see a fix comment citing a
crash class:

- Grep the codebase for EVERY site performing the same operation class. One
  fix handled `Path.resolve()` on NUL-byte paths while sibling `os.open()` and
  `expanduser()` calls still raised `ValueError: embedded null byte`.
- Read the existing regression test and compare it to the PRODUCTION call
  shape: the test may pass `None` for a parameter the production caller ALWAYS
  provides (e.g. a remote-script fallback), so the buggy path was never
  exercised. If the test doesn't match the production call, it proves nothing.
- Fix the whole class: every sibling site gets the same guard, plus defense in
  depth at the shared entry point.

## 2. Instrument the boundary instead of theorizing

When static analysis can't derive the failing input (a NUL-byte path whose
origin you can't trace), stop reading and instrument:

- Monkeypatch the boundary function to LOG every call — arguments, results —
  then rerun the repro. The trace shows the offending value in one run.
- Reproduce with the EXACT production call shape (same cwd, same callbacks).
  A clean repro with different arguments proves nothing: one repro was clean
  because the path resolved to a nonexistent file, while production resolved
  to a real binary and took the buggy branch.

## 3. Stale process bytecode — tests and servers disagree

A long-lived server process imports modules at startup; file edits do NOT
apply until restart.

- Check `ps -o lstart -p <pid>` against the file's mtime before concluding a
  fix doesn't work. A process started before the patch still executes the OLD
  bytecode; pytest (fresh process) runs the NEW code. They can disagree in
  BOTH directions.
- Traceback signature: frames whose displayed source lines don't match the
  crash site (wrong function body at the cited line, or `???` placeholders)
  mean the executing bytecode and on-disk source disagree — stale process or
  frozen module, not a mystery.
- `???` frames are NOT proof of stale `__pycache__`; deleting the cache
  changed nothing. Verify by running the same call in a clean interpreter.

## 4. A security guard must be a total function

- Every input maps to a decision; NONE raises. Catch the exception class the
  input can produce (ValueError for NUL-byte paths) at every path-touching
  site, and treat "can't read" as "nothing to scan" (fail-safe), never crash.
- Fail CLOSED on uncertainty: when the system contract says a resource is
  sealed/forbidden, never take the permissive branch (e.g. "continue with the
  sealed snapshot anyway") — that recreates the original bug one layer down.
- Bound the work: a hostile or unbounded input source (a fallback returning a
  20 MB decoded binary) can hang the guard via pathological tokenization. Cap
  input size and fail closed on oversized input, mirroring the bounded-read
  path.
- A binary check can be defeated one layer down: the local read correctly
  skipped binaries, but a fallback then `cat`-ed the file and re-decoded it as
  text. The "is this binary" decision must hold at EVERY reader, or the guard
  re-scans machine code (crash or false-positive block).

## Verification

For each lesson: write the regression test first (red on current code, green
after the class-level fix), run the adjacent suite, then check the live
process has actually restarted before declaring victory.
