# Desktop rebuilds, and the restart markers that lie

## The update rebuilds and packages the Desktop app for you

`hermes update` runs the TUI, the web UI, then "Building/Packaging the desktop packaged app"
(ad-hoc signed when no Developer ID is set). No separate `pnpm run dist` is needed after an update.

A running Desktop process still executes the OLD bundle until quit-and-reopen. Relaunch
`~/.hermes/hermes-agent/apps/desktop/release/mac-arm64/Hermes.app`. `/Applications/Hermes.app` is the
0.0.1 `Hermes-Setup` stub, not the app.

When you rebuild by hand, the pinned toolchain matters — pnpm 12.15.0 lives at
`~/.hermes/tools/pnpm-12.15.0-darwin-arm64` and must be on `PATH`:

```bash
cd ~/.hermes/hermes-agent/apps/desktop
pnpm run builder --dir --publish never
```

`actool not found: packaging assets/icon.icns only` is benign on a machine without Xcode 26; the
macOS 26 layered icon is skipped and the app still packs.

## `--no-gateway-restart` leaves the fleet stale

Every CLI call then warns. A later `hermes update --yes` retries the restart, but when it is invoked
from inside the gateway it can report `Stopped 1 manual gateway process(es) ... Restart manually` and
still leave the old PID serving. That leftover needs `hermes gateway restart` from a real shell — the
in-session guard blocks `restart`/`stop`/`launchctl kickstart` on the gateway label, and KeepAlive is
`SuccessfulExit: false`, so never hand-roll a SIGUSR1/kill to force it.

The gateway then serves the modules it imported at start, whatever the checkout says;
`post-update-check` reports that as "serving pre-update modules".

## A false "did not restart running gateways" warning survives a real restart

The warning reads the host obligation record
(`~/.local/state/hermes/gateway-locks/host-update-restart-<install>.json`), which is FAIL-CLOSED: an
inventory row `{"pid": <old>, "stopped_unmapped": true}` (the updater killing a gateway it could not
map to a profile) can never be proven discharged, so the marker stays armed and every CLI call prints
the warning even after the fleet is current.

Confirm the truth first — `hermes gateway list` must say `(current)`, and the gateway PID's start time
must be after the HEAD commit — then discharge with the module's own function (this is what the
restart phase calls; state cleanup, not a restart), from `~/.hermes/hermes-agent`:

```bash
./venv/bin/python -c "from hermes_cli.update_host_obligation import clear_host_obligation; clear_host_obligation()"
```

Re-running `hermes update` to clear it is the wrong move: it retries the stop and can leave the
gateway down.

## Storage optimisation refuses while writers hold the database

`hermes sessions optimize-storage` refuses while the gateway (or the Desktop backend) holds
`state.db` — correct, not a fault. Stop the writers first; `--force` under a live writer is the
documented path to the retired `state.db-wal` error.

## Services need time to bind, and stale 409s are expected

- The webui and dashboard take ~40s to bind after `launchctl kickstart -k`; an `lsof` run immediately
  after shows no listener and looks like a failed restart. Re-probe before reacting.
- WebUI 409s `agent_runtime_stale` after every agent update (expected, not a fault):
  `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`.
- The Desktop backend (`hermes serve`) goes stale too; the app respawns its own child after a TERM.
- Verification detail and the Desktop token check: `post-update-service-restarts.md`.
- Restarting from a phone session, where there is no shell to fall back on:
  `restarting-services-from-a-phone-session.md`.
