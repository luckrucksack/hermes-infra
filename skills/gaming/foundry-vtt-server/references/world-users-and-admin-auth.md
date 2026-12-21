# Foundry v14 — world users, seats, join auth, admin credentials, provisioning

Verified iteratively against a live Foundry v14.365 server (port 30000, world
`deltagreen`); hashing/join internals read from the app bundle
(`dist/core/auth.mjs`, `dist/sessions.mjs`, `dist/server/views/{join,setup}.mjs`).

## The two credential planes — never conflate them

- **Server admin key** — `Config/admin.txt` (hex pbkdf2 hash; salt in
  `Config/options.json` under `passwordSalt`). Guards the Setup UI and
  server-level actions (world launch/shutdown, adminConfigure). On this host
  it lives in the ttrpg profile `.env` as `FOUNDRY_ADMIN_PASSWORD` — never
  echo it into logs or chat.
- **World user password** — per-user, inside the world's LevelDB. Guards
  joining the world as that user.
- POSTing the admin key to the join route returns `JOIN.ErrorInvalidPassword`
  — that is the wrong KIND of credential, not a wrong password.

## The seat password mechanism (read from source)

- Stored `password` = `pbkdf2Sync(password, passwordSalt, 1000, 64, 'sha512')`
  → 128 hex chars; `passwordSalt` = 64 hex chars.
- **Passwordless seats store the hash OF THE EMPTY STRING**: `pbkdf2('', salt)`.
  The join page submits the literal field content, so an empty field sends
  `""` and matches. This is how one-click player seats are built.
- Validation = `testPassword(provided, user.password, user.passwordSalt)` —
  no fallback salt for world users (the constant fallback salt applies only
  to the admin password).
- Join endpoint: `POST /join {"action":"join","userid":...,"password":...}`
  → success `{"status":"success","message":"JOIN.LoginSuccess","redirect":"/game"}`;
  failure = `JOIN.ErrorInvalidPassword` (401) + log line `User authentication
  failed for user X; invalid password`. It doubles as an offline credential
  test — verify seats with curl, no browser needed. The same cookie can
  `GET /game`: grep its HTML for module `<script>` tags to prove the server
  is feeding browsers a given module (`references/setup-api.md`).
- Trust NOTHING that merely looks logged-in: confirm BOTH the log line
  `User authentication successful for user X` AND a bump in `/api/status`'s
  `users`. A stale tab keeps rendering cached in-game UI after its session
  is gone.

## Writing seats and world data directly (LevelDB — offline, deterministic)

- Paths: users = `<dataPath>/Data/worlds/<world>/data/users`; world role
  permissions = `.../data/settings`. Both are LevelDB, not JSON.
- Open with `classic-level`, `{keyEncoding:'utf8', valueEncoding:'utf8'}`;
  values = full JSON docs. User fields that matter: `name`, `role`
  (1 = Player, 2 = Trusted, 3 = Assistant GM, 4 = Gamemaster), `password`,
  `passwordSalt`, `_id`.
- **The DBs are LOCKED while the world runs** — writes fail with
  `Database failed to open`. Stop the world first (next section).
- **Two-phase write, always**: drain the iterator into an array FIRST, close
  it, THEN `db.put()`. Writing while the iterator is live can corrupt the
  doc set (an orphaned hash with no matching preimage traced to this once).
- Verify afterwards from a fresh `cp -R` copy in a separate process:
  `pbkdf2('', salt) === password` (passwordless) or `pbkdf2(known, salt) ===
  password`; healthy lens = 128/64.
- **World role permissions**: the settings doc with key `core.permissions`
  holds `value` = a JSON STRING mapping ACTION → array of role ids, e.g.
  `"ACTOR_CREATE":[3,4],"ITEM_CREATE":[3,4]`. To let plain Players create
  characters/gear, parse the string, add `1` to `ACTOR_CREATE` and
  `ITEM_CREATE`, re-stringify. Touch only the keys you need.
- **DIAGNOSTIC — a missing UI control for a player is a permission in this
  map, not a UI bug.** Before hunting for a hidden button (e.g. no
  "Create Actor" in the Actors directory), read `core.permissions`; if the
  role id is absent, the control will never render.

## Headless world stop/launch (no UI, no launchctl)

`launchctl bootstrap/bootout` is **blocked inside the Hermes gateway**
(restart-loop guard) — do not route service control through it. The admin
password can instead ride in the POST body and marks that session admin;
reuse ONE cookie jar for stop, install, and launch:

```bash
PW=$(grep '^FOUNDRY_ADMIN_PASSWORD=' ~/.hermes/profiles/ttrpg/.env | cut -d= -f2-)  # never echo
JAR=~/.hermes/cache/scratch/fj.txt
# STOP — the /join view's "shutdown" action (NOT "returnToSetup"; that name does not exist in v14)
curl -s -c "$JAR" -X POST http://127.0.0.1:30000/join -H 'Content-Type: application/json' \
  -d "{\"action\":\"shutdown\",\"adminPassword\":\"$PW\"}"
# expect {"status":"success","message":"The game world has been successfully deactivated"}; /api/status → {"active":false}
# ...edit the LevelDBs now (unlocked) ...
# LAUNCH — same admin-marked jar (or the UI's Launch World)
curl -s -b "$JAR" -c "$JAR" -X POST http://127.0.0.1:30000/setup -H 'Content-Type: application/json' \
  -d "{\"action\":\"launchWorld\",\"world\":\"deltagreen\",\"adminPassword\":\"$PW\"}"
```

- A stop+launch drops every live session (`users` → 0); everyone re-joins
  (passwordless seats: two clicks). Batch ALL offline work — module installs
  and activation (flow: `references/setup-api.md`; activation = the
  `core.moduleConfiguration` setting, NOT `world.json`), LevelDB patches —
  into ONE window so users eat a single blip; tell the user before bouncing
  when they're mid-session.
- Without an admin-marked session, `launchWorld` bounces `You lack server
  administrator permission` — the credential didn't stick, the action isn't
  unavailable.
- `/api/status` fields: `active`, `world`, `system`, `users` (live
  connections), `uptime` (ms, monotonic — cross-check log timestamps before
  treating it as wall-clock).

## The browser join lane (join page on screen)

- **Saved-login autofill is THE recurring join failure** — a stale Firefox
  saved login for the join origin fills the password field and the join
  fails `invalid password` with a value you never typed. **Current Firefox
  autofills even in Private windows** — a "fresh private window" is NOT
  immune. Permanent fix: delete the saved login (about:logins → search the
  origin → select entry → Remove → confirm "Remove password?"). After the
  delete, a fresh join page's field reads `value: None`.
- **Before EVERY join click, read the password field's AX value**: `None` =
  empty = good; any dots (`•`, `••••`) = junk (autofill or form-restore) and
  the join WILL fail. Clearing in place with cmd+a/delete often misses (focus
  lives elsewhere) — prefer a fresh page/window navigation over fighting a
  dirty field.
- User dropdown = plain HTML `<select>`: focus its AX token and press a
  single letter (`c` for the owner, `g` for Gamemaster) — then verify the
  selected value from AX.
- After any world stop+launch, old game tabs are stale: navigate afresh to
  the base URL; you'll land on the join page.

## cua-driver mechanics

The screen-driving discipline this lane relies on — `bring_to_front`
verification before foreground keys, re-snapshot-before-click (tokens go
stale), verifying field state via AX values before submitting, `<select>`
type-ahead, window-screenshot pixel-coordinate math, and the
modal-cloaks-the-AX-tree rule — is documented canonically in the
**`macos-desktop-automation`** skill. Load it before driving a multi-window
session.

## Socket.IO join flow — the callback-shape trap

- `getJoinData` — the callback must be the SOLE argument; extra arguments
  make the call hang until timeout.
- With an admin-authenticated session, `loginAs` can impersonate any user
  (`dist/server/views/join.mjs`) — the elevation path for provisioning a
  service account without a browser. Requires a live `admin.txt`; a missing
  file fails silently.

## Stale admin credentials — offline verification

- A renamed-away `admin.txt.bak` can be checked without starting Foundry:
  replicate `hashPassword()` (pbkdf2-sha512, 1000 iterations, salt from
  `options.json`) and compare. The symptom "wrong password" may really be
  "no admin key is set at all" — check the file exists first.
- Foundry hashes user passwords SERVER-SIDE on create (`_preCreate` hook),
  so a provisioning script may submit plaintext; it is never stored as
  given. Scripted creation is viable when authenticated as admin.

## Service account for the MCP bridge

`laurigates/foundryvtt-mcp` authenticates as a dedicated world user
(convention: `mcp-api`, role 3 = Assistant GM). Failure mode with a missing
account: the MCP server EXITS (`User "mcp-api" not found`) and Hermes
registers zero `mcp_foundry_*` tools — check the account exists before
debugging credentials. Provisioning is blocked while no live admin key
exists; that is a user decision, not a workaround target.
