# Foundry VTT MCP bridge

## What it is

The GM Bot reaches Foundry through Hermes's native MCP client, which launches
the `foundryvtt-mcp` npm server (MIT, `laurigates/foundryvtt-mcp`). The server
logs into the *running* world over Socket.IO as a dedicated `mcp-api` user and
exposes Foundry documents as `mcp_foundry_*` tools. The socket path needs no
Foundry module; only the diagnostics and compendium extras do (below).

## Config (in the profile's `config.yaml`, under `mcp_servers`)

The ttrpg world runs a **vendored, patched build** of the server
(`~/ttrpg_gm/bridge/vendor/setup.sh`; re-run it after any version bump — the
delta prints each run). It raises the journal page-text limit via
`FOUNDRY_JOURNAL_TEXT_LIMIT`, adds `delete_journal_entry`, and maps Delta
Green's `system.health` / `wp` / `sanity` into the actor shape so
`get_actor_details` and `search_actors` report real numbers instead of
`Unknown`.

```yaml
foundry:
  command: /Users/chriscoon/.local/bin/node      # absolute: the spawn may lack an interactive PATH
  args: ["/Users/chriscoon/ttrpg_gm/bridge/vendor/foundryvtt-mcp/dist/index.js"]
  cwd: <repo>/bridge          # pin this — see the .env trap below
  env:
    FOUNDRY_URL: http://localhost:30000
    FOUNDRY_USERNAME: mcp-api
    FOUNDRY_PASSWORD: ${MCP_FOUNDRY_PASSWORD}
    FOUNDRY_WRITE_ENABLED: "true"
    FOUNDRY_JOURNAL_TEXT_LIMIT: "20000"
```

(A stock world instead runs `command: npx` + `args: ["-y", "foundryvtt-mcp@<PIN>"]`.)

- **Pin the version.** Tool names and parameter shapes are version-specific; a
  float-up to latest breaks the skill's parameter names silently. Here the pin
  lives in `bridge/vendor/setup.sh`, and the built copy is regenerated from it.
- The secret lives only in the profile `.env` (mode 600) as
  `MCP_FOUNDRY_PASSWORD`. An **unset** `${VAR}` is passed through *literally*,
  so auth fails with a password that looks like `${...}` — that means the
  variable is missing from the `.env` the profile loads.

## Verify (first, every time)

The repo ships `bridge/check.sh`. It proves four links in order: Foundry
answers on its HTTP port → `MCP_FOUNDRY_PASSWORD` is present → credentials
authenticate → the MCP server registers its tools. `--list` prints every tool
name. It also pins the server cwd and prints the server's stderr on failure, so
it distinguishes a *configured* bridge from an *authenticated* one.

## Failure modes (each verified, each costs time)

- **A stray `.env` in the server's cwd kills it.** The server calls
  `dotenv.config()`, which reads `.env` from its *working directory*. A stray
  file there with, e.g., `LOG_LEVEL=INFO` (uppercase; the schema accepts only
  `debug|info|warn|error`) kills startup with an opaque "Connection closed".
  Fix: pin `cwd` to the bridge dir and keep the value lowercase.
- **Zero tools in a session ≠ bridge offline — separate the two causes.**
  *Bridge-level:* Foundry down or credentials wrong ⇒ the server exits; prove
  it with `check.sh`. *Session-level:* the bridge is healthy (check passes, a
  one-shot of the profile sees the full set) but the serving backend kept a
  process-wide MCP registration that went stale in earlier world bounces, so
  this session's toolset was built without the tools. Fix ladder: the user
  types `/reload-mcp` in the WebUI chat (auth-gated; not callable from the
  shell — first confirm the build intercepts it; some pass the text through
  as a plain message) → a fresh chat seats the tools → serving-backend
  restart only with user consent. Only the bridge-level cause warrants
  narrative-only; for the session-level play-anyway branch see the SKILL's
  rule 3.
- **No toolseat? Drive the bridge from a shell anyway.** The repo ships
  `bridge/foundry/foundry-call.py`: it reads `MCP_FOUNDRY_PASSWORD` from the profile
  `.env`, pins the server cwd to the repo's `bridge/`, and speaks the same stdio
  JSON-RPC the Hermes client would — `list`, a single `tool '{json}'` call, or a
  `--file calls.json` batch. This is the proven path for creating journals and
  running reads when the session itself has no `mcp_foundry_*` tools.
- **Stale cache after a Foundry restart.** Reads normally follow live document
  changes, but a restart can leave the cache cold ⇒ call `refresh_world_data()`.
- **Auth is a socket login, not an API key.** The username must exist in the
  *running* world; a user in a different world does nothing. Role must be
  Assistant GM or higher to read world data and mutate state.
- **Spawn tests leave phantom servers.** A test that launches `npx
  foundryvtt-mcp` and kills only the wrapper can orphan the node child under
  launchd (ppid 1), still holding a Foundry socket — it shows as a phantom
  connection. Sweep ppid-1 matches only; never blanket-`pkill` (the live
  session's server matches too). Sweep command: `hermes-profile-services`
  skill.

## Tools (verify the exact set with `check.sh --list`)

Read/query: `search_actors`, `get_actor_details`, `search_items`,
`search_journals`, `get_journal`, `search_world`, `search_compendium`,
`get_scene_info`, `get_world_summary`, `get_users`, `get_chat_messages`,
`refresh_world_data`, `roll_dice`.

Write (require `FOUNDRY_WRITE_ENABLED=true` AND Assistant GM+ permission):
`update_actor_attributes`, `create_actor_item`, `update_actor_item`,
`delete_actor_item`, `create_journal_entry`, `delete_journal_entry` (local
patch), `start_combat`, `next_turn`,
`end_combat`, `set_initiative`, `move_token`, `apply_status_effect`.

- Parameter names are **exact and case-sensitive** (`actorId`, not
  `actor_id`). `update_actor_attributes` patch keys are dot-paths **relative to
  `actor.system`** — write `attributes.hp.value`, never
  `system.attributes.hp.value`.
- **There is no `create_actor` tool.** Actors are created in Foundry's UI or
  imported, then referenced by the bot. Marking a combatant defeated is also not
  a tool: zero the actor's wound field with `update_actor_attributes`, then
  advance with `next_turn(skipDefeated=true)`.
- **Journals: no update path — an edit is delete + recreate.** The vendored
  build has `create_journal_entry` and `delete_journal_entry`; nothing edits a
  page in place. Read first (`get_journal`), then delete, then recreate with the
  same name and pages — `bridge/foundry/foundry-call.py --file calls.json` runs the
  whole sequence in one session. A stock (unpatched) server instead has no
  journal delete and caps every page at 500 chars: there, edits are UI work and
  `bridge/foundry/read-journals.py` recovers full text from a copy of the world data.
- **Authoring a journal with long or markup-heavy pages — assemble the call in a scratch script; never inline it in a shell argument.** Em dashes, quotes, and list markup mangle through shell quoting. The script builds the `[{"tool": "create_journal_entry", "args": {...}}]` payload (`json.dump(..., ensure_ascii=False)`; set `visibility` explicitly — `gm-only` for GM reference material), then `foundry-call.py --file calls.json` runs it; the create output returns the new id. **Verify by reading the target back**: `get_journal` on that id — every page present, bullets and em dashes round-trip through the patched build — and `get_world_summary`: the journal count must advance by exactly the number of entries created (the cheap parity check that the write landed).
- **Stubs — never use:** `lookup_rule` and `diagnose_errors` return templated
  placeholders and consult no real source.
- The version-exact tool reference for this campaign is the repo's
  `bot/skills/ttrpg-foundry-bridge.md`; keep it in sync when the pin changes.

## Diagnostics + compendium access need the LOCAL REST module

`get_recent_logs`, `search_logs`, `get_system_health`, `get_health_status`, and
`search_compendium` return no data until `FOUNDRY_API_KEY` is set AND the
**Foundry Local REST API** module (laurigates's own companion module) is
installed and enabled in the world. It is local — no cloud relay — unlike the
relay-based REST modules; prefer it.

Install:
1. Foundry → Add-on Modules → Install Module → paste
   `https://github.com/laurigates/foundryvtt-mcp/releases/latest/download/module.json`
2. Enable it in the world.
3. Copy the generated API key.
4. Add `FOUNDRY_API_KEY=<key>` to the profile `.env` and the MCP `env` block.

Without it, `roll_dice` also rejects parentheses. Treat a no-result from any of
these as "not provisioned yet", not "broken".

## Foundry data layout (read-only)

`~/Library/Application Support/FoundryVTT/`
- `Data/worlds/<id>/world.json` — world meta; the `modules` array lists enabled
  modules (`[]` = none).
- `Data/worlds/<id>/data/<collection>/` — the world's documents as LevelDB
  (`journal/`, `actors/`, `scenes/`, ...). Copy a collection, then read the
  copy; safe while Foundry runs. In the journal DB an entry is
  `!journal!<id>` and every PAGE is a separate `!journal.pages!<journalId>.<pageId>`
  record holding the page HTML — `bridge/foundry/read-journals.py` turns them back
  into text.
- `Data/Modules/`, `Data/Systems/` — installed modules and game systems.
- `Config/` — server config (admin key, `options.json`, upnp). Reading `Data/`
  is fine; modifying `Config/` or creating/deleting worlds needs approval.
