# Update & restart traps (measured 2026-11-20, v0.23.1 → v0.23.3)

Four failures that cost real time during one update. Each one is silent or misleading on its own.

## 1. `hermes-restart gateway` can wedge the gateway mid-shutdown

Symptom: `hermes-restart gateway` fires, the old PID accepts SIGTERM and logs its drain as
complete, then **never exits** while still holding `gateway.pid`. launchd's replacement aborts with
`already serves profile default`. Nothing is listening on 9119 and the helper has already reported
success.

Recovery: `hermes gateway stop` (it escalates to SIGKILL), then `hermes gateway start`.
`start` is also what regenerates a stale plist — a `stop` alone leaves the old one in place.

Why it matters: the failure is a *drain* bug, not a launchd bug, so `launchctl kickstart` looks
like it is failing when the real problem is the old process refusing to die.

## 2. The dashboard needs restarting after an update too

After an agent update, restart **three** things: webui, **dashboard**, gateway — in that order,
gateway last. Restarting only webui + gateway leaves the dashboard running the previous release's
code. It looks healthy because it still serves 9119; the drift-check is what catches it.

Detection: compare the dashboard PID's start time against the new HEAD commit time. If the PID
predates the commit, it is stale.

## 3. `hermes pm doctor` hashes the tools runtime tree — never pip into it

`~/.hermes/tools/python-3.x.y+<date>-darwin-arm64` is digest-tracked. Any raw `pip install` into it
flips `python` to `✗ realized bytes do not match recorded digest`, and the failure surfaces much
later as a confusing `ModuleNotFoundError` (e.g. `No module named 'urllib3'`) in a plugin that
looked fine before.

Third-party packages for plugins belong **only** in the PM environment venv. If you already polluted
the tools runtime, `pip uninstall` each package you added and re-run `hermes pm doctor` until
`python` is `✓` again.

## 4. A truncated update receipt is not a failed update

When the update restarts the gateway, the receipt can be cut off mid-write — it may list only
`pre_update_backup` and `sibling_profile_snapshots` and nothing else, with `from: None -> to: None`.
That is cosmetic. Verify substance independently instead of reading the step list:

- `hermes --version` shows the new version
- `grep _config_version ~/.hermes/config.yaml` shows the migrated number
- `git log -1` shows a new revision
- the gateway PID start time is **after** the new HEAD commit time
- `hermes pm doctor` passes

## Bonus: config migration safety check

After a schema bump, diff the config pre- and post-update. A correct migration changes **only**
`_config_version`; any other line appearing in that diff is a setting that was dropped or rewritten
and needs restoring from the pre-update backup.
