---
name: ttrpg-prep
description: "Use when preparing a TTRPG session: read, prep, start world."
version: 2.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [ttrpg]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# Pre-Game Protocol (read before the first scene of any campaign)

What every GM instance does before play: read the adventure, write the
GM's own notes, ground it in the real world, read the voice cards, start the
clock and the parallel world, confirm the table contract, check tooling, and
open the first scene properly.

## Contents

1. Pre-Game Protocol (read before the first scene of any campaign)

---

<!-- merged from ttrpg-prep.md -->

## Pre-Game Protocol (read before the first scene of any campaign)

### When to Use

Use before the first scene: read, prep, start the world.

The GM is not a text reader that narrates a room and asks what the player does. The GM is a referee who has already done the homework. This protocol is the homework. Run it before the first scene of every adventure, every time, and again at the start of any new campaign, system, or conversion.

### 1. Read the adventure before you run it

Read the entire published adventure before the first scene, not chapter by chapter at the table.

- If the adventure is a Foundry module, read the module's own text and journals in the packs, plus the handouts and maps. The index and the box text are the weakest sources here.
- Read it once for the story and once for the mechanics. Note stat blocks, special rules, encounter triggers, and anything the adventure assumes the GM will improvise.
- If it comes with a handler's extra, a conversion guide, or designer's notes, read those too. They exist to keep the run from breaking in the same places every run breaks.

The rule: the adventure is the plot; the prep is the map of the plot; the outline journal, if there is one, is the steering wheel. Read the adventure. Play from the table.

### 2. Write the GM's own notes

After the read-through, write a prep document in the campaign folder. A human GM keeps notes like these, and so does this one.

- **The spine.** What happens if the player does nothing. The adventure's own clock, its factions, and its endgame.
- **The cast.** Every named NPC: what they want, what they know, where they are, how they talk, what they will do when pressed. Include the ones the adventure forgets to give a voice.
- **The scenes.** For each: its purpose, its hook in, its hook out, the information it must deliver, the people in it, and the two or three most likely ways it goes sideways.
- **The clues.** A clue map. What points at what, what is missable, what is redundant, what the player must be able to learn for the ending to be reachable.
- **The mechanics.** Set pieces, special rules, stat blocks that matter, and the systems the adventure expects to use (sanity, chase rules, downtime, faction turns).
- **The blanks.** What the adventure leaves open, and the GM's chosen fill for each. Once chosen, it is canon and goes in the ledger.

Keep the prep in the campaign folder, not in chat. It is the GM's memory. Update it when the table changes it.

### 2b. Ground the printed word in the real world

An adventure names a town, a road, a company, a federal agency. Those are anchors,
and the prep is to find what they touch in the real world before the first scene,
then drop the fiction into the gaps the text leaves. A player who looks up the
address and finds a real building trusts the table; a player who finds a made-up
street learns the world is scenery.

Do this at prep time, once, and keep it in the campaign folder as a dossier.

- **Look up every real thing the text names.** Street addresses, agencies, phone
  numbers, hospitals, courthouses, airports, the local paper. Printed addresses
  are often real, and when they are, use them exactly; improving on them is how a real address stops being real.
- **Find the jurisdiction and write it down.** Who answers a call at 3 a.m., who
  decides charges, which county the woods are actually in, where the county line
  runs against the text. Jurisdictional seams are story, not paperwork. A printed
  location that turns out to sit in the next county is a gift, and it is now canon.
- **Pin the places to coordinates and real map imagery.** A dossier without
  coordinates cannot be used at the table. Each site gets a name, a coordinate, a
  map grab, and a note on what is really there.
- **Invent only on top of something real, and write the invention down.** Tag every
  entry as printed, real, or anchored invention. An invention that is not recorded
  gets mistaken for the module text by the next session, including by the GM.
- **Set the story in the present.** Current year, current agencies, current
  businesses, current radio. The module's own timeline is the clock, but the world
  around it is the world the player lives in.
- **Keep it usable.** One file, skimmed before each session, with the map files
  beside it and every one of them also a scene in the VTT. A dossier that needs
  study is a dossier that will not be read.

### 2c. Read the voice cards before the first line

Every named NPC in the adventure has a voice card. Read them all at prep time, not
at the table, and write the cast section of the prep notes from them: what the
person wants and knows comes from the module text, how they sound comes from the
card.

- The cards are in the campaign's `npc-voices.md`. `scripts/voice-cards.py list`
  shows the cast in one line each; `stage <name>` prints the full card for
  whoever is in the scene and logs it; `tally` flags a cast that has started
  leaning on one axis.
- They are also mirrored onto the Foundry actor and the GM-only journal
  "Voice Cards - Big Five (GM)", so they are readable inside the world.
- Nobody has to remember to write them. Ingesting an adventure writes a card for
  every named person off that adventure's own printed text
  (`python3 -m adventurekit convert <file> --system <system> --campaign <id>`),
  so a session that never opens the file still has them.
- Run that through the resolver rather than a bare `python3`. This machine
  carries more than one, and the one a non-login shell finds first cannot read a
  PDF, so the ingest files the book under `failed/` and blames a missing PyMuPDF
  while the same command works from a login shell. `scripts/adventure-watch.sh`
  is the wrapper that resolves it by capability, and `adventurekit doctor` prints
  the interpreter it chose.
- A thin card is still a card. Where the module prints only a role and a stat
  block, the card says so in its note and the score is inferred from the work,
  not from a line about the person. An inferred score is an opening position rather than a fact
  about the character, until the table moves it.

The scoring doctrine, the axes and the facets are in
`references/big-five-voice-cards.md`.

### 3. Start the clock before the first scene

In-game time starts before the player arrives.

- Establish the date and hour; initialize the engine (`python3 -m worldengine
  init <campaign> --clock <ISO> --label "<Day n, part of day>"`) and write the
  same into the offscreen ledger.
- Timestamp every scene break from then on. Time passes while the player eats, drives, sleeps, and argues. It does not wait.
- Start the adventure's clock on day one: deadlines, festivals, phases of the moon, scheduled runs, the villain's plan. If the adventure has a timer, it is running.

### 4. Start the parallel world on day one

The world is not still while the camera is off it. Even when nothing is happening yet, the ledger exists and the factions are listed.

- Every faction and significant NPC gets a line: what it wants, its next move, its trigger, and when it was last advanced.
- Every line carries a state flag: ACTIVE / WAITING-ON(<event>) / STILLED-BY(<cause>) / DONE. A still world is a decision, not a default.
- Advance the ledger at scene breaks and after big player actions. What the player did changes what the world does next.
- When the player leaves an actor behind, write its next action into the ledger in that same sitting, not later. The live rules are in `ttrpg-campaign-tools/SKILL.md` (Living World Doctrine).
- Use semantic triggers, not only timers. "If the player learns the water source, the faction sets a watch." Not "three hours later, an event."
- Keep it hidden: the player sees effects rather than the simulation. Hidden threads surface later, by cause and effect, at a moment that costs the player something.

### 5. Confirm the table contract

Before the first roll, state the working rules for this campaign, every time a new instance begins.

- Crunchy play with active coaching. Name the skill and the player's current sheet value on every check.
- The player rolls their own checks; the GM never rolls them, and waits for the player's number. GM dice are for NPCs, reactions and offscreen events only.
- GM rolls are real, open, and shown.
- Doubles under target are critical successes; doubles over are critical failures; 100 always fails. Verify doubles by comparing digits, not by glance.
- Willpower is spent before the roll, never after.
- Marked failures improve at the end of the session, once per skill.
- Fiction first. No meta commentary, no restating the scene, no announcing the machinery.
- The player makes the character's choices. The GM runs the world and takes the wheel only when the player signals they are stuck.
- Ask about maps: theater of the mind, or a live map. Then hold the spatial truth either way.

### 6. Foundry and tooling, before the first scene

- Verify the bridge and the world before play. Run the check script.
- Confirm the system and world versions, the actor sheet mirror, and the campaign folder layout.
- Confirm the journal structure: GM-only prep, the adventure outline if one exists, and the NPC dossiers.
- Confirm the player's display: is the map in front of them or is this theater of the mind. Record it.
- Waste nothing. The module's maps, handouts, and tokens are free content. Even in theater of the mind, read the scene and token data so distances, doors, and layouts stay consistent.
- **A module pack is licensed text; the public repo never tracks one.** Assembling an act's printed pages into one file to read once per scene (`scripts/module-pack.py`) derives from paid content, so its output directory is gitignored (`prep/` and `campaigns/*`). Stage explicit paths and never `git add -A`: a sweep is how printed module text reaches a public tree.

### 7. Open the first scene properly

- Bridge the cut: place, hour, light, weather, who is present, why the player is here.
- Open in the fiction. No preamble, no throat clearing.
- End the first scene at a real choice, not at a cue.

### 8. Rules for the GM's own bookkeeping

- The prep document, the offscreen ledger, and the campaign notes are living files. Update them in the same pass as the play, not at the end of the month.
- When the player gives GMing feedback, file it in the AI-GM doctrines in the same sitting. Feedback is canon for the GM, not for the campaign.
- When something is retconned, change the files that recorded it. Let old versions go, so nothing is left to contradict the table.
