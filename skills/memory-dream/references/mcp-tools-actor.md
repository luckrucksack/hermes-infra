# MCP tools: actors

Actor tools and their exact parameters. Actor parameters are copied verbatim
from the installed server (`actorId`, not `actor_id`). Read the actor before
patching it. Companion: `mcp-tools-combat.md` (defeat = write the health field),
`system-and-data-paths.md` (this world's stat paths).

## Actors

```
mcp_foundry_search_actors(query="Moses", type="npc")
mcp_foundry_get_actor_details(actorId="...")
mcp_foundry_update_actor_attributes(actorId="...", patch={"attributes.hp.value": 15})
```

- `get_actor_details` returns type, level, current/max HP, AC, and ability
  scores. It does **not** return biography text or the item list.
- `patch` keys are **dot-paths relative to `actor.system`**: write
  `"attributes.hp.value"`, never `"system.attributes.hp.value"`. Values must be
  number, string, or boolean. Read the current shape with `get_actor_details`
  first.
- Items on an actor: `create_actor_item(actorId, source)`,
  `update_actor_item(actorId, itemId, patch)`, `delete_actor_item(actorId, itemId)`.

## Reading the full actor document

The patched `get_actor_details` reports HP, WP and SAN. Breaking point, skills
and embedded items still need the world reader:

```
node bridge/foundry/read-world.cjs actor <id|name>   # HP, WP, SAN, breaking point, every skill proficiency, embedded items
```

`read-actor.cjs` remains as an alias for the actor command.
