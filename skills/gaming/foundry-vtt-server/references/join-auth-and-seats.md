# Foundry v14 join auth + writing user seats directly

## The auth mechanism (from dist/core/auth.mjs + dist/sessions.mjs)

- Stored `password` = **pbkdf2Sync(password, passwordSalt, 1000, 64, 'sha512').hex** (128 hex chars); `passwordSalt` = 64-char hex string.
- **Passwordless users store the hash of the EMPTY STRING**: `pbkdf2('', salt)`. The join page submits the literal field content; an empty field sends `""` and matches.
- Join validation = `testPassword(provided, user.password, user.passwordSalt)` — no fallback salt for users (the S3KT constant is only the admin-password fallback salt).
- Join handler: `POST /join {"action":"join","userid":...,"password":...}` → success = `{"status":"success","message":"JOIN.LoginSuccess","redirect":"/game"}`; failure = `JOIN.ErrorInvalidPassword` + server log `User authentication failed for user X; invalid password` (HTTP 401).
- The join endpoint also works for verification/tests via curl — no browser needed.

## Writing seats directly (the deterministic route)

- Users db: `<dataPath>/Data/worlds/<world>/data/users` — LevelDB; open with `classic-level`, `{keyEncoding:'utf8', valueEncoding:'utf8'}`; values = full user JSON docs.
- **The db is LOCKED while the world runs** — writes fail with "Database failed to open". Stop the world first.
- **Two-phase write pattern**: (1) drain the iterator into an array; (2) THEN `await db.put(k, JSON.stringify(doc))` each. Writing inside a live iterator is the suspected cause of a corrupted/orphaned hash observed once.
- After writing: verify with a separate process on a fresh copy — `pbkdf2('', passwordSalt) === password` (passwordless) or `pbkdf2(known, salt) === password`.
- User doc fields that matter: `name`, `role` (1=player, 2=trusted, 3=assistant?, 4=gamemaster), `password`, `passwordSalt`, `_id`, `_stats`.
- Same lock/two-phase rules apply to the world settings db (`…/data/settings`): role permissions live in the `core.permissions` setting (a JSON string inside `d.value`); e.g. `ACTOR_CREATE`/`ITEM_CREATE` default to `[3,4]` — add `1` to let players create their own characters.

## The join-page browser lane

- Fresh **private** windows are the reliable path — BUT recent Firefox (129+, confirmed on 156) **can autofill saved logins even in private windows**. The permanent fix = delete the saved login for the site: `about:logins` → search the host → select the entry → **Remove** → confirm. This ended hours of phantom "invalid password" failures.
- **Always read the password field's AX value before clicking JOIN** — `value: None` = empty = good; anything else (even a single `•` mask char) = a stray character and the join WILL fail.
- A stray `•` after a reload = form-restore junk or a leaked keystroke; prefer a fresh window/navigation over fighting a dirty field.
- Type-ahead select on the user dropdown: target its AX element_token and send a single letter key (`c`, `g`, …) with `delivery_mode: foreground`. Verify the selection by reading the popup's AX value afterwards.
- Never trust a join until BOTH the log says `User authentication successful for user X` AND `/api/status` counts `users` up.

## World launch / lifecycle

- Launch via UI (setup page → Launch World) or `POST /setup {"action":"launchWorld","world":"<id>"}` with a session cookie. The cookie trick often bounces with `You lack server administrator permission` when the session isn't admin.
- **`launchctl bootstrap`/`bootout` is BLOCKED inside the supervised Hermes gateway** (an explicit guard — don't try other launchctl verbs either). Never plan a world stop/start around launchctl. Instead, put `adminPassword` in the POST body (`authenticateAdmin` reads `body.adminPassword` and marks the session admin):
  - STOP: `curl -s -c jar -X POST /join -H 'Content-Type: application/json' -d '{"action":"shutdown","adminPassword":"<pw>"}'` → expect `{"status":"success","message":"The game world has been successfully deactivated"}`.
  - RELAUNCH (same admin-marked jar): `curl -s -b jar -X POST /setup -H 'Content-Type: application/json' -d '{"action":"launchWorld","world":"<id>","adminPassword":"<pw>"}'`.
  - Server-admin pw lives in `~/.hermes/profiles/ttrpg/.env` (`FOUNDRY_ADMIN_PASSWORD`) — reference it via `$(grep …)`, never echo it.
  - A stop+launch drops all live sessions; passwordless seats rejoin in two taps.
- `/api/status` fields: `active`, `world`, `system`, `users` (live connected count), `uptime` (ms — monotonic; don't read as wall-clock without cross-checking log timestamps).
- **Remote play**: the server binds `*:30000` — reachable over Tailscale (e.g. `http://<tailscale-ip>:30000`) and the LAN (`http://<lan-ip>:30000`). The LAN IP is DHCP and may drift; the Tailscale IP is stable. If the macOS app firewall is on, allow the node binary.
