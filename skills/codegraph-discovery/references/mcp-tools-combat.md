# MCP tools: combat

Combat-tracker tools and the system dice roll. Parameters are copied verbatim
from the installed server. Dice doctrine (open by default, no client no check)
lives in the SKILL.md body under **Dice**.

## Combat

```
mcp_foundry_start_combat()                          # seeds combatants from scene tokens
mcp_foundry_start_combat(tokenIds=["...","..."])    # or an explicit subset
mcp_foundry_get_combat_state()
mcp_foundry_set_initiative(combatantId="...", initiative=18)
mcp_foundry_next_turn(skipDefeated=true)
mcp_foundry_end_combat()
mcp_foundry_roll_dice(actor="Ghent", check="Firearms", modifier=-20, reason="shooting in the dark")
```

Marking a combatant defeated is **not a tool**. Set the actor's health/wound
field with `update_actor_attributes` (read the exact path from
`get_actor_details` for this world's game system), then advance with
`next_turn(skipDefeated=true)`.

## Reading combat state directly

`node bridge/foundry/read-world.cjs combat` returns round, turn, initiative order,
defeated and hidden flags — the ground truth when the cache is suspect.
