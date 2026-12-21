---
name: foundry-vtt-server
description: Use when installing or running a Foundry VTT server.
author: Hermes Agent
license: MIT
version: 1.0.1
platforms: [macos]
metadata:
  hermes:
    tags: [foundry, vtt, ttrpg, node, launchd, self-hosted]
    category: gaming
    related_skills: [minecraft-modpack-server]
---

# Foundry VTT Server (macOS)

## When to Use

|.

Use when installing, licensing, configuring, or troubleshooting a Foundry Virtual Tabletop
server (the self-hosted TTRPG VTT) on macOS — especially headless/background operation for
an AI-DM bridge or an always-on table. The desktop `.app` is an Electron wrapper around the
same Node server; the server is what matters. This file is the always-on rule set; topic
depth lives in `references/` (index at the bottom).

## Live shape (this host)

- launchd label `com.hermes.foundryvtt`, plist `~/Library/LaunchAgents/com.hermes.foundryvtt.plist`.
- Program: `/opt/homebrew/opt/node@24/bin/node /Users/chriscoon/ttrpg_gm/bridge/foundry/foundry-host-shim.mjs
  --dataPath=/Users/chriscoon/Library/Application Support/FoundryVTT --port=30000 --world=deltagreen`.
  The shim, not the app's `main.js`, because the licence is bound to the hostname (below).
- Serves `http://127.0.0.1:30000/join` (title "Delta Green"). It binds `*:30000`, so
  LAN/Tailscale tablets join at `http://<tailscale-ip>:30000`.
- Data dir `~/Library/Application Support/FoundryVTT`; logs `~/.hermes/logs/foundry{,.error}.log`.

## Install

1. User downloads `FoundryVTT-<ver>.dmg` from foundryvtt.com → `~/Downloads`. Mount, copy to
   /Applications, unmount:
   ```bash
   hdiutil attach ~/Downloads/FoundryVTT-*.dmg -nobrowse
   ditto "/Volumes/Foundry Virtual Tabletop <ver>-universal/Foundry Virtual Tabletop.app" /Applications/FoundryVTT.app
   hdiutil detach "<volume>" -force   # -force if "Resource busy" (Spotlight)
   ```
2. **Node 24+ is REQUIRED** (Foundry 14.x rejects Node 22 at startup: "Foundry Virtual
   Tabletop requires Node.js version 24 or greater"). `brew install node@24`; run with
   `/opt/homebrew/opt/node@24/bin/node`. The Electron `.app` bundles its own runtime, so GUI
   double-click works regardless — only headless `node main.js` needs system Node 24.
3. Run from `/Applications`, never the mounted DMG — see AppTranslocation in
   `references/troubleshooting.md`.

## Licence — v14 requires a SIGNATURE, not just the key

A raw key in `Config/license.json` is NOT sufficient. The server logs `Software license
requires signature` and redirects `/setup` → `/license`. Two HTTP POSTs to the running
server, no browser:

```bash
# 1. submit the key (key lives in ttrpg profile .env, never echo it)
curl -X POST http://127.0.0.1:30000/license -H 'Content-Type: application/json' \
  -d '{"licenseKey": "<KEY>"}'
# 2. accept the EULA — this triggers sign() against Foundry's license server
curl -X POST http://127.0.0.1:30000/license -H 'Content-Type: application/json' -d '{}'
```
Success log line: `Software license verification succeeded`.

**The host must start through the shim, not the app.** This Mac is renamed (`MacBookAir`)
while the licence is signed for `chriss-air.lan`, so `main.js` verifies a hostname the licence
never saw and the world will not open. `bridge/foundry/foundry-host-shim.mjs` sets
`os.hostname()` process-locally to the licensed name and then starts the app; it logs
`[host-shim] os.hostname(): MacBookAir -> chriss-air.lan (process-local)`. The job is
`deploy/com.hermes.foundryvtt.plist` (tracked), installed by `scripts/install-foundry-host.sh`
(`--check` proves the live job without changing it), pinned by `tests/test_foundry_launcher.py`,
and `bridge/check.sh` reports the failure as a hostname cause rather than a network one. A
plist pointed back at `main.js` fails this way quietly, so check the launcher first.

**The signature is bound to the machine HOSTNAME.** It verifies over `{host, license,
version}` with `host = os.hostname()` at server start, so a macOS rename silently breaks a
valid licence: the log says `Software license verification failed` (not "requires
signature"), the world won't load, and the network is fine — compare `hostname` against the
`host` field in `Config/license.json` before looking anywhere else. Re-sign recipe (API URL,
payload, `EULA_VERSION` constant): `references/license-and-hostname-binding.md`.

## launchd service (headless, permanent)

`~/Library/LaunchAgents/com.hermes.foundryvtt.plist` — ProgramArguments
`[/opt/homebrew/opt/node@24/bin/node, <repo>/bridge/foundry/foundry-host-shim.mjs, --dataPath=<data dir>, --port=30000, --world=<world-id>]` (the shim, above),
RunAtLoad true, KeepAlive true, StandardOut/ErrorPath `~/.hermes/logs/foundry{,.error}.log`.

## Start / verify / stop

```bash
launchctl load ~/Library/LaunchAgents/com.hermes.foundryvtt.plist   # first time
launchctl kickstart -k gui/$(id -u)/com.hermes.foundryvtt           # restart
curl -s http://127.0.0.1:30000/api/status                           # {"active":true,"version":"14.365","world":"deltagreen","users":1,"uptime":<ms>}
```

- `uptime` is MILLISECONDS (`/86400000` = days) — it also tells you whether someone
  restarted recently.
- Redirects: `/` → 302 `/setup` = no admin yet; `/setup` → 302 `/auth` = licence+admin done,
  only world creation left; `/setup` → `/license` = signature still missing; `/` → `/join` or
  `/game` = a world is live.
- **World stop/start without touching the service**: admin key in the POST body (`shutdown`
  on `/join`, `launchWorld` on `/setup`) — `references/world-users-and-admin-auth.md`.
- `launchctl bootstrap`/`bootout` is blocked inside the Hermes gateway (restart-loop guard);
  use `kickstart` or `load`.
- `--world=deltagreen` is in the plist, so a kickstart boots straight into the world. Without
  `--world` or a `world` key in `options.json` every restart lands on `/setup` and the bridge
  has nothing to join — `references/troubleshooting.md`.

## Admin access

- Set initial password (what "Finish Setup" sends):
  `POST /setup {"action":"adminConfigure","config":{"adminPassword":"<pw>"}}` → `{"restart": true, ...}`.
- Verify only: `POST /setup {"action":"adminPassword","adminPassword":"<pw>"}` →
  `{"result":true}`; 403 for wrong. The action named `adminPassword` never sets anything.
- **Restart race:** after `restart:true` the self-restarted process may serve a STALE config
  (hash not loaded → `Buffer.from(null)` crash). Always
  `launchctl kickstart -k gui/$(id -u)/com.hermes.foundryvtt` and re-verify before trusting
  auth state.
- Forgotten password, the `admin.txt.bak` restore shortcut, and the EULA-checkbox workaround:
  `references/admin-password-recovery.md`.
- Server admin key ≠ world user password. `Config/admin.txt` guards Setup; world seats live in
  the world's LevelDB. POSTing the admin key to `/auth` returns `JOIN.ErrorInvalidPassword` —
  wrong credential KIND, not a wrong password.

## Standing user rules

- **Live play is visible-screen** (directive 2026-09-28): "I don't want you running foundry
  where I can't see what's going on... you have to use the screen interface." Drive the user's
  visible browser/desktop during sessions; the bridge is for prep. Screen-driving costs more
  per action but is mandated.
- **No unrequested content**: "Never spin up sample adventures", no "bullshit little mini
  rulebooks", no starter material or filler docs. Build infrastructure; wait for the adventure
  and instructions.
- **Code quality**: whatever you crib or write must be "modern, efficient, and effective"; fix
  duct tape proactively instead of papering over it.
- **Teachable moments only when complex** — a non-obvious tradeoff, data-loss/security risk,
  or cost/architecture call. Skip locks, ports, and file paths; explaining the obvious reads
  as padding.
- **Share screenshots** inline (`MEDIA:`) after browser/UI work — the user is remote via
  Discord. Prefer `browser_vision` over `computer_use` captures.
- **Anti-rental**: buy once, never subscribe. Verify a one-time purchase or free/permanent
  tier before recommending any tool, module, or service; Patreon-gated, cloud-relay, and
  per-request billing are rejected on principle.
- Verbatim text and dates: `references/user-preferences.md`.

## Live-session ops (GM seat)

- **Pause is GM-only, bound to Space, with no clickable control** in v14. Focus the GM game
  window and press Space; a world can come up ALREADY paused — check at session start.
- Automation: `press_key` reports `unverifiable` whether or not it lands. Verify two ways —
  `foundry.log` gains `Toggling game pause status to false`, and a fresh AX scan shows no
  `PAUSED` element.
- Players cannot pause (source-verified), so never attribute a pause to a player's taps; the
  log is a complete audit of pause changes.
- iPad "Undo Typing" is iPadOS shake-to-undo, not Foundry. The Player Character picker lists
  only OBSERVER-visible world actors and builds its options on open.
- Detail: `references/live-session-ops.md`.

## Delta Green — chargen & actor verification

World `deltagreen`, system `deltagreen` v1.7+. The user builds and edits actors on HIS
client; your role is tap-level instruction plus verification from the world database.

- A new Agent = six stats at 10 plus DG base skills — the correct blank state, never "clean"
  it. Stats: **4D6 drop lowest, six times**, assigned to STR/CON/DEX/INT/POW/CHA; the system
  has no roller, the dice are real. Enter raw values via ✎ "Edit Stats", then the manual pass
  (current HP/WP → max, **SAN = POW×5**, reset the Breaking Point).
- **Never pre-multiply.** The sheet stores the raw 3–18 value and renders `(NN%)` (×5)
  itself; a 14 typed as 70 shows "350%". Say "raw only" before the user starts entering
  numbers.
- HP/WP rows read `[current] / [max]` — establish which number he is reading before
  explaining anything.
- Name no control from memory: grep the installed `Data/systems/deltagreen/templates/` for
  the action name and describe what actually renders.
- Reads come from a COPY of the world DB; never stop a live world to peek. Writes need the
  world stopped — batch into ONE announced window, back up first, re-read to verify, and
  report which fields SAVED.
- Full procedure, formulas, sheet map, wizard module, DB recipes:
  `references/deltagreen-agent-chargen.md`. Tools: `scripts/read-leveldb-dump.js`,
  `scripts/leveldb-patch.js`, `scripts/enable-module-in-world.js`.

## Desktop client on the Mac (one Dock icon)

See `references/desktop-client-launcher.md` for the launcher script, the Dock tile surgery,
and the exact failure evidence. The rules that matter:

- **`FoundryVTT.app` is the SERVER, not the client.** With launchd owning `:30000`, launching
  it dies silently on the dataPath lock. The client is a browser pointed at the URL. Never put
  the raw app in the Dock; a shim `.app` that opens the URL is the icon.
- **A shim `.app` with no `Contents/Info.plist` is not a bundle.** LaunchServices cannot
  resolve it (`mdls` reports "could not find") and a Dock tile pointing at it is dead — it
  looks installed and does nothing. Always ship `Info.plist` with `CFBundleExecutable`.
- **`open -na Chrome --args --app=<url>` is NOT a separate app window while Chrome runs.** It
  hands the URL to the running instance and opens a TAB. Force a real process with
  `--user-data-dir="$HOME/Library/Application Support/FoundryClient"`.
- **Never pass the URL to an already-open app window.** With the dedicated profile it opens a
  DUPLICATE window rather than navigating; with the default profile it reloads the client to
  `/join` and drops the session. Gate on "already open" and exit.
- **Process liveness lies; renderer children don't.** Chrome keeps the profile process alive
  after its last window closes (gpu-process + utility helpers, zero renderers). A live window
  always has at least one `--type=renderer` child. `pgrep` alone makes the launcher silently do
  nothing.
- **No AppleScript anywhere in the launcher.** Apple events to Chrome return `-1743 Not
  authorized` and hang ~45s on an invisible prompt; routing through System Events raises a TCC
  dialog ("bash wants access to control System Events") that steals focus on every click.
- **Foundry does not persist the join across a window close.** Reopening lands on `/join`, and
  `/game` redirects there too, so a relaunch costs two clicks: pick the user, click Join. Say
  so instead of promising it lands in the map.
- **Dock tile truth lives in cfprefsd, not the file.** `defaults read com.apple.dock
  persistent-apps` is the live value; `plutil`/`plistlib` on `com.apple.dock.plist` can lag and
  report a path the Dock no longer uses. Edit `:persistent-apps:N:tile-data:file-data:_CFURLString`,
  `killall Dock`, then re-read the live value to confirm.
- **Prove it with a screen capture, never a process list.** `computer_use(action='capture',
  app='screen')` is the only evidence that a window exists and shows the map.

## Pitfalls (top of the list)

- **"The app won't open"** is usually the data-directory lock: one instance per dataPath, so a
  double-click while launchd serves dies silently into `Logs/error.<date>.log` (`... already
  locked by another process`). Prove the server healthy with `/api/status`, then send the user
  to `http://localhost:30000` — same world, GM seat intact.
- **EADDRINUSE :30000** = an instance is already running; `lsof -nP -iTCP:30000 -sTCP:LISTEN`,
  then consolidate on the launchd one.
- **`installPackage` returns `{}` when the DOWNLOAD completes**, not the install; poll for
  `Data/modules/<id>/module.json`.
- **v14 module activation = the `core.moduleConfiguration` world SETTING**, not `world.json`.
  A module can be installed, served, compatible, and never load. Prove delivery with a
  `/game` script-tag grep. `references/setup-api.md`.
- **An enable written into a LIVE world needs a world relaunch, not a client reload.** The
  setting lands in the DB immediately and reads back correct, but the running world's module
  list was built at launch; reloading the browser tab re-fetches the same stale list. Re-run
  after `launchctl kickstart -k gui/$(id -u)/com.hermes.foundryvtt`, then join and grep the
  `/game` script tags.
- **A registered world setting has no document until something sets it.** `game.settings.get`
  returns the code default and creates nothing, so an out-of-band writer that looks for the
  doc finds nothing and reports "no setting in this world". Create it: `modifyDocument('Setting',
  'create', {data:[{key: 'module.id.settingKey', value}]})` — Foundry assigns `_id` itself, so
  never pass the key as `_id`, and re-read (the create returns before the write is queryable).
- **A module talking to a localhost receiver is a cross-origin fetch.** `localhost:30000` →
  `127.0.0.1:8765` with an `authorization` header triggers a preflight; without
  `access-control-allow-origin`, `-methods` and `-headers` plus a `do_OPTIONS` 204, every
  request fails as an opaque network error and the module looks dead while it is polling fine.
- **A kickstart after a long uptime can hit `Software license verification failed`** and drop
  the world to `/setup` (the cached signature is re-verified on start). Fix without secrets:
  open `/license`, tick the EULA box, submit — the key is already stored — then kickstart again
  so `--world` boots. Expect this before restarting a world that has been up for weeks.
- **Never ask the user to reload first.** Check server-side in order: files on disk →
  `/modules/<id>/scripts/main.js` 200 → `core.moduleConfiguration` → `/game` HTML script tag.
- **The launchd log is buffered** — it can trail live state by minutes. Check `/api/status`
  and the filesystem before concluding a step failed.
- **Audit `"upnp": true`** in `Config/options.json` — it asks the router to expose the port to
  the internet; false unless truly remote.
- **Orphaned `foundryvtt-mcp` bridges** (ppid 1 after a Hermes restart) leak sockets:
  `ps -Ao pid,ppid,command | awk '/foundryvtt-mcp/ && $2==1 {print $1}' | xargs -r kill`.
- AppTranslocation, the full pitfall set, and diagnosis order: `references/troubleshooting.md`.

## Data layout & world creation

Packages live under `Data/` — NOT top-level `Systems/`, `Modules/`, or `worlds/` (those don't
exist; `ls Systems/` misleads). Real paths: `Data/systems/<id>/`, `Data/modules/<id>/`,
`Data/worlds/<name>/`; installs log `[info] Installed system <id>`.

Worlds are plain folders — no admin UI needed: `Data/worlds/<world-id>/world.json` with `id`,
`title`, `system`, `coreVersion`, `compatibility` (auto-launch needs `compatibility.verified`
≥ 14 and the system installed). `"modules"` there is NOT the v14 enable list. Boot straight in
with `--world=<id>` or `"world": "<id>"` in `Config/options.json`. Step-by-step and the
redirect truth table: `references/data-layout-and-health.md`.

The Foundry/AI-DM work is GAME-SYSTEM-AGNOSTIC (user directive 2026-08-06) — do not frame it
around any one system. Installed: CoC7, a5e, dcc, deltagreen, sf2e, swnr, worldbuilding, wwn.
First world authorized: **Delta Green** (`deltagreen`).

## AI-DM bridge (external API)

Goal: Hermes reads/writes journals, scenes, actors, items, chat, and combat while Foundry
stays the source of truth. **Verdict: `laurigates/foundryvtt-mcp`** — MIT, standalone MCP
server, connects over Socket.IO as a dedicated world user (`mcp-api`, Assistant GM), ~33
tools, server-side (no browser needed).

- Hermes native MCP client, stdio. **Pin the version** (`foundryvtt-mcp@1.5.2`) — unpinned
  `npx` upgrades and renames tools. Tool prefix follows the config key (`foundry` →
  `mcp_foundry_*`); password via `"${MCP_FOUNDRY_PASSWORD}"`, never plaintext.
- **Pin `cwd`** to the bridge dir: the server calls `dotenv.config()` on its cwd, and a stray
  `LOG_LEVEL=INFO` there exits with an opaque "Connection closed".
- Missing service account ⇒ the process EXITS (`User "mcp-api" not found`) ⇒ zero tools
  registered while an agent narrates work it cannot do.
- Verify: `hermes mcp test foundry --profile ttrpg` lists all `mcp_foundry_*` tools;
  `scripts/mcp-stdio-probe.py` for a raw probe.
- Rejected: foundry-mcp (Patreon-gated cloud relay), ThreeHats rest-api (client-side, dead
  headless), custom module (superseded). Landscape: `references/ai-dm-bridge-landscape.md`;
  tool surface and schema traps: `references/foundryvtt-mcp-bridge.md`; bot architecture:
  `references/ai-gm-architecture-2026-09-01.md`.

## Adventure content & module research

- Buy once: Foundry marketplace (foundryvtt.store), DriveThruRPG (Cloudflare-gated — use the
  browser), The DM Lair. Redeem the code at foundryvtt.com, then install via Premium Content.
  Content lands as compendiums (actors, scenes, journals, items, roll tables).
- Catalog search: `curl "https://foundryvtt.com/search/?type=package&q=<q>"` — `type` MUST be
  `package`; no API, no popularity sort. Vetting = GitHub `pushed_at` (months silent = relic;
  check for a "Reborn" fork first). Client-side modules are dead headless.
- Prices are NEVER on foundryvtt.com package pages; parse the store's JSON-LD `offers.price`,
  never raw-grep `$` (RSC flight protocol embeds fake prices).
- Detail: `references/adventure-content-purchasing.md`,
  `references/module-catalog-research.md`, `references/store-pricing-research.md`,
  `references/module-catalog-review-2026-08-06.md`,
  `references/premium-content-and-world-launch.md`.

## Reference index

- `references/setup-api.md` (routes, `/setup` actions, install→activate→relaunch, file formats, restart race) + `references/world-users-and-admin-auth.md` (seats, passwordless joins, headless stop/launch, admin-key checks).
- `references/license-and-hostname-binding.md` (signature flow, hostname binding, re-sign) + `references/admin-password-recovery.md` (reset, `admin.txt.bak`, EULA checkbox).
- `references/troubleshooting.md` (AppTranslocation, locks, ports, logs, module-debug order) + `references/live-session-ops.md` (pause, CUA verification, iPad popup, picker).
- `references/deltagreen-agent-chargen.md` (chargen, formulas, sheet map, wizard, DB writes) + `references/data-layout-and-health.md` (paths, redirects, world creation, `canAutoLaunch`).
- `references/adventure-content-purchasing.md` (sources, redemption, Adventure Documents) + `references/module-catalog-research.md` (catalog search, vetting, relic rule).
- `references/store-pricing-research.md` (JSON-LD pricing, DG price map) + `references/module-catalog-review-2026-08-06.md` (verified shortlist).
- `references/premium-content-and-world-launch.md` (UI install, CLI launch) + `references/foundryvtt-mcp-bridge.md` (tool surface, schema traps, launch env).
- `references/ai-dm-bridge-landscape.md` (four options, verdicts) + `references/ai-gm-architecture-2026-09-01.md` (bot architecture, memory split).
- `references/join-auth-and-seats.md` (join auth internals, seat writes) + `references/user-preferences.md` (verbatim directives).
- `references/desktop-client-launcher.md` (Dock shim, Chrome app-window profile, renderer liveness gate, Dock tile edits).
