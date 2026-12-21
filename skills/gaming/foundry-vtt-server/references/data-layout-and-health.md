# Data layout, health checks, and world creation (v14)

Depth behind "Data layout & world creation" and the verify lines in
SKILL.md. All verified against Foundry v14.365 source and this host's data
dir (`~/Library/Application Support/FoundryVTT`).

## Data layout (v14)

Packages live under `Data/` — NOT top-level `Systems/`, `Modules/`, or
`worlds/` (those don't exist; `ls Systems/` returns nothing and misleads).
The real paths are:

- `Data/systems/<id>/`
- `Data/modules/<id>/`
- `Data/worlds/<name>/`

Inspect with `ls Data/systems/` etc.; the server log confirms installs with
`[info] Installed system <id>`.

Per-world data lives under `Data/worlds/<name>/data/<collection>` — LevelDB
per collection (`actors`, `journal`, `users`, `settings`, …), LOCKED while
the world runs.

## Server state diagnosis via redirects

One-call health check (world, version, users, uptime):

```bash
curl -s http://127.0.0.1:30000/api/status
# {"active":true,"version":"14.365","world":"deltagreen","users":1,"uptime":<ms>}
```

Uptime is in MILLISECONDS (`/86400000` = days), so it also tells you whether
someone restarted the server recently. It is monotonic — cross-check log
timestamps before treating it as wall-clock.

Redirect truth table:

- `/` → 302 `/setup` = setup incomplete (no admin yet); 302 → `/setup` is
  also the normal state until a world launches.
- `/setup` → 302 `/auth` = licence + admin DONE; only world creation
  remains. The world can be created via `POST /setup {"action":"editWorld"...}`
  or the web UI.
- `/setup` → `/license` = licence signature still missing (see
  `references/license-and-hostname-binding.md`).
- `/` → 302 `/join` or `/game` = a world is live.

## World creation — filesystem + auto-launch (verified v14 source 2026-08-06)

Worlds are plain folders; no admin-password UI session needed to create one:

1. **Create the folder + manifest** (verified against
   `dist/packages/world.mjs`): `Data/worlds/<world-id>/world.json` with
   fields `id`, `title`, `system` (the system id, e.g. `deltagreen`),
   `coreVersion`, `compatibility`, and `modules` (**NOT consulted at boot in
   v14 — the real enable list is the world's `core.moduleConfiguration`
   setting; see the module-activation pitfall in
   `references/troubleshooting.md`**). On first launch Foundry initializes
   the DB files.
2. **Auto-launch gate — `canAutoLaunch`** (source: `world.mjs`): requires the
   system installed (not MISSING_SYSTEM), no core-version incompatibility,
   AND `compatibility.verified` set to a version ≥ the core generation (14).
   A world without `compatibility.verified` will NOT auto-launch.
3. **Boot straight into the world** (source: `dist/core/config.mjs`
   `e.world && (t.world=String(e.world))` + init auto-setup path in
   `dist/init.mjs`): add `"world": "<world-id>"` to `Config/options.json` OR
   pass `--world=<world-id>` in the launchd ProgramArguments. Foundry then
   auto-launches that world on startup — headless, no browser, no admin
   login. This is what makes the server-side bridge alive the moment the
   process starts.

World availability check: `/setup` → 302 `/auth` means licence+admin done,
world creation is all that remains. After creating the world + setting
`world` in options.json, `launchctl kickstart -k gui/$(id -u)/com.hermes.foundryvtt`
and verify `curl http://127.0.0.1:30000/` no longer redirects to /setup.

## Next steps after setup

**User directive (2026-08-06): the Foundry/AI-DM work is GAME-SYSTEM-AGNOSTIC.**
Do not frame the project around any single system (DCC is merely one of the
installed systems, NOT the target). Systems currently installed on this
machine: CoC7, a5e, dcc (Dungeon Crawl Classics), deltagreen (Delta Green),
sf2e, swnr, worldbuilding, wwn. First world authorized: **Delta Green**
(`deltagreen`).

World creation and system installs are web-UI actions, but the setup API can
install packages: `POST /setup {"action":"installPackage", ...}` (see
`references/setup-api.md`). For DCC (Dungeon Crawl Classics), the free MIT
system is `foundryvtt-dcc/dcc` (no paid compendium needed for sheets; Goodman
Games content is a separate purchase). The AI-DM bridge plan: local
authenticated WebSocket module against this server.

## Files in the data dir worth knowing

- `Config/admin.txt` — hex pbkdf2 hash of the server admin password.
- `Config/license.json` — licence key + signed `{host, license, version, signature}`.
- `Config/options.json` — app config: `passwordSalt`, port, `world`, `upnp`, etc.
- `Config/options.json.lock` — a DIRECTORY while the server runs (`rm -rf`).
- `Logs/error.<date>.log` — the only place some launch failures surface.
