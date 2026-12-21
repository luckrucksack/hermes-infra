# Worked session flows

Two worked call sequences. These are examples of the standing rules in the
SKILL.md body, not replacements for them.

## Session flow

### Player says "I go see the blacksmith"

1. `mcp_foundry_search_actors(query="blacksmith")` to find the NPC
2. `mcp_foundry_get_actor_details(actorId)` for current stats and state
3. Check campaign memory (TencentDB) for prior interactions
4. Narrate the scene and NPC dialogue via the narrator skill
5. Significant NPC ⇒ look the sheet up (`mcp_foundry_search_journals` → `mcp_foundry_get_journal` on the NPC's dossier journal) and voice them from it

### Combat starts

1. `mcp_foundry_start_combat()` (seeds combatants from the scene)
2. `mcp_foundry_roll_dice(formula=...)` for initiative, then
   `set_initiative(combatantId, initiative)`
3. Narrate the opening
4. Each turn: `get_combat_state()` → tactics → `next_turn(skipDefeated=true)`
5. Damage/conditions: `update_actor_attributes` and
   `apply_status_effect(tokenId, statusId)`
6. Defeated: zero the actor's health field (see `mcp-tools-combat.md`)
