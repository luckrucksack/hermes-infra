# AI GM Architecture — Bot Mode + Foundry MCP (2026-09-01)

A Hermes-native AI Game Master that runs published adventures via
Foundry VTT. The bot reads imported adventure journals, manages
combat, voices NPCs, and persists campaign memory — all without
recurring subscription costs.

## Architecture

```
Hermes Bot (ttrpg profile, Bot Mode)
  ┃ native MCP client (mcp_servers in config.yaml)
  ┃
  ┃ laurigates/foundryvtt-mcp (MIT, npx/bunx)
  ┃  Tool prefix: mcp_foundryvtt_*
  ┃  25+ tools: actors, items, scenes, journals, combat,
  ┃  tokens, dice, world search, game-state mutations
  ┃
  ▼
Foundry VTT (:30000, launchd)
  ┃ imported published adventure (bought once)
  ┃  → journal entries = adventure narrative, room descriptions
  ┃  → actors = NPCs, monsters with full statblocks
  ┃  → scenes = maps with walls, lights, tokens
  ┃  → roll tables = encounters, loot, random events
  ┃
  ┃ TencentDB Agent Memory (ttrpg profile, :8421)
  ┃  → campaign memory: plot threads, faction relationships
  ┃  → session logs, NPC knowledge boundaries
  ┃  → player state, key decisions
  ┃  → never duplicates Foundry data — only semantic summaries
  ┃
  ▼
Player surfaces: Discord (Hermex) / Foundry chat / Hermes webui
```

## How a session flows

1. **GM Bot** receives player message via Discord
2. **GM Bot** reads adventure journals via MCP tools — knows the
   current scene, NPCs, and plot from the published adventure
3. **GM Bot** loads campaign memory from TencentDB — what the
   party has done, key relationships, pending quests
4. **GM Bot** narrates the scene, voices NPCs (direct response
   or via `delegate_task` to NPC bots)
5. **On combat:** GM Bot uses MCP tools to spawn encounter, roll
   initiative, manage turns, apply damage/conditions, run monster
   turns
6. **Between sessions:** GM Bot writes session log to TencentDB,
   updates campaign memory, advances NPC agendas (cron)

## Bridge: laurigates/foundryvtt-mcp (MIT, PREFERRED)

### Setup

```yaml
# In ~/.hermes/config.yaml (default/target profile):
mcp_servers:
  foundryvtt:
    command: "npx"
    args: ["-y", "foundryvtt-mcp"]
    env:
      FOUNDRY_URL: "http://localhost:30000"
      FOUNDRY_USERNAME: "mcp-api"        # dedicated user
      FOUNDRY_PASSWORD: "<strong password>"
      FOUNDRY_WRITE_ENABLED: "true"      # enables mutations
    timeout: 120
```

Create the dedicated Foundry user (`mcp-api`, Assistant GM role)
via Configuration → User Management.

### Tools available (25+)

- **Actors:** search_actors, get_actor_details, create_actor_item,
  update_actor_attributes, update_actor_item, delete_actor_item
- **Items:** search_items, create_actor_item (and update/delete)
- **Scenes:** get_scene_info, foundry:// resources for current scene
- **Journals:** search_journals, get_journal, create_journal_entry
- **Combat:** start_combat, next_turn, end_combat, set_initiative,
  apply_status_effect
- **Tokens:** move_token (A* with collision/door interaction)
- **Dice:** roll_dice (standard notation; supports + only, no 4d6kh3)
- **World:** search_world, get_world_summary, refresh_world_data,
  foundry:// resources

### Write guard

`FOUNDRY_WRITE_ENABLED=true` is required for mutations. Without it,
the server is read-only. Start without write, test reads, then enable
writes after confirming connectivity.

### Missing tools (needed for full AI GM — may require extending MCP
server or adding a companion module)

- Voice/TTS (Familiar has this; not yet in MCP server)
- Music/ambience control
- NPC auto-pilot (Familiar's "Run NPC" on D&D 5e)
- Automated loot/XP distribution
- Skill/ability/save rolls (MCP server has generic `roll_dice`
  but not system-specific D&D 5e rolls Familiar offers)

## Crib notes from Familiar

Familiar ($6/mo SaaS — rejected on principle, but the architecture
is the reference model). 211 tools across 25 domains. Key categories
to replicate:

- **Combat & initiative** — start encounter, roll init, advance
  turn, apply damage/heal, rest, XP award, conditions, defeat
- **Combat AI** — run monster turns automatically (D&D 5e 2024
  rules engine), reactions fire automatically (Shield, Counterspell)
- **Actor CRUD** — inspect, create, update, clone actors, import
  from compendium, manage inventory/effects
- **Journals** — read/search/create campaign notes, session
  recaps, persistent memory banks
- **Scenes** — tokens, walls, doors, lighting, weather, fog,
  trigger regions, battlemap generation
- **Audio** — playlists, crossfade, individual track control,
  sound effects
- **Voice** — TTS per NPC, remembers voices, live transcription
- **Published adventures** — reads imported adventure journals,
  never invents story, runs what you gave it
- **Campaign memory** — stored as Foundry journal entries the
  AI maintains between sessions

Familiar's key design principle: **the AI never invents the story.**
It runs a published adventure the user imported. The plot, NPCs,
maps, and encounters come from the module, not the LLM. This is
what makes it reliable for published adventures vs chatbots that
drift.

## Purchased adventures — format and workflow

### What you buy

- **Foundry VTT Marketplace** (foundryvtt.store) — official store,
  one-time purchase, direct install. Wizards of the Coast, Paizo,
  Free League, Kobold Press content available.
- **DriveThruRPG** — activation codes for Foundry content (Cloudflare
  gated, use browser).
- **The DM Lair** — Foundry-specific adventure packs.

### What arrives (compendiums)

- **Journal entries** — the adventure text, room descriptions, NPC
  dialogue, plot hooks — the primary content the AI GM reads
- **Actors** — NPCs, monsters, named characters with statblocks
- **Scenes** — maps with walls, lighting, tokens, ambient sound
- **Roll tables** — random encounters, loot, weather, NPC traits
- **Items** — magic items, equipment specific to the adventure

### How the AI GM uses the adventure

1. GM Bot searches `mcp_foundryvtt_search_journals` to find the
   adventure's journal entries
2. Reads journal pages via `mcp_foundryvtt_get_journal` for room
   descriptions, NPC dialogue, encounter triggers
3. Looks up NPC/monster actors for stats via
   `mcp_foundryvtt_search_actors` + `get_actor_details`
4. When combat triggers: `start_combat` → `next_turn` loop →
   `update_actor_attributes` for HP changes
5. After session: `create_journal_entry` for session log + memory

### Price research

Store pricing is in JSON-LD embedded in product pages, never in
raw HTML (the Next.js RSC flight protocol embeds `$N` as reference
IDs, not dollar amounts). See `references/store-pricing-research.md`.

## Differences from the 2026-08-06 plan

| 2026-08-06 | 2026-09-01 |
|------------|------------|
| Custom Foundry module (unbuilt, v14 gap) | laurigates/foundryvtt-mcp (exists, MIT, works now) |
| Standalone Python ~5300 lines framework | Hermes Bot Mode (native, zero code) |
| Hermes profiles for NPC bots | Bot Mode named bots / delegate_task |
| DCC mechanics in code (planned) | Foundry handles all rules via MCP |
| Homebrew/design-your-own adventures | Buy published adventures in Foundry format |
| SaaS rejected on principle (Brave, FoundryAI) | Hardened: Familiar rejected despite quality |

## Pitfalls

- **MCP server needs its own Foundry user.** Create a dedicated
  `mcp-api` user with Assistant GM role. Don't reuse your admin/GM
  account — the user's chat actions and document operations are
  attributed separately, and revoking the MCP user doesn't affect
  your account.
- **Write guard is OFF by default.** `FOUNDRY_WRITE_ENABLED` defaults
  to `false`. Start read-only, verify connectivity, then enable writes.
- **npx vs bunx.** `npx foundryvtt-mcp` works if Node.js has npx.
  `bunx foundryvtt-mcp` works if Bun is installed. Either works with
  Hermes MCP client.
- **Familiar is a crib target, not a replacement.** Don't recommend
  buying Familiar — it's $6/mo SaaS and this user doesn't rent. But
  its tool categories define the completeness target for our build.
- **Adventure content costs money but is one-time.** Buying the
  Foundry version of an adventure is a permanent purchase, cheaper
  than recurring SaaS. The user accepts this model.
- **Combat AI (auto-pilot monster turns) requires D&D 5e rules
  engine.** The laurigates MCP server has generic combat tools but
  no system-specific combat AI. For D&D 5e this would need extension.
  For other systems, manual bot adjudication is the baseline.

## Related references

- `references/ai-dm-bridge-landscape.md` — original 2026-08-06
  evaluation of bridge options (historical, custom-module direction
  now superseded)
- `references/module-catalog-review-2026-08-06.md` — Foundry AI
  module catalog (Simulacrum, Noodlr, Familiar, FoundryAI, etc.)
- `references/store-pricing-research.md` — JSON-LD price extraction
  for foundryvtt.store
- `/Users/chriscoon/ttrpg_gm/docs/ttrpg-gm-architecture-2026-08-27.md`
  — previous architecture document (Bot Mode + NPC bots + Foundry +
  TencentDB)
