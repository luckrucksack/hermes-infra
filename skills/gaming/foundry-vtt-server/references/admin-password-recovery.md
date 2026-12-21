# Admin password — setup, recovery, and the EULA checkbox trap

Depth behind the Admin access section of SKILL.md. The server admin key is
`Config/admin.txt` (hex pbkdf2 hash, no newline, 128 chars); the salt lives in
`Config/options.json` under `passwordSalt`. It guards the Setup UI and
server-level actions only — world seats are separate (see
`references/world-users-and-admin-auth.md`).

## Setting / verifying it over the API (no browser clicks)

Reverse-engineered from `dist/server/views/setup.mjs` (minified). The endpoint
is `POST /setup` with a JSON body; every action requires admin auth (trivially
granted while no password is set):

- **Set initial password** (this is what the "Finish Setup" button sends):
  `{"action": "adminConfigure", "config": {"adminPassword": "<pw>"}}` →
  `{"restart": true, ...}` (server restarts itself; hash written to
  `Config/admin.txt`, salt to `Config/options.json`).
- **Verify password** (health check): `{"action": "adminPassword",
  "adminPassword": "<pw>"}` → `{"result": true}` for correct, 403 for wrong.
  NOTE: the action named `adminPassword` only *verifies* — it does NOT set
  anything.
- Other actions (from the switch statement): adminLogout, checkPackage,
  getPackages, installPackage, launchWorld, editWorld, createBackup, etc.
  Full list: `references/setup-api.md`.

When a password IS already set, `adminConfigure` needs the current password
supplied via a prior successful `adminPassword` action in the same session.

## PITFALL — restart race

After `adminConfigure` returns `restart:true`, the self-restarted process may
serve with a STALE config (hash not loaded → `testPassword` crashes with
`Buffer.from(null)` / "first argument must be of type string..."). Always
force one clean launchd restart and re-verify before trusting auth state:

```bash
launchctl kickstart -k gui/$(id -u)/com.hermes.foundryvtt
# then: POST /setup {"action":"adminPassword","adminPassword":"<pw>"} → expect {"result":true}
```

Any config change that says `restart:true` is not the final state — kickstart
+ verify, always.

## Admin password recovery (when forgotten)

Foundry stores the password hash in `Config/admin.txt`. Recovery:

0. **If only `admin.txt.bak` exists (no live key), RESTORE it — don't reset:**
   `mv Config/admin.txt.bak Config/admin.txt` then kickstart. The stored hash is
   still valid (salt falls back to a constant when `options.json` has no
   `passwordSalt`), so the old password works again and you skip the whole
   EULA/Setup dance. Verified 2026-09-09: a missing live `admin.txt` is what
   makes admin-authenticated actions fail while user login still returns a
   misleading 401 (`JOIN.ErrorInvalidPassword`) — wrong credential KIND, not
   wrong password.
1. **Otherwise (key genuinely unknown) back up then delete the file:**
   `cp Config/admin.txt Config/admin.txt.bak && rm Config/admin.txt`
2. **Restart Foundry** — kill the process (find PID via `lsof -i :30000`,
   `kill <PID>`), then start fresh. Foundry will boot with no password.
3. **Accept the EULA** — on first visit after reset, Foundry shows the licence
   agreement. The checkbox may not respond to `browser_click` — use JS
   `cb.checked=true; cb.dispatchEvent(new Event('change'))` then click "Agree"
   (see the EULA pitfall below).
4. **Set new password** via the Setup UI (Configure tab) or API:
   `POST /setup {"action":"adminConfigure","config":{"adminPassword":"<pw>"}}`
5. **Force a clean restart** after setting: the self-restart may load stale
   config. Use `launchctl kickstart -k gui/$(id -u)/com.hermes.foundryvtt`
   or kill the PID and restart, then verify with
   `POST /setup {"action":"adminPassword","adminPassword":"<pw>"}` →
   expect `{"result":true}`.

A stale `admin.txt` from a previous half-failed setup: delete it and kickstart
so the server loads with no password, then set it fresh.

## PITFALL — EULA checkbox not registering clicks

After deleting `admin.txt` to reset the admin password, Foundry redirects to
the EULA page. The checkbox "I agree to these terms" may NOT respond to
`browser_click` — the click events don't register. Workaround: use JS to
toggle it and dispatch a change event:

```javascript
const cb = document.querySelector('input[type="checkbox"]');
if(cb) { cb.checked = true; cb.dispatchEvent(new Event('change', {bubbles: true})); }
```

Then click the "Agree" button. Verified against Foundry v14 Build 365.

## Data-dir notes

Default data dir is `~/Library/Application Support/FoundryVTT` with
`Config/{admin.txt, license.json, options.json}` (plus an
`options.json.lock` DIRECTORY created during saves — `rm -rf`, not `rm -f`).
