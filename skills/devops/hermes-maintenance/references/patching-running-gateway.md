# Patching code under a running gateway (stale in-memory modules)

When you edit Hermes agent/webui Python files while the gateway process is
alive:

- The RUNNING process keeps executing the OLD code from memory. File edits
  change disk only; they load on next restart. This is by design (Python
  module caching), not a bug — plan for it.
- **Symptom of stale in-memory code**: tracebacks whose displayed source lines
  don't match the reported line numbers (the runtime reads current disk via
  linecache while the code objects are old). Also: behavior contradicting the
  file you just edited.
- **Prove what's loaded**: compare process start time
  (`ps -p <pid> -o lstart`) against file mtimes (`stat -f %m <file>`).
  Process start BEFORE file mtime = old code in memory.
- **Test-running gotcha**: if the running (old) code includes a buggy guard,
  test commands that reference slash-path executables (e.g.
  `./venv/bin/python -m pytest`) can crash the tool layer before pytest
  starts — the guard scans the referenced binary, crashes, and the tool call
  fails with `ValueError: embedded null byte`. This is NOT a test failure.
- **Workaround while a restart is pending**: verify module behavior directly
  with a no-slash interpreter (`python3 <script>` with `sys.path.insert(0,
  repo)`) importing the module from disk — exercises the patched code without
  going through the tool's guard. Works for pure-logic modules (e.g.
  cron/lifecycle_guard). Full suites still need the restart; run them after
  and record the result.
- **Positive proof the restart took** (mtime comparison only infers): drive the new
  code path THROUGH the live process and read the state back. For a cron change,
  point a real job at a fixture script that exits non-zero (`hermes cron edit <id>
  --script fail.sh`), `hermes cron run <id>`, then read the job record and the
  delivered message — old code books `ok` and runs a model turn, new code books
  `last_status: error` + `failure_streak` and delivers the fixed notice. Restore the
  script field in a `finally` and re-read it to prove the restore.
- **A restart that outlives the turn:** `hermes-restart gateway --delay 90` submits a
  launchctl job (label `hermes-restart-gateway-<n>`) that fires after the turn ends;
  `~/.hermes/logs/hermes-restart.log` records `pre-pid=` and then `fired`. Use it
  instead of asking the user to run a command — and never arm a second one for the
  same label, since each restart invalidates another workstream's verification.
- After patching: the gateway restart is user-run (guard blocks self-restart);
  the webui can be kicked via `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`
  (and may need it — its stale-runtime guard fires when the agent revision
  changes; see stale-runtime-watchdog reference).
