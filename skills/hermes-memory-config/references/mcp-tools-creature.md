---
name: ttrpg-cozyvtt-bridge-refs
description: "Reference files for CozyVTT MCP tools"
version: 0.1.0
author: Hermes Agent
license: MIT
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are synced from it by scripts/sync-skills.sh) -->

# CozyVTT MCP Tool Reference — Creature Library

## creature_search

Search library templates for later placement with `token_place_creature`.

```python
result = mcp_cozyvtt_creature_search(
    search="ghoul",           # name/search filter
    source="custom",          # "srd" (DND_5E only) or "custom" or ""
    cr="1",                   # challenge rating filter (text, e.g. "1/2", "3")
    limit=20,                 # 1..100, capped at 100
    offset=0                  # skip results
)
```

**Source rules:**
- `srd` requires DND_5E campaign (Open5e provides D&D 5e content only)
- `custom` works across all systems
- Empty source searches both in DND_5E, custom otherwise
- v1.5.0 restricts creature library reads to the DM

**Returns:** List of creature templates with `id`, `name`, `imageUrl`/`tokenImageUrl`/`image`, and stats.

---

## token_place_creature

Create a visible 1x1 token from a library template's name and image (DM only).

```python
# 1. Search
creatures = mcp_cozyvtt_creature_search(search="deep one", source="custom")

# 2. Place
result = mcp_cozyvtt_token_place_creature(
    creature_id="creature123...",
    map_id="map123...",
    x=500.0,
    y=500.0
)
```

**Reads the template and copies only name/image into a token:** does not create a sheet or copy creature stats. Fails before creation if no usable image field exists (`imageUrl`, `tokenImageUrl`, or `image`).

**Use `token_add` for:** custom size, layer, controller, visibility, or a character link.

---

## Creature template structure

Creature templates in CozyVTT have:

```json
{
  "id": "creature123...",
  "name": "Deep One Hybrid",
  "imageUrl": "asset://creatures/deep-one.png",
  "tokenImageUrl": "asset://creatures/deep-one-token.png",
  "data": {
    "attributes": { "str": 60, "con": 50, "dex": 40, "int": 40, "pow": 50, "cha": 30 },
    "hp": { "value": 12, "max": 12 },
    "skills": { "alertness": 40, "stealth": 50, "swim": 60, "unarmed": 55 },
    "attacks": [
      { "name": "Claw", "skill": "unarmed", "damage": "1d6+1" },
      { "name": "Bite", "skill": "unarmed", "damage": "1d6" }
    ],
    "armor": { "value": 1, "notes": "Tough hide" },
    "traits": ["Amphibious", "Darkvision"]
  }
}
```

The Delta Green game system package includes a **creature template** section for NPCs/monsters with these fields.

---

## Delta Green creatures on CozyVTT

For Delta Green, common creature types:

| Creature | Source | Notes |
|----------|--------|-------|
| Deep One Hybrid | custom | Amphibious, claws, bite |
| Ghoul | custom | Claws, bite, paralysis |
| Mi-Go | custom | Flight, surgical tools |
| Shoggoth | custom | Massive, amorphous, acidic |
| Human Cultist | custom | Use character sheet instead |
| Federal Agent | custom | Use character sheet instead |

**For human NPCs (cultists, agents, police):** Create a character sheet via `character_create` instead of using the creature library. The creature library is for monsters/aliens with stat blocks that don't map to PC-style sheets.

---

## Creature library workflow

```python
# 1. Search for the creature type
results = mcp_cozyvtt_creature_search(search="deep one", source="custom", limit=10)

# 2. Pick the template ID
creature_id = results["creatures"][0]["id"]

# 3. Place on map
mcp_cozyvtt_token_place_creature(
    creature_id=creature_id,
    map_id="current_map",
    x=1000.0,
    y=500.0
)

# 4. If it needs custom stats or HP tracking, create a character sheet instead
mcp_cozyvtt_character_create(
    name="Deep One Hybrid",
    data={...},  # full stat block
    token_image_url="asset://creatures/deep-one.png"
)
# Then use token_add with character_id to link them
```

---

## Important notes

- **Creature library ≠ character roster.** `character_list` shows campaign PCs/NPCs with sheets. `creature_search` shows library templates for monsters.
- **No stats copied.** `token_place_creature` only copies name and image. HP, skills, attacks must be tracked separately (character sheet or GM notes).
- **DM only.** v1.5.0 restricts creature library reads and placement to DM.
- **Image required.** Template must have `imageUrl`, `tokenImageUrl`, or `image` field populated.
