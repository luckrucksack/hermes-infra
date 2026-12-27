# Case study: the NUL-byte guard crash (hermes-agent lifecycle_guard.py)

## Symptom

Terminal tool returned exit -1 on ordinary commands that referenced a binary
by a path containing `/` (e.g. `.venv/bin/python probe.py`). Traceback:
`ValueError: embedded null byte` at `os.open` inside
`cron/lifecycle_guard.py` — the security guard that blocks gateway lifecycle
commands from inside the gateway.

## Reproduction with instrumentation (the key move)

Static analysis of the tokenizer could NOT find the NUL path — that was the
signal to stop analyzing and reproduce. Import the guard module directly and
monkeypatch the boundary function to log every path it reads, then call with
the PRODUCTION call shape. Critical detail: the first reproduction passed
cleanly because the cwd was wrong (file missing → fallback failed). A
reconstruction that passes is evidence the reconstruction is wrong, not the
code — reproduce with the production parameters (correct cwd where the binary
exists, `read_remote_script` provided, exactly as `terminal_tool.py` calls
it).

## The crash chain (5 whys)

1. The guard treats any executable containing `/` as a "referenced script"
   (by design, to catch `./deploy.sh`).
2. `.venv/bin/python` is read locally; `_read_referenced_script` correctly
   detects the binary (NUL byte in first chunk) and returns "nothing to scan".
3. BUT the caller then fires the remote fallback
   (`read_remote_script` → `env.execute("cat <path>")`) — and `cat` succeeds
   on binaries, returning the raw bytes decoded as UTF-8 with NULs preserved.
   The binary-skip verdict was lost at the fallback boundary.
4. The guard recursively scans the decoded machine code as shell text; a
   NUL-containing "path" token reaches `os.open()`.
5. `os.open` raises `ValueError`; only `OSError` was caught → crash.

## The incomplete-fix pattern

Prior fix #76762 ("a guarded path must never crash the guard") covered ONE of
THREE sibling NUL-byte sites: `Path.resolve()` (wrapped). The siblings:
- `os.open()` in `_read_referenced_script` (ValueError uncaught)
- `expanduser` inside the script-directory resolver (`_resolve_script_directory`),
  reached with the raw unresolved NUL path

And the prior regression test passed `read_remote_script=None` — but
production ALWAYS passes it. The test never exercised the production call
shape, so the fix looked complete while the crash persisted for every real
call.

## The fix (three layers)

1. Root: `terminal_tool._read_script_in_env` — NUL-byte check in BOTH local
   and remote branches, mirroring the guard's own binary semantics
   (binaries are "nothing to scan", never resurrected as text).
2. Guard total-function guarantee: catch `ValueError` alongside `OSError` at
   `os.open` AND wrap the directory-resolver call — every path-touching site
   returns a decision instead of raising.
3. Bounded work: oversized fallback text (>1MB, hostile/unbounded reader) →
   fail closed, mirroring the local read path's oversized handling. Without
   this, a 20MB decoded binary hangs the guard in pathological tokenization.

## Two gotchas worth remembering

- **Stale-bytecode red herring**: `<frozen posixpath>` frames render as `???`
  in pytest failure output — looks like stale .pyc, but deleting `__pycache__`
  changes nothing. The real tell was the frame's argument (`path='~\x01...'`
  — a NUL-containing path reaching `expanduser`). Check the frame module
  before theorizing about staleness.
- **Running repo tests**: hermes-agent's runtime venv lacked pytest; the webui
  test venv lacked `requests`. By-the-book: install pytest into the RUNTIME
  venv (`python -m pip install pytest`) and run `python -m pytest` from the
  repo root — `python -m` puts cwd on sys.path so the repo's packages import.

## Proof standard

3 new tests: guard-level (binary + text-returning fallback → no crash, False),
terminal_tool local binary (not blocked, no `cat` fallback fired), remote
binary output (not blocked). Red run: crash + two false-positive blocks.
Green: 85/85 (3 new + 82 existing) in the full guard test file. Note the
false-positive block risk the fix also closes: a binary containing the literal
string "hermes gateway restart" (docstrings live in binaries) would have
blocked innocent commands.
