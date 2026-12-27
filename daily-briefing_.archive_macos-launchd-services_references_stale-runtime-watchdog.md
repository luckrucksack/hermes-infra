# Stale-runtime watchdog pattern (launchd service self-healing)

Situation: a launchd service imports code from a git checkout (e.g., Hermes WebUI
importing the agent runtime in-process). When the checkout's revision changes
while the service runs, the service's own fail-closed guard refuses new work
(e.g., 409 `agent_runtime_stale`) until the service restarts. Manual restart
means outage until a human notices — unacceptable when the user is phone-only.

Pattern: a cron `no_agent` watchdog script in `~/.hermes/scripts/`, every 10 min:

- **Silent when healthy** (empty stdout = silent for no_agent cron jobs; print
  one line only when it kicks).
- **Kick triggers**: (1) agent HEAD commit time > service process start time
  (forward move); (2) HEAD hash changed between runs while (pid, start epoch)
  unchanged (backward/sideways moves — checkout/reset/revert: the guard fires
  on ANY hash change, but an older commit's timestamp is not newer than the
  process start, so trigger 1 alone is blind to rollbacks).
- **State file** (`~/.hermes/state/<name>.state`) records pid/start/hash each
  run to enable trigger 2.
- **Testability**: `DRY_RUN=1` prints instead of kicking; env overrides
  (`AGENT_DIR`, `LABEL`, `STATE_DIR`) for exercising branches without touching
  real services. Verify healthy-silent, not-running, and planted-state kick
  paths before wiring the cron.
- **Kick**: `launchctl kickstart -k gui/$(id -u)/<label>`.

Caveats:
- A kick can truncate in-flight work. It is safe when the service's own guard
  refuses ALL new work while stale (no turns can be in flight) — say so in the
  script header, accurately, and note the residual risk otherwise.
- NEVER auto-restart the gateway itself: it owns the live session, and the
  lifecycle guard blocks gateway restarts from inside by design (user-only
  action). The watchdog covers UI/aux services only.
- The commit-time heuristic is a faithful proxy because the webui captures the
  agent revision at first import, effectively process start.

Reference implementation: `~/.hermes/scripts/webui-stale-watchdog.sh` (with
cron job; state file `~/.hermes/state/webui-watchdog.state`).
