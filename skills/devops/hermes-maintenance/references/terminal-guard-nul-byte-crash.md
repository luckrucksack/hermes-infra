# Terminal lifecycle guard: NUL-byte crash (incomplete-fix pattern)

Case study — 2026-08-03. Terminal tool returned `exit_code: -1` with
`Failed to execute command: embedded null byte` for ordinary commands that
referenced a binary by path (e.g. `.venv/bin/python ...`). Every terminal
call crashed until the agent routed around it — which the user rightly
flagged as workaround behavior. The guard itself was the bug.

## The crash chain (5 Whys)

1. `cron/lifecycle_guard.py` treats ANY executable containing `/` as a
   "referenced script" (to catch `./deploy.sh`-style laundering). So
   `.venv/bin/python` gets flagged for scanning.
2. `_read_referenced_script` correctly detects the binary (NUL byte in first
   chunk) and returns "nothing to scan" — **but the caller then fires the
   remote fallback** (`read_remote_script` → `tools/terminal_tool.py`
   `_read_script_in_env` → `env.execute("cat <path>")`). `cat` on a binary
   SUCCEEDS; the bytes are decoded as UTF-8 with NULs preserved.
3. The guard recursively scans that decoded machine code as shell text; the
   garbage contains strings that tokenize as paths with embedded NUL bytes.
4. Path-touching calls raise `ValueError: embedded null byte` — and only
   `OSError` was caught. **Incomplete-fix pattern:** the #76762 fix
   ("a guarded path must never crash the guard") covered ONE of three
   sibling sites — `Path.resolve()` — but not `os.open()` nor the
   expanduser-based script-directory resolver. Its regression test passed
   `read_remote_script=None` while production ALWAYS passes one, so the
   failing path was never exercised.

## The fix (three guard sites + the source)

- `cron/lifecycle_guard.py` `_read_referenced_script`: `except (OSError, ValueError)` on `os.open` — ValueError = embedded NUL.
- `cron/lifecycle_guard.py` `_contains_unsafe_gateway_action`: wrap
  `_resolve_script_directory(str(resolved))` in the same except pair
  (expanduser raises ValueError on NUL paths; traceback shows as
  `<frozen posixpath>:268`).
- Same function: oversized fallback text (> `_MAX_REFERENCED_SCRIPT_BYTES`)
  now fails CLOSED (returns True), mirroring the local read path's oversized
  handling — a hostile/unbounded fallback can no longer DoS the guard with a
  20MB string.
- `tools/terminal_tool.py` `_read_script_in_env` (the ROOT fix): NUL-byte
  content = binary = "nothing to scan", in BOTH the local and remote
  branches. Binaries never reach the guard's recursion at all.

## Principles (generalize beyond this bug)

- **A guard/validator is a total function**: every input maps to a decision,
  none raises. When a fix claims to close a crash class, grep for the
  failing primitive (open/stat/resolve/expanduser) and audit EVERY call
  site — siblings are the rule, not the exception.
- **Regression tests must mirror the production call shape.** Check the real
  caller's arguments. A test that omits a parameter production always
  passes can certify an incomplete fix (this exact failure).
- **"???" frames in pytest tracebacks** = linecache can't display source,
  usually a FROZEN stdlib module (`<frozen posixpath>:268`) — NOT stale
  bytecode. Do not burn turns deleting `__pycache__` (that theory was
  tested and disproven here).
- **Tiny deterministic fixtures over real artifacts.** Using
  `sys.executable` (20MB) as test input turned a fast crash into a
  pathological tokenization hang. Canned 20-byte fixtures with exactly the
  adversarial bytes are faster, deterministic, and isolate the class.
- `.get(key, default)` only covers MISSING keys — an explicit `None` value
  defeats the default. Use `(result.get("error") or "")`.

## Regression tests added

Three tests in `tests/hermes_cli/test_gateway_restart_loop.py`:
1. Guard-level: existing binary + text-returning fallback → no crash, False.
2. terminal_tool-level local: binary referenced → not blocked, no `cat`
   fallback fired (assert `not any("cat " in c for c in calls)` — the
   command execution itself records a call; asserting `not calls` fails).
3. terminal_tool-level remote: env.execute returns NUL-containing output →
   not blocked. Red pre-fix (crash / false-positive Blocked), 85/85 green
   after (3 new + 82 existing).

## Operational notes

- **Patching `~/.hermes/hermes-agent/*.py` does NOT affect the running
  gateway** — modules load at startup; the old bytecode keeps crashing
  until restart. The guard blocks gateway restart from INSIDE the gateway
  (by design) — the user must run it in a separate shell:
  `launchctl kickstart -k gui/$(id -u)/ai.hermes.gateway`
- **Running the agent repo's own tests**:
  `cd ~/.hermes/hermes-agent && PATH="$HOME/.hermes/hermes-agent/venv/bin:$PATH" python -m pytest tests/...`
  (`python -m` inserts cwd on sys.path so `cron.*`/`tools.*` import from the
  repo). The hermes venv needed `pip install pytest`; `--timeout=` requires
  the pytest-timeout plugin (not installed — drop the flag).
- **While a broken guard crashes on `/`-executables**: PATH-resolved bare
  commands (`python -m pytest` vs `./venv/bin/python`) bypass the crash —
  the guard only scans executables containing `/`. Workaround only; fix the
  guard.

## Operational rules & upstream resolution

The terminal tool's command guard scans any `/`-containing executable as a
"referenced script". It must be a TOTAL function — every input maps to a
decision, none raises. Known failure class: `ValueError: embedded null byte`
from NUL-containing paths (binaries decoded as text and re-tokenized), which
previously crashed EVERY terminal call (`exit_code: -1`). Fixed at all three
path-touching sites + the script reader; do not regress:

- `os.open` and `_resolve_script_directory` in the guard must catch
  `(OSError, ValueError)`.
- `tools/terminal_tool.py` `_read_script_in_env`: NUL byte in content =
  binary = "nothing to scan", in both local and remote branches.
- Oversized fallback text → fail closed (mirror the local oversized path).

Rules that still apply after the fix:
- **Patching agent code does NOT affect the running gateway** — modules load
  at startup. Restart needed for fixes to take effect; the guard blocks
  restart from inside, so the user runs
  `launchctl kickstart -k gui/$(id -u)/ai.hermes.gateway` in a separate shell.
- Agent repo tests:
  `cd ~/.hermes/hermes-agent && PATH="$HOME/.hermes/hermes-agent/venv/bin:$PATH" python -m pytest tests/...`
  (pytest installed in the hermes venv; `--timeout=` needs pytest-timeout,
  which is NOT installed — drop the flag).
- **Upstream now ships the TOTAL fix (RESOLVED 2026-08-06, update to
  c8d48b8b1+):** PR #80258 ("sanitize at ingestion, not per-syscall")
  superseded the per-callsite fragments (the chain #76762→#77703→#77780→
  #78256 each crashed one frame away from the previous fix). #80258
  sanitizes path candidates once at the ingestion boundary, sanitizes
  read_remote_script text at the recursion boundary (NUL=binary=skip;
  >1MiB=fail closed), bounds the remote fallback read at the source
  (`head -c`), and makes the public guard total by construction (walk
  failure logs + falls back to direct-scan verdict). Follow-ups:
  c135b88d2 (4-angle review findings), 863e31318 (simplify-pass).
  Regression suite: tests/hermes_cli/test_gateway_restart_loop.py (92
  tests incl. NUL-path, binary-callback, oversized-read, unset-HOME,
  walk-crash, never-raises sweep). Local PR #77894 was closed as
  superseded — branch fix/guard-nul-byte-crash RETIRED. Re-check the
  suite only if a future update regresses it.
- **Running code vs disk: traceback line/source mismatch = in-memory stale
  module.** After patching agent files, the RUNNING gateway still executes
  the old code (modules load at startup). Signature: traceback frame lines
  don't match the current file content (linecache shows disk text against old
  code objects) — deleting `__pycache__` changes NOTHING. Corollary: a
  pytest command containing `./venv/bin/python` (slash token) dies inside
  the OLD guard BEFORE pytest starts — use the PATH form above, or restart
  the gateway first.
- Complex one-liners (nested subshells, oversized payloads) can be rejected
  by the command parser itself — split into simple commands and retry.

Full case study (crash chain, incomplete-fix pattern, regression tests,
"???"-frame and fixture-design pitfalls): `references/terminal-guard-nul-byte-crash.md`
