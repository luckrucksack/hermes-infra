---
name: ttrpg-cozyvtt-bridge-refs
description: "Reference files for CozyVTT MCP tools"
version: 0.1.0
author: Hermes Agent
license: MIT
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are synced from it by scripts/sync-skills.sh) -->

# CozyVTT MCP Tool Reference — Character Tools

## character_list

List the campaign roster to discover character IDs and assignments.

```python
result = mcp_cozyvtt_character_list()
# Returns { "characters": [ { "id": "...", "name": "...", "gameSystem": "...", "campaignId": "..." }, ... ] }
```

Use `character_get` for one full sheet or `character_create` to add a sheet.

---

## character_get

Read a full character sheet by ID, preserving unknown fields.

```python
result = mcp_cozyvtt_character_get(character_id="abc123...")
# Returns the complete character object with nested data:
# {
#   "id": "...",
#   "name": "Agent Jouse",
#   "gameSystem": "DELTA_GREEN",
#   "data": {
#     "attributes": { "str": 50, "con": 50, "dex": 60, "int": 70, "pow": 60, "cha": 50 },
#     "hp": { "value": 10, "max": 14 },
#     "wp": { "value": 10, "max": 15 },
#     "san": { "value": 75, "max": 75 },
#     "skills": { "alertness": 70, "firearms": 30, ... },
#     "bonds": [...],
#     "motivations": [...],
#     "disorders": [...],
#     "gear": [...],
#     "weapons": [...]
#   },
#   "tokenImageUrl": "..."
# }
```

Use `character_list` to discover roster IDs and `character_update` to patch a sheet.

---

## character_update

Patch an existing sheet while preserving unspecified fields (owner or campaign DM).

```python
# First read the sheet
sheet = mcp_cozyvtt_character_get(character_id="abc123...")

# Then patch - only name/data/tokenImageUrl allowed at top level
result = mcp_cozyvtt_character_update(
    character_id="abc123...",
    data={
        "data": {
            "hp": { "value": 8 },  # nested data merges recursively
            "skills": { "firearms": 40 }
        }
    }
)
```

**Merge rules:** Nested data dictionaries merge recursively after a GET; arrays/scalars replace whole values and null is an explicit value, not deletion.

**Concurrency:** Updates are locked only within this process; concurrent browser saves may be lost outside this tool's GET-to-PUT window.

---

## character_create

Create a character sheet and ensure it appears in the current campaign roster.

```python
result = mcp_cozyvtt_character_create(
    name="Agent Torres",
    data={
        "attributes": { "str": 50, "con": 50, "dex": 50, "int": 60, "pow": 60, "cha": 50 },
        "skills": { "alertness": 40, "firearms": 30, "first_aid": 20 }
    },
    token_image_url="https://..."
)
# Returns { "character": { "id": "...", ... }, "assigned": true }
```

Campaign gameSystem determines the initial schema. Do not trust `character_validate` as a save gate.

---

## character_validate

Read upstream validation diagnostics for an owned character with a fixed gameSystem.

```python
result = mcp_cozyvtt_character_validate(character_id="abc123...")
# Returns { "isValid": true, "validation_reliable": false, "validation_note": "...", ... }
```

v1.4.0 ignores validation failures, so `isValid=true` does not prove validity. Always inspect upstream diagnostics.

---

## character_delete

Delete a character sheet permanently (owner only). DM authority alone does not grant deletion rights.

```python
result = mcp_cozyvtt_character_delete(character_id="abc123...")
```

This deletes the sheet itself, not just its campaign assignment. It has no undo tool and does not remove map tokens.
