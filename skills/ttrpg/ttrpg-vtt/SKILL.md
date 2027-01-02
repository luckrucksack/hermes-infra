---
name: ttrpg-vtt
description: "Use when running a VTT table: Foundry, CozyVTT, canvas, screen."
version: 2.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [ttrpg]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# The virtual table: Foundry, CozyVTT, canvas and the screen

Running the virtual table like a person, on either VTT: the Foundry and
CozyVTT MCP tool references, the standing GM operations rules, workflow,
pitfalls, the canvas arithmetic and operation surface, reading adventure
content and running a published module, dice doctrine, error handling, and
how to use the Mac's screen without taking it (route by who owns the state;
pixels last).

## Contents

1. TTRPG Foundry Bridge: MCP Tool Reference
2. TTRPG CozyVTT Bridge: MCP Tool Reference
3. Running the virtual table like a person
4. The screen is his, the table is shared
5. Foundry VTT GM Operations

---

<!-- merged from ttrpg-foundry-bridge.md -->

## TTRPG Foundry Bridge: MCP Tool Reference

### When to Use

Use for Foundry VTT MCP calls: actors, journals, combat.

> Operating the canvas itself (scenes, tokens, drawings, pings, chat) is its own
> skill: `ttrpg-vtt/SKILL.md`. The MCP server has no scene or drawing tools, so
> the canvas runs through `bridge/foundry/vtt.py` and the ttrpg-gm-bridge module. Read
> that skill before putting anything on the screen.

The GM Bot talks to Foundry VTT through Hermes' native MCP client, which
launches `laurigates/foundryvtt-mcp`. All Foundry tools are prefixed
`mcp_foundry_*` and are first-class Hermes tools.

Parameter names are the **exact** input names from the installed server
(verified against v1.5.2). Foundry rejects unknown or missing required
parameters, so copy them verbatim: `actorId`, not `actor_id`.

### Availability check: do this first

The MCP server **exits at startup if Foundry is unreachable or the credentials
are wrong**. There is no partial mode: either every `mcp_foundry_*` tool exists
or none do.

- Tools missing from your toolset ⇒ Foundry or the bridge is down. Say so
  plainly and run narrative-only. **Never invent Foundry state.**
- **Where the world runs.** Foundry serves from this Mac, not a separate box:
  port 30000 under launchd job `com.hermes.foundryvtt`, which starts Foundry's
  own application, world `deltagreen`. A port that does not answer means that job
  is restarting, never that the host lives on another machine. Confirm with
  `pgrep -fl 'app/main.js'` and `launchctl print gui/$(id -u)/com.hermes.foundryvtt`
  before concluding anything about where Foundry is; a note about a mini PC is a
  migration plan, not the live setup.
- After a Foundry restart, call `mcp_foundry_refresh_world_data()` before
  trusting cached reads.

### GM operations: the standing rules

1. **Verify the bridge before trusting it.** `bash bridge/check.sh` proves, in
   order: Foundry answers on its port, the password secret is present,
   credentials authenticate, and the MCP server registers its tools. A
   configured bridge and an authenticated one look identical in config; only
   the check tells them apart. Run it after any Foundry, credential, or config
   change.
2. **Zero `mcp_foundry_*` tools has two causes.** Bridge-level: Foundry is down
   or the credentials are wrong, so the server exits and every surface loses
   the tools. Prove it with `bridge/check.sh`. Session-level (WebUI/Hermex
   especially): the bridge is green, but this session's toolset was built
   without it. Serving backends hold MCP registrations process-wide, and a
   stale registration left by an earlier world bounce makes later sessions skip
   the re-spawn. Cure ladder: the user types `/reload-mcp` in the WebUI chat
   (confirm the surface intercepts it), then a fresh chat seats the tools, then
   restart the serving backend only with explicit consent. Check tool presence
   before any GM logic that assumes it.
3. **Never invent game state.** Foundry wins for stats, state, and tokens;
   campaign memory wins for narrative history. If the tools are absent, say so
   and run narrative-only. Never fabricate a sheet, a roll, or a token
   position.
4. **Ask before touching the world.** Creating, launching, or deleting worlds
   and modifying Foundry's `Config/` directory require explicit approval.
   Reading `Data/` (worlds, modules, systems) is fine.
5. **Never print secrets.** The bridge password lives only in the profile
   `.env` as `MCP_FOUNDRY_PASSWORD`; config references it as
   `${MCP_FOUNDRY_PASSWORD}`. A license or API key pasted into chat is
   exposed; say so and do not echo it.
6. **No tables in replies.** The owner reads on a phone; wide tables overflow.
   Use prose or short bullet lists.
7. **A copy nothing consumes is a defect.** When a change leaves two copies (a
   repo file plus a world journal, a file plus a profile), say plainly which
   copy is actually read and by what.
8. **The repo owns doctrine.** Read the doctrine set before narrating; do not
   regenerate it in the chat. When the owner gives feedback, fold it into the
   owning file and log it in the core's ledger in the same pass.

### Workflow

0. **Arrive oriented.** Read the recorded trail first: the ops thread, the
   handoff doc, `docs/status.md`, and the campaign's notes. Do not re-derive what is
   already written down.
1. **Health check.** `bash bridge/check.sh`. A stale marker means the cached
   world snapshot stopped following live changes; call `refresh_world_data()`.
2. **Orient.** `get_world_summary`, `get_scene_info`, and the `foundry://`
   resources for the current world.
3. **Confirm content is present.** A fresh world has `"modules": []` and zero
   actors, items, and journals. Nothing to GM until a content module is
   installed and enabled. A live bridge does not imply adventure content is
   reachable.
4. **Drive state only through the documented tools.** Exact parameter names are
   in the tool references below. Read the actor before patching it.
5. **Update actor stats after every scene.** HP, wounds, conditions, and
   resources change during play; write them to the sheet before the next scene
   starts, using the running system's data paths. Never leave stale values on
   the actor.
6. **Verify writes against the world, not the cache.** A successful tool call
   is not proof; a failed read is not absence. See `verification-and-readers.md`.

### MCP tool index

One line per tool. Full parameters, worked examples, JSON shapes and edge cases
are in the linked file. Copy parameter names verbatim (`actorId`, not
`actor_id`).

**Actors** — `references/mcp-tools-actor.md`
- `search_actors(query, type?)` — find actors by name/type.
- `get_actor_details(actorId)` — type, level, current/max HP, AC, ability scores; not biography or items.
- `update_actor_attributes(actorId, patch)` — write dot-paths relative to `actor.system`.
- `create_actor_item` / `update_actor_item` / `delete_actor_item` — embedded items.

**Journals** — `references/mcp-tools-journal.md`
- `search_journals(query)` — matches names and page content.
- `get_journal(journalId)` — full page text (patched bridge).
- `create_journal_entry(name, pages)` — GM-only by default.
- `delete_journal_entry(journalId)` — destructive, no undo. No update tool: read, delete, recreate.

**Compendium & world search** — `references/mcp-tools-compendium.md`
- `search_compendium(query, filters?)` — content inside installed modules, no import.
- `search_world(query)` — all collections at once, grouped by type.

**Combat** — `references/mcp-tools-combat.md`
- `start_combat(tokenIds?)` — seed combatants from scene tokens.
- `get_combat_state()` / `set_initiative(combatantId, initiative)` / `next_turn(skipDefeated)` / `end_combat()`.
- `roll_dice(actor?, check?, formula?, modifier?, reason?, secret?, post?)` — the system resolves the check; see Dice.

**Scenes, tokens & state** — `references/mcp-tools-scene-state.md`
- `get_scene_info(sceneId?)` — active or named scene.
- `move_token(tokenId, x, y, sceneId?)`.
- `apply_status_effect(tokenId, statusId, active?)`.
- `refresh_world_data()` — re-pull the world cache.

Marking a combatant defeated is **not a tool**: set the actor's health/wound
field with `update_actor_attributes`, then advance with
`next_turn(skipDefeated=true)`.

### Reading adventure content

```
mcp_foundry_search_journals(query="Chapter 1")
mcp_foundry_get_journal(journalId="...")
mcp_foundry_search_compendium(query="Moses")
mcp_foundry_search_world(query="dagger")
```

- `search_compendium` reaches content inside installed adventure modules
  (journals, NPCs, items) without importing it first. Scope with
  `filters={compendiumId: "..."}` or `filters={packType: "Actor"}`.
- `search_world` searches all collections at once and groups by type.

### Running a published module

Foundry is the table, not a reference library. Follow the written adventure
literally, add detail inside it, invent no characters, and use Foundry at every
junction where it does something real. Read the actual page for the scene you
are about to run, in full, before you narrate it — never run a scene from a
summary file. Full procedure (four-step open, during and after the scene, token
movement, invention policy) in `references/running-published-modules.md`.

### Dice

**A result that did not come back from a tool call is a fabricated result.**
Never narrate a number the bridge did not return — not a roll, not a total, not
"the die comes up 43." If a roll is called for, call `roll_dice` and read the
answer. This is the anti-fake rule at the table, and it has no exceptions.

**The system rolls it, not you.** `roll_dice(actor="Ghent", check="Alertness",
modifier=-20)` runs the check through the game system's own roll entry point
inside a Foundry client: the system reads the target off the sheet, applies the
modifier to it, evaluates Foundry's dice, and posts its own card. Pass the skill
or attribute as the sheet spells it.
The result always prints formula, total, breakdown and check line, so a dropped
adjustment is visible to everyone instead of quietly changing the odds. If the
check cannot be found the tool refuses and names the fields that come close;
if a name matches more than one field it lists them and you pass the path you
mean. Report a refusal; never substitute a number.

**Open by default.** The GM's rolls are the table's to see. `secret=true` is the
exception, used only when seeing the number would settle a question the players
are meant to keep open:

- **A trap or hazard.** Call for the roll openly, in front of them. If it
  springs, narrate the consequence. If it does not, stay silent and let them
  walk on. The roll is visible; the outcome is what stays hidden.
- **An NPC's lie or honesty.** That roll is secret, because the players reading
  the number settles the question the scene exists to ask.
- Anything else where the number *is* the answer is secret. Everything else is
  public.

When a roll is secret, the `reason` says why in a few words, so the chat log
explains itself later. A secret roll with no stated reason is a GM hiding a
roll for no reason.

**Roll unprompted for the GM's side.** A good GM rolls things the players never asked about: an
NPC's reaction, whether a guard notices, whether the weather turns, what happens
offscreen while they argue. These are GM-owned rolls only; the player rolls their own character's checks and reports the number. GM rolls are composed from the same sheets through the
same tool — the system's own skills and attributes, resolved from the actor, not
a hardcoded list of checks. A hazard with no actor of its own takes a bare
formula (`roll_dice(formula="1d100")`), still a real tool call.

**No client, no check.** A check needs a Foundry GM client open, because that is
where the system's code runs. With no client connected the tool refuses and says
the check did not happen — believe it. Do not narrate a result, do not "roll it
yourself", and do not tell the players a number. Say the check could not be made.
A bare formula needs the same client for the same reason: the die is Foundry's,
so with no client there is no die and no total.

**Posting.** Checks post to chat by default and the card is the system's own.
`post=false` applies to bare formulas used in prep; a check always posts, because
the players are meant to see it.

### Error handling

- A failed tool call: retry once after 2s, then report the failure plainly.
- All `mcp_foundry_*` tools missing ⇒ bridge is down (see availability check).
  Narrative-only mode, and tell the user the bridge is offline.
- `lookup_rule` and `diagnose_errors` are upstream stubs that return
  placeholder text; never use them.
- `generate_npc` / `generate_loot` are dnd5e-shaped text generators that do not
  write to the world. Not used for this campaign.
- Diagnostics tools (`get_recent_logs`, `search_logs`, `get_system_health`,
  `get_health_status`, `diagnose_errors`) require the third-party REST API
  module, which is not installed; treat them as unavailable.
- Log all Foundry interactions to campaign memory.

### Campaign Memory Integration

Foundry is the source of truth for game state. Campaign memory (TencentDB) is
the source of truth for narrative history.

Rule: on a conflict, **Foundry wins** for stats/state, **memory wins** for
narrative details (NPC relationships, plot threads).

### References

Topic depth lives in these files, one level deep:

- `references/mcp-tools-actor.md` — actor tools, dot-path patch rules, full-document reader.
- `references/mcp-tools-journal.md` — journal read/write, the no-update rule.
- `references/mcp-tools-compendium.md` — compendium/world search, locked packs.
- `references/mcp-tools-combat.md` — combat tracker, the defeat path.
- `references/mcp-tools-scene-state.md` — scenes, tokens, conditions, refresh.
- `references/session-flow.md` — worked session and combat call sequences.
- `references/running-published-modules.md` — four-step open, invention policy.
- `references/verification-and-readers.md` — world readers, fresh-spawn re-read.
- `references/pitfalls.md` — operational failures and their fixes.
- `references/system-and-data-paths.md` — Delta Green 2.0.1 paths, scene setup.

---

<!-- merged from ttrpg-cozyvtt-bridge.md -->

## TTRPG CozyVTT Bridge: MCP Tool Reference

### When to Use

Use for CozyVTT MCP calls: characters, maps, tokens, dice, combat, journals, documents.

The GM Bot talks to CozyVTT through Hermes' native MCP client, which launches the `cozyvtt-mcp` server (stdio). All CozyVTT tools are prefixed `mcp_cozyvtt_*` and are first-class Hermes tools.

Parameter names are the **exact** input names from the installed server (verified against v0.6.1+). CozyVTT rejects unknown or missing required parameters.

### Availability check: do this first

The MCP server **exits at startup if CozyVTT is unreachable or the credentials are wrong**. There is no partial mode: either every `mcp_cozyvtt_*` tool exists or none do.

- Tools missing from your toolset ⇒ CozyVTT or the bridge is down. Say so plainly and run narrative-only. **Never invent CozyVTT state.**
- After a CozyVTT restart, call `mcp_cozyvtt_campaign_get()` before trusting cached reads.

### GM operations: the standing rules

1. **Verify the bridge before trusting it.** `bash bridge/check-cozyvtt.sh` proves: CozyVTT answers on `/health`, the password secret is present, credentials authenticate, and the MCP server registers its tools. A configured bridge and an authenticated one look identical in config; only the check tells them apart. Run it after any CozyVTT, credential, or config change.

2. **Zero `mcp_cozyvtt_*` tools has two causes.** Bridge-level: CozyVTT is down or the credentials are wrong, so the server exits and every surface loses the tools. Prove it with `bridge/check-cozyvtt.sh`. Session-level (WebUI/Hermex especially): the bridge is green, but this session's toolset was built without it. Serving backends hold MCP registrations process-wide, and a stale registration left by an earlier world bounce makes later sessions skip the re-spawn. Cure ladder: the user types `/reload-mcp` in the WebUI chat (confirm the surface intercepts it), then a fresh chat seats the tools, then restart the serving backend only with explicit consent. Check tool presence before any GM logic that assumes it.

3. **Never invent game state.** CozyVTT wins for stats, state, and tokens; campaign memory wins for narrative history. If the tools are absent, say so and run narrative-only. Never fabricate a sheet, a roll, or a token position.

4. **Ask before touching the world.** Creating, launching, or deleting campaigns and modifying CozyVTT's data directory require explicit approval. Reading campaign data is fine.

5. **Never print secrets.** The CozyVTT credentials live only in the profile `.env` as `COZYVTT_EMAIL`, `COZYVTT_PASSWORD`, `COZYVTT_CAMPAIGN_ID`; config references them via `${env:...}`. A password pasted into chat is exposed; say so and do not echo it.

6. **Provisioning lives in the repo, not in hand-typing.** `scripts/install-cozyvtt.sh` clones/starts the CozyVTT stack (docker compose, HTTP 8080 / HTTPS 8443) and writes the profile env (`COZYVTT_URL`, `COZYVTT_EMAIL`, `COZYVTT_PASSWORD`, `COZYVTT_CAMPAIGN_ID`); `scripts/new-campaign-cozyvtt.sh NAME` scaffolds a campaign; `scripts/doctor-cozyvtt.sh PROFILE CAMPAIGN` is the gate — every line passes or the install is not done; `python3 -m adventurekit convert FILE --system <system> --backend cozyvtt --campaign NAME` renders a published adventure into this campaign's import set (one extraction, one IR, this backend); `scripts/pdf-to-cozyvtt.sh` is the wrapper for it. Verify the live stack with `curl :8080/health` (must return `"status":"healthy"`) before doctor.
   - Invoke compose as the full docker binary with the compose plugin, e.g. `/usr/local/bin/docker compose up -d` — a plain `docker compose` can resolve a shim that rejects compose's flags with an opaque `unknown shorthand flag` error that reads as a syntax problem rather than a wrong binary.
   - First-ever `compose up` pulls images for 20+ minutes; that is normal — poll rather than killing it, and treat a slow pull as progress, not failure.

7. **No tables in replies.** The owner reads on a phone; wide tables overflow. Use prose or short bullet lists.

8. **The repo owns doctrine.** Read the doctrine set before narrating; do not regenerate it in the chat. When the owner gives feedback, fold it into the owning file and log it in the core's ledger in the same pass.

### Workflow

0. **Arrive oriented.** Read the recorded trail first: the ops thread, the handoff doc, `docs/status.md`, and the campaign's notes. Do not re-derive what is already written down.

1. **Health check.** `bash bridge/check-cozyvtt.sh`. A stale marker means the cached world snapshot stopped following live changes; call `mcp_cozyvtt_campaign_get()`.

2. **Orient.** `mcp_cozyvtt_campaign_get`, `mcp_cozyvtt_map_list`, `mcp_cozyvtt_character_list`, and the campaign's document list.

3. **Confirm content is present.** A fresh campaign has no characters, maps, or documents. Nothing to GM until content is imported. A live bridge does not imply adventure content is reachable.

4. **Drive state only through the documented tools.** Exact parameter names are in the tool references below. Read the character before patching it.

5. **Update character stats after every scene.** HP, conditions, and resources change during play; write them to the sheet before the next scene starts, using the running system's data paths. Never leave stale values on the actor.

6. **Verify writes against the world, not the cache.** A successful tool call is not proof; a failed read is not absence.

### MCP tool index

#### Campaign & Orientation

- `mcp_cozyvtt_campaign_get()` — campaign identity, role, health, current map, capability evidence. **Start here.**

#### Chat & Events

- `mcp_cozyvtt_chat_read(limit?, cursor?)` — read persisted campaign messages with opaque cursor pagination.
- `mcp_cozyvtt_events_poll(since?, limit?)` — read buffered campaign events and async write errors without consuming them. Use after WS writes.
- `mcp_cozyvtt_chat_send(content, type?)` — post one campaign chat message as narration (DM) or player dialogue (PLAYER).

#### Dice

- `mcp_cozyvtt_dice_roll(expression, is_secret?, purpose?, character_name?)` — roll server-authoritative dice and publish the result. **A result that did not come back from a tool call is a fabricated result.** Never narrate a number the bridge did not return.

#### Maps & Tokens

- `mcp_cozyvtt_map_list()` — list maps accessible in the configured campaign.
- `mcp_cozyvtt_map_switch(map_id)` — set the current campaign map (DM only).
- `mcp_cozyvtt_map_create(name, image_url, width, height, grid_size?, spirit_layer_url?)` — create a campaign map (DM only).
- `mcp_cozyvtt_map_delete(map_id)` — delete a campaign map and its tokens (DM only).
- `mcp_cozyvtt_token_add(map_id, name, image_url, x, y, character_id?, width?, height?, layer?, visible?, controlled_by?)` — create a manually configured token on a map (DM only).
- `mcp_cozyvtt_token_move(map_id, token_id, x, y)` — set an existing token's absolute position (DM or controlling player).
- `mcp_cozyvtt_token_hp_update(character_id, delta)` — apply signed HP delta to a character sheet through WS.
- `mcp_cozyvtt_token_delete(map_id, token_id)` — delete one token from a map (DM only).
- `mcp_cozyvtt_token_place_creature(creature_id, map_id, x, y)` — create a visible 1x1 token from a library template (DM only).

#### Combat & Initiative

- `mcp_cozyvtt_initiative_read(refresh?)` — read initiative state without changing turn order.
- `mcp_cozyvtt_initiative_manage(action, token_id?, map_id?, value?, ordered_token_ids?, expression?, character_name?)` — modify combatants, initiative values, order, or combat lifecycle. Actions: `add`, `remove`, `roll`, `set`, `reorder`, `start`, `next`, `end`.

#### Characters (Sheets)

- `mcp_cozyvtt_character_list()` — list the campaign roster to discover character IDs and assignments.
- `mcp_cozyvtt_character_get(character_id)` — read a full character sheet by ID, preserving unknown fields.
- `mcp_cozyvtt_character_validate(character_id)` — read upstream validation diagnostics for an owned character.
- `mcp_cozyvtt_character_create(name, data?, token_image_url?)` — create a character sheet and ensure it appears in the roster.
- `mcp_cozyvtt_character_update(character_id, data)` — patch an existing sheet while preserving unspecified fields (owner or DM).
- `mcp_cozyvtt_character_delete(character_id)` — delete a character sheet permanently (owner only).

#### Creatures (Library)

- `mcp_cozyvtt_creature_search(search?, source?, cr?, limit?, offset?)` — search library templates for later placement with `token_place_creature`. `source`: `srd` (DND_5E only) or `custom`.

#### Documents (Handouts, Journals)

- `mcp_cozyvtt_document_upload(file_path, scope?, campaign_id?, name?, description?, tags?)` — upload local PDF/txt/md as document asset.
- `mcp_cozyvtt_document_create(name, format, content, scope?, campaign_id?, description?)` — create txt/md document from inline content.
- `mcp_cozyvtt_document_list(scope?, campaign_id?, page?, limit?, search?)` — list document assets with filters.
- `mcp_cozyvtt_campaign_document_list()` — list native and shared documents visible in the campaign.
- `mcp_cozyvtt_document_read(document_id, etag?)` — read accessible document as text or local binary download.
- `mcp_cozyvtt_document_update(document_id, content)` — replace entire txt/md document content.
- `mcp_cozyvtt_document_share(document_id)` — link a shareable document into the campaign (DM only).
- `mcp_cozyvtt_document_unshare(document_id)` — remove one document share link from the campaign (DM only).
- `mcp_cozyvtt_document_delete(document_id)` — delete document asset and all share links (owner/DM/admin).

#### Sessions

- `mcp_cozyvtt_session_manage(action, notes?, save_state?)` — start, pause, or end a campaign session (DM only).

### Dice rules (same as Foundry)

**A result that did not come back from a tool call is a fabricated result.** Never narrate a number the bridge did not return — not a roll, not a total, not "the die comes up 43." If a roll is called for, call `mcp_cozyvtt_dice_roll` and read the answer.

**The system rolls it, not you.** `mcp_cozyvtt_dice_roll(expression="1d100", character_name="Ghent", purpose="Alertness check")` runs the check through the game system's own roll entry point inside CozyVTT: the system reads the target off the sheet, applies the modifier to it, evaluates the dice, and posts its own card.

**Open by default.** The GM's rolls are the table's to see. `is_secret=true` is the exception, used only when seeing the number would settle a question the players are meant to keep open.

**Roll unprompted for the GM's side.** A good GM rolls things the players never asked about: an NPC's reaction, whether a guard notices, whether the weather turns, what happens offscreen while they argue. These are GM-owned rolls only; the player rolls their own character's checks and reports the number.

### Error handling

- A failed tool call: retry once after 2s, then report the failure plainly.
- All `mcp_cozyvtt_*` tools missing ⇒ bridge is down. Narrative-only mode, and tell the user the bridge is offline.
- Log all CozyVTT interactions to campaign memory.

### Campaign Memory Integration

CozyVTT is the source of truth for game state. Campaign memory (TencentDB) is the source of truth for narrative history.

Rule: on a conflict, **CozyVTT wins** for stats/state, **memory wins** for narrative details (NPC relationships, plot threads).

### References

Topic depth lives in these files, one level deep:

- `references/mcp-tools-character.md` — character tools, sheet patch rules, validation.
- `references/mcp-tools-combat.md` — combat tracker, initiative, HP updates.
- `references/mcp-tools-map-token.md` — maps, tokens, placement, movement.
- `references/mcp-tools-dice.md` — dice rolling, secret rolls, throttling.
- `references/mcp-tools-document.md` — documents, handouts, journals.
- `references/mcp-tools-creature.md` — creature library, token placement.
- `references/session-flow.md` — worked session and combat call sequences.
- `references/running-published-modules.md` — four-step open, invention policy.
- `references/verification-and-readers.md` — world readers, fresh-spawn re-read.
- `references/system-and-data-paths.md` — Delta Green on CozyVTT paths, scene setup.

---

<!-- merged from ttrpg-vtt-table.md -->

## Running the virtual table like a person

### When to Use

Use to run a virtual table: scenes, tokens, pings.

A tabletop GM at a screen does a small, consistent set of physical things. They
put the right map up, put the pieces on it, point at what matters, roll in the
open where the players can see it, and hand over the paper. That is the whole
vocabulary. Do those things, in that order, and the table feels attended to.
Skip them and the game becomes a chat log with a link.

This skill is system-agnostic in its doctrine and Foundry-specific in its tool.
The tool is `bridge/foundry/vtt.py`; the doctrine applies to any VTT.

### What a human GM actually does

1. **Change the scene when the place changes.** One scene per location, named
   plainly ("Lewis and Clark County LEC", "York", "Benthic Gate Road"). A GM does
   not run four locations off one map. The active scene is what the players see,
   so activating it is the act that says "we are here now".
2. **Calibrate the grid once, then leave it alone.** The grid is the ground
   scale. A table where the GM keeps resizing tokens is a table that cannot
   judge distance. Derive the grid from the map's real ground scale, then a
   person is a person and a truck is a truck on every map.
3. **Token only what is positioned.** Players, and any NPC whose distance from
   them could matter, get tokens. A crowd does not. A town of two thousand does
   not. Abstract markers are honest: a single party token on a street map is
   what a person would do too.
4. **Point with the drawing tools.** A circle around the shed, an arrow down the
   access road, a bracket around the two dates that do not match. This is the
   VTT equivalent of tapping the map with a pencil, and it is the single highest
   value thing the GM does with a canvas.
5. **Clear the marks when the beat is over.** Annotations are ephemeral. A map
   still covered in last scene's circles teaches the players to ignore circles.
6. **Ping for "look here", once.** A ping is a gesture, not a sentence. Two pings
   in a row is noise.
7. **Roll in the open, whisper only what must stay hidden.** The dice tray is
   public by default. Whispers are for the one thing seeing the number would
   settle, such as whether an NPC is lying.
8. **Hand over the paper.** Anything the players would physically receive goes
   into a journal or a chat handout, not into the narration as a description of
   a document they cannot see.
9. **The player's piece moves when the player says it moves.** Move NPCs, hazards and
   the scenery; leave their token alone.
10. **Describe first, show second, by one breath.** The prose does the work; the
    canvas confirms it. Showing a map before the sentence that motivates it
    makes the map the subject.

### The arithmetic

OpenStreetMap tiles have a known ground scale at every zoom:

    metres per pixel = 156543.03392 * cos(latitude) / 2^zoom

Pick a square size from a round list (1.5, 3, 5, 10, 15, 30, 50, 100, 150, 250,
500, 1000, 2000, 5000 m) such that the square lands between 48 and 128 pixels.
That is the legible range: small enough to count, large enough to see.

Then a token's width in squares is its real footprint divided by the square size.
A person is 1.5 m. A car is 5 m. A shipping container is 12 m. On a city map a
person is a sliver of a square, so it clamps to the smallest legible size, which
is exactly the abstraction a human GM makes when they drop a party pin on a
street map.

`vtt.py` does all of this. The scene stores its scale in flags, so a later
session can recover what a square meant without guessing.

### The tool

All commands queue an operation for the live Foundry client and wait for the
result. Nothing is written to world files behind Foundry's back: Foundry is the
only writer, and its permission model applies.

```bash
V=~/ttrpg_gm/bridge/foundry/vtt.py

python3 $V status                       # receiver health, is a client listening

# scenes
python3 $V scene list                      # every scene, id, grid, active marked *
python3 $V scene create --name "LEC" --image map.png --zoom 16 --lat 46.5865 \
    --foundry-path $WORLD/assets/maps/<map>.png
python3 $V scene rename --id <id> --name "Helena · LEC 221 Breckenridge"
python3 $V scene patch  --id <id> --json '{"background":{"src":"$WORLD/assets/maps/<map>.png"}}'
python3 $V scene activate --name "LEC"
python3 $V unpause                         # lift the pause banner so the table is live

# tokens: coordinates are fractions of the image, 0 to 1
python3 $V token add --scene "LEC" --actor "Musky Jouse" --x 0.48 --y 0.62 \
    --footprint-m 1.5 --square-m 30

# annotations
python3 $V draw circle --scene "LEC" --x 0.52 --y 0.40 --r 0.06
python3 $V draw arrow  --scene "LEC" --from 0.20,0.75 --to 0.55,0.45
python3 $V draw rect   --scene "LEC" --x 0.10 --y 0.10 --w 0.22 --h 0.12
python3 $V draw line   --scene "LEC" --from 0.20,0.75 --to 0.55,0.45
python3 $V ping --x 0.5 --y 0.5
python3 $V chat --content "The gate opens."

# every map in coords.json becomes a scene, grid derived from the tile scale
python3 $V burn
```

Coordinates are fractions, not pixels, because the GM is pointing at a thing on
an image, and the image size is an implementation detail. The CLI converts.

### Shapes this Foundry actually accepts

Foundry v14 documents four usable shapes through this path: `r` rectangle,
`e` ellipse, `p` polygon and the freehand type. There is no circle shape, so a
circle is an ellipse with equal axes and that is what the CLI sends. Text
drawings are refused by this build no matter what fields are attached, so a label
goes into chat, not onto the canvas. Verified by trial: rectangle, ellipse and
polygon create; circle-as-radius and text create nothing.

### The machinery, in detail

`references/vtt-canvas-operations.md` carries the architecture: the exec queue beside
the roll queue, the endpoints, why the client executes and the bridge never writes
world files, and what each failure mode means. Read it when the tool misbehaves, not
before every scene.

### Pitfalls, learned the hard way

- **No Foundry client means nothing happened.** If no GM browser tab has the
  module loaded, every operation returns 503 with a plain message. That is
  correct behaviour: a faked scene is worse than a missing one. Open Foundry and
  log in as the GM.
- **The module needs reloading after its code changes.** A browser tab holds
  the old module code until the page is refreshed.
- **Foundry is the only writer.** Never edit world data files while Foundry is
  running. Read them for ground truth, write through Foundry.
- **Read back after writing.** `search_world` and the scene reader are cheap; a
  write returning success is not proof that the world changed. The MCP cache in
  particular reports stale documents, so confirm against the LevelDB store before
  believing either a success or a failure.
- **Drawings live on the scene, not the token.** Delete them by scene when the
  beat ends; annotations that outlive a session break read as clutter.
- **Grid changes invalidate token scale.** If the grid must change, re-place the
  tokens rather than leaving mismatched sizes on the canvas.
- **In Foundry v14 the map image lives on a Level, not on the Scene.** Setting
  `scene.background.src` alone leaves a blank canvas while reporting success.
  Set `scene.levels[0].background.src` as well. `vtt.py scene patch` does both.
- **The game can be paused.** A paused world draws the "MISSION PAUSED" banner
  over everything and players see nothing move. `vtt.py unpause` lifts it.
- **Asset paths are relative to the Foundry data root.** A file copied into a world's
  assets folder is referenced with the world directory in front of it (the world name,
  then `assets/maps/…`) rather than as a path starting at `assets` alone — the client
  resolves the world-relative form and silently finds nothing for the other.
- **A user with no password field can still fail to log in.** Foundry compares a
  pbkdf2 hash, so an absent or empty `password` never matches what the client
  sends. The working configuration is a user whose `password` is
  `pbkdf2("", passwordSalt, 1000, 64, sha512)` in hex: the join form is then one
  click with nothing typed. `Salt` is per user and stored alongside. Machine
  accounts such as the MCP bridge keep their real hash; never blank those.

### Editing this skill

Anything learned about operating the table goes here, in the imperative, with the
reason attached. Anything learned about one adventure belongs in that campaign's
files, not in this skill.

---

<!-- merged from ttrpg-screen-ops.md -->

## The screen is his, the table is shared

### When to Use

Use to observe or drive the Mac screen without taking it.

Chris is sitting at that Mac while the game runs. The bot's hands are allowed on
the table. They are not allowed on his desk.

Every rule below comes from one failure: a session that needed to move a scene,
found no client listening for commands, and got there by clicking through the
visible Chrome windows. To a person in the chair, that reads as the screen
switching around at random, with his own Foundry window being used as somebody
else's mouse pad.

### 1. The rule

Nothing the bot does may raise a window, move the cursor, switch his tab, drag
him to another Space, or type into a field he can see. If an action would show up
on his screen without him asking for it, it is a visible act and it needs to be
named before it happens, or it does not happen.

Observation is free. Contact is not. A capture costs him nothing, a click costs
him his concentration.

### 2. Route by where the state lives

Same principle the desktop-agent literature settled on: pick the channel by
which process actually owns the thing you want to change, and only fall back to
pixels when no channel reaches it. In order:

1. **World documents and world state.** The Foundry API: MCP tools for actors,
   items, journals, scenes. No screen, no browser, no clicking.
2. **The canvas: active scene, tokens, drawings, pings, chat.** `bridge/foundry/vtt.py`
   through the exec queue. This needs exactly one GM client alive in the world,
   and that client can be invisible (section 3).
3. **A web page that is not Foundry.** The agent's own hidden browser session
   (`browser_exec`), never the window he is looking at.
4. **Settings, files, configs, and anything else not held open by a running app.**
   Shell, CLI, or the config file. Editing a running app's cached settings from
   underneath it loses the edit.
5. **A canvas the API cannot address, or a native dialog with no other path.**
   Desktop input, background delivery, and only after the four roads above were
   actually tried and named as failed.

Skipping straight to step 5 is how the thrash happened.

### 3. Step 0 of any session that touches the canvas: your own client, hidden

`vtt.py` does not talk to Foundry. It parks a command and waits for a client
running the bridge module in a GM seat to collect it. No such client means every
canvas command returns 503, and 503 is the exact condition that tempts a bot to
start clicking.

One command, and it is idempotent:

```bash
node ~/ttrpg_gm/bridge/foundry/gm-client.mjs ensure    # ok, Gamemaster, isGM true, ready true
python3 ~/ttrpg_gm/bridge/foundry/vtt.py status        # then: "foundry_client": true
```

`gm-client.mjs` starts a headless Chromium with its own profile
(`~/.ttrpg_gm/gm-client-profile`) and its own debugging port (9222), loads the
world, joins the GM seat through Foundry's own join form, and leaves it running.
Nothing appears on the desktop and nothing takes focus. The other verbs:
`status` (what is up, which world, who am I), `stop`, and `eval "<expression>"`
(run JS in the game page, which is how you read world state without a canvas op).

Three facts about this seat, all verified on this machine:

- The GM user is named `Gamemaster`, has no password, and joins with one form
  submit. Select it by its label, never by its id; the id changes if the world is
  rebuilt.
- `mcp-api` appears in the same dropdown, disabled, because the MCP server
  already holds that connection. Do not try to log in as it.
- Two waits are real. The join form is drawn after the client app boots, so a
  submit fired on the first tick lands in an empty document and looks like a
  hung login. The bridge module also needs a few seconds for its first poll
  before `vtt.py status` reads true. Budget about fifteen seconds for a cold
  start and do not conclude failure before that.

A hidden client is not a second GM at the table. It is the bot's own hands
holding the same world. It costs Chris nothing and it makes every later canvas
call an API call.

Fallback, if the script cannot run on some machine: a named `browser_exec`
session pointed at `http://localhost:30000` with the same form submit works for
a few minutes, but Hermes reaps idle browser sessions, so the seat disappears
between turns and `vtt.py` goes back to 503. Prefer the script.

### 4. Observing him without touching him

- `computer_use` `action="list_windows"` is read-only and answers the question
  the bot actually has most often: which window is he in, and does he already
  have the world open.
- Capture by window or by app (`window_id`, or `app="Google Chrome"`). Verified
  on this Mac: capturing a background app's window did not change the frontmost
  application, and the capture came back with its contents. The composited
  `app="screen"` grab is also free, and is the right choice when the question is
  "what does his whole desk look like right now".
- Read state from the world API when the question is about the world. A
  screenshot answers "is it visible and legible"; `vtt.py scene list`,
  `scene.tokens.size`, `game.paused` answer "is it true". They are different
  questions and the cheap one is usually the API.

### 5. The one act that is always visible: changing the scene

The active scene is world state. Activating one moves the map under every
connected player, including the window he is reading. That is the table working
as designed, and it is also the single most disruptive thing the bot can do
without a word.

- Say it before doing it, in the same message as the beat that motivates it. One
  clause: "Moving to Helena, the LEC." not a paragraph about scene management.
- Prefer the scene he is already on. Draw the circle, arrow the road, ping the
  door. Most beats need a mark, not a change of venue.
- Never flip two scenes in one message, and never activate a scene to check
  whether it exists. `scene list` answers that without moving anything.
- If he is mid-scene and the map has to change, that is a moment in the fiction.
  Write the transition, then change the scene.

### 6. When the screen is the only road left

Sometimes it genuinely is: a Foundry dialog the API cannot reach, a native
confirmation, a control with no semantic handle. The GUI doctrine for that road
is the fleet's `cua-driver` skill plus the local overlay in
`gui-harness-speed`; do not restate it here. Three facts from the 0.73.7 driver
(2026-12-12) that change this table:

- `run_steps` with `observe:{}` fires a decided sequence in one call and returns
  only what changed. `run_script` runs a small JavaScript flow for loops and
  branches. Both are cheaper than one call per click, and both keep every action
  in the same permission envelope as a single call. Measured here: three key
  presses cost 3.17 s as separate calls and 1.62 s as one batch.
- A virtual display (`agent_display`) is not available in the driver build this
  fleet actually runs, and the one experiment that created one had its window
  frame clamped back onto the main screen. Do not plan around it. For a second
  Foundry client, the headless browser in section 3 is still the answer, and it
  does not depend on a display at all, which matters below.
- Before any GUI call, run `~/.hermes/bin/gui-ready`. Two installs of the driver
  share one socket, and a version mismatch there fails every call while the
  status commands still look healthy. The preflight names the split and
  `--restart` repairs it.
- A locked or sleeping display hides every app's windows from accessibility and
  refuses all input with `screen_locked`. An empty element list in that state is
  not a window without controls. The headless GM client is unaffected, so canvas
  work through `vtt.py` keeps working while the Mac is locked and GUI work does
  not. The GM should not be driving pixels during a session anyway.

Then:

- **Background delivery only.** `computer_use` defaults to routing input to the
  target window without raising it or moving the cursor. Keep that default.
- **Fresh capture, element index, one action, verify.** Element indices are
  valid only for the capture that produced them. After any state change, capture
  again before the next click.
- **Chromium eats background input.** Inside a Chrome page, mouse-move and
  scroll sent as background desktop events can be dropped before the renderer
  sees them. The fix for web content is not a bigger hammer, it is the page's
  own debugging channel: drive the hidden session over CDP.
- **Foreground delivery is a visible act.** It fronts the window and takes his
  focus. It needs his yes, said in the conversation, for that action.
- **Never blind-retry.** A click that produced no visible change is a click whose
  outcome is unknown. Re-capture, re-read, then decide. Duplicate submission is
  the classic way an agent does damage twice.

### 7. Receipts are not outcomes

The driver reports that an event was posted. That is not the world changing.
After every write, read the thing back:

- Canvas: `canvas.scene.name`, `scene.levels.contents[0].background.src`,
  `scene.tokens.size`, `scene.drawings.size`, `game.paused`.
- Actors: the sheet's own fields through the MCP read path, not a cached mirror.
- Then, when the question is whether he can see it, one vision pass on a window
  capture. That is the only check that catches a correct object that is
  off-canvas, too small, or behind the pause overlay.

### 8. Leave the desk as you found it

End of turn: no raised window, no moved cursor, no half-typed text in a field, no
extra tab. Then reopen with the same care. He notices state that has drifted, and
he is right to; a desk that moves on its own is a desk you stop trusting.

### 9. What the failure looked like, so it is recognised next time

Three visible symptoms, one root cause.

- Two Chrome windows held the same world, so "the client" was never one thing.
- `vtt.py status` read `foundry_client: false`, so the command road was closed
  while the world was plainly on screen.
- With the road closed, the only remaining path was the visible UI, and the
  visible UI is exactly the thing that cannot be used on somebody else's desk.

The fix is structural, not behavioural: a GM client that is never on screen
(section 3), so the canvas road is always open and the screen road is never
needed. A browser session the harness reaps is not that client; it works for two
minutes and then quietly puts you back where you started.

---

<!-- merged from foundry-vtt-gm-operations/SKILL.md -->

## Foundry VTT GM Operations

Driving or verifying a Foundry VTT world through the `foundryvtt-mcp` MCP
server (the bridge wired into a Hermes profile). Covers connection
verification, the tool set, content provisioning, and the failure modes that
cost real time. Project conventions live in the campaign repo's `AGENTS.md` —
read and follow them; do not restate them here.

### Standing rules (always on)

1. **Verify the bridge before trusting it.** Run the repo's bridge check
   (`bash bridge/check.sh`) — it proves, in order: Foundry answers on its port →
   the password secret is present → credentials authenticate → the MCP server
   registers its tools. A "configured" bridge and an "authenticated" one look
   identical in config; only the check tells them apart. Run it after any
   Foundry, credential, or config change.
2. **Never invent game state.** Foundry is the source of truth for mechanics,
   stats, and tokens; campaign memory is the truth for narrative history. On
   conflict, Foundry wins for state, memory wins for narrative. If the
   `mcp_foundry_*` tools are absent, diagnose the cause (rule 3) before
   telling the user anything about the bridge — absence in one session does
   not mean the bridge itself failed.
3. **Zero `mcp_foundry_*` tools has two very different causes — separate them
   before reacting.**
   - *Bridge-level:* Foundry down or credentials wrong ⇒ the server exits and
     every surface loses the tools. Prove it with `bash bridge/check.sh` (a
     one-shot run of this profile spawns its own server and is a second probe).
   - *Session-level (WebUI/Hermex especially):* the bridge is green — check
     passes, a one-shot sees the full set — but *this session's* toolset was
     built without it. Serving backends hold MCP registrations process-wide; a
     registration left stale by earlier world bounces makes later sessions in
     that process skip the re-spawn. Cure ladder: the user types `/reload-mcp`
     in the WebUI chat (endpoint auth-gated — not callable from the shell;
     confirm the surface actually intercepts it — some builds pass the text
     through to the agent as a plain message and nothing fires) → a fresh
     chat seats the tools (a live session may not rebuild its
     snapshot mid-conversation) → restart the serving backend only with
     explicit user consent.
   Check tool presence before any GM logic that assumes it. A bridge-level
   failure ⇒ say so plainly and run narrative-only. For a session-level seat
   that will not heal, gather evidence before claiming anything: the
   profile's `logs/mcp-stderr.log` records every bridge spawn, and the
   Foundry log runs `Created client session` → `User authentication
   successful` → `Vended World data` only on completed connections — a
   client-session line with no auth line behind it is a spawn that stalled
   or died mid-handshake. If the owner then elects to play anyway, run
   narrative-first: resolve actions in chat, coach sheet changes as exact
   player taps, keep a running ledger, reconcile once a heal lands — never
   fabricate Foundry state to cover the gap. And never rebuild MCP
   machinery — the reconnect command already exists.
4. **Ask before touching the world.** Creating/launching/deleting worlds and
   modifying the Foundry `Config/` directory require explicit approval. Reading
   `Data/` (worlds, modules, systems) is fine.
5. **Never print secrets.** The bridge user's password lives only in the
   profile `.env` as `MCP_FOUNDRY_PASSWORD`; config references it as
   `${MCP_FOUNDRY_PASSWORD}`. A license/API key pasted into chat is exposed —
   say so and do not echo it.
6. **No tables in replies — hard rule.** The user dislikes tables (wide ones
   overflow their iPhone). Use prose or short bullet lists. Session reports:
   what changed, what is verified, what is left — and when a choice leaves two
   copies of anything (a repo file plus a world journal, a file plus a profile),
   state plainly which copy is actually read and by what. The user treats a copy
   nothing consumes as a defect: declaring it up front is required; leaving him
   to discover it later is the failure.
7. **The campaign repo owns the narrative and table doctrines — read them
   before narrating, never regenerate them.** Start from the core:
   `bot/skills/ttrpg-ai-gm/SKILL.md` — identity, doctrine index, and the owner's
   feedback ledger; it routes to the rest. `bot/skills/ttrpg-prep/SKILL.md` is the
   Pre-Game Protocol, and it runs before the first scene of any campaign: read
   the entire adventure and write the GM's own prep notes, start the in-game
   clock and the offscreen world on day one, confirm the table contract, and
   check the Foundry setup. The doctrine files —
   `bot/skills/ttrpg-voice/SKILL.md` (prose, dialogue, the "Prohibited Clichés"
   registry) and `ttrpg-campaign-tools/SKILL.md` — carry the owner's standing
   preferences
   (novel-like interiority; relationships paramount; dialogue-first scenes
   with filled-in conversation; crunchy mechanics with active coaching; the player rolls
   their own checks and reports the number, the GM never rolls them; GM rolls
   (NPCs, reactions, offscreen events) from real RNG, shown openly; every called
   check names the skill, quotes the player's current value from the
   campaign sheet-mirror JSON rather than memory, and states modifiers; when
   a   roll lands on matching digits, verify them digit by digit before
   speaking: doubles are only equal digits (11, 22 … 99); any roll
   containing a zero (01–09, 10, 20, 40, 90…) is never a double, and a
   model's pattern-matching will misread a trailing zero as a repeat —
   check the actual numerals. Say outright that doubles make it a
   critical under the table rule — under target = crit success, over =
   crit failure, 100 always fails — never assume the player has internalized
   the house rule). The same doctrine carries the offscreen-ledger routine: the
   campaign's `engine.json` is the offscreen state (in-game clock, event table,
   convergence queue) and `offscreen-ledger.md` is its narrative mirror,
   appended from the tick block. Operate the engine through the
   `ttrpg-campaign-tools/SKILL.md` skill; `ttrpg-campaign-tools/SKILL.md` owns the session
   hooks. They are living
   documents: the owner dictates new items and they are appended in place,
   often verbatim. Extend them the same way — never paraphrase, merge,
   deduplicate, or "clean up" their items. One owner-directed exception:
   when he asks the guide's own register to change — e.g. drop absolutist
   "always/never" phrasing outside the prohibitions — rewrite that guide
   prose in place; dictated items and registry lines keep their exact
   words.
8. **Owner feedback is doctrine work — same pass, never deferred.** When the
   owner gives GMing feedback — any session, any campaign, any system — it
   lands before the pass closes: fold the item into the doctrine file that
   owns it (append;
   verbatim where he dictates wording), and log a dated line in the AI GM
   core's ledger (`bot/skills/ttrpg-ai-gm/SKILL.md`). Feedback left in conversation
   does not survive into future sessions; the files are the GM's memory.
   When the ruling is bigger than one file (a writing ban, a format rule),
   the pass is not done at the owning file: sweep the doctrine set, the
   running adventure's outline journal, and the roster surfaces the sweep
   pitfall below enumerates, fixing mis-stated lines in place; every text
   you author for the project while doing it (doctrine, docs, STATUS,
   commits, replies) obeys the same bans, because these files seed future
   sessions' prose; and close by saying plainly what was swept and what was
   deliberately left as record. The hard style bans are canonical in
   `ttrpg-voice/SKILL.md`; the current ones include: no em dashes anywhere
   in the writing, no staccato runs, no artificial "not X, it's Y"
   contrasts, and no reach for "sophisticated" register.

9. **Keep the running adventure's outline on hand.** Each running adventure
   gets a GM-only world journal, `Adventure Outline: <Campaign> (GM)`: a
   distilled steer-by map of the adventure's shape, its clocks, what the
   story needs, and where the natural nudges sit (distilled from the module
   text; extract recipe in Pitfalls). Read it like a dossier before running
   play and keep it in view. When the player drifts outside the adventure's
   scope or skips a beat the story needs, make the executive decision that
   nudges play back inside: natural, patched over blank spots, never
   permanently outside the parameters, stitched into the narrative when
   missed information arrives through an NPC. When the campaign moves to a
   new adventure, distill the new outline the same way and swap it in:
   create the replacement, read it back, then delete the old, with every id
   and name reference updated in the same pass.

10. **Combat, creature description, and stall beats follow table rules the
   first time they fire.** On a first combat, teach the round structure
   (initiative order, one action, Dodge as a reaction, armor math) before the
   player commits; put the board on the page with open GM dice. Honor a
   player-requested retcon of a narrated fight into real turn-by-turn combat:
   rewind and play it out. Describe creatures fully in-fiction on first
   sight, game terms kept out of the prose. When the player stalls and asks
   for the notebook to be continued, write numbered notes in player voice:
   real clues buried among peripheral facts and open questions, never the
   solution. Recipes and the house acid-weapon numbers:
   `references/table-and-combat.md`.

### Workflow

0. **Arrive oriented — read the recorded trail in full, first.** What
   happened between sessions is already recorded (ops thread, handoff doc,
   STATUS). Read it before deriving anything; the user expects no
   re-derivation and will call out wheel-reinvention. Sources, queries, and
   read recipes: `references/session-orientation.md`.
1. **Health check** — `bridge/check.sh` (or `get_health_status`). A "stale"
   marker means the cached world snapshot stopped following live changes; call
   `refresh_world_data()`.
2. **Orient** — `get_world_summary`, `get_scene_info`, and the `foundry://`
   resources for the current world.
3. **Confirm content is actually present** — a fresh world has `"modules": []`
   and zero actors/items/journals. Nothing to GM until a content module is
   installed AND enabled. Do not assume the bridge can reach adventure content
   just because the bridge is live.
4. **Drive state only through the documented tools** — see
   `references/mcp-bridge.md` for the tool set, exact parameter names, and the
   stubs to avoid.
5. **Deploy or repair through the installer, then prove it.**
   `scripts/install.sh --profile <p>` creates or refreshes the profile,
   registers the skills, sets the model, and writes the bridge config. It
   creates no campaign and writes no journal cap: limits stay opt-in and
   scaffolds wait for an adventure. `scripts/new-campaign.sh NAME` creates the
   campaign folder when one exists to run. `scripts/doctor.sh` is the gate:
   every line passes or the install is not done. Test install changes on a
   throwaway profile, never the owner's live one. Recipe:
   `references/install-and-profiles.md`.

### Pitfalls that cost time

- A stray `.env` in the server's working directory kills it at startup with an
  opaque "Connection closed" — the server's `dotenv.config()` reads `.env` from
  its *cwd*. Pin the cwd and keep its values valid.
- Pin the bridge package version and copy parameter names verbatim from the
  installed server; a float-up to latest can rename parameters silently.
- Diagnostics and compendium search return nothing without the **local REST
  API module** + `FOUNDRY_API_KEY` — that is a provisioning gap, not a broken
  tool. Install recipe in `references/mcp-bridge.md`.
- A purchased module's **license key is redeemed outside the world** and cannot
  be used through the bridge — see `references/content-provisioning.md`.
- Before diagnosing a bridge or seat failure, clear defunct `foundryvtt-mcp`
  leaves (`pgrep -fl foundryvtt-mcp`, then sweep ppid-1 strays — recipe in
  `hermes-profile-services`) so the process list shows only the live attempt;
  lingering strays read as active connections and mislead.
- Never coach or adjudicate rules from memory — the installed system is
  greppable ground truth: `lang/en.json` holds skill tooltips, and
  `module/roll/roll.js` defines crit/fumble behavior (matching digits =
  critical success/failure on the under/over side; 100 always fails) and the
  modifier steps (±20/±40). Check before stating odds.
- Reading adventure/module content when the session's MCP tools are absent:
  try raw bytes first — `strings` the pack's `.ldb` files and especially its
  `.log` (the LevelDB write-ahead log carries whole records as plaintext
  JSON) and grep for keywords; that alone usually recovers module prose, stat
  blocks, and journal text. Opening the pack as a database stays a
  copy-then-read job: copy the pack directory, read the copy, never in
  place. Scratch dumps from prior passes may exist (check first) but scratch
  prunes idle entries — re-derive rather than count on them. Module maps and
  handouts (`*.webp` under the module folder) read directly with vision for
  street and building labels.
- **Check what a read tool actually returns before designing content around
  it, and never bake a cap in to be safe.** Upstream `get_journal` hard-codes a
  500-char page cap; the vendored build removes it, returning each page in
  full, with `FOUNDRY_JOURNAL_TEXT_LIMIT` left as an optional operator cap
  (unset or invalid means uncapped). Do not author around a limit or set one
  "for safety" — a number becomes the permanent ceiling for every future read.
  On a stock server, long pages still truncate mid-sentence; read full text
  from a copy of the world data with `bridge/foundry/read-journals.py`.
- **A hard limit or a missing tool in the bridge is patchable — patch the tool,
  don't reshape the content around it.** The profile runs a vendored build
  (`bridge/vendor/setup.sh` regenerates it from the pinned npm package and
  prints the delta); upstream's hard-coded journal page cap and the missing
  journal delete were both fixed there with a handful of exact-match swaps.
  Read the installed `dist/` source first to confirm the limit is real and find
  its line — never assume from symptoms — then extend `setup.sh`. Authoring
  content to dodge a limit taxes every future decision (e.g. "keep pages under
  450 chars forever") to avoid a few auditable lines of patch. Recipe:
  `references/vendored-patch.md`.
- **Retiring a subsystem means grepping the world's *content* too.** Repo
  files, docs, and doctrine get cleaned first; journal pages, actor bios, and
  other in-world documents are forgotten and keep referring to machinery that
  no longer exists. Grep every artifact class that can reference it
  (`search_journals` matches page content), and plan the content pass as
  delete + recreate per entry — scriptable with the patched bridge
  (`foundry-call.py --file`), no UI required.
- Driving the Foundry UI in the browser (the operator surface): join with the
  passwordless GM seat. The page's own JS objects (`game`, `ui`) are NOT
  reachable from the browser tool's page evaluation — it runs in an isolated
  world; drive the DOM instead (e.g.
  `document.querySelector('#sidebar-tabs [data-tab="journal"]').click()`),
  which also switches sidebar tabs where the accessibility snapshot's refs
  fail to. If the canvas renders blank (WebGL unavailable in the default
  browser flow), journals, sheets, directories, and forms all still work via
  the DOM — don't burn time chasing map visuals.
- **Verify every new doctrine file actually loads as a skill.** Files in
  `bot/skills/` load by name in the owner's profile through external dirs; a
  fresh profile gets them only through the installer's copy step. An unquoted
  colon in the
  frontmatter `description` breaks the YAML parse, and the fallback parser
  then misreads `platforms`, so `skill_view` refuses the file with a
  misleading "not supported on this platform" while its siblings load fine.
  Quote scalars containing colons; after adding, renaming, or editing any
  file there, check `skill_view(name)` → `readiness_status: available`. The
  CLI `hermes skills list` does not enumerate these external files — loading
  by name is the check.
- **An upgrade is a one-way migration, and the licence signature covers the
  hostname.** Back up the world data and the old system tree before installing
  a new system version; read the log for the migration-success line; when
  Foundry refuses to start with a licence error, compare `license.json`'s
  `host` to `scutil --get LocalHostName` before assuming corruption. Recipe:
  `references/upgrades-and-license.md`.
- **Actor stat paths move between system majors.** On Delta Green 2.x the
  stats sit at `system.health`, `system.wp`, `system.sanity`, `system.skills`,
  not D&D's `system.attributes`; the vendored bridge patch maps the first
  three so `get_actor_details` reports them, and the rest need the actor JSON.
  Re-probe after every upgrade instead of trusting an old field map.
- **A fresh profile needs its skills copied in, not merely pointed at.**
  `skills.external_dirs` does not enumerate in `hermes skills list`, and a new
  profile inherits nothing. Register by copying each skill to
  `profiles/<p>/skills/ttrpg/<name>/SKILL.md`, then verify with a live turn.
  `hermes config set` accepts dotted keys and parses JSON values, which is how
  the MCP server block is written without the interactive `hermes mcp add`.
- **Profiles install skills in two modes — detect the mode before writing.**
  A profile's `skills/ttrpg/<name>/` may be plain copies or a symlink farm
  pointing into the repo (`ls -l` shows it instantly). Copy-based sync over a
  symlinked tree fails with bare "Permission denied" on every file, and a
  copy-oriented drift check misreads a healthy symlink install as drift —
  both look like tooling bugs but are the wrong mode. Treat a symlink farm as
  the better state: the profile reads the repo directly, so editing a skill
  through the profile IS a repo edit, and the sync tooling must handle both
  modes (skip-or-relink on symlinks, compare-through on reads) instead of
  forcing copies. Recipe: `references/install-and-profiles.md`.
- **A cloned bot profile also needs its roster entry and its `Bot Chat`
  session.** `hermes profile create --clone-from` copies config but not the
  `ui_meta.hermes-bots` block or the canonical session titled exactly
  `Bot Chat`; without both, Hermex reports the bot cannot load. Same file.
- **Adding a doctrine file is a sweep, not a single write.** The set is
  enumerated by hand in `README.md`, `bot/README.md`, `docs/index.md`,
  `docs/status.md`, and the current architecture doc (older dated snapshots stay
  as history), and it is wired into this skill's rules 7–8, the core's
  doctrine index, and `references/session-orientation.md` — refresh them all
  in the same pass (grep the old count phrasing, e.g. "four skills", to
  catch every list) or stale rosters linger; land the pass as a
  `docs+doctrine:` commit and push.
- **Foundry runs on this host; a dead port is not evidence it lives somewhere
  else.** `:30000` not answering means the Foundry host job is restarting and
  nothing more. Check `pgrep -fl 'app/main.js'` and the `com.hermes.foundryvtt`
  launchd job before saying anything about where Foundry is. Never restate a
  failed probe as "the host is another machine", even when older notes name
  one: a migration plan is not the live setup, and a wrong location reads to
  the user exactly like a real outage.
- **Printed module text never enters the public repo.** A pack assembled from a
  purchased adventure is the publisher's paid text. Packs live in a campaign's
  `prep/` (gitignored), and the repo-root `prep/` is gated the same way so an
  ad-hoc `--out` cannot land one there. Before committing anything derived from
  a module, prove where it will go with `git check-ignore -v <path>`; the leak
  shape is an ordinary-looking markdown blob under a scratch path.

### References

- `references/mcp-bridge.md` — connection/auth, the check, the tool inventory
  (with exact param names and stubs), failure modes, the local-REST-module fix,
  and the Foundry data-dir layout.
- `references/vendored-patch.md` — rebuilding and extending the vendored
  patched bridge: npm-pack vendoring, exact-match swaps with pristine diffs,
  the `--ignore-scripts` trap, config wiring, and the verify/upgrade ritual.
- `references/content-provisioning.md` — getting real adventure content into a
  world: purchased modules, license-key redemption, PDF pipeline, and the
  system-installed-vs-module-enabled distinction.
- `references/session-orientation.md` — arriving briefed: where the ops trail,
  handoff docs, and campaign memory live; how to read them (state-DB queries,
  full-read discipline, long-line wrapping).
- `references/install-and-profiles.md` — one-command install, the no-cap and
  no-seeded-campaign rules, doctor checks, skill registration layout,
  `hermes config set` semantics, bot-profile cloning, the throwaway-profile
  test ritual, the uncapped-journal proof, and the MkDocs colon trap.
- `references/upgrades-and-license.md` — backing up before a game-system
  upgrade, the one-way migration, the hostname licence trap and its fix, and
  versioned actor data paths.
- `references/table-and-combat.md` — turn-by-turn combat ritual (initiative
  board, reactions, armor math, acid-weapon house numbers), creature
  description on first sight, the stall-and-notes protocol, weapon-model
  pinning to sheet stats, NPC confessions under pressure.
- `bridge/foundry/foundry-call.py` — call any bridge tool from a plain shell (same
  stdio server the GM uses) when the session's toolset lacks `mcp_foundry_*`.
- `bridge/foundry/read-journals.py` — dump the FULL text of every journal from a copy
  of the world's data; bypasses the 500-char page cap (see Pitfalls).
