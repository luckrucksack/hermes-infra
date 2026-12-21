# MCP tools: scenes, tokens & state

Scene-info, token movement, conditions and the world cache refresh. There is no
create-scene and no create-token tool: a map must exist in Foundry first, with
its tokens placed; the GM can then read and move them.

## Tokens & conditions

```
mcp_foundry_apply_status_effect(tokenId="...", statusId="prone")
mcp_foundry_apply_status_effect(tokenId="...", statusId="prone", active=false)
mcp_foundry_move_token(tokenId="...", x=1200, y=800)
```

`statusId` is Foundry's condition id (lowercase: `prone`, `stunned`,
`blinded`), not a display label. `active=false` removes the condition.

## Scene info & world cache

```
mcp_foundry_get_scene_info()                 # active scene: name, id, active flag, dimensions, global light, darkness
mcp_foundry_get_scene_info(sceneId="...")
mcp_foundry_refresh_world_data()             # re-pull the world cache after a Foundry restart
```

`move_token` also takes an optional `sceneId`. After a Foundry restart, call
`refresh_world_data()` before trusting cached reads. `refresh_world_data`
timing out proves nothing — verify against the world (see
`verification-and-readers.md`).

## Reading a scene directly

`node bridge/foundry/read-world.cjs scene <id|name>` returns size, active flag, and
every token with x, y, hidden, and actor id. Convert pixel coordinates to grid
squares before describing positions.
