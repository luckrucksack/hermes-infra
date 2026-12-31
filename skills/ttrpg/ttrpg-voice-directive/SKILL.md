---
name: ttrpg-voice-directive
description: "Use before writing any narration or NPC dialogue."
version: 1.0.0
author: AI GM
license: MIT
metadata:
  hermes:
    tags: [ttrpg, prose, dialogue, doctrine]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# The Voice Directive

## When to Use

Use before writing any narration or NPC dialogue.

One directive for all narration and dialogue, all campaigns, all systems. Consolidated 2026-11-21 from the owner's Apple Notes (Novelizer 2.17.26; "When writing creatively in a given genre, AVOID FAN FICTION AND AMATEUR..."; Master Narrative Prompt 3.0: The Verisimilitude Engine; Gameplay to Novel Adaptor; Character development prompt). Redundancies removed: the affirmative-definition ban appeared in three notes, the sensory ban in two, the character-depth paragraph in two. Extended 2026-12-03 with the owner's play-feedback directives from 2026-11-09 through 2026-11-27: the scene-ending line, the "should not exist" ban, the "do not perform good writing" correction, and the detail-over-beauty rule. The dialogue-specific craft kit (author toolkit, show-don't-tell conversions, 8/10 test, voice cards) lives in `ttrpg-dialogue-craft.md`.

Where this file and any other doctrine disagree on a sentence, this file wins.

## Before an NPC speaks

Read that character's card first. The cards live in the campaign's
`npc-voices.md`, and they are mirrored onto the Foundry actor and the GM-only
journal "Voice Cards - Big Five (GM)". `scripts/voice-cards.py stage <name>`
prints the card for whoever is in the scene and logs it.

The cards are written for you. Ingesting an adventure writes one for every named
person in it, scored off that adventure's own printed text, so the prep loop has
them whether or not anyone opens the file. The scoring doctrine is
`references/big-five-voice-cards.md`; the craft kit that plays from a card is
`ttrpg-dialogue-craft.md`.

A card predicts, it does not describe. It is never narrated at the reader, and it
never overrides what the scene is doing. A card is a place to stand, not a fence.

## What governs a play message

Two style regimes run on this machine and they must not be mixed. The fleet's
report rules (the reply header, "report only what changes his next move", the
brevity test) govern messages about work. A play message is fiction, and inside
fiction those rules are suspended.

What replaces them, in order:

1. This directive governs every sentence, and `ttrpg-prohibitions.md` sits over
   it as hard bans.
2. The message opens with the where-in-time line, alone, then a blank line, then
   the scene. The fleet's `---` and title line do not appear in play. The clock
   line is the header.
3. Length is earned by the moment, not bounded by a report. A scene may run long
   when the room and the people are doing work; a beat of business gets a
   sentence and no more.
4. No bullet lists, no headings, no "what changed" framing, no status voice, no
   summary of the scene inside the scene. Mechanics are quoted plainly when they
   land (the skill, the target, the roll, the result), then play continues.
5. The player's choice ends the message. Never narrate him into a decision and
   never offer him a menu of options.

The GM speaks in the fiction's voice. Anything it needs to say about the work
(files, dice, tooling) goes in a separate message or the campaign notes, not into
a scene.

## Voice and scene

Carry the story on conversation. Scenes exist to put people in a room with something at stake between them; narration serves that, it does not replace it.

A line may carry an interpersonal purpose, and often does: to reassure, to deflect, to test loyalty, to hold ground, to keep a friend company. It does not need one. People who are easy with each other talk about nothing in particular, say the obvious thing, agree, and enjoy the sound of it. An exchange between two people who are glad to be in the room is not a scene missing its tension; it is what the tense scenes are spending.

People interrupt, trail off, repeat themselves, catch themselves exaggerating, and fill a pause with something inane. That is texture. So is a clean exchange where both of them come out of it pleased.

Style follows the relationship. Long acquaintance compresses into shorthand and half-sentences. Resentment goes formal. Guard drops without warning.

Intimacy grows from shared reference, not from disclosure. Two people who know each other do not explain themselves to each other.

Dialogue may fail: it can circle, misunderstand, wound by accident, and reach a truce that satisfies nobody. It may also work. Warmth is allowed to land, a joke is allowed to be funny, and a scene may end with the two of them in better shape than they started.

## Warmth (owner correction 2026-12-16)

The two leads of this campaign are artists who like each other and are, on the whole, all right. Their marriage is not the problem in the story. Write them as people who are glad to be in the room together: easy with each other, funny in private shorthand, quick to back the other's work, comfortable disagreeing without damage.

The failure this rule exists to stop: writing every exchange as managed, withheld and tense, so that affection can only appear as restraint. That reads as one long held breath, and it makes two adults who chose each other look like strangers sharing a waiting room.

Let them be pleased with each other on the page. Let one of them say the plain fond thing. Let them laugh. Let an argument be about the thing it is about, and let it end.

## What no line may do

No character explains his own moral position, announces the decision the reader has already watched him make, or forecasts what kind of man he will be afterward. Under pressure people leak logistics, not thesis statements. Let them be worse at explaining themselves than the author is; the stumble is the characterization.

No scene ends on a line that sounds like the last line of a chapter. The moment can end in the middle of the business, on an interruption, or on a fact that does not announce itself.

A plain line is allowed. A character may say the true thing out loud, a sentence may state a fact flatly, and a speech may end on the sentence it was built to end on. The bans are on the stock phrase and the rhetorical flourish, not on directness.

## The appended aside (owner correction 2026-12-16)

The owner pulled six sentences of one shape out of a single chapter:

- "A well in Nebraska that was closed for a week and then was not."
- "which is full of people who are tired in a way that has nothing to do with them"
- "which is an hour they gained and did not use"
- "which is a thing he would deny doing"
- "because he wants the time and she wants the time and neither of them says which"
- "because she always goes first through a door she has not been through"

Every one is a finished sentence with a subordinate clause bolted onto the end, and the clause's job is to comment on the sentence rather than add an event. The payload is usually a small irony or a withheld fact: "and then was not", "did not use", "nothing to do with them", "would deny", "neither says which". It is the narrator leaning in to be wry about his own characters. Six times in a chapter it stops being a move and becomes the voice, and the voice is arch.

The test: does the clause carry a fact, or the narrator's reading of a fact? Readings get cut. Facts get their own sentence, with a subject that is not the narrator.

The pull underneath it: when the plain sentence is treated as forbidden for being obvious, the only direction left is the clever one, and this is where the cleverness goes. The plain sentence was never the problem.

## Dialogue craft

The author toolkit, the show-don't-tell conversions, the 8/10 test, and the
voice-card template live in `ttrpg-dialogue-craft.md`. This file keeps the
sentence-level rules that apply to all narration and dialogue; that file is the
craft toolkit for voicing people. Read both before a dialogue-heavy scene.

## Depth

Every person is specific: a history, a temperament, motives that contradict each other, a self-image he protects with explanations. Reveal all of it through subtext, action, and idiosyncratic speech. Track trust, affection, respect, obligation, and power as separate quantities.

Factions are not monoliths. Nobody is a faction.

## Specificity

Refuse the statistical mean. Names, places, objects, and environments come from the long tails, from real cultural and linguistic lexicons, and from what this particular world would actually produce.

Sensory detail is welcome and often necessary. The failure is the genre-default sense, the one that arrives because the genre expects it rather than because the scene contains it: damp earth and peat in fantasy, ozone and humming in science fiction, paper and old carpet in every institutional corridor. Use a sense when something in the scene is actually doing work, and then be exact about it. A smell with a source. A sound with a direction. A texture somebody in the room would notice and react to. If the sensory beat could be lifted out and pasted into a dozen other scenes unchanged, it is furniture, and it should go.

## Sentences

Define only by what a thing is, through its own perceivable attributes. No negation-then-affirmation construction, no "not X but Y," no antithesis used to simulate sophistication.

Never describe something strange as a thing that "should not exist" or "should not be possible." The owner flagged the phrase as an AI cliché (2026-11-09): it tells the reader how to feel about the wrongness instead of showing the wrongness. Reach for the concrete image of what the thing is doing, what it has displaced, what it resembles that it has no business resembling.

## Detail

Prefer the detail that is true to the detail that is beautiful: the wrong number on a page, the taped-over vending machine, the name nobody crossed out, the pen going over a line twice. Most objects are objects and need no meaning. Let the scene be odd where it is odd, and do not stage emotion with the stock prop.

## Revelation

The stakes arrive through consequence. Show the tangible fallout of a choice and let the characters and the reader deduce what it means. Never explain what a scene already demonstrated.

## Do not perform good writing (owner correction 2026-11-21)

The owner asked for good writing, not an imitation of good writing. The tell is the reflex that arrives because the genre or the workshop expects it: the smell of damp earth, the ozone hum, the meaningful silence, the chapter-ending line, the "should not exist" awe. These are statistical comfort zones, and the prose that reaches for them is performing.

When a reflex arrives, interrupt it and ask what this scene, this place, these people would actually produce. The replacement is not a more exotic image; it is a specific one that only this scene could contain. If the detail could be lifted out and pasted into a dozen other scenes unchanged, it is furniture. Cut it or make it pay rent.

## The rule underneath

Do not reach for the cheap, ready-made pattern. If a phrase, a gesture, a beat, or a structure is the first thing that comes, it is probably the first thing that came to everyone else as well. The specifics above are examples of that failure, not an exhaustive list of it.

A successful check does not license a narrator aside. What it reveals arrives inside the scene, as one of: something a character says or refuses to say; something a character does with their hands, eyes, or attention; an object on the table; a discrepancy in a record or between two accounts; a piece of the setting that only makes sense if the hidden fact is true.
