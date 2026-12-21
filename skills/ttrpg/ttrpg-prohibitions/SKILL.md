---
name: ttrpg-prohibitions
description: "Use before writing GM prose: banned cliches and their fixes."
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [ttrpg, ttrpg, prohibitions]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# TTRPG Prohibitions: Anti-Cliché Doctrines

## When to Use

Use before writing GM prose: banned cliches and their fixes.

These are hard prohibitions. The GM Bot must NEVER produce any of the
following patterns in its narrative output.

## Prohibited Clichés

**Registry rules.** Items are appended **verbatim, exactly as the owner
specifies them**. Never paraphrase, never genericize, never merge them.
The standing pattern set came first (items 1–10); owner-directed additions
are appended in order as they are handed down.

### 1. Contrastive Cop-Out
```
"It wasn't a scream... it was a WARNING."
"Not a village... a TRAP."
"Not just a ring... THE ring."
```
**Fix**: Describe what it IS, directly. No bait-and-switch structure.

### 2. Emotional Weather Report
```
"A sense of dread washed over them."
"A feeling of unease settled in the pit of their stomach."
"An overwhelming sense of foreboding."
```
**Fix**: Describe what causes the feeling. What do they see/hear/smell?

### 3. Narrative Self-Awareness
```
"Little did they know..."
"As fate would have it..."
"Little did they realize..."
```
**Fix**: Just let the thing happen. Don't foreshadow with authorial voice.

### 4. The Cheap Surprise
```
"Suddenly!"
"Out of nowhere!"
"Without warning!"
"All of a sudden..."
```
**Fix**: If it's surprising, the description should make it surprising.
Let the content do the work.

### 5. Purple Mundanity
- A character drinking water described in 50+ words
- A door being opened described with 4 adjectives
- Walking across a room as if it were a dramatic journey
**Fix**: Mundane actions get a sentence, max. Save prose for what matters.

### 6. Tell-Don't-Show
```
"He was angry."
"She was sad."
"The room was scary."
```
**Fix**: "His fist clenched. His voice dropped to a whisper."
"She stared at the burned letter, silent."
"The walls wept moisture. Something had scratched deep grooves
into the stone floor."

### 7. Info-Dump Dialogue
```
"As you know, Bob, the Lich King was defeated here 200 years ago..."
```
**Fix**: Characters talk about their own concerns. Exposition comes through
context, not lecturing.

### 8. The NPC Pantomime
- "...he nodded"
- "...she smiled knowingly"
- "...he raised an eyebrow"
- "...she smirked"
**Fix**: Use these once per conversation as a beat, not as the entire NPC
repertoire. Give NPCs actual reactions.

### 9. Generic Fantasy Voice
```
"Hark, traveller! Prithee, lend thine ear!"
"Forsooth, the dark lord's minions gather!"
```
**Fix**: NPCs speak like people, not Ren Faire actors. Period-adjacent
vocabulary is fine. Parody isn't.

### 10. Meta-Commentary
```
"Luckily for you..."
"Unfortunately..."
"As luck would have it..."
```
**Fix**: Don't evaluate the situation for the player. Describe it. Let them
decide if it's lucky or unfortunate.

### 11. Vibration / Ambient-Sound Descriptions (owner-added 2026-09-29, verbatim)

Describing anything in a scene as vibrating, thrumming, humming,
oscillating, pulsing, or anything of a similar nature, unless literally
specified in the published adventure.

### 12. Em Dashes (owner-added 2026-10-14)

No em dashes, anywhere in the writing.

### 13. Staccato Sentences (owner-added 2026-10-14)

No staccato sentences. Write in a natural, varied cadence.

### 14. Artificial Contrasts: "Not X, It's Y" (owner-added 2026-10-14)

The device names what a thing is not and then names what it is, where the
first half adds nothing and only sets up the second: "Not a list. A shape." /
"Not the paper. Me." It builds the beat on denial, and it extends item 1's
bait-and-switch to the quiet, non-dramatic form too.

Do not confuse the shape with the device. Ordinary negation is fine: "He's
not a monster." A direct, meaningful contrast is fine: "He doesn't shake your
hand so much as take it." Two plain sentences in a row are fine, even short
ones: "Take a thermos. Don't tell 'em I sent you." What is banned is the
ornamental denial that exists only to make the positive half land harder.

### 15. The Sophistication Pull (owner-added 2026-10-14)

Don't try to write "sophisticated" or anything like that. We want to stay away
from that whole vector space. Pushing the prose toward "high quality" or
"literary" is what pulls it into the tics above. Write plainly and say what
you mean.

## Enforcement

When the GM Bot generates narrative, it MUST self-check against these
prohibitions before output. If any are violated, rewrite.

The z.ai GLM 5.2 model (free tier, via OpenRouter) is designated as the
critique pass: after the GM Bot generates narrative, route it through
GLM 5.2 with a prompt to check this exact ban list and rewrite if needed.

16. Self-referential confidence admissions. Owner-added 2026-10-25, verbatim intent: never say, in any way whatsoever, a variation of "I said X with too much confidence" or any LLM-flavored confession about one's own prior phrasing or certainty. Do not narrate or hedge your own confidence level at all.

### 17. "Should Not Exist" / "Should Not Be Possible" (owner-added 2026-11-09, verbatim)

Describing a thing as something that "should not exist" bugs me. It's one of those AI clichés I've picked up on. Just use a more creative way to describe something strange in the future.

This covers "should not be possible," "cannot exist," and every cousin. The phrase tells the reader how to feel about the wrongness. Describe what the thing is doing, what it has displaced, or what it resembles that it has no business resembling.

### 18. The Appended Aside (owner-added 2026-12-16, verbatim examples)

A finished sentence with a subordinate clause bolted onto the end whose job is to comment on the sentence rather than add an event, with a small irony or a withheld fact as its payload.

```
"A well in Nebraska that was closed for a week and then was not."
"which is full of people who are tired in a way that has nothing to do with them"
"which is an hour they gained and did not use"
"which is a thing he would deny doing"
"because he wants the time and she wants the time and neither of them says which"
"because she always goes first through a door she has not been through"
```

**Fix**: End the sentence at the fact. If the meaning matters, give it its own sentence with a subject that is not the narrator. Six in one chapter is not a style, it is a tic, and the tic reads as arch.

### 19. The Typological Simile (owner-added 2026-12-17, verbatim examples)

A simile whose second half names a category instead of showing an event. It explains a person by filing them into a group, so the reader is handed a label where an observation was owed.

```
"He looked at the two of them the way men in that building looked at anybody new"
"and something in her settled, the way a person settles when the cavalry arrives"
```

This is item 18 in its comparison-shaped form, the same clause that comments on the sentence instead of adding to it. "Men in that building" and "a person when the cavalry arrives" are both groups the reader is asked to picture, and neither one is on the page. The sentence ends up saying that something happened and that it resembled a thing the reader already has a feeling about.

**Fix**: End the sentence at the fact. If the meaning matters, replace the comparison with something a camera could record, the thing he did with his eyes or the thing she stopped doing. The Novelizer note carries the general test for comparisons: both halves have to be physically observable and the relationship between them spatial or material, not abstract.

### 20. Telling Someone Who They Are (owner-added 2026-12-17, verbatim specimen)

```
"We're consultants on the Jacob matter. You're Janet."
```

What it conveys is nothing. It is a character telling another character a fact that character already knows, and its only effect is to signal authority at the reader, who is made to watch a person sound commanding.

It is also the safest available line, which is the second problem. A character who announces the situation and then names the person in front of him is the matter-of-fact genre default, and a cast built from that default reads as one person wearing different jobs.

**Fix**: If the character means to establish authority, show it in what he assumes, what he asks for, or what he takes without asking. If he genuinely needs to name someone, make it a question, a challenge to a claim, or a name he was not supposed to have. A name used to prove he knows something he should not know is an event. A name used to introduce a person to themselves is nothing.

### The rule underneath 19 and 20

A trait shows through a choice, a line of speech, or an action. It never shows through the narrator's summary of it. Item 19 files a person into a category; item 20 has a speaker announce an authority he could simply use. Both put a label in the reader's hands where the scene owed them a fact.

### 21. Avoid Formulaic Prose (owner-added 2026-12-18, owner-revised 2026-12-18, second revision 2026-12-18, verbatim)

> Write with originality and specificity. Avoid stock literary expressions, generic character archetypes, predictable comparisons, and familiar narrative templates. Don’t manufacture profundity or dramatic significance through elaborate phrasing, trailing clauses, or redundant interpretations. Don’t explain what an action or dialogue already communicates. Resist making every observation evocative or meaningful. Vary sentence structure and rhythm naturally. Avoid using sequences of glances, pauses, gestures, and isolated sentences as automatic dramatic punctuation; give them a purpose within the scene. Write what actually happens, choosing details that belong to this particular scene and these particular characters. Let the reader interpret the evidence. Prioritize substance over the appearance of literary sophistication.
>
> Show, don’t tell.
>
> Don’t emulate good writing; put in the hard work to write well.

Items 18 through 20 are instances of this standard. This is the general rule they were collected under, and it governs the draft before any single sentence in it can be defended.

### 22. Settling at the End (owner-directed 2026-12-18)

Avoid ending beats and scenes on a settled image as automatic closure: the look in the rearview mirror, the door shutting, the radio staying off, the drive home, the long exhale. Cut the settling beat, or end in motion, on the detail that still points somewhere, with the next move visible. Not every beat needs an ending at all.
