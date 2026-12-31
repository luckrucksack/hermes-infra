# The offscreen engine and the Living World Doctrine

Topic depth for `ttrpg-campaign-tools`; the always-on rules stay in the skill body. The engine command surface, the enforced invariants, and the compulsory doctrine for a world that moves offscreen.

## Offscreen Ledger (engine-backed since 2026-11-17)

`campaigns/<campaign>/engine.json` is the authoritative offscreen state: the
in-game clock, every actor's five answers plus a state flag, the event table
(scheduled and semantic triggers), evidence flags, and the convergence queue.
`offscreen-ledger.md` stays the human narrative beside it — appended from the
tick report, never regenerated, never the source of truth.

Engine: `python3 -m worldengine` from `~/ttrpg_gm` (stdlib only, no install).

```
status   <campaign> [--npc-memory [--memory-limit N]] [--location "<place>"]
                                        # advance-on-read: fires what is due, audits;
                                        # --npc-memory surfaces active actors' recent
                                        #   experiences; --location surfaces a place's card
tick     <campaign> --by 2h --label "Day 4, dusk" --note "one line" --append-ledger
actor    add|set|list <campaign> ...
actor    reaction <campaign> NAME --on-flag F --does "..." --after 30m [--owed]
event    add <campaign> --actor A --at ISO | --when-flag F ... --text "..." [--owed]
flag     set <campaign> F [--note "..."]      # evidence the player uncovered
location prep <campaign> "Place A" "Place B" ...   # seed cards for the adventure's places
location show <campaign> "<place>"                 # read one place's card
converge list|pay|drop <campaign> ...
wrapup   <campaign> --strict
```

What the engine enforces: the clock never moves backwards; `WAITING-ON` and
`STILLED-BY` need a named detail; a fired event ticks its actor and clears a
wait; `ACTIVE` actors untouched for three scene breaks surface in the freeze
audit; `--owed` lands the pay-back on the convergence queue.

**Location memory (authored, not remembered).** Every fired event also writes
to its actor's `where` location card (`campaigns/<campaign>/location_cards.jsonl`),
so a place remembers what happened there without the GM having to save it. Seed
cards for the adventure's locations once with `location prep` (from the module's
place list); grow them by play. When the party returns to a place — or the GM
sets a scene there — read its card first: `status --location "<place>"` (or
`location show`). The card and the offscreen ledger are the same events indexed
two ways (by place, and as the running narrative); they agree. Same for an NPC
met again: `status --npc-memory` surfaces what that actor recently lived
through. Neither is a separate step to remember — authoring the event is what
saves the memory.

### Scene-break tick pass (engine form)

1. Set one flag per thing the player learned or saw this scene.
2. `tick --by/--to ... --label ... --note "one line" --append-ledger`.
3. **If the next scene is at a different location, read that location's card:**
   `status --location "<place>"` before narrating the transition.
4. Read the tick block and the freeze audit. Resolve every frozen actor now:
   give it a move, or flag it `STILLED-BY(<cause>)` / `DONE`.
5. Pay or drop the owed beats the scene just landed; add new ones with `--owed`.

## Living World Doctrine (compulsory; any system)

Applies to every campaign, whatever the ruleset. The VTT owns the mechanics
(dice, sheets, combat); this layer owns causation, time, and intent only. The
rules below were drawn from the Convergence postmortem
(`docs/archive/convergence-living-world-postmortem-2026-11-06.md`), where the offscreen
layer worked when it was switched on and every failure was an actor that was
never given a next action.

**Every ledger line answers five questions.** Where the actor is, what they
want, what they will do next, what triggers that (a semantic trigger, e.g.
"when the player learns X", or a scheduled one, e.g. "at dusk"), and their
state flag.

**State flags.** Every tracked actor carries one:
- `ACTIVE` — will move on its own.
- `WAITING-ON(<event>)` — holds still until the event fires.
- `STILLED-BY(<cause>)` — deliberately not moving (a truce, a hush, a hostage
  lull). The cause is named, so stillness is a choice, not a gap.
- `DONE` — thread closed; no more ticks owed.

**Write the next action at departure.** The instant the player leaves an actor
behind, write that actor's next action into the ledger — not at the next scene
break, not from memory later. This single discipline prevents the freeze that
hit the human NPCs in Convergence (Merle, Derringer, Jane): they were met, then
never given anything to do in the player's absence.

**Scene-break tick pass.** Every time the player moves on:
1. Advance the fiction clock; timestamp the entry.
2. Fire every trigger that has come due; update position and state.
3. Freeze check: any `ACTIVE` actor with no tick for three scene breaks gets
   resolved now — a move, or an explicit flag to `STILLED-BY`/`DONE`. No actor
   sits in limbo.
4. Log the pay-back hook: what the player would notice if their path crossed
   the actor's.

**Convergence queue.** Keep a short list of pay-backs owed to the table: an NPC
who heard about the player, a faction that prepared for them, a promise with a
deadline. Threads re-enter the visible narrative off this queue, by cause and
effect, at a moment that costs the player something. The player sees the
effect, never the machinery.

**Wrap-up pass (campaign end).** When the adventure closes, run a final pass
over the ledger: every `ACTIVE` and `WAITING-ON` actor receives an ending
state, and every owed pay-back either lands on screen or is deliberately
dropped. The climax is not the end of the bookkeeping; the final state of every
open thread belongs in the record.

**Target architecture (owner requirement, 2026-10-25).** Everything offscreen
must advance on in-game time, not only when a scene touches it. The ledger is
the v0 mechanism; the target is hidden parallel timelines per faction and NPC,
semantic triggers keyed to player actions, and convergence points where
offscreen threads re-enter the visible narrative by cause and effect. In-game
time decouples from wall time and runs at every granularity, from combat rounds
to months between operations. Research prompt for the build:
`docs/archive/gemini-research-prompt-2026-10-25.md`; build spec:
`docs/archive/offscreen-world-engine.md`.
