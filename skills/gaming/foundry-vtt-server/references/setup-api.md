# Foundry VTT setup API — reverse-engineered contract (v14.365)

Source: minified `dist/server/views/setup.mjs`, `views/license.mjs`,
`core/config.mjs`, `core/auth.mjs` inside
`/Applications/FoundryVTT.app/Contents/Resources/app/dist/`.
Read these with `python3 -c` regex extraction or `search_files` — the
files are single-line minified bundles; plain grep is noisy.

## Routes

- `GET /setup` → renders setup page, or redirects:
  - `/license` if `config.license.needsSignature`
  - `/game` or `/join` if a world is running
  - `/auth` if admin auth is required and no admin session
- `POST /setup` — action dispatch on `body.action`; returns JSON.
  Every action checks admin auth first: no password configured =
  trivially authenticated (that's why the initial adminConfigure works
  with no session).
- `GET /license` / `POST /license` — license signature flow.
- `GET /auth` / `POST /auth` — admin login page (redirects to /setup
  on success).

## License flow (POST /license)

Step depends on whether a license is already applied:
- No license → render "key" step; body `{"licenseKey": "<KEY>"}` calls
  `config.license.applyLicense(key)` → re-renders as "eula" step.
- License present → render "eula" step; body `{}` (or `{"decline": ...}`
  to quit) calls `config.license.sign()` against Foundry's licensing
  server. Success → redirect `/setup`; error → `applyLicense(null)` +
  redirect back to `/license`.

## Setup actions (POST /setup)

Verified action names from the switch statement:
`adminLogout`, `adminConfigure`, `adminPassword`, `checkPackage`,
`getPackageFromRemoteManifest`, `getPackages`, `installPackage`,
`resetPackages`, `uninstallPackage`, `lockPackage`,
`migratePackageManifest`, `manageModule`, `editWorld`, `launchWorld`,
`createBackup`, `createSnapshot`, `deleteBackup`, `deleteSnapshot`,
`restoreBackup`, `restoreSnapshot`, `listBackups`,
`checkCreateSnapshotDiskSpace`, `checkRestoreSnapshotDiskSpace`.

Key handlers:
- `adminPassword` → `#a(e)`: `testPassword(body.adminPassword,
  config.adminPassword, getSalt(config.passwordSalt))` →
  `{"result": true|false}`. ONLY verifies. Crashes with
  `ERR_INVALID_ARG_TYPE ... Received null` (Buffer.from(null)) when
  `config.adminPassword` is null — i.e. the running process did not
  load admin.txt.
- `adminConfigure` → `updateServerConfiguration`: body
  `{"config": {"adminPassword": "<pw>", ...}}`. When no password is
  set, `setAdministratorPassword` hashes and writes admin.txt; when a
  password IS set, the body must ALSO carry the current password via a
  prior successful `adminPassword` action (instance field `#e`).
  Returns `{"restart": true, "changes": {...}}` — server self-restarts.

## Package install → activation → relaunch (verified working, v14.365)

Installing a module/system = download → async extract → activate → relaunch.
Do it all in ONE stopped-world window (`world.json` and the LevelDBs are both
server-owned while live; bounce recipe: `references/world-users-and-admin-auth.md`)
and reuse the same admin-marked cookie jar for stop, install, and launch.

1. Stop the world; `/api/status` → `{"active":false}`.
2. `POST /setup {"action":"installPackage","type":"module","id":"<id>","manifest":"<manifest-url>","adminPassword":"<pw>"}`
   - **Response `{}` = the DOWNLOAD finished, not the install** — extraction runs
     on in the background. Do not reinstall; do not declare failure.
   - Progress signs: a transient staged archive `Data/modules/<id>.zip`, then
     extraction. **Success = `Data/modules/<id>/module.json` exists** — poll for
     it (a small module takes seconds).
   - Version badges are advisory: a v13-verified module installs and loads on
     14.365 with no errors (cosmetic "unverified" notice at most). Core
     min/max RANGE is what blocks an install, not the verified badge.
3. Activate — **v14 keeps the world's enable list in the `core.moduleConfiguration`
   SETTING, not `world.json`** (verified v14.365: the client payload sets
   `active = moduleConfiguration[id] ?? false`, and `/game` emits module
   scripts only for entries `=== true`). While stopped, edit the settings
   LevelDB: find the doc whose `key === "core.moduleConfiguration"` (LevelDB
   key = random `!settings!<id>` — match the doc field, never the key) and set
   its `value` (a JSON string) to include `"<module-id>": true`. Optionally
   mirror the id into `world.json`'s `"modules"` array for human readers —
   harmless, but never rely on it. Never edit either while the world runs —
   the server owns both. Guard: only enable ids whose extracted `module.json`
   exists. Re-runnable: `scripts/enable-module-in-world.js <world-dir> <module-id>`.
4. Relaunch: `POST /setup {"action":"launchWorld","world":"<world>","adminPassword":"<pw>"}`
   → verify `/api/status` `active:true` and read `world.json` back. Full boot
   logs `Launching World | Complete` (~40s; the log is buffered — see
   Diagnosing).
5. Verify the CLIENT is fed the module — the end-to-end check no file read can
   give you. Log in as a world user over HTTP (`POST /join
   {"action":"join","userid":"<id>","password":"<pw>"}` + cookie jar — the
   service account `mcp-api` with `MCP_FOUNDRY_PASSWORD` from the ttrpg `.env`
   works) and grep the `/game` HTML:
   ```bash
   curl -s -b "$JAR" http://127.0.0.1:30000/game | grep -oE 'modules/<id>/[^"]*'
   # script + style tags present ⇒ every browser that joins will load the module
   ```
   There is no `/logout` route — the test session ages out on its own. After
   boot, also re-read a FRESH copy of the settings DB and confirm the entry
   survived (the launch runs a module-configuration downsize pass that can
   prune entries on generational changes).

Recovery: the staged zip disappears after extraction (absence is normal); if
an activation guard ran too early (dir not yet extracted), re-check and bounce
once more — nothing to reinstall.

## PITFALL — restart race after adminConfigure

After `adminConfigure` returns `{"restart": true}`, the response is NOT the
final state: the self-restarted process may serve with a STALE config (hash
not loaded → `testPassword` crashes with `Buffer.from(null)` / "first
argument must be of type string..."). Always force one clean launchd restart
and re-verify before trusting auth state:

```bash
launchctl kickstart -k gui/$(id -u)/com.hermes.foundryvtt
# then: POST /setup {"action":"adminPassword","adminPassword":"<pw>"} → expect {"result":true}
```

Full recovery procedure (including the `admin.txt.bak` restore shortcut and
the EULA-checkbox workaround): `references/admin-password-recovery.md`.

## Auth internals (core/auth.mjs)

- `hashPassword(pw, salt)`: pbkdf2-sha512, 1000 iterations, 64 bytes.
- `testPassword(pw, hash, salt)`: pbkdf2 + timingSafeEqual; hash is
  hex (admin.txt = 128 hex chars).
- `getSalt(v)`: `v ?? globalThis.options?.passwordSalt` — falls back
  to the options object; a string salt of nonzero length wins.
- `config.load()` reads `Config/admin.txt` → `config.adminPassword`
  (null if missing). The salt lives in `Config/options.json` under
  `passwordSalt`.

## File formats (data dir = ~/Library/Application Support/FoundryVTT)

- `Config/admin.txt` — hex pbkdf2 hash of the admin password (no
  newline, 128 chars).
- `Config/license.json` — `{"licenseKey": "XXXX-..."}` (raw key; the
  SIGNED state lives in the license object once sign() succeeds).
- `Config/options.json` — app config; contains `passwordSalt`, port,
  hostname, etc. NOT adminPassword (that's admin.txt).
- `Config/options.json.lock` — a DIRECTORY (weird but true); `rm -rf`,
  never `rm -f`.

## Verification recipe (post-setup health check)

```bash
curl -s -X POST http://127.0.0.1:30000/setup \
  -H 'Content-Type: application/json' \
  -d '{"action":"adminPassword","adminPassword":"<pw>"}'
# expect {"result":true}; 403 = auth enforced (wrong pw or session required)
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:30000/
# 302 → /setup = normal pre-world; 302 → /license = signature missing
```

## Diagnosing a running instance

- Port owner: `lsof -nP -iTCP:30000 -sTCP:LISTEN`
- Which app/data dir: the `--dataPath` in the process args, or
  `User Data Directory` line in the server log. An Electron instance
  launched from the DMG runs from an AppTranslocation path and uses
  the default data dir (~/Library/Application Support/FoundryVTT).
- Logs: `~/.hermes/logs/foundry.log` / `foundry.error.log` (launchd
  service), or the app's own Logs/ dir. **launchd stdio is buffered — the log
  can trail live state by minutes.** Verify a step via `/api/status` and the
  filesystem first; treat the log as confirmation, not a live feed.
