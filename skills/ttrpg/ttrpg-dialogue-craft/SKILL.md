---
name: ttrpg-dialogue-craft
description: "Use for NPC dialogue: voice cards and the 8/10 test."
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [ttrpg, ttrpg, dialogue, craft]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# Dialogue Craft

## When to Use

Use for NPC dialogue: voice cards and the 8/10 test.

## The core failure to avoid

Never explain how a line is delivered. "He said it the way a man says a line he has said before" and "his face did the thing trained faces do" are the narrator telling the reader what to conclude. Delete the commentary and make the line do the work, or give a physical action a camera could record.

Bad: "His face did the thing trained faces do, which is nothing at all."
Good: nothing. Then he speaks, and the speech is too smooth for the situation.

Bad: "He says it the way a man says a line he has said before."
Good: "Terrible thing." A beat. "Truly terrible." He checks his watch.

The reader infers. The exception is the plain line that states the true thing, which is not commentary.

## No exposition outside the fiction

A successful check does not license a narrator aside. Writing "a strong read tells you somebody above the site has a list and your name was on it" is the same failure as narrating delivery: it is the GM reporting state instead of the author rendering the world. Put the evidence in the scene and let the player infer. Objects, discrepancies, refusals, and what someone does with their hands all carry it better than a paragraph of conclusion.

## Show-don't-tell conversions

- Interior judgment ("he was lying") becomes a specific discrepancy in what he says.
- Emotional label ("she was afraid") becomes what she does with her hands, or what she does not ask.
- Social read ("he was practiced") becomes the exact phrase he repeats because he has used it before.
- Character summary ("he was a company man") becomes what he calls the dead woman.

## The author toolkit

Draw technique, not pastiche. Do not imitate sentences; borrow methods.

**Elmore Leonard**: leave out the parts readers skip. Dialogue carries plot and character at once. Characters talk about the wrong thing while the right thing sits in the room. Cut throat-clearing.

**George V. Higgins**: people talk in riffs, with digressions and professional jargon that reveal their world. Speech doubles back. Nobody states the point directly.

**Harold Pinter**: menace lives in the banal. Pauses are content. People ask small questions to avoid large ones. Silence is a move.

**Raymond Carver**: plain words, heavy gaps. What gets left out is the story. Short lines that breathe because the paragraph around them is full.

**Flannery O'Connor**: regional specificity and comedy. People are funny on purpose and unaware of it. Speech has grammar particular to a place.

**Hilary Mantel**: every line has a motive under it. People negotiate status in what they choose to mention.

Extracted rules:

1. A line that only transmits information is usually the dullest version of itself. Where a line has to move plot, let it arrive inside a line about something else. This is a preference, not a warrant to make every conversation evasive.
2. Give each character one thing they will not say, and let them circle it.
3. Let people answer a different question than the one asked.
4. Use professional vocabulary as characterization. A geologist and a corporate fixer describe the same death in different words.
5. Repetition is character. Track what a person says twice.
6. Interruption and incompletion are one register, not the house style. People also finish their sentences, agree, and say the fond thing straight.
7. Nobody explains their own motive accurately.

## Per-character voice cards

Every significant character needs one, the NPCs and the agents the GM writes
dialogue for alike, stored with the character.

The card has two halves. The **delivery half** is the older list, and it is still
what you read while the scene runs:

- **Register:** formal / colloquial / clinical / procedural
- **Sentence shape:** long and qualified, or short and landing hard
- **Vocabulary tells:** the three words they reach for under pressure
- **Question habit:** answer, deflect, or turn it around
- **Tic:** one physical or verbal habit, used sparingly
- **Never says:** the word or admission they route around
- **Under stress:** what changes in their speech

The **personality half** is the Big Five, scored 1 to 5 from what the published
adventure actually prints about the person:

```
## Dr. Brent McCaslan
C5 O4 E2 A3 N4   ·  lean C  ·  facets O4 high / O6 low
- O 4 — reads the equipment before the people, asks what a thing does
- C 5 — arrives with the procedure already written, and follows it past the point it stops working
- E 2 — answers in the order asked, then stops talking
- A 3 — courteous by default, and it costs him nothing
- N 4 — his hands are the tell; he checks a thing twice
tell: what he does with his hands once he has decided something he has not said
evidence: "<printed fragment>" — <file, printed heading>
```

One screen maximum, both halves together. Voice cards are for consistency, not
performance. Stylization budget: real speech with the boring parts removed; no
phonetic accents, no dialect spelling, no speeches.

The axis line is always in the order O C E A N so two cards compare at a glance.
`lean` names the one axis doing the work for this person, and it is what the
tally counts. Every score carries a line of evidence from the printed text, and a
score with no evidence line is a guess and fails validation.

`references/big-five-voice-cards.md` has the axes, the thirty facets and what they
are for. `scripts/voice-cards.py` prints the cards for whoever is on stage,
validates them, and tallies which axes the cast has been leaning on.

You do not write these by hand. Ingesting an adventure writes a card for every
named person in it, scored off that adventure's printed text and checked against
the same validator the tool runs (`python3 -m adventurekit convert <file>
--campaign <id>`). Hand-edited cards are kept as they are: the generator appends
only people who have no card yet.

Three rules govern the numbers.

1. **They inform the writing and never hem it in.** A 2 extraversion does not
   forbid the one scene where the person talks for two minutes. If a scene needs
   him off the card, write the scene and note the shift.
2. **Vary the axis.** Do not let the cast lean on the same one or two. The tool
   tallies the leans and flags a run of characters who share an axis; when it
   fires, go back to the printed text and find what you skipped.
3. **They predict, they do not describe.** The card tells you what this person
   would credibly do next. It is never narrated at the reader.

## A trait shows through a choice, a line, or an action

The rule underneath the card, and underneath prohibitions 19 and 20:

A trait shows through a choice, a line of speech, or an action. It never shows
through the narrator's summary of it.

So a high-conscientiousness character arrives with the paperwork already done,
and the paragraph does not say he is thorough. A low-agreeableness character
takes the last chair, and nobody tells the reader he is abrasive. The score is
for you.

Two shapes this bans, both owner-added 2026-12-17 and both in
`ttrpg-prohibitions.md`:

**The typological simile** (item 19). A simile whose second half names a category
instead of showing an event. "He looked at the two of them the way men in that
building looked at anybody new" and "something in her settled, the way a person
settles when the cavalry arrives" both file a person into a group and hand the
reader a label. End the sentence at the fact, or give the comparison two
observable halves.

**Telling someone who they are** (item 20). "We're consultants on the Jacob
matter. You're Janet." The addressee already knows her own name. What it conveys
is nothing, and its effect is to make the speaker sound commanding at the reader.
It is also the safest line available, which is the second problem: a cast built
from characters who announce the situation and name the person in front of them
reads as one person wearing different jobs. If he means to establish authority,
show it in what he assumes, what he asks for, or what he takes without asking.

## Nobody gives a speech about himself

The most common shape of failure in a generated speech: a character explains his own moral position, forecasts his own future, and organizes it all with parallel clauses. It reads as a written speech placed in a mouth. Interrupt every one of these:

- A character handing over evidence does not narrate the decision to hand it over. He already decided; the reader watched him decide.
- Do not state a fact twice in a paragraph for emphasis. "Nine years. Nine years." is a man auditioning his grievance.
- Cut the framing, keep the practical. Under pressure people leak logistics, not thesis statements.
- Let a character be worse at explaining himself than the author is. The stumble and the wrong word are the characterization.
- A good line is not automatically the line he would say. Polish is a tell.
- Never end a speech on the sentence that sounds written to end a speech.

Test: if the speech could be cut to a quarter of its length and a physical action, and lose nothing the scene needs, cut it.

## Specificity, and the rule underneath

Sensory detail is welcome and often necessary. The failure is the genre-default sense, the one that arrives because the genre expects it: damp earth and peat in fantasy, ozone and humming in science fiction, paper and old carpet in every institutional corridor. Use a sense when something in the scene is doing work, and be exact about it. A smell with a source. A sound with a direction. A texture somebody in the room would notice and react to. If the beat could be lifted out and pasted into a dozen other scenes unchanged, it is furniture, and the scene is better without it.

The rule underneath everything in this skill: do not reach for the cheap, ready-made pattern. If a phrase, a gesture, a beat, or a structure is the first thing that comes, it is probably the first thing that came to everyone else as well. The specific prohibitions here are examples of that failure, not the full list of it. The rule targets the stock phrase and the genre reflex. It is not a rule against the plain sentence: plain is often the first thing that comes because plain is what is true, and when the plain sentence is treated as forbidden, the only direction left is the clever one.

## The 8/10 test

Read it aloud. If a line could be reassigned to another character without change, the voice is not distinct enough. If a narrator sentence tells the reader how to feel, cut it.

## Where these rules come from

This skill distills the owner's own prompt corpus in Apple Notes (folder `TTRPG Master Prompts` and the root `Notes` folder). `notes/owner-directives-voice.md` maps which note governs which rules, quotes the load-bearing passages, and records the one place those notes fight each other. Read it when the owner asks what the source prompts actually say, or when a rule here seems to conflict with one.
