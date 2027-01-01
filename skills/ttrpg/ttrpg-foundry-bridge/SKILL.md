---
name: ttrpg-foundry-bridge
description: "Use for Foundry VTT MCP calls: actors, journals, combat."
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [ttrpg, ttrpg, foundry, bridge]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# TTRPG Foundry Bridge: MCP Tool Reference

## When to Use

Use for Foundry VTT MCP calls: actors, journals, combat.

> Operating the canvas itself (scenes, tokens, drawings, pings, chat) is its own
> skill: `ttrpg-vtt-table.md`. The MCP server has no scene or drawing tools, so
> the canvas runs through `bridge/foundry/vtt.py` and the ttrpg-gm-bridge module. Read
> that skill before putting anything on the screen.

The GM Bot talks to Foundry VTT through Hermes' native MCP client, which
launches `laurigates/foundryvtt-mcp`. All Foundry tools are prefixed
`mcp_foundry_*` and are first-class Hermes tools.

Parameter names are the **exact** input names from the installed server
(verified against v1.5.2). Foundry rejects unknown or missing required
parameters, so copy them verbatim: `actorId`, not `actor_id`.

## Availability check: do this first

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

## GM operations: the standing rules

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

## Workflow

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

## MCP tool index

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

## Reading adventure content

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

## Running a published module

Foundry is the table, not a reference library. Follow the written adventure
literally, add detail inside it, invent no characters, and use Foundry at every
junction where it does something real. Read the actual page for the scene you
are about to run, in full, before you narrate it — never run a scene from a
summary file. Full procedure (four-step open, during and after the scene, token
movement, invention policy) in `references/running-published-modules.md`.

## Dice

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

## Error handling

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

## Campaign Memory Integration

Foundry is the source of truth for game state. Campaign memory (TencentDB) is
the source of truth for narrative history.

Rule: on a conflict, **Foundry wins** for stats/state, **memory wins** for
narrative details (NPC relationships, plot threads).

## References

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
