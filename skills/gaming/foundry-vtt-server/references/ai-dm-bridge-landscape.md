# AI-DM Bridge Landscape — Foundry v14 (2026-08-06)

**⚠️ UPDATED 2026-09-01:** Option 4 (laurigates/foundryvtt-mcp) now
PREFERRED over the custom-module direction. See
`references/ai-gm-architecture-2026-09-01.md` for the current
recommendation and the SKILL.md AI-DM bridge section.



Goal: expose Foundry world data to Hermes (read journals/scenes/actors/items,
create/update content, drive chat/combat) while Foundry remains the source of
truth. Hermes acts as an intelligent layer over the VTT.

Constraint that decides everything: the server runs HEADLESS under launchd
(no logged-in GM browser at :30000 most of the time). Any client-side-only
mechanism is dead weight for autonomous work.

## Option 1 — foundry-mcp (alexivenkov/foundry-api-bridge-module)

- MIT module; MCP protocol; GM-only client-side module holding a WebSocket
  to a relay.
- The relay is **commercial SaaS**: foundry-mcp.com, Patreon-gated API keys
  (`pk_...`), default `wss://foundry-mcp.com/ws`. World data transits their
  cloud.
- Verdict: **REJECTED** — paid cloud relay violates the sovereign/keyless
  stance (same reason Brave search API was rejected).
- Still valuable as a FEATURE REFERENCE — its command vocabulary is the
  right shape for a self-hosted bridge:
  - chat/dice: roll-dice, send-chat-message
  - actors: get-actors, get-actor, create-actor, create-actor-from-compendium,
    update-actor, delete-actor; roll-ability/skill/save/attack/damage
  - combat: create/delete/start/end combat, next/previous/set turn,
    add/remove/update combatant, roll-initiative, get-combat-state,
    get-combat-turn-context, toggle-combatant-visibility
  - tokens: create/delete/move/update-token, get-scene-tokens (move-token
    uses A* pathfinding with collision/door interaction)
  - items: get-items, get-item, get-actor-items, use/activate-item,
    add-item-to-actor, update/delete-actor-item
  - journals: get-journals, get-journal, create/update/delete-journal,
    create/update/delete-journal-page
  - scenes: get-scene, get-scenes-list, activate-scene, capture-scene
    (scene screenshot as base64 WebP with grid overlay)
  - effects/status, roll tables, doors, world info/compendiums

## Option 2 — ThreeHats foundryvtt-rest-api (module + relay)

- MIT, TypeScript; module connects OUT to a relay server via WebSocket;
  external tools hit the relay's REST API. Relay is either their cloud
  (foundryrestapi.com, account + API key) or self-hosted (separate Node
  server; docs at threehats.co).
- The module runs in the browser context (GM client) — with the headless
  server, no browser session exists → bridge dead when nobody is logged in.
- Verdict: **REJECTED for autonomous use** (client-side limitation), even
  though self-hosting the relay is possible.

## Option 3 — custom server-side module (superseded 2026-09-01)

- A Foundry module with a `"main"` entry point runs inside the Foundry Node
  process (server-side). It can open a local authenticated HTTP/WebSocket
  endpoint (e.g. 127.0.0.1:30001, bearer token) exposing document CRUD,
  chat, and combat state.
- Always alive while the launchd service runs — headless-friendly, no keys,
  no cloud, no relay. Full control of the vocabulary; DCC-agnostic (uses
  Foundry's generic document APIs).
- Same bridge pattern as the Google Drive bridge script (local authenticated
  JSON endpoint).
- Build path: Foundry server → DCC system → bridge module → ttrpg TencentDB
  for semantic campaign memory (facts/relationships/history), NOT full sheet
  duplication. Canonical data stays in Foundry; TencentDB holds summaries;
  Hermes native memory holds transient reasoning.
- **Superseded (2026-09-01).** The custom-module direction had a v14
  verification gap (whether `"main"` in manifest.json still loads is
  UNVERIFIED) and would require building from scratch. The MCP server below
  already exists, is MIT, and works with the Hermes native MCP client — use
  that instead. Custom module remains a fallback if the MCP server lacks
  needed tools.

## Memory architecture principle (validated by external review)

- Leave canonical campaign data in Foundry.
- Store semantic summaries, relationships, historical events in TencentDB
  (ttrpg profile, :8421): e.g. "the party distrusts Captain Vargo after the
  bridge incident", "the emerald key opens the dwarven vault".
- Retrieve full NPC sheets from Foundry on demand when exact stats/inventory
  are needed. Keeps the memory DB compact, cuts embedding costs, avoids
  sync issues.

## State on 2026-08-06 (this machine)

- Foundry v14.365.0, launchd com.hermes.foundryvtt, :30000, data at
  `~/Library/Application Support/FoundryVTT`.
- License + admin done (`/setup` → `/auth`); NO world created yet.
- Systems installed: dcc 0.70.45 (foundryvtt-dcc/dcc, MIT), CoC7, a5e,
  deltagreen, sf2e, swnr, worldbuilding, wwn. Modules: none.
- FOUNDRY_LICENSE_KEY + FOUNDRY_ADMIN_PASSWORD in ttrpg profile .env.
- Next step pending user: create first world (DCC), then scaffold bridge
  module in Data/modules/.

## Option 4 — laurigates/foundryvtt-mcp (PREFERRED, 2026-09-01)

MIT. Standalone MCP server that connects to Foundry over Socket.IO as a
dedicated world user (Assistant GM role, convention `mcp-api`). **~33-34
tools** (the count drifts with the package — ground truth is the installed
package's `dist/tools/definitions.js` → `getAllTools()`, or
`bash bridge/check.sh`'s PASS line, NOT the README, which lags) covering
actors, items, scenes, journals, combat, tokens, world search, compendium
search, and game-state mutations. Runs server-side — no browser needed.

Bridge connection: Hermes native MCP client over stdio — configure as a
standard `mcp_servers` entry. Pin the version in `args`
(`foundryvtt-mcp@1.5.2`); an unpinned `npx` silently upgrades and can rename
tools. Tool prefix follows the config KEY, so an entry named `foundry`
registers `mcp_foundry_*`. Pass the password as `"${MCP_FOUNDRY_PASSWORD}"`
(Hermes interpolates it) — never plaintext.

**Second verified failure mode (2026-09-09): the launch cwd kills it.** The
server calls `dotenv.config()`, which reads `.env` from its *cwd* — the repo
`.env` carried `LOG_LEVEL=INFO`, which the package's lowercase enum rejects,
so the process exited with an opaque "Connection closed". Fix: pin
`cwd: /Users/chriscoon/ttrpg_gm/bridge` in the `mcp_servers.foundry` block and
keep stray vars out of that `.env`. Verify with
`hermes mcp test foundry --profile ttrpg` — it must list all `mcp_foundry_*`
tools (33 as of the 1.5.2 audit; the count can drift with the package).
Mechanism + generic A/B probe: `stdio-launch-environment.md` (in the
`native-mcp` skill) plus this skill's `scripts/mcp-stdio-probe.py`.

**Verified failure mode:** with the service account missing the server
**exits the process** (`User "mcp-api" not found`) instead of degrading, so
Hermes registers ZERO tools and an agent can silently narrate work it cannot
do. Verify the account exists before debugging credentials.

**Doc drift is real:** the repo's own bridge docs had 9 wrong parameter
names, a nonexistent `create_actor`, and omitted `search_compendium` (the
tool for INSTALLED adventure modules — the one that matters for purchased
content). Schema traps + full inventory:
`references/foundryvtt-mcp-bridge.md` (incl. the launch-cwd/`.env` trap that
presents as "Connection closed"). Re-runnable stdio probe:
`scripts/mcp-stdio-probe.py`.

**Verdict: PREFERRED** — MIT, zero cloud, server-side, no browser. Its
upstream docs are not trustworthy; the package is.
