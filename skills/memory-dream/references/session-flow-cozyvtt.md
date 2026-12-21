---
name: ttrpg-cozyvtt-bridge-refs
description: "Reference files for CozyVTT MCP tools"
version: 0.1.0
author: Hermes Agent
license: MIT
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are synced from it by scripts/sync-skills.sh) -->

# CozyVTT MCP Tool Reference — Session Flow & Verification

## Session flow (worked sequences)

### Session start

```python
# 1. Orient
campaign = mcp_cozyvtt_campaign_get()
current_map = campaign.get("current_map")
chars = mcp_cozyvtt_character_list()
init = mcp_cozyvtt_initiative_read(refresh=True)

# 2. If opening at known location, read location card (worldengine)
# python3 -m worldengine status CAMPAIGN --location "Place"

# 3. Generate opener based on where party left off
# 4. Send opener via chat_send
mcp_cozyvtt_chat_send(content="The morgue's fluorescent lights hum...", type="DM")
```

### During play: skill check

```python
# Player: "I search the desk for clues"
# GM calls for Search check (target 30)
mcp_cozyvtt_dice_roll(
    expression="1d100",
    character_name="Agent Jouse",
    purpose="Search (30%) - searching the desk"
)
# Wait, then poll events
events = mcp_cozyvtt_events_poll(since=last_seq)
# Read result from dice.roll event
# Narrate outcome
```

### During play: NPC dialogue

```python
# 1. Read NPC dossier before voicing
dossier = mcp_cozyvtt_document_read(document_id="npc_dossier_id")

# 2. Voice NPC in narration (no bot-voice marker)
mcp_cozyvtt_chat_send(
    content='"Morning, Agent. What brings you to my morgue?" Dr. Ghent doesn\'t look up from her notes.',
    type="DM"
)
```

### Combat round

```python
# 1. Add combatants
mcp_cozyvtt_initiative_manage(action="add", token_id="player_tok", map_id="cur_map")
mcp_cozyvtt_initiative_manage(action="add", token_id="npc_tok", map_id="cur_map")

# 2. Start combat (system derives initiative from DEX)
mcp_cozyvtt_initiative_manage(action="start")

# 3. Loop turns
while combat_active:
    init = mcp_cozyvtt_initiative_read(refresh=True)
    current = init["state"]["combatants"][init["state"]["currentTurn"]]
    
    if current["isPlayer"]:
        # Player's turn: narrate options, call skill checks
        mcp_cozyvtt_dice_roll(expression="1d100", character_name="Agent Jouse", purpose="Firearms (30%)")
    else:
        # NPC's turn: GM rolls (secret if hidden info)
        mcp_cozyvtt_dice_roll(expression="1d100", is_secret=True, character_name="Creature", purpose="Unnatural attack")
    
    # Apply damage
    mcp_cozyvtt_token_hp_update(character_id="npc_char_id", delta=-6)
    
    # Next turn
    mcp_cozyvtt_initiative_manage(action="next")

# 4. End combat
mcp_cozyvtt_initiative_manage(action="end")
```

### Scene break

```python
# 1. Advance worldengine clock
# python3 -m worldengine tick CAMPAIGN --by 4h --label "Day 1, evening" --append-ledger

# 2. Read next location's card if moving
# python3 -m worldengine status CAMPAIGN --location "Next Place"

# 3. Switch map if needed
mcp_cozyvtt_map_switch(map_id="next_map")

# 4. Place tokens
mcp_cozyvtt_token_add(map_id="next_map", name="Agent Jouse", image_url="...", x=100, y=100, character_id="player_char")
mcp_cozyvtt_token_add(map_id="next_map", name="Sheriff Potter", image_url="...", x=200, y=100, character_id="npc_char")

# 5. Narrate transition
mcp_cozyvtt_chat_send(content="The drive to the sheriff's office takes twenty minutes...", type="DM")
```

---

## Verification rules

### Never trust a tool call receipt

A successful tool call is not proof the world changed. A failed read is not proof of absence.

### Verify writes against the world

```python
# After token_add
tokens = mcp_cozyvtt_character_list()  # or inspect VTT
# Confirm token appears

# After character_update
sheet = mcp_cozyvtt_character_get(character_id="...")
# Confirm patch applied

# After dice_roll
events = mcp_cozyvtt_events_poll(since=before_roll)
# Confirm roll result in dice.roll event
```

### Fresh reads after CozyVTT restart

After any CozyVTT restart, call `mcp_cozyvtt_campaign_get()` before trusting cached reads.

### Bridge down = narrative only

If all `mcp_cozyvtt_*` tools are missing, the bridge is down. Say so plainly and run narrative-only. Never fabricate a sheet, a roll, or a token position.

---

## Delta Green on CozyVTT: system data paths

The Delta Green game system package (`templates/cozyvtt/game-systems/delta-green.json`) defines:

### Character sheet sections

| Section | Key fields |
|---------|------------|
| Identity | name, player, service, role, profession, clearance |
| Attributes | str, con, dex, int, pow, cha (1-100, rollable) |
| Resources | hp (max: (con+str)/10), wp (max: pow/10), san (max: pow×5) |
| Bonds | table: bond, value (1-100), status |
| Motivations | table: motivation, description |
| Disorders | table: disorder, severity (1-10), notes |
| Skills | 37 percentile skills (Accounting 10% → Unnatural 1%) |
| Gear | table: item, notes |
| Weapons | table: weapon, skill, damage, range, ammo |
| Notes | long text |
| GM Notes | long text (GM only) |

### Computed fields (auto-calculated)

- `hp_max` = floor((CON + STR) / 10)
- `wp_max` = floor(POW / 10)
- `san_max` = POW × 5

### Initiative

`1d10 + DEX_tens` (tens digit of DEX)

### Conditions

Wounded, Incapacitated, Dying, Unconscious, Shocked, Frenzied, Stunned

### Character update paths (for character_update)

Patch inside `data` object:

```python
mcp_cozyvtt_character_update(character_id="...", data={
    "data": {
        "hp": { "value": 8 },
        "wp": { "value": 8 },
        "san": { "value": 70 },
        "skills": { "firearms": 40 },
        "conditions": ["Wounded"]
    }
})
```

### Creature template (for NPCs/monsters)

- Attributes: str, con, dex, int, pow (1-300)
- Skills: free-form table (Skill, Value, Roll)
- Attacks: table (Attack, Skill, Damage, Notes)
- Armor: Value (0-20) + Notes
- Traits: free-form list
- GM Notes (GM only)

---

## Reading adventure content

```python
# List campaign documents
docs = mcp_cozyvtt_campaign_document_list()

# Read a specific document (chapter, handout, NPC dossier)
doc = mcp_cozyvtt_document_read(document_id="doc123...")

# Search for content
docs = mcp_cozyvtt_document_list(search="Chapter 1", scope="CAMPAIGN")
```

**Read the actual page for the scene you are about to run, in full, before you narrate it — never run a scene from a summary file.**