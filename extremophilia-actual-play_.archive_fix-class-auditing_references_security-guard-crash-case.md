# Case Study: Security-Guard Crash (Incomplete-Fix Pattern)

A terminal security guard (`cron/lifecycle_guard.py` in a gateway product) crash-looped
with `ValueError: embedded null byte`, taking down every terminal command. Canonical
worked example of the incomplete-fix pattern and the total-function rule for guards.

## The bug chain (5 whys)

1. The guard treats any `/`-containing executable in a command as a "referenced shell
   script" (so `./deploy.sh` gets scanned) — this also catches binaries like
   `.venv/bin/python`.
2. The local reader correctly detects the binary (NUL byte in first chunk) and says
   "nothing to scan" — **but the caller still fires the remote-fallback reader**
   (`read_remote_script`), which runs `cat <path>`; `cat` succeeds on binaries and the
   output is decoded as UTF-8 with NUL bytes preserved.
3. The guard recursively scans that decoded machine code as if it were shell text.
4. The garbage text yields "paths" containing NUL bytes → `os.open(path)` raises
   `ValueError: embedded null byte` — but only `OSError` was caught around it.
5. Uncaught → the guard raises → every terminal call dies.

## The incomplete fix

A prior issue (#76762) had fixed the *same* crash class at ONE site:
- `Path.resolve()` was wrapped with `except (OSError, ValueError)` — correct.
- A NUL-byte binary skip was added to the local script reader — correct.
- **But two sibling sites were bare**: `os.open()` and `expanduser` inside the
  script-directory resolver (called with the raw fallback path).
- **And the regression test never matched the production call shape**: it called the
  guard WITHOUT `read_remote_script`, while the real caller (terminal tool) *always*
  passes it. The test went green while production kept crashing.

Audit rule: when a previous fix cites a crash/error class, (a) grep every call site that
uses the same raising primitive (`os.open`, `Path.resolve`, `expanduser`, `abspath`,
`.exists()`, `stat`) in the same function family, and (b) diff the regression test's call
shape against the production call site — defaults vs what the real caller always passes.

## Diagnosis method that worked

- Static analysis of the tokenizer could NOT find the NUL path (the input is a 20 MB
  decoded binary — unreadable by eye).
- Instrumented reproduction: monkeypatch the guard's reader function to log every path it
  attempts to open, then call the guard with the production call shape.
- Shape comparison cracked it: the same command passed with cwd=A (file missing → `cat`
  fails → no fallback text) and crashed with cwd=B (file exists → `cat` succeeds →
  binary text enters recursion). The missing-vs-present file was the switch.

## Red herring: "???" traceback frames

The crash traceback showed `> ???` frames and `<frozen posixpath>:268` — linecache cannot
display source for frozen modules, so pytest shows `???`. This was misread as evidence of
stale bytecode (a "stale .pyc" theory). Decisive experiment: delete `__pycache__` and
rerun — identical behavior → staleness ruled out. Lesson: `???` + frozen module = display
artifact; test the staleness hypothesis with the pyc deletion experiment, don't theorize.

## The fix shape (total-function guard)

A security guard must be a **total function**: every input maps to a decision, none raises.

1. Wrap EVERY path-touching call (`os.open`, `resolve`, `expanduser`) to catch
   `(OSError, ValueError)` — ValueError covers embedded-NUL paths.
2. Binary content (NUL in first chunk) = "nothing to scan" — in BOTH the local reader
   AND the remote fallback (the fallback was the hole that resurrected binaries).
3. Bound the work: oversized fallback text → fail CLOSED (consistent with the local
   reader's oversized handling), so a hostile/unbounded fallback cannot hang the guard.
4. Never let binary bytes reach the pattern matcher: a real Python binary can contain
   the literal string "hermes gateway restart" in a docstring — scanning decoded binary
   text causes false-positive BLOCKING of innocent commands, not just crashes.

## Regression tests (guard + tool layers)

- Guard level: a binary path + a text-returning fallback (emulating the buggy reader)
  must not crash; result False.
- Tool level: local binary referenced by a command → not scanned, no `cat` fallback
  fired; remote binary output with NULs → not scanned, no false-positive block.
- Test-harness pitfalls hit along the way:
  - `result.get("error", "")` does NOT protect against the key existing with an explicit
    `None` value — use `(result.get("error") or "")`.
  - The command itself executes through the same env hook the fallback uses, so "no
    calls at all" is the wrong assertion — assert no `cat `-prefixed call instead.
  - An unbounded emulated fallback (real 20 MB binary) causes a pathological hang —
    keep canned fixtures small and deterministic.

## Operational notes

- The runtime venv may lack pytest (the test venv may lack other deps): installing
  pytest into the runtime venv is the standard way to run the repo's own tests.
- A fix in a long-running process (gateway) only takes effect after a process restart —
  the process imported the module at startup. Verify with the process start time vs
  file mtime, not by re-reading the file.
