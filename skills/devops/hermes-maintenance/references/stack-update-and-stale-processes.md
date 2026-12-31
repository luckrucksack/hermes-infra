# The standing update pass, and why a stale process is its own class

`~/.hermes/bin/stack-update` covers every moving part, not just core: Hermes core, plugins, the
TencentDB memory package, MarkItDown, SearXNG, camofox, the Hermex webui, Homebrew formulae, then a
reconnect sweep over every port the architecture doc lists.

```bash
stack-update                                  # check only (default)
stack-update --apply --only memory,camofox    # subset
stack-update --json                           # state.json on stdout
```

Weekly by launchd `com.hermes.stack-update` (Sun 04:00, `--apply`). It writes
`~/.hermes/run/stack-update/state.json`, which `gen-architecture.py` renders as the software
inventory, so the doc's versions are a live probe plus the last run's verdict. The state file's
per-component verdict is a claim about the machine *when it ran*: the generator must say so when the
live probe disagrees (`probe-pitfalls.md`).

A plist dropped into `~/Library/LaunchAgents` is inert until the next login; the doc's "installed
but not loaded" line is the tell.

## A port that answers can still be running old code

A long-lived Python process keeps the modules it imported at start, so an update that lands new files
leaves it broken on the first turn that touches a moved symbol. The symptom is an `ImportError:
cannot import name 'X' from 'persistence.workers.vocabulary'` naming a file where `X` plainly exists.

The stale-process sweep compares each service's process start time with the mtime of the code it
loads and restarts the ones that predate it. The port sweep cannot see this class at all, a green
port is not a current process. Restarting the process is the whole fix; do not patch imports to work
around it.

## Contract per component

Read the real source (registry / git remote / live process) → apply → PROVE the service answers →
roll back to the version it came from if it does not. A service that will not boot is worse than a
stale one.

## Script constraints that are not style preferences

- **No gateway kickstart anywhere in the script.** The terminal guard scans the script *text*, so one
  `launchctl kickstart … ai.hermes.gateway` line makes it unrunnable from any session. `:8642` is
  delegated to `scripts/update/post-update-land.sh`, launched detached (`nohup … &`) from the launchd-owned
  job so it outlives the gateway it replaces.
- Never wrap `hermes update` in a timeout inside the script: the orphaned completion worker
  problem. Everything else gets one.
- Git checkouts fast-forward only. A fork that is both ahead and behind (the webui today) is reported
  `manual`: merging upstream into local commits is a decision, not a timer.
- Homebrew formulae only, never casks: a cask upgrade can prompt, and nobody is at the keyboard at
  04:00.

## A detached child can die silently

A detached `nohup ... &` child of a launchd job can die with the job's process group and leave no
trace. Have the child write a `started pid=` line as its first act, and have the parent check
`kill -0` after a few seconds, otherwise "delegated" in the log means nothing.

## Prove an updater by reading, never by running it

- To answer "does this scheduled job work", run its non-mutating mode (`stack-update --check`,
  `hermes update --check`). Kickstarting a job whose plist says `--apply` is a deployment wearing a
  test's clothes: 45 minutes of real work against the live tree, and afterwards you still only know it
  ran once, and says nothing about whether its schedule is right.
- `launchctl list` printing `0` for a job with `runs = 0` means loaded-and-never-fired, not "not
  loaded". Check `launchctl print gui/$UID/<label>` for `runs` and `last exit code` before calling a
  job absent.
- A long-running job must log each stage as it *starts*. `log()` writing to the script's own `$LOG`
  while launchd names `StandardOutPath` at a different file produces the worst case: two
  near-identical filenames, the one a person opens empty, and a working run that reads as a hang.
  Mirror stage lines to stdout (stderr under `--json`).
- `hermes update --no-gateway-restart` leaves the gateway on the modules it imported; a recurring
  updater carrying the same flag never fixes it by itself.

## An update run inside a gateway session self-restarts it

Do not double-restart. Verify by process identity: the gateway PID's start time must be AFTER
`git log -1` HEAD commit time. The checkout moving is not the fleet moving.
