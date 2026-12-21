# Premium Content Install & CLI World Launch

## Installing owned premium content (visible UI path)
1. Setup screen → Add-on Modules → **Install Module** button.
2. In the dialog: click the search field via AX, then `type_text` with the keyword (e.g. `convergence`). AX text insertion works in Firefox fields.
3. The filtered result row shows owned premium content; click its **Install** button on the right of the row.
4. Verify: server log shows `Installing package - NN%` → `Installed module <id>`; check `Data/modules/<id>/` exists.
5. Post-install tidy: delete the `__MACOSX` junk dir from the module folder (zip artifact).
6. Enable in a world: while the world is STOPPED, add the id to the world's
   `core.moduleConfiguration` SETTING in the settings LevelDB (v14 — editing
   `world.json`'s `"modules"` array does NOT activate anything; see
   `references/setup-api.md` and `references/troubleshooting.md`).
7. Launch the world. The log shows `Migrating Package Data - 100%` when a newly enabled module's data loads.

Adventure-type modules surface in-game as a compendium (Compendium Packs sidebar); the GM opens it and imports — scenes/journals/actors land in the world.

## Launching a world from CLI (admin key in the POST body)
Setup API actions need an **admin session**. The reliable headless route: put the server admin key in the POST body — `authenticateAdmin` accepts `adminPassword` from the body and marks that session admin, so the same cookie jar then passes `launchWorld`, `shutdown`, etc.:

```bash
PW=$(grep '^FOUNDRY_ADMIN_PASSWORD=' ~/.hermes/profiles/ttrpg/.env | cut -d= -f2-)  # never echo
JAR=~/.hermes/cache/scratch/fj.txt
curl -s -c "$JAR" -b "$JAR" -X POST http://127.0.0.1:30000/setup -H 'Content-Type: application/json' \
  -d "{\"action\":\"launchWorld\",\"world\":\"<world>\",\"adminPassword\":\"$PW\"}"
# success = empty {} and /api/status shows {"active":true,"world":"<world>"}
```

A bare POST without the key bounces `You lack server administrator permission`. The older workaround — scraping the browser's session cookie out of Firefox's `cookies.sqlite` and reusing it — still works while that browser session is admin-authed, but dies as soon as it isn't; prefer the body-key route. Headless STOP (action `shutdown` on `/join`, same jar) and the full stop→edit→launch cycle: `references/world-users-and-admin-auth.md`.

Caveats:
- Reading cookies.sqlite may trigger the macOS TCC prompt “<process> would like to access data from other apps”; the read generally still succeeds. Tell the user it is safe to deny if it lingers.
- After launch, `http://127.0.0.1:30000` 302s to `/join`; `open -a Firefox http://localhost:30000` puts the user on the join screen. User login itself is the user's (their password).
- The world tile right-click menu (Launch World / World Configuration / Delete World / Take Backup) opens via synthetic right-click, but its native items are NOT exposed to AX queries — not clickable via accessibility. Prefer the body-key CLI route above. Double-click on the tile via synthetic events also did not launch.

## "Wrong zoom factor" warning (1024x768)
Fires when the browser's usable viewport is under 1024x768; on Retina screens Foundry words it as a zoom issue even at 100% zoom. Real fix = more viewport: hide the bookmarks toolbar (⌘⇧B ≈ +30px) or a bigger window. Otherwise cosmetic; the exact numbers are shown in the banner.

## Data-safety: the world lock
A running server holds `Config/options.json.lock`. The setup UI's Delete World cannot complete while locked (the delete silently bounces) — the same lock blocks the desktop app from starting. To actually delete/replace world files, stop the service first.
