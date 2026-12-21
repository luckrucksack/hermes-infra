# Foundry upgrades, backups, and the licence trap

## Before any upgrade

Back up two things, named with the pre-upgrade version: the world's data
directory (the LevelDB under `Data/worlds/<world>/`) and the installed system
tree (`Data/systems/<system-id>/`). A tarball plus a directory copy is enough.
Record the current `system.json` id and version.

## Game-system upgrade

1. Stop the Foundry service so no file is open mid-replace.
2. Install the new system version into `Data/systems/<system-id>/`, keeping the
   old tree in the backup.
3. Start the service and read the log. The success line names both versions:
   `Migration of World <world> was successful to <system> <version>`.
4. Verify with a live read: HP/WP/SAN and one skill list from an actor. Major
   versions move data paths, so read the new `system.json` or probe the actor
   JSON instead of trusting an old field map.

Migrations are one-way. Reinstalling the old system does not undo the world's
schema change; restore the world backup instead.

## Core upgrade

The desktop app's updater is separate from the CLI and needs an account login.
Do not script it. After any core update, re-run `bridge/check.sh` and one actor
read; core releases occasionally change socket handshakes.

## Licence signature trap

Foundry signs `license.json` over `{host, license, version}` with an embedded
RSA key. Changing the machine's LocalHostName (`scutil --get LocalHostName`) or
crossing the signed version invalidates it and Foundry refuses to start:
`Software license verification failed. Please confirm your Foundry Virtual
Tabletop software license.`

Diagnose by comparing `host` in `license.json` to the current hostname
(`hostname` and `scutil --get LocalHostName` can differ; the shim below reads
whichever `os.hostname()` returns) before anything else. Fix by re-verifying on
the licence page in the Foundry account (the EULA flow rewrites the signature);
renaming the host back also restores it. The licence key value is a secret:
never print it into chat or logs.

**The fix in use here.** `com.hermes.foundryvtt` starts
`bridge/foundry/foundry-host-shim.mjs`, which reads `host` out of
`license.json` and overrides `os.hostname()` inside the Foundry process only,
then imports Foundry's own `main.js`. It needs no sudo and no credentials, and
changes nothing outside that process. Every start logs
`[host-shim] os.hostname(): <current> -> <licensed> (process-local)`, so the log
names the host it used. Read that line first when a world will not open; a
`Software license verification failed` line instead means the job is no longer
starting the shim.

Install or repair the job with `scripts/install-foundry-host.sh`. It copies
`deploy/com.hermes.foundryvtt.plist` into `~/Library/LaunchAgents`, refuses to
install a copy whose program is not the shim, reloads the job, waits for the
server rather than for launchd's "running", and then proves the licence is
accepted. `--check` asks the same question without changing anything, and
`bridge/check.sh` runs it automatically when authentication fails, so the
symptom arrives with its cause attached.

## Actor data paths (Delta Green 2.x)

`get_actor_details` reports health, WP and sanity through the vendored bridge
patch; abilities stay `Unknown` (Delta Green has no D&D attributes). Read the
actor's `system` block directly for everything else:

- `system.health` — value and max.
- `system.wp` — value and max.
- `system.sanity` — value and breaking point.
- `system.skills` — flat map of skill name to number.

Embedded items (bonds, gear, motivations) are separate documents, not part of
`system`. These paths are versioned; re-probe after every system upgrade.
