---
name: ttrpg-cozyvtt-bridge-refs
description: "Reference files for CozyVTT MCP tools"
version: 0.1.0
author: Hermes Agent
license: MIT
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are synced from it by scripts/sync-skills.sh) -->

# CozyVTT MCP Tool Reference — Combat & Initiative (CozyVTT)

## initiative_read

Read initiative state without changing turn order or advancing combat.

```python
result = mcp_cozyvtt_initiative_read(refresh=True)
# Returns { "state": { "combatants": [ { "tokenId": "...", "initiative": 18, "actorName": "..." }, ... ], "round": 1, "currentTurn": 0 }, "stale": false }
```

Use `initiative_manage` to modify combat and `events_poll` for broadcast history. By default, requests a new WS state and waits up to two seconds; timeout returns `state=null/stale=true`, not proof that combat is inactive.

---

## initiative_manage

Modify campaign combatants, initiative values, order, or combat lifecycle.

```python
# Add a token to combat
mcp_cozyvtt_initiative_manage(action="add", token_id="tok123", map_id="map456")

# Roll initiative for a token (DND_5E, PATHFINDER_2E, SHADOWRUN_6E only)
mcp_cozyvtt_initiative_manage(action="roll", token_id="tok123", map_id="map456", expression="1d20+2", character_name="Agent Jouse")

# Set manual initiative
mcp_cozyvtt_initiative_manage(action="set", token_id="tok123", map_id="map456", value=18)

# Reorder combatants
mcp_cozyvtt_initiative_manage(action="reorder", ordered_token_ids=["tok1", "tok2", "tok3"])

# Start combat
mcp_cozyvtt_initiative_manage(action="start")

# Next turn
mcp_cozyvtt_initiative_manage(action="next")

# End combat
mcp_cozyvtt_initiative_manage(action="end")

# Remove combatant
mcp_cozyvtt_initiative_manage(action="remove", token_id="tok123")
```

**Actions:** `add`, `remove`, `roll`, `set`, `reorder`, `start`, `next`, `end`

**System gates:** `roll` requires DND_5E, PATHFINDER_2E, or SHADOWRUN_6E. CoC7e (and Delta Green) use DEX ordering — use `add`/`start` or `set` instead.

**Returns:** `sent:true, confirmed:false, status:"pending"` — dispatch is not a business ACK. Read `events_poll` for results/system.error and inspect state before further action; never blindly resend.

---

## token_hp_update

Apply a signed HP delta to a character sheet through WS, not to a token ID.

```python
# Damage
mcp_cozyvtt_token_hp_update(character_id="abc123...", delta=-5)

# Heal
mcp_cozyvtt_token_hp_update(character_id="abc123...", delta=3)

# Zero requests no numerical change (can trigger effects)
mcp_cozyvtt_token_hp_update(character_id="abc123...", delta=0)
```

Upstream requires character ownership or DM authority and campaign assignment; its system-specific HP rules determine the result. Repeating applies the delta again and is not idempotent.

**Returns:** `sent:true, confirmed:false, status:"pending"` — read `events_poll` for results.

---

## Combat workflow (Delta Green on CozyVTT)

Delta Green uses percentile skills and doesn't roll initiative dice — initiative is `1d10 + DEX_tens` (tens digit of DEX). The CozyVTT system handles this automatically when you use `initiative_manage` with `action="add"` then `action="start"`.

### Running a combat round

```python
# 1. Ensure tokens are on the current map (token_add or token_place_creature)

# 2. Add combatants to initiative
mcp_cozyvtt_initiative_manage(action="add", token_id="player_token", map_id="current_map")
mcp_cozyvtt_initiative_manage(action="add", token_id="npc_token", map_id="current_map")

# 3. Start combat (system derives initiative from DEX)
mcp_cozyvtt_initiative_manage(action="start")

# 4. Read initiative order
init = mcp_cozyvtt_initiative_read(refresh=True)

# 5. For each turn in order:
#    - Player's turn: narrate options, call skill checks via dice_roll
#    - NPC's turn: GM rolls skill checks via dice_roll (secret if hidden info)
#    - Apply damage/healing via token_hp_update
#    - Advance: mcp_cozyvtt_initiative_manage(action="next")

# 6. End combat
mcp_cozyvtt_initiative_manage(action="end")
```

### Skill checks in combat

```python
# Player fires handgun
mcp_cozyvtt_dice_roll(
    expression="1d100",
    character_name="Agent Jouse",
    purpose="Firearms (30%) - shooting at the creature"
)
# System evaluates: target = skill value (30), roll 1d100, succeed if roll <= target
# Doubles (11, 22, 33...) are criticals

# NPC attacks
mcp_cozyvtt_dice_roll(
    expression="1d100",
    is_secret=True,
    character_name="Creature",
    purpose="Unnatural attack"
)
```

---

## Damage and conditions

Apply damage to HP:

```python
mcp_cozyvtt_token_hp_update(character_id="abc123...", delta=-6)
```

Conditions (Wounded, Incapacitated, Dying, Unconscious, Shocked, Frenzied, Stunned) are tracked on the character sheet in `data.conditions` array. Use `character_update` to add/remove conditions, or `token_hp_update` which may auto-apply conditions based on HP thresholds per the game system.

---

## CoC/Delta Green specific

For Call of Cthulhu 7e / Delta Green campaigns:

- **Initiative:** No dice roll. System orders by DEX (tens digit). Use `add` + `start` or manual `set`.
- **Skill rolls:** Percentile (1d100 vs skill). Roll under to succeed. 100 always fails. Doubles (11, 22...) are criticals.
- **SAN loss:** Separate roll (1d100 vs current SAN). On failure, roll damage dice (1d6, 1d10, etc.) and apply to SAN via `token_hp_update` with resource="san".
- **Lethality:** HP 0 → Dying condition. No fudging.

The game system package defines these mechanics; the bridge just executes the tools.
