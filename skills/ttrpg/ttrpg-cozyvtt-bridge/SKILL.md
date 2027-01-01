---
name: ttrpg-cozyvtt-bridge
description: "Use for CozyVTT MCP calls: characters, maps, tokens, dice, combat, journals."
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [ttrpg, cozyvtt, bridge]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are synced from it by scripts/sync-skills.sh) -->

# TTRPG CozyVTT Bridge: MCP Tool Reference

## When to Use

Use for CozyVTT MCP calls: characters, maps, tokens, dice, combat, journals, documents.

The GM Bot talks to CozyVTT through Hermes' native MCP client, which launches the `cozyvtt-mcp` server (stdio). All CozyVTT tools are prefixed `mcp_cozyvtt_*` and are first-class Hermes tools.

Parameter names are the **exact** input names from the installed server (verified against v0.6.1+). CozyVTT rejects unknown or missing required parameters.

## Availability check: do this first

The MCP server **exits at startup if CozyVTT is unreachable or the credentials are wrong**. There is no partial mode: either every `mcp_cozyvtt_*` tool exists or none do.

- Tools missing from your toolset ⇒ CozyVTT or the bridge is down. Say so plainly and run narrative-only. **Never invent CozyVTT state.**
- After a CozyVTT restart, call `mcp_cozyvtt_campaign_get()` before trusting cached reads.

## GM operations: the standing rules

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

## Workflow

0. **Arrive oriented.** Read the recorded trail first: the ops thread, the handoff doc, `docs/status.md`, and the campaign's notes. Do not re-derive what is already written down.

1. **Health check.** `bash bridge/check-cozyvtt.sh`. A stale marker means the cached world snapshot stopped following live changes; call `mcp_cozyvtt_campaign_get()`.

2. **Orient.** `mcp_cozyvtt_campaign_get`, `mcp_cozyvtt_map_list`, `mcp_cozyvtt_character_list`, and the campaign's document list.

3. **Confirm content is present.** A fresh campaign has no characters, maps, or documents. Nothing to GM until content is imported. A live bridge does not imply adventure content is reachable.

4. **Drive state only through the documented tools.** Exact parameter names are in the tool references below. Read the character before patching it.

5. **Update character stats after every scene.** HP, conditions, and resources change during play; write them to the sheet before the next scene starts, using the running system's data paths. Never leave stale values on the actor.

6. **Verify writes against the world, not the cache.** A successful tool call is not proof; a failed read is not absence.

## MCP tool index

### Campaign & Orientation

- `mcp_cozyvtt_campaign_get()` — campaign identity, role, health, current map, capability evidence. **Start here.**

### Chat & Events

- `mcp_cozyvtt_chat_read(limit?, cursor?)` — read persisted campaign messages with opaque cursor pagination.
- `mcp_cozyvtt_events_poll(since?, limit?)` — read buffered campaign events and async write errors without consuming them. Use after WS writes.
- `mcp_cozyvtt_chat_send(content, type?)` — post one campaign chat message as narration (DM) or player dialogue (PLAYER).

### Dice

- `mcp_cozyvtt_dice_roll(expression, is_secret?, purpose?, character_name?)` — roll server-authoritative dice and publish the result. **A result that did not come back from a tool call is a fabricated result.** Never narrate a number the bridge did not return.

### Maps & Tokens

- `mcp_cozyvtt_map_list()` — list maps accessible in the configured campaign.
- `mcp_cozyvtt_map_switch(map_id)` — set the current campaign map (DM only).
- `mcp_cozyvtt_map_create(name, image_url, width, height, grid_size?, spirit_layer_url?)` — create a campaign map (DM only).
- `mcp_cozyvtt_map_delete(map_id)` — delete a campaign map and its tokens (DM only).
- `mcp_cozyvtt_token_add(map_id, name, image_url, x, y, character_id?, width?, height?, layer?, visible?, controlled_by?)` — create a manually configured token on a map (DM only).
- `mcp_cozyvtt_token_move(map_id, token_id, x, y)` — set an existing token's absolute position (DM or controlling player).
- `mcp_cozyvtt_token_hp_update(character_id, delta)` — apply signed HP delta to a character sheet through WS.
- `mcp_cozyvtt_token_delete(map_id, token_id)` — delete one token from a map (DM only).
- `mcp_cozyvtt_token_place_creature(creature_id, map_id, x, y)` — create a visible 1x1 token from a library template (DM only).

### Combat & Initiative

- `mcp_cozyvtt_initiative_read(refresh?)` — read initiative state without changing turn order.
- `mcp_cozyvtt_initiative_manage(action, token_id?, map_id?, value?, ordered_token_ids?, expression?, character_name?)` — modify combatants, initiative values, order, or combat lifecycle. Actions: `add`, `remove`, `roll`, `set`, `reorder`, `start`, `next`, `end`.

### Characters (Sheets)

- `mcp_cozyvtt_character_list()` — list the campaign roster to discover character IDs and assignments.
- `mcp_cozyvtt_character_get(character_id)` — read a full character sheet by ID, preserving unknown fields.
- `mcp_cozyvtt_character_validate(character_id)` — read upstream validation diagnostics for an owned character.
- `mcp_cozyvtt_character_create(name, data?, token_image_url?)` — create a character sheet and ensure it appears in the roster.
- `mcp_cozyvtt_character_update(character_id, data)` — patch an existing sheet while preserving unspecified fields (owner or DM).
- `mcp_cozyvtt_character_delete(character_id)` — delete a character sheet permanently (owner only).

### Creatures (Library)

- `mcp_cozyvtt_creature_search(search?, source?, cr?, limit?, offset?)` — search library templates for later placement with `token_place_creature`. `source`: `srd` (DND_5E only) or `custom`.

### Documents (Handouts, Journals)

- `mcp_cozyvtt_document_upload(file_path, scope?, campaign_id?, name?, description?, tags?)` — upload local PDF/txt/md as document asset.
- `mcp_cozyvtt_document_create(name, format, content, scope?, campaign_id?, description?)` — create txt/md document from inline content.
- `mcp_cozyvtt_document_list(scope?, campaign_id?, page?, limit?, search?)` — list document assets with filters.
- `mcp_cozyvtt_campaign_document_list()` — list native and shared documents visible in the campaign.
- `mcp_cozyvtt_document_read(document_id, etag?)` — read accessible document as text or local binary download.
- `mcp_cozyvtt_document_update(document_id, content)` — replace entire txt/md document content.
- `mcp_cozyvtt_document_share(document_id)` — link a shareable document into the campaign (DM only).
- `mcp_cozyvtt_document_unshare(document_id)` — remove one document share link from the campaign (DM only).
- `mcp_cozyvtt_document_delete(document_id)` — delete document asset and all share links (owner/DM/admin).

### Sessions

- `mcp_cozyvtt_session_manage(action, notes?, save_state?)` — start, pause, or end a campaign session (DM only).

## Dice rules (same as Foundry)

**A result that did not come back from a tool call is a fabricated result.** Never narrate a number the bridge did not return — not a roll, not a total, not "the die comes up 43." If a roll is called for, call `mcp_cozyvtt_dice_roll` and read the answer.

**The system rolls it, not you.** `mcp_cozyvtt_dice_roll(expression="1d100", character_name="Ghent", purpose="Alertness check")` runs the check through the game system's own roll entry point inside CozyVTT: the system reads the target off the sheet, applies the modifier to it, evaluates the dice, and posts its own card.

**Open by default.** The GM's rolls are the table's to see. `is_secret=true` is the exception, used only when seeing the number would settle a question the players are meant to keep open.

**Roll unprompted for the GM's side.** A good GM rolls things the players never asked about: an NPC's reaction, whether a guard notices, whether the weather turns, what happens offscreen while they argue. These are GM-owned rolls only; the player rolls their own character's checks and reports the number.

## Error handling

- A failed tool call: retry once after 2s, then report the failure plainly.
- All `mcp_cozyvtt_*` tools missing ⇒ bridge is down. Narrative-only mode, and tell the user the bridge is offline.
- Log all CozyVTT interactions to campaign memory.

## Campaign Memory Integration

CozyVTT is the source of truth for game state. Campaign memory (TencentDB) is the source of truth for narrative history.

Rule: on a conflict, **CozyVTT wins** for stats/state, **memory wins** for narrative details (NPC relationships, plot threads).

## References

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
