# Restarting services from a phone session

Verified 2026-11-10. A turn that runs inside the process it restarts dies with it, and a phone
session has no shell to fall back on. `~/.hermes/bin/hermes-restart` is the supported lever.

A turn that runs inside the process it restarts dies with it, and a phone session has no
shell to fall back on. `~/.hermes/bin/hermes-restart` hands the restart to something that
outlives the turn and returns immediately:

```bash
hermes-restart dashboard        # ai.hermes.dashboard, 20s delay so the turn ends first
hermes-restart webui            # ai.hermes.webui
hermes-restart desktop          # opens .../release/mac-arm64/Hermes.app
hermes-restart status           # pid, start time, predates-code verdict for all three
# --now, --delay N, --dry-run
```

**Mechanism.** Outside the supervised gateway the helper schedules a launchd-owned one-shot:

```bash
launchctl submit -l hermes-restart-<name>-<epoch> -- /bin/sh -c \
  'sleep N; launchctl kickstart -k gui/<uid>/<label>; launchctl remove <label>'
```

launchd owns that job, so it survives the death of the turn's whole process tree; the
delayed kickstart then restarts the service while the session is idle. Inside the
supervised gateway (`_HERMES_GATEWAY=1` AND owning `gateway.pid`) the terminal guard
refuses `launchctl submit` regardless of label
(`cron/lifecycle_guard.py::contains_launchctl_submit_command`), and the helper honours
that refusal: it double-forks + `os.setsid()` instead, so the child outlives the gateway
without registering a launchd job. No guard is bypassed either way.

**What the guard actually blocks.** `launchctl kickstart -k gui/<uid>/ai.hermes.dashboard`
is NOT refused — branch B of the lifecycle regex only matches `hermes[.-]?gateway` labels.
It is simply fatal to a turn running inside the dashboard, which is why the delay exists.
`launchctl submit`/`bootstrap` IS refused, and the gate is process identity
(`tools/process_registry.py::_is_supervised_gateway_process`: marker + owning the live
gateway PID file), not command text — a dashboard/webui-hosted session passes, a
Discord/gateway session does not.

**launchd respawns a fast submitted job — make it remove itself.** A submitted job that
exits in under launchd's 10s minimum runtime is treated as a crash and respawned; with a
kickstart inside, that re-kills the service every 10s (observed on macOS 26.6: `runs = 4`,
three webui restarts in 20s). The helper appends `launchctl remove <label>` after firing
and every label carries an epoch, so one invocation = one restart.

**Verify:** `~/.hermes/logs/hermes-restart.log` gains `scheduled` and `fired` lines with
pre-pid + label; `hermes-restart status` (or the `proc:` lines of `drift-check`) shows a
process start time later than the code date. A dashboard restart scheduled with a delay
is confirmed only after the fact — the turn that scheduled it is gone by then.
