---
name: ttrpg-cozyvtt-bridge-refs
description: "Reference files for CozyVTT MCP tools"
version: 0.1.0
author: Hermes Agent
license: MIT
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are synced from it by scripts/sync-skills.sh) -->

# CozyVTT MCP Tool Reference — Maps & Tokens

## map_list

List maps accessible in the configured campaign to choose a map ID and inspect dimensions.

```python
result = mcp_cozyvtt_map_list()
# Returns { "maps": [ { "id": "...", "name": "Benthic Morgue", "width": 2000, "height": 1500, "gridSize": 50, ... }, ... ] }
```

Use `map_switch` to activate one; listing does not switch maps or place tokens.

---

## map_switch

Set the current campaign map through REST, then notify via WS map.change (DM only).

```python
result = mcp_cozyvtt_map_switch(map_id="map123...")
# Returns { "persisted": true, "broadcast_pending": true, "broadcast": { ... } }
```

REST persistence and WS dispatch are separate: `persisted=true` does not prove clients received the change. A WS failure returns `ok=false` with `data.persisted=true`; do not replay or roll back the saved change.

---

## map_create

Create a campaign map using existing image assets (DM only).

```python
result = mcp_cozyvtt_map_create(
    name="Benthic Morgue",
    image_url="asset://maps/benthic-morgue.png",  # existing map image asset ID or URL
    width=40,   # grid squares
    height=30,
    grid_size=50,  # pixels per grid square
    spirit_layer_url="asset://maps/benthic-spirit.png"  # optional
)
```

Upstream checks image access and normalizes asset URLs. Newer servers require MAP image assets, cap width/height at 500 squares, and default grid sizes outside 10..500 to 50.

---

## map_delete

Delete a campaign map and its stored tokens and map state (DM only).

```python
result = mcp_cozyvtt_map_delete(map_id="map123...")
```

Upstream rejects deletion of the current map with HTTP 400. Use `token_delete` to remove only one token instead of the entire map. Destructive, no undo tool.

---

## token_add

Create a manually configured token on a campaign map (DM only).

```python
result = mcp_cozyvtt_token_add(
    map_id="map123...",
    name="Agent Jouse",
    image_url="https://.../token.png",
    x=1000.0,  # map units (grid squares * grid_size)
    y=750.0,
    character_id="char456...",  # optional: link existing sheet
    width=1,    # 1..10 grid squares
    height=1,
    layer="token",  # or "spirit"
    visible=True,
    controlled_by="user123..."  # optional
)
```

Position uses map units; upstream checks map bounds and layer. Width/height are integer sizes in 1..10. Newer servers require whole-square coordinates and clamp the token footprint.

**Returns:** `persisted=true, broadcast_confirmed=false` — inspect `events_poll` or the VTT for visibility.

---

## token_move

Set an existing token's absolute position through REST.

```python
result = mcp_cozyvtt_token_move(
    map_id="map123...",
    token_id="tok789...",
    x=1050.0,
    y=800.0
)
```

**Role requirement:** DM or the controlling player. SPECTATOR cannot move tokens.

**Returns:** `persisted=true, broadcast_confirmed=false` — REST updates do not automatically emit `map.changed`. Inspect `events_poll` or the VTT before assuming others saw the move.

---

## token_delete

Delete one token from a campaign map (DM only).

```python
result = mcp_cozyvtt_token_delete(map_id="map123...", token_id="tok789...")
```

Deletion removes the placed token, not its linked character sheet or HP. v1.5.0 also removes its combatants and repairs initiative order; do not send a second initiative write.

---

## token_place_creature

Create a visible 1x1 token from a library template's name and image (DM only).

```python
# First, search for a creature
creatures = mcp_cozyvtt_creature_search(search="ghoul", source="custom")

# Then place it
result = mcp_cozyvtt_token_place_creature(
    creature_id="creature123...",
    map_id="map123...",
    x=500.0,
    y=500.0
)
```

Reads the template and copies only name/image into a token: does not create a sheet or copy creature stats. Fails before creation if no usable image exists.

---

## Coordinates

All token/map coordinates are in **map units** (grid squares × grid_size). A 40×30 map with grid_size=50 has coordinate range x: 0..2000, y: 0..1500.

The CLI (`bridge/foundry/vtt.py`) accepts fractions (0.0–1.0) and converts to map units. The MCP tools require map units directly.

---

## Layer visibility

- `token` (default): normal token layer, visible to all
- `spirit`: hidden layer, visibility governed by role and fog of war

---

## Fog of war

CozyVTT has a fog of war system. Tokens on the `token` layer respect fog. The GM can reveal/hide fog via the VTT interface; the MCP bridge does not currently expose fog control tools.

---

## Delta Green map setup

For Delta Green on CozyVTT, typical maps:

| Location | Grid | Notes |
|----------|------|-------|
| Benthic Morgue | 40×30 | Indoor, rooms, corridors |
| Sheriff's Office | 30×20 | Small town building |
| Reservoir | 60×60 | Outdoor, water, dam |
| Malmstrom AFB | 80×60 | Military base, hangars |
| Water Treatment Plant | 50×40 | Industrial, tanks, pipes |
| Jacob Farm | 40×40 | Rural, barn, fields |

Token footprints: person = 1×1, vehicle = 2×3 or 3×4, large creature = 2×2 or 3×3.
