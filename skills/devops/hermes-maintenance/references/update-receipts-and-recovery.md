# Update: receipts, traps & recovery

What an update actually did, and how to read its verdict without trusting the exit code.

## Update

```bash
cp ~/.hermes/config.yaml ~/.hermes/config.yaml.pre-update
cp ~/.hermes/.env ~/.hermes/.env.pre-update
hermes update --backup --yes
```

### Read the receipt, not the exit code (verified 2026-09-29)

`~/.hermes/logs/update_receipts/latest.json` is authoritative; the console summary is
not. `outcome: failed` is often COSMETIC -- check which step failed:

```bash
python3 -c "import json;d=json.load(open('$HOME/.hermes/logs/update_receipts/latest.json'));\
print(d['outcome'], d.get('exit_code'), d.get('stop_reason'));\
[print(' FAILED:',s['name'],'->',s.get('detail')) for s in d['steps'] if not s.get('ok')]"
```

A lone `historical_completion -> [Errno 32] Broken pipe` with `pm_sync: ok` means the
updater's own completion channel died as the gateway restarted mid-flight; the code pull,
config migration and package sync still landed. Confirm substance independently before
believing either verdict: `git log -1` (new revision), `_config_version` in config.yaml
(migrated), `load_memory_provider('memory_tencentdb').is_available()` (memory intact).
An update can also leave the gateway on OLD code -- `hermes config get` will say "Run
`hermes update` or `hermes gateway restart`". Restart is the last step, always.

An update run INSIDE a gateway session self-restarts it, do not double-restart.
When `hermes update` is invoked from within a gateway process tree, it signals that
gateway to restart and drain itself at turn end (avoids the cron-update deadlock),
so the receipt's `Update follow-up 'gateway_restart' did not finish` warning and
"Stale gateways keep serving pre-update code" are EXPECTED, not failures. Verify by
process identity, not by the warning: the gateway PID's start time must be AFTER
`git log -1` HEAD commit time, `hermes gateway status` shows a supervised PID on
current code, and `lsof -iTCP` shows the new PID on the listener. Only when the
launchd gateway is still an OLD PID does a manual `hermes gateway restart` from a
real shell belong.

### The launchd plist is GENERATED -- env guards go in .env (verified 2026-09-29)

Any update or gateway restart REGENERATES `~/Library/LaunchAgents/ai.hermes.gateway.plist`
and rewrites EnvironmentVariables down to `HERMES_HOME` + `HERMES_SUPERVISED_CHILD` + `PATH`.
Hand-added vars are silently WIPED (2026-09-29: both `HERMES_CRON_TIMEOUT=1200` and
`HERMES_STREAM_STALE_GIVEUP=2` vanished from the plist mid-session while the restart
logged "Updated gateway launchd service definition"). Surfaced output:
`↻ Updated gateway launchd service definition; reload deferred to a transient launchd job`.

- **Env-only knobs belong in `~/.hermes/.env`** -- the gateway loads it into os.environ at
  startup (the log documents the pattern: "agent.max_turns from config.yaml, or
  HERMES_MAX_ITERATIONS from .env, or default 500"). `HERMES_STREAM_STALE_GIVEUP`
  (`agent/chat_completion_helpers.py`, `env_int(..., 5)`) and `HERMES_CRON_TIMEOUT`
  (`tools/cronjob_tools.py`, default 600s inactivity) have NO config key -- `.env` is the
  only durable home. A cron/child run inherits the gateway's env, so this covers cron too.
- Knobs with a config surface beat env vars: `providers.<id>.stale_timeout_seconds`
  sits in config.yaml and survived the same update untouched.
- Verify after EVERY update: `plutil -p ~/Library/LaunchAgents/ai.hermes.gateway.plist |
  grep -A6 EnvironmentVariables` plus `grep <VAR> ~/.hermes/.env`.

### An update can silently disable a configured behaviour

`hermes doctor` afterwards names it: e.g. `session_reset.mode: both is no longer applied`
(idle/daily session resets quietly stopped) -- the fix the doctor prints is the replacement
plugin: `hermes plugins install <name>` **and** `hermes plugins enable <name>` (install alone
leaves it inert), then restart. Process the doctor's issue list every update; a dropped
behaviour is invisible in normal use.

### Stale completion markers: the "could not be finished automatically" fix

**Symptom:** every `hermes` command prints `hermes: a source update could
not be finished automatically (N attempts); run \`hermes update\` from a
shell to finish it` to stderr, and running `hermes update --backup --yes`
again either times out or does nothing.

**Root cause:** the update's code pull and dependency sync landed, but its
completion tail (launchers, products, maintenance) never ran. The
mechanism in `hermes_cli/venv_sync.py::_prepare_source_relaunch` checks
two state marker files in `~/.hermes/installs/<hash>/` (`install_state_dir`
from `pm.environments`):

- `source-completion-pending` content: "source update tail not finished"
- `source-completion-attempts` content: retry count (6 = max attempts)

When the counter hits `COMPLETION_RETRY_MAX_ATTEMPTS` (6), it stops
retrying and prints the warning on every invocation. The markers are not
cleared by a successful update run because the tail never executed.

Detection:
```bash
cd ~/.hermes/hermes-agent && git log -1 --oneline   # confirm code is already current
find ~/.hermes/installs -name "source-completion-pending" -o -name "source-completion-attempts"
```

**Fix:** remove both marker files, this is state cleanup, not a restart:
```bash
rm -v ~/.hermes/installs/<hash>/source-completion-pending ~/.hermes/installs/<hash>/source-completion-attempts
```

**Pitfall:** do not run `hermes update` again, the code is already at the
target version and retrying it is what failed 6 times. The fix is deleting
the stale markers, not re-running the update.

### "Backup skipped (no files found or write failed)" is a per-file error, not disk space

`create_pre_update_backup()` returns `None` and leaves `backups/pre-update-*.incomplete.zip`
whenever the archive records ANY per-file error: one bad member marks the whole zip
incomplete and the caller drops it. The console line names nothing; the host's
`~/.hermes/logs/agent.log` does, right before it:

```bash
grep -E "Full-zip backup aborted|zip write failed|Full-zip backup skipped" ~/.hermes/logs/agent.log | tail -5
```

Two causes seen on a live HERMES_HOME (both fixed by local patch 0010, live on both
hosts: skip `._*` AppleDouble stubs, skip a file that vanished between the walk and the
write instead of recording an error):

- macOS AppleDouble stubs (`._notepad.db`, 163 B, "AppleDouble encoded Macintosh file")
  carried into a copied profile tree on Linux. Any `*.db` name goes to the SQLite
  snapshotter, which fails on the stub and aborts the archive
  (`profiles/bosgame-b1/cron/._notepad.db`, Hermina 2026-12-31).
- Transient files (telemetry `task_ledger/*.json`, `conduit-live-steps.json`,
  `desktop/interrupted_turns.json`) removed between the file walk and the write
  (Mac 2026-12-31: 3 vanished files, a 1.87 GB salvage dropped).

Verify a fix by calling the function itself and reading the zip, not the console:

```bash
cd ~/.hermes/hermes-agent
venv/bin/python -c "import sys; sys.path.insert(0,'.'); import hermes_bootstrap; \
from hermes_cli.backup import create_pre_update_backup; print(create_pre_update_backup())"
python -c "import zipfile,sys; z=zipfile.ZipFile(sys.argv[1]); print(len(z.namelist()), z.testzip())" <zip>
```

`import hermes_bootstrap` first: the launcher loads the dependency paths from it, so a
bare `python -c "from hermes_cli.backup import ..."` dies with `ModuleNotFoundError:
ruamel` on a host whose deps live in the uv cache (Hermina). A successful run replaces
the old salvage; delete the leftover `.incomplete.zip` after the fresh zip passes
`testzip()` (report `df` before and after).

### Stale autostash entries accumulate (and are safe to clear once archived)

Every update stashes local changes as `hermes-update-autostash-<ts>` and never drops them;
one install left 5 alive, dated back 3 months, each holding real edits (100 lines in one).
Archive then clear -- content preserved as patches means zero data loss:

```bash
cd ~/.hermes/hermes-agent
BK=~/.hermes/backups/stash-archive-$(date +%Y%m%d-%H%M%S); mkdir -p "$BK"
for s in $(git stash list | sed -n 's/^\(stash@{[0-9]*}\):.*/\1/p'); do
  n=$(echo "$s" | tr -dc '0-9'); git stash show --stat "$s" | tail -1
  git stash show -p "$s" > "$BK/stash-$n.patch"; done
git stash clear && echo "cleared; patches in $BK"
```
