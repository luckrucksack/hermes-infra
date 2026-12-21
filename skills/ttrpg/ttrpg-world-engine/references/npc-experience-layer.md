# Authored-memory layer

The gap it fills: the world engine tracks what NPCs *do* (events, flags, freeze
states), but nothing tracked what they *experienced*, and nothing tracked what
happened at a *place*. An NPC who watched the player leave, or heard a rumor
through a deputy, carried no memory into the next scene — and a location the
players revisited held no record of the last visit. The GM re-authored both from
scratch every time.

The layer has two views over one body of authored experience:

- **by actor** — `experiences.jsonl`, what an NPC lived through.
- **by place** — `location_cards.jsonl`, what happened at a location.

## The experience log (by actor)

An append-only log per campaign: `campaigns/<id>/experiences.jsonl`, one JSON
object per line, in the shape of the `Experience` dataclass
(`worldengine/experience.py`). `ExperienceStore` reads it back — `load_for_npc`
for one NPC, `load_recent_for_actors` for the snapshot. It is a log, not mutable
state: never rewrite a line, append a correcting one.

## The loop

```
GM authors event  ->  engine fires it on tick  ->  experience auto-recorded
                                                          |
                            +-----------------------------+
                            |                             |
             actor's experience log           actor's `where` location card
                            |                             |
     status --npc-memory -> opener      status --location -> scene at that place
```

Recording is a side effect of authorship, not a separate step. Two triggers
write automatically:

- **`event add` fires** (`_fire` in `engine.py`) -> a `direct` experience for
  the event's actor, tagged with the event id, *and* a card entry at the
  actor's `where` location.
- **a `reaction` flag trips** (`set_flag`) -> a `hearsay` experience for the
  reacting NPC, tagged with the flag name.

`experience add` is the manual path for anything the two triggers miss (an NPC
witnessing something the GM narrated but never scheduled).

The GM never has to remember to "save a memory": authoring the event *is*
saving it. The card is the read path when the players come back.

## Location cards (by place)

`campaigns/<id>/location_cards.jsonl` holds one `LocationCard` per place: the
place name, last scene-break, last clock, and the events that happened there
(each carrying its actor, time, and the direct/hearsay mark).

- **Seeded at prep.** `location prep <campaign> "Place A" "Place B" ...` (or
  `--from-file`) creates an empty card for every location the published
  adventure names, so a card exists *before* the first visit. `location show`
  reads one; `status --location "<place>"` appends it to the snapshot.
- **Grown by play.** Every fired event with a `where` adds to that place's card
  automatically, same trigger as the experience log.
- **Feeds the ledger.** The offscreen ledger (`offscreen-ledger.md`) is the GM's
  running narrative of what NPCs do offscreen; the location card is the same
  events indexed by place. They are the same data viewed two ways — a returning
  visit reads the card, and the card's entries trace back to ledger blocks.

A self-correcting memory, not a warning: the GM cannot "forget" to save a
location's state, because the state is written by the act of authoring the event
that created it. Returning to a place is the retrieval trigger, and it cannot be
skipped without skipping the event that put anything there.

## Consequence levels

The record carries a `consequence` of `low` / `medium` / `high`, set by the
producer (semantic event -> high, owed event -> medium, otherwise low). It is a
ranking hint for the opener, not a gate. `status --npc-memory` prints a mark
for medium and high so the GM's eye lands on what matters first.

## What it deliberately does not do

- **No autonomous perception.** Nothing scans the played scene and decides what
a bystander saw. That was the rejected alternative — it needs a model call per
break (breaks rule 1: bookkeep, don't narrate), and it manufactures perception
the GM never authored. An experience exists only because the GM scheduled the
event or tripped the flag.
- **No retrieval scoring.** `status --npc-memory` returns the most recent N
(a cap, default 3), not a ranked top-N. There is no embedding index, no
relevance model. With a handful of experiences per NPC, recency is enough; if a
campaign ever piles up enough that recency lies, add a ranker *then*, not now.
- **No separate service.** It is a module in the same stdlib package, not a
second daemon or store. It reads the engine's clock and scene-break counter; it
does not own time.
