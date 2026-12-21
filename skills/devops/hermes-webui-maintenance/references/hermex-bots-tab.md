# Hermex 2.0 Bots tab: "Could not load messages — open this bot's chat in Hermes Desktop"

Detail behind the Bots-tab section of SKILL.md.

Hermex 2.0's Bots tab (a bot = profile with `ui_meta.hermes-bots` in its `profile.yaml`) loads the bot's canonical chat over the dashboard/gateway RPC protocol, NOT the webui. Its attach path calls `session.list(profile:)` and REQUIRES **exactly one row** named by title (`rows.count == 1`, else `BotFailure.missingChat` → the "Open this bot's chat in Hermes Desktop, then refresh" error). The row's `id`/`resolved_id` contract is the canonical **"Bot Chat"** session — a real installed-version registry resolved by exact title, unique per profile (desktop `canonical-chat.ts`: "one bot, one forever-chat, identified by NAME, never by pointer"); legacy stored-id pins in `ui_meta.hermes-bots.chat` are ignored.

## Host-side fix without the desktop app

Mint the registry row the same way the desktop plugin does (RPC `session.create` with `title` in the launch policy; the desktop also passes `hidden:true, follow_profile_config:true`, which the CLI path simply omits — visibility/flag semantics only, not existence):

```bash
hermes -p <profile> chat -c "Bot Chat" --create-if-missing -q "Introduce yourself in two sentences."
```

Then verify the contract the phone checks: exactly ONE `title='Bot Chat'` row in that profile's `state.db` (a second row breaks `count==1`), with `id` + `resolved_id` resolvable rows.

```bash
sqlite3 ~/.hermes/profiles/<p>/state.db "SELECT id,title FROM sessions WHERE title='Bot Chat'"
```

Prune any stray extra "Bot Chat" rows via `hermes -p <p> sessions delete` before the phone re-attaches.

## Pitfall

A bare `session.new`/webui chat/start does NOT materialize the row — `session.create` is lazy ("the stored row does not exist until something writes to it"), and the desktop's eager `session.title` write or an actual first prompt is what persists it. A CLI run with `-q` gives it a real first turn, which also proves the chat loads.
