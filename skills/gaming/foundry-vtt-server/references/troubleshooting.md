# Troubleshooting — the full pitfall set and diagnosis order

Depth behind the "Pitfalls (top of the list)" section of SKILL.md. Start with
`/api/status` and the filesystem; the launchd log is confirmation, not a live
feed.

## The app won't open (no window, no dialog) = the DATA-DIRECTORY LOCK

Foundry allows exactly ONE instance per data directory: the live process holds
`Config/options.json.lock`, so a second launch in the same `--dataPath` dies
instantly and only whispers to `Logs/error.<date>.log`:

```
Foundry VTT cannot start in this directory which is already locked by another process.
```

With the headless launchd service up, EVERY double-click of
`/Applications/FoundryVTT.app` produces one of those lines and no UI — the
user reports "it won't open" and blames Hermes. Diagnose in one shot:

```bash
grep -c 'already locked' "$HOME/Library/Application Support/FoundryVTT/Logs/error.$(date +%Y-%m-%d).log"   # count = their click attempts
curl -s http://127.0.0.1:30000/api/status                                                                   # JSON: version, world, users, uptime
```

Fixes:

- (a) **The .app is only an Electron wrapper around the same server** — send
  them to `http://localhost:30000` in the browser, same world, GM seat intact,
  zero changes.
- (b) To hand the data dir to the GUI app, `launchctl bootout
  gui/$(id -u)/com.hermes.foundryvtt` FIRST — a plain `kill` is useless
  because RunAtLoad/KeepAlive respawns the job and the two then fight for the
  lock; re-load the plist when they're done. While the GUI app runs on port
  30000 the MCP bridge keeps working unchanged.

`Config/options.json.lock` is a DIRECTORY — remove with `rm -rf`, never
`rm -f`.

## AppTranslocation

Launching the app from the mounted DMG runs it from
`/private/var/folders/.../T/AppTranslocation/...` (seen in process paths and
error stack traces). The DMG copy dies when the volume unmounts. Always run
from /Applications.

**Also fires for a quarantined copy IN /Applications** (verified 2026-09-28):
with `com.apple.quarantine` set, Finder/Dock launches run from an
AppTranslocation temp copy — error-log stack traces show
`/private/var/folders/.../AppTranslocation/<uuid>/d/FoundryVTT.app/...` even
though the app lives in /Applications. Clear with:

```bash
xattr -dr com.apple.quarantine /Applications/FoundryVTT.app
```

The launchd/CLI path is unaffected.

## EADDRINUSE on :30000

An instance is already running (the user's Electron app or an earlier
launch). Don't fight it — find the owner
(`lsof -nP -iTCP:30000 -sTCP:LISTEN`), decide which instance should live, and
consolidate on the launchd one.

## A restart can silently land on /setup with no world running

Historical failure (verified 2026-09-09): a service whose ProgramArguments
carry no `--world` flag and whose `options.json` has no `world` key boots to
the Setup screen after any `launchctl kickstart` — the world isn't loaded, so
the bridge's Socket.IO login has nothing to join and every MCP call fails.

The live plist now carries `--world=deltagreen`, which fixes this permanently.
If you rebuild the service or copy the shape to another host, keep either
`"world": "<world-id>"` in `Config/options.json` or `--world=<world-id>` in
the plist. Without it, relaunch the world over the API after a restart:
`POST /setup {"action":"launchWorld","world":"<world-id>"}`. Confirm a world
is actually live before debugging credentials. For the headless stop/launch
pair without any UI (admin key in the POST body), see
`references/world-users-and-admin-auth.md`.

## installPackage resolves before the install finishes

The `/setup` `installPackage` call returns `{}` when the package DOWNLOAD
completes — extraction continues in the background (a transient
`Data/modules/<id>.zip` appears, then the extracted dir). A zip-without-dir is
mid-extraction, not an error; poll for `Data/modules/<id>/module.json` before
declaring failure. Full flow: `references/setup-api.md`.

## Module activation in v14 = the `core.moduleConfiguration` world SETTING

Not `world.json`. Boot consults only the settings LevelDB: the client payload
marks each module `active = moduleConfiguration[id] ?? false`, and `/game`
emits a module's `<script>`/`<style>` tags only for entries `=== true`
(verified v14.365 source). Editing the `"modules"` array in `world.json` does
nothing for activation — a module can be installed, served, and compatible yet
never load while that setting lacks its entry.

Enable while the world is stopped: open the settings DB, find the doc whose
`key === "core.moduleConfiguration"` (the LevelDB key is a random
`!settings!<id>` — match the doc field, never the key), set its `value` (a
JSON string) to include `"<module-id>": true`, then relaunch and re-read a
FRESH copy to confirm the boot kept it. Re-runnable:
`scripts/enable-module-in-world.js`; full flow + verification:
`references/setup-api.md`.

## Never debug a missing module/UI feature by asking the user to reload first

Verify the server-side feed in order:

1. Files on disk (`Data/modules/<id>/module.json`).
2. `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:30000/modules/<id>/scripts/main.js`
   — 200 = file servable (necessary, NOT proof of delivery).
3. The `core.moduleConfiguration` entry.
4. Log in as a service user and grep the `/game` HTML for the module's script
   tag — present = every browser that joins will load it (the decisive check;
   login recipe: `references/world-users-and-admin-auth.md`, module check:
   `references/setup-api.md`).

A client reload can only reveal what the server already serves — server
first, then the user's browser.

## The app log is buffered (launchd stdio)

`~/.hermes/logs/foundry.log` can trail live state by minutes — never conclude
a step failed from log-tail silence; check `/api/status` and the filesystem
first.

## Audit `upnp` in `Config/options.json`

A `"upnp": true` entry asks the router to forward the Foundry port to the
internet — fine only if you truly play remotely; otherwise set it false.
Found 2026-09-09 on this host.

## Orphaned `foundryvtt-mcp` bridges leak

When the Hermes process that spawned a bridge dies (session end, webui
restart), the `npx` wrapper survives as a ppid-1 orphan still holding sockets
to :30000 — a slow process leak, not a crash. Sweep without touching live
bridges:

```bash
ps -Ao pid,ppid,command | awk '/foundryvtt-mcp/ && $2==1 {print $1}' | xargs -r kill
```

## Server admin key ≠ world user password

`Config/admin.txt` is the *server* admin credential (Setup/Configuration).
World users (GM, Assistant GM) are separate records with their own passwords,
stored in the world's LevelDB (`Data/worlds/<w>/data/users`), not JSON.
POSTing the admin key to `/auth` returns `JOIN.ErrorInvalidPassword` — that
means you used the wrong KIND of credential, not that the password is wrong.
A missing live `admin.txt` (only `admin.txt.bak` present) means no admin key is
currently set, so admin-authenticated socket actions silently fail. Details
(seat writes, passwordless joins, world permissions, headless stop/launch,
offline admin-key verification): `references/world-users-and-admin-auth.md`.

## Restart race after a config change

After a config change that says `restart:true`, the response is not the final
state — kickstart + verify (see `references/admin-password-recovery.md`).

## Install notes (facts that were in the old single-file skill)

- macOS system node is often older than 24; `brew install node@24` is the fix
  — the service then runs `/opt/homebrew/opt/node@24/bin/node`. node@24 is a
  brew leaf, so nothing else pulls it in.
- The service follows the same launchd pattern as any other Hermes-managed
  service: plist in `~/Library/LaunchAgents`, RunAtLoad + KeepAlive,
  StandardOut/ErrorPath into `~/.hermes/logs/`.
- The `.app` is only an Electron wrapper around the same server. While the
  GUI app serves port 30000 the MCP bridge keeps working unchanged.

## Launchd / service control from inside Hermes

`launchctl bootstrap` / `bootout` is blocked inside the Hermes gateway
(restart-loop guard). Use `launchctl kickstart -k gui/$(id -u)/<label>` or
`launchctl load <plist>` instead.
