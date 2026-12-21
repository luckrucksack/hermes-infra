---
name: ttrpg-cozyvtt-bridge-refs
description: "Reference files for CozyVTT MCP tools"
version: 0.1.0
author: Hermes Agent
license: MIT
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are synced from it by scripts/sync-skills.sh) -->

# CozyVTT MCP Tool Reference — Dice Rolling

## dice_roll

Roll server-authoritative dice and publish the result to the permitted audience.

```python
result = mcp_cozyvtt_dice_roll(
    expression="1d100",
    is_secret=False,      # false = public, true = secret to roller + DMs
    purpose="Firearms check (30%) - shooting at the creature",
    character_name="Agent Jouse"
)
# Returns { "sent": true, "confirmed": false, "status": "pending", "expression": "1d100", "secret": false, ... }
```

**Dispatch is not a business ACK.** The `status: "pending"` means the roll was sent to the server but not yet confirmed as processed. Read `events_poll` for results/system.error and inspect state before further action; never blindly resend.

---

## Dice rules (same as Foundry)

### A result that did not come back from a tool call is a fabricated result.

Never narrate a number the bridge did not return — not a roll, not a total, not "the die comes up 43." If a roll is called for, call `mcp_cozyvtt_dice_roll` and read the answer.

### The system rolls it, not you.

`mcp_cozyvtt_dice_roll(expression="1d100", character_name="Ghent", purpose="Alertness check")` runs the check through the game system's own roll entry point inside CozyVTT: the system reads the target off the sheet, applies the modifier to it, evaluates the dice, and posts its own card.

### Open by default.

The GM's rolls are the table's to see. `is_secret=true` is the exception, used only when seeing the number would settle a question the players are meant to keep open:

- **A trap or hazard.** Call for the roll openly, in front of them. If it springs, narrate the consequence. If it does not, stay silent and let them walk on. The roll is visible; the outcome is what stays hidden.
- **An NPC's lie or honesty.** That roll is secret, because the players reading the number settles the question the scene exists to ask.
- Anything else where the number *is* the answer is secret. Everything else is public.

When a roll is secret, the `purpose` says why in a few words, so the chat log explains itself later. A secret roll with no stated reason is a GM hiding a roll for no reason.

### Roll unprompted.

A good GM rolls things the players never asked about: an NPC's reaction, whether a guard notices, whether the weather turns, what happens offscreen while they argue. These are composed from the same sheets through the same tool — the system's own skills and attributes, resolved from the actor, not a hardcoded list of checks. A hazard with no actor of its own takes a bare formula (`mcp_cozyvtt_dice_roll(expression="1d100")`), still a real tool call.

### No client, no check.

A check needs a CozyVTT connection because that is where the system's code runs. With no connection the tool refuses and says the check did not happen — believe it. Do not narrate a result, do not "roll it yourself", and do not tell the players a number. Say the check could not be made.

---

## Throttling

The bridge enforces a **2.1-second minimum interval** between actual dice sends, retaining the older 30/minute policy. Newer servers allow higher rates but the bridge queues locally. This applies to `dice_roll` and any tool that emits dice (like `initiative_manage` with `action="roll"`).

---

## Expression syntax

CozyVTT's dice parser accepts standard notation:

| Expression | Meaning |
|------------|---------|
| `1d100` | Percentile (Delta Green, CoC) |
| `1d20+5` | D20 with modifier |
| `2d6` | Two six-siders, sum |
| `4d6kh3` | 4d6 keep highest 3 (D&D ability scores) |
| `1d10+2` | Initiative (DEX tens) |
| `1d6+1d8` | Damage roll |

Invalid syntax is reported asynchronously via `events_poll`.

---

## Delta Green / CoC specific

### Percentile skill checks

```python
mcp_cozyvtt_dice_roll(
    expression="1d100",
    character_name="Agent Jouse",
    purpose="Firearms (30%)"
)
# System: target = skill value (30), roll 1d100, succeed if roll <= target
# 100 always fails
# Doubles (11, 22, 33, 44, 55, 66, 77, 88, 99) = critical success/failure
```

### Initiative

```python
mcp_cozyvtt_dice_roll(
    expression="1d10+6",  # DEX 60 → tens digit = 6
    character_name="Agent Jouse",
    purpose="Initiative"
)
# Or let the system derive it via initiative_manage
```

### SAN loss

```python
# 1. SAN check (roll vs current SAN)
mcp_cozyvtt_dice_roll(
    expression="1d100",
    character_name="Agent Jouse",
    purpose="SAN check vs 75"
)
# 2. On failure, roll damage and apply to SAN
mcp_cozyvtt_token_hp_update(character_id="abc123...", delta=-4)  # 1d6 SAN loss
```

---

## Secret rolls

```python
# NPC lying
mcp_cozyvtt_dice_roll(
    expression="1d100",
    is_secret=True,
    character_name="Sheriff Potter",
    purpose="Persuade (40%) - lying about the water tests"
)
# Only the GM and the roller see the result
# Players see: "[Secret roll: Persuade - lying about the water tests]"
```

---

## Reading results

After `dice_roll`, poll for the result:

```python
# Wait a moment, then poll
events = mcp_cozyvtt_events_poll(since=last_seq, limit=50)
# Look for dice.roll events in the payload
for event in events.get("events", []):
    if event.get("type") == "dice.roll":
        result = event.get("payload", {})
        # result has: total, formula, rolls[], success?, critical?, etc.
```

The system's own card is posted to chat (public rolls) or sent privately (secret rolls). The bridge does not perform random generation or rules calculations.
