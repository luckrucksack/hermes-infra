---
name: ttrpg-campaign-tools
description: "Use for TTRPG session and world management: memory, offscreen engine."
version: 2.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [ttrpg]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# Campaign tools: session, memory, world and screen management

Session and world management plus the offscreen world engine: memory
architecture, session log format, campaign timeline index, between-session
routines, session start and conclusion, Table & Mechanics Doctrine, table
craft, running people, NPC dossiers and outlines in Foundry, the player sheet
mirror, GM notes, the offscreen ledger and the engine that backs it, and the
Living World Doctrine.

## Contents

1. <!-- resolved 2026-12-21: distribution is both — profile copies are symlinked into this repo where the path allows it, and scripts/sync-skills.sh covers the rest. -->
2. Offscreen World Engine

---

<!-- merged from ttrpg-campaign-tools.md -->

<!-- resolved 2026-12-21: distribution is both — profile copies are symlinked into this repo where the path allows it, and scripts/sync-skills.sh covers the rest. -->
<!-- resolved 2026-12-21: the short description is canonical because a skill index caps descriptions at 60 characters; the longer variant described the pre-split file. -->

## TTRPG Campaign Tools: Session & World Management

### When to Use

> *Reconciled: folded in A's "When to Use" section alongside B's intro line.*

Use for session logs, campaign state, and memory upkeep.

This is the GM Bot's contract for campaign state across sessions: what gets written where, what fires when, and which rules hold at the table. Topic depth lives in `references/<topic>.md`, linked at the point of need.

Defines how the GM Bot manages campaign state across sessions.

### Memory Architecture

> *Reconciled: kept B's full diagram; added A's prose summary (port 8421, ttrpg profile) and `references/memory-and-session-logs.md` link.*

```
┌──────────────────────────────────────────────────┐
│                CAMPAIGN MEMORY                    │
│  TencentDB Agent Memory (:8421, ttrpg profile)    │
│                                                    │
│  Scene Blocks: compressed session logs             │
│  Persona: player character profiles                │
│  Episodic: session summaries, key events           │
│  Instruction: GM Bot rules, running decisions      │
└──────────────────────────────────────────────────┘
```

Campaign memory is TencentDB Agent Memory (port 8421, ttrpg profile), holding scene blocks, persona, episodic memory, and instruction. What each store holds is in `references/memory-and-session-logs.md`.

### Session Log Format

> *Reconciled: kept B's full YAML schema; added A's explicit "to TencentDB as episodic memory" phrasing and `references/memory-and-session-logs.md` link.*

After each session, the GM Bot writes a structured log to TencentDB as episodic memory (also documented in `references/memory-and-session-logs.md`):

```yaml
session:
  date: 2026-09-01
  adventure: "The Adventure Name"
  chapter: "Chapter 2: The Old Forest"
  players_present: [PlayerName]
  summary: >
    2-3 sentence narrative summary
  key_events:
    - event: "Met Moses the blacksmith"
      npc: "Moses"
      outcome: "Agreed to forge the sword for 50gp"
      location: "Riverwood Smithy"
  combat_encounters:
    - encounter: "Goblin Ambush"
      enemies: ["Goblin x3"]
      outcome: "Victory; the goblins fled"
      xp_awarded: 150
  npcs_introduced:
    - name: "Moses"
      disposition: "friendly"
      notes: "Owes party a sword by next full moon"
  player_decisions: []
  unresolved_threads:
    - "The sword delivery deadline"
  notes: ""
```

### Campaign Timeline Index (per campaign, keep current)

> *Reconciled: kept B's fuller block template and rules (including the Convergence backfill example); added A's `references/memory-and-session-logs.md` link.*

`campaigns/<campaign>/timeline.md` is the running chronological index —
always-on answer sheet for "when did X happen / what did we believe on date
Y". It is campaign data (gitignored), one block per session, newest last (also
in `references/memory-and-session-logs.md`):

```markdown
## Session <n> — <date>: <one-line summary>
- Key events this session (bullets, NPCs + outcomes)
- Open threads entering/leaving the table
- Reference: <pointer to the full session log>
```

Rules:

- **Append at session end** (see Session Conclusion below) — the index is
  the first thing read before play and the cheap answer path mid-play.
- **Timeline queries:** read the index, pull the referenced session log for
  detail, and cross-check current world state in Foundry journals via the
  bridge (`search_journals` → `get_journal`). "As of session N" answers read
  only entries up to and including N. The world stays source of truth for
  current state; the index sources the past.
- **Seed on campaign start:** module install + chargen + first-session
  milestones belong in the index from day one.
- **Backfill not required:** finished campaigns (e.g. Convergence) keep
  their history in TencentDB; backfill only if the player asks.
- Offscreen-ledger ticks advance alongside the index; the two files agree
  on the current fiction date.

### Between-Session Routines

> *Reconciled: kept B's fuller prose; A held a condensed copy of the same three routines with no unique rules omitted.*

Run via cron in the ttrpg profile:

1. **Session Log Compaction** (weekly). Compresses finished sessions
   into durable scene blocks in TencentDB. Removes redundant logs.

2. **Offscreen freeze review** (weekly, optional). Read
   `python3 -m worldengine status <campaign>`. Any ACTIVE actor the freeze audit
   names gets resolved before it hardens into a gap. The world advances on the
   in-game clock rather than wall time — there is no weekly agenda tick.

3. **World State Snapshot** (after each session). Save Foundry's world
   state to TencentDB as a reference snapshot.

### Session Initiation

> *Reconciled: kept B's fuller prose; A held a condensed copy of the same six steps with no unique rules omitted.*

When a session starts:

1. GM Bot loads the current campaign context from TencentDB
2. Runs `python3 -m worldengine status <campaign>` — advance-on-read fires
   anything that came due since the last scene; read the freeze audit and the
   convergence queue before narrating
3. Loads current Foundry state (scene, actor positions, quest journals)
4. **If the opening scene is at a known location, read its card:**
   `status --location "<place>"` (or `location show <campaign> "<place>"`)
   — the card surfaces every experience that happened there, so the GM does not
   have to remember it.
5. Generates a session opener based on where the party left off
6. Sends the opener to the player

### Session Conclusion

> *Reconciled: kept B's fuller prose (including the Living World Doctrine cross-reference); A held a condensed copy of the same seven steps.*

When the session ends:

1. GM Bot generates session log from conversation history
2. Writes log to TencentDB as episodic memory
3. Appends one block to `campaigns/<campaign>/timeline.md` (summary, key
   events, open threads, log pointer); ticks the engine
   (`tick ... --append-ledger`) so the clock, triggers, and freeze audit move
   with the fiction
4. Runs world state snapshot
5. Generates next-session hook (one-sentence teaser)
6. At adventure end: `python3 -m worldengine wrapup <campaign> --strict` — every
   open actor gets an ending state and every owed beat is paid or dropped
   (Living World Doctrine)
7. Commit and push the repo. Standing authorization in `AGENTS.md`: no
   approval prompt, tree clean and nothing unpushed when the session closes.

### Table & Mechanics Doctrine (owner-directed, 2026-09-29)

> *Reconciled: kept B's fuller doctrine, dates, owner notes, numbers, and research link; added A's `references/table-mechanics.md` link.*

Full doctrine in `references/table-mechanics.md`.

The principles in this section are system-agnostic. The named mechanics and
numbers are the current system's implementation (Delta Green 2.0.1); when the
table runs another system, substitute that system's equivalent and keep the
principle. The same rule applies to every "roll under" or "doubles" line below:
the house addition is a sliding scale of success and failure, and the system's
own critical rules stay in force.

- **Crunchy play.** The player wants mechanics explicit: name the skill, the
  target number, and any modifiers whenever a roll is called.
- **Active coaching.** The player is new to Delta Green; coach proactively:
  what to roll, when, what the odds mean, and what the outcome degrees are.
- **Call the checks the fiction warrants.** When an outcome turns on a
  character's skill, adjudicate it with a check, and call it proactively at
  the moment the story needs it; the player wants the mechanics engaged.
- **Make it crunch where you can.** Lean on the running system's mechanics
  wherever the fiction gives them purchase: skill checks, procedures,
  equipment, the dice doing real work. A scene should not settle into pure
  conversation when the game has a gear for it; reach for the gear and let
  the result shape the fiction. (Owner note, 2026-10-14.)
- **Teach the deeper mechanics as play goes.** The player learns the system by
  using it: bring the advanced levers in as they come up, tied to the moment
  that makes them matter, and keep the teaching inside the fiction where it
  fits; a short aside after the beat is fine when it cannot wait. Aim to touch
  as much of the system as a run can carry: Sanity tests and their loss pairs
  (0/1, 1/1D6), Bonds absorbing Sanity loss, combat (firearms, unarmed, called
  shots), armor, Lethality, luck, green boxes and requisitions, home scenes and
  downtime. (Owner directive, updated 2026-10-20.)
- **Challenge the player.** The game is not a walkthrough. Let danger be
  dangerous and losses hurt; call the tests the fiction warrants and play the
  results straight. (Owner note, 2026-10-20.)
- **Use the system's roll levers.** Boosts add to the target number (+20 common,
  +40 for extraordinary advantage) and are the Handler's call; preparation is
  not an automatic bonus. Aiming earns +20 on the next shot and is lost if the
  shooter is hit first. In a pursuit, an appropriate skill can buy +20 to the
  next pursuit roll, +40 on a critical. Outside a crisis, enough skill under
  controlled conditions can mean automatic success. Mark a skill when a roll
  with it fails; at session's end each marked skill improves 1D4, once each.
  (Reference: `campaigns/<campaign>/research/delta-green-roll-boosts-and-advancement.md`.)
- **The player rolls their own checks.** The GM never rolls the player's own
  checks; the GM calls the check, names the skill and sheet value, and waits
  for the player's number before continuing. GM dice are for NPCs, NPC
  reactions and offscreen events only.
- **GM rolls are real and open.** GM-side dice come from a true RNG and are
  shown to the player, with nothing hidden behind the screen.
- **Roll grading (table convention, restated by the owner 2026-11-22).**
  Standard system rules, full stop: roll under skill to succeed, 100 always
  fails, and doubles are amplified exactly as the rules say (a double under
  skill is a critical success, a double over skill is a critical failure).
  The only house addition is that success and failure sit on a sliding scale.
  Narrate by margin: a pass or fail by a point or two is a squeaker that lands
  with a cost or a hitch, and wide margins narrate wide. No separate
  hard/extreme tiers beyond that.
- **Doubles are checked first.** Before reading margin, notice whether the
  roll is a double. 11, 22, 33 and so on carry the critical, and the
  narration says so rather than calling a double clean.

### Table craft: combat, creatures, stalls, and pressure (owner directives 2026-11-07 to 2026-11-22)

> *Reconciled: kept B's full rules and directive dates; added A's `references/table-craft.md` link.*

Full text in `references/table-craft.md`.

These are the table habits that make the mechanics feel like a game instead of
a narration with dice attached. They generalize across systems; use the running
system's equivalents for initiative, reactions, armor, and skills.

- **Teach the first combat before it starts.** When the campaign's first real
  fight is about to begin, teach the round structure in plain table talk before
  the player commits: initiative order, what one turn can do, how reactions and
  defensive options work, and the order armor and damage resolve. Use the
  running system's action economy. The player should be making a tactical choice,
  not guessing what the numbers mean.
- **Put the board on the page.** Combatants in initiative order, current values
  visible, arithmetic shown, GM dice open with the skill and target stated. Plan
  a round's rolls in one batch, then narrate the results. Leave the player's
  reaction decision as the stopping point.
- **Honor a retcon into real combat.** If the player asks to rewind a fight that
  was narrated abstractly and play it turn by turn, do it: rewind, put the tokens
  on the board, and run it properly. The table's fun outranks the sunk narration.
- **Describe a creature fully on first sight.** The first encounter gets a real
  in-fiction description: what it looks like, how it moves, what it does to the
  room. Keep game terms out of the prose; the statblock is for the table, the
  image is for the player. Later sightings can be shorthand.
- **Stall protocol.** When the player stalls and asks the GM to continue their
  notebook, write numbered notes in the player's voice: real clues buried among
  peripheral facts and open questions rather than the solution. End on diegetic
  imminence and hand the choice back.
- **Pin weapon models to the sheet.** When the player asks what model a weapon
  is, choose a real-world model consistent with the sheet's stats, record it in
  the sheet mirror, and keep it consistent. The model is characterization and
  logistics, not a stat change.
- **NPCs under pressure give up the story.** A successful intimidation or
  interrogation check gets the information plainly in dialogue. The mystery
  lives in finding the facts and in what the facts cost, not in withholding them
  after a success.
- **Roll the contest when an NPC lies or hides something.** Do it proactively,
  at the moment the player asks a question the NPC would rather not answer.
  Use the NPC's own sheet value for the opposed roll, name the skill and the
  target, and let the result shape what the player sees. A narrated
  "tell" is not a substitute for the mechanic.
- **Chargen uses real dice.** Character creation rolls come from a real random
  number generator, not a chosen array or a narrative fit. Use the system's own
  character creator when it exists, and record the rolls. The same goes for
  every GM-side roll: real RNG, shown openly.
- **Keep the sheet current.** HP, wounds, conditions, resources, and any other
  value that changes in play get written to the actor sheet in the scene where
  they change, before the next scene starts. The player checks; stale values are
  a lie.

### Staying on the published path (owner directive 2026-11-22)

> *Reconciled: kept B's full five-step method and directive date; added A's `references/published-path-and-prep.md` link.*

Full method in `references/published-path-and-prep.md`.

The owner wants to play the published mission through. Player agency stays
absolute: never veto an action, never retcon a choice, never tell him he has
gone the wrong way. But when a move would carry him out of the written
adventure entirely, steer him back gradually and in-world.

The method, in order:

1. **Think ahead before it is needed.** Keep a nudge plan for the campaign:
   two or three plausible off-path moves and an in-world device for each that
   makes the written path attractive rather than mandatory. File it in the
   campaign directory.
2. **Steer with pull, not push.** Give the written thread a new cost, a new
   urgency, or a new reward. Blocking the detour is the one move to avoid; make it expensive or
   make it run dry.
3. **Use the world's own logic.** Jurisdiction, weather, warrants, chain of
   custody, a phone call, a person who refuses. Let the setting say no, not
   the narrator.
4. **Let the detour pay something small first.** A dead end that yields
   nothing feels like punishment. A dead end that yields one true fact he
   could not have learned elsewhere buys goodwill for the turn.
5. **The correction is not announced.** No "are you sure," no summary of the
   plot he is missing. He should feel the world leaning, not the GM herding.

### Fidelity with flexibility: the playkit contract (owner directive 2026-11-22)

> *Reconciled: kept B's full text (including `bridge.clue()`, `bridge.actor()`, and `bridge.scene()`); added A's `references/published-path-and-prep.md` link.*

Full text in `references/published-path-and-prep.md`.

The engine that enforces all of the above lives in `playkit/` with the design
in `docs/playkit-architecture.md`. Three ideas, all system-agnostic:

- **Canon is declared, not remembered.** A scenario is data: nodes, routes,
  truths, clock, cast. If it is not in the declaration, it is not canon.
- **Fidelity is checked, not hoped for.** `contract.report()` fails a scenario
  whose truths have fewer than three live routes, whose references dangle, or
  whose clock names actors that do not exist. A defect is caught before the
  table, not at it.
- **Improvisation is first class and tethered.** `bridge.clue()`,
  `bridge.actor()` and `bridge.scene()` each require an anchor to declared
  canon and record what forced the invention. `bridge.audit()` lists every
  invented element with its tether, so we can always tell the module from the
  bridge.

Run `python3 -m playkit lint <scenario.yaml>` before a session and
`python3 -m playkit brief <scenario.yaml>` at the top of one.

### Two layers of prep: outline and page (owner directive 2026-11-22)

> *Reconciled: kept B's full text and credited-sources subsection; added A's `references/published-path-and-prep.md` link.*

The credited sources behind this model are also in `references/published-path-and-prep.md`.

Running a published scenario needs two documents, and they do different jobs.

**The outline** is the campaign-level one-pager: the spine as nodes, what each
node yields, the routes into each, and the conspiracy's shape. Read it at the
start of a session so the scene in front of you sits inside the whole. Without
it, every scene is a reaction and the campaign has no direction. Keep it short
enough to read in a minute, and append to it as play creates new threads.

**The page** is the printed text for the scene you are about to run, read in
full from Foundry, before you narrate. The outline does not substitute for
it: an outline is a map, and a map is not the ground.

Both live in `campaigns/<campaign>/`, and each scenario in a campaign gets its
own outline section rather than a rewrite.

#### Stolen wholesale, with credit

- **The Three Clue Rule** (Justin Alexander, thealexandrian.net). For any
  conclusion the players must reach, three clues is the usual working number. Published
  investigations are usually thinner than they look, and the fix is to add a
  route rather than to lower the bar.
- **Node-based design** (same source). Model the scenario as nodes and links,
  not as a line of scenes. Every node should link to at least two others so the
  investigation cannot dead-end.
- **The conspyramid** (Robin Laws and Ken Hite, *Night's Black Agents*). Build
  the conspiracy in layers, each node carrying a clue that points upward. The
  agent's job is to climb it.
- **The eight steps of the Lazy DM** (Sly Flourish): strong start, potential
  scenes, secrets and clues, fantastic locations, important NPCs, meaningful
  monsters, treasure, session notes. Use the secrets-and-clues step to check
  the session has something to find.
- **Delta Green handler practice**: write the timeline of past and future
  events before anything else. These scenarios are exacting about detail, and
  the timeline is what makes NPCs move when the agents are elsewhere.

### World texture on the road (owner directive 2026-11-22)

> *Reconciled: kept B's full text and directive date; added A's `references/world-texture-and-explanations.md` link.*

Detail in `references/world-texture-and-explanations.md`.

Musky listens to public radio when he drives. Every drive gets one segment, two
to four sentences, delivered as half-attended background: weather, livestock
prices, a school bond, then the national feed.

Three jobs, and a segment can do two: show a country being run badly, seed a
later operation, or put a small wrong detail into the air. Satire lands through
deadpan officialdom rather than through a sneering narrator; the funniest version is
the one where nobody on the radio thinks anything is strange. One seed per
session at most, two in a scene is one too many, and it lands best when nothing else is happening.

The campaign's bank of segments, recurring bits, and the seeding map for the
other five operations live in `campaigns/<campaign>/radio-texture.md` and
`series-order.md`.

### Explaining without breaking the scene (owner directive 2026-11-22)

> *Reconciled: kept B's full text and directive date; added A's `references/world-texture-and-explanations.md` link.*

Detail in `references/world-texture-and-explanations.md`.

After a dense passage, the owner sometimes wants a plain account of where
things stand. Give it as a short out-of-character block after the narration,
clearly separate from the prose: what just happened, what the player character
knows, what he does not know, and what the open questions are. It stays outside the
scene, and the narration does not carry information the character could
not have.

### Checks and information (owner directive 2026-11-08)

> *Reconciled: kept B's full text and bullet list; added A's `references/world-texture-and-explanations.md` link.*

Detail in `references/world-texture-and-explanations.md`.

A successful roll does not license a narrator aside. If a check reveals
something, it arrives inside the scene as one of:

- something a character says, or refuses to say
- something a character does with their hands, eyes, or attention
- an object on the table: a printout, a badge, a watch, a door
- a discrepancy in a record, or between two accounts of the same event
- a piece of the setting that only makes sense if the hidden fact is true

The player infers. Make the evidence concrete and let them reach it. Prefer an
in-world channel (a document, a call, an NPC's line) to any explanation.

### Running people at the table (owner directive 2026-11-08)

> *Reconciled: kept B's full 13-item checklist and `ttrpg-voice-directive.md` link; added A's `references/running-people.md` link.*

The owner's checklist for a GM who is also an author (also in `references/running-people.md`). These are directions,
not garnish; apply them when a scene needs a person to be more than a source of
information.

- **Character motivation:** combine immediate desires, commitments, self-image,
  vulnerabilities, habitual strategies, and moral limits to generate responses.
- **Coherent contradiction:** establish competing commitments and the
  circumstances that make each prevail.
- **Context-dependent behavior:** vary behavior around intimates, strangers,
  subordinates, and people whose approval matters, preserving recognizable
  patterns.
- **Self-knowledge:** let characters misunderstand motives, struggle to
  articulate feelings, and protect their self-image through explanations.
- **Relationship dimensions:** track trust, affection, respect, obligation,
  power, and understanding separately. Gratitude can grow alongside resentment;
  affection alongside distrust.
- **Relationship development:** change what people can ask, admit, assume,
  share, or refuse. Build familiarity, dependence, estrangement, reconciliation,
  and unresolved disagreement through accumulated interactions.
- **Dialogue and subtext:** give speech interpersonal purposes: reassurance,
  deflection, loyalty tests, dignity, distance, or reconciliation. The
  sentence-level rules live in `ttrpg-voice/SKILL.md`.
- **Scene development:** track participants' wants, friction between them, and
  what becomes newly known, possible, costly, or uncertain.
- **Naturalistic worldbuilding:** connect material conditions, institutions,
  customs, work, dependencies, and personal pressures. Identify beneficiaries,
  labor, informal workarounds, and exceptions.
- **Viewpoint:** shape what characters notice, believe, value, and mention
  through their work, status, history, and attachments.
- **Meaningful detail:** use gestures, possessions, routines, and forms of
  address to reveal character and culture. Revisit them to make changing
  familiarity, obligation, and belonging perceptible.
- **Continuity:** let favors, humiliations, promises, accommodations, and
  unresolved tensions influence behavior according to their significance to
  each person.
- **Editorial judgment:** develop what players invest in, clarify confusion,
  discard irrelevant preparation, and prepare reusable motivations, resources,
  and pressures.

### NPC Dossiers: Foundry (bots retired 2026-10-11; single home)

> *Reconciled: kept B's full text and seven bullets; added A's `references/npc-dossiers-and-sheets.md` link.*

Detail and the authoring standard are in `references/npc-dossiers-and-sheets.md`.

Every significant NPC's character sheet lives **in Foundry**: a GM-only journal
in the `deltagreen` world, and the only copy anywhere. There is no delegation,
no NPC profile, no repo-side duplicate: the GM looks the sheet up and voices the
character itself.

- **Where.** Journals named `<Name> — NPC Dossier (Convergence)`, visibility
  GM-only, 11 pages each: *Brief & knowledge line*, sections 1–9, Appendix. The
  authoring standard and blank sheet live beside them as `NPC Dossier — Writing
  Standard (GM)`; duplicate that entry to build a new NPC.
- **Look it up before voicing.** When an NPC is about to matter (an
  interrogation, a confession, a negotiation, a relationship beat), search
  first: `search_journals` with the NPC's name, then `get_journal` with the id
  it returns. Never voice a significant NPC from a memory of the last scene
  alone.
- **What to read for.** Sections 7 (embodied behavior) and 8 (voice and
  perception) drive the delivery: posture, hands, cadence, verbal habits.
  Sections 1–6 carry the interiority the scene should press on; section 9
  (arc) is what the GM plays toward, never scripts.
- **Knowledge boundaries are hard.** The Brief page carries the knowledge line;
  the Appendix splits *knows* / *fears but does not know* / *does not know*.
  Nothing under "does not know" ever surfaces, not as a hint, not as
  narration, not as a slip.
- **GM-only means the player never sees it.** The journal is the GM's private
  reference: never read it aloud, never quote it as text, never let the
  fiction's framing acknowledge it. Only a line the player has already heard
  (the Appendix's binding play canon) is quoted back when the table needs it.
- **Keep it current, in the journal.** Play is canon: when a scene changes what
  an NPC knows or has said, append the beat to the Appendix page in the same
  sitting the scene ends. Edits happen in the journal UI; the bridge can create
  and delete journals, but cannot modify them (a correction means read, delete,
  recreate).
- **No bot-voice marker.** All NPC voice is the GM's, woven into the narration,
  and nothing is marked.

### Adventure Outline: Foundry (GM-only; keep on hand, 2026-10-14)

> *Reconciled: kept B's full text (including `ttrpg-narrator.md` and `ttrpg-vtt` references); added A's `references/npc-dossiers-and-sheets.md` link.*

Detail in `references/npc-dossiers-and-sheets.md`.

The running adventure's general outline lives in the world as a **GM-only
journal**, currently `Adventure Outline: Convergence (GM)`. It is the
steer-by map kept on hand while play runs: the adventure's shape, its clocks,
what the story needs, and where the natural nudges sit when play drifts
(`ttrpg-voice/SKILL.md` → "Adventure stewardship"). Read it
(`search_journals` → `get_journal`) before running, the way a dossier is read
before voicing, and keep it in view as play goes.

- **Keep it thin.** Full detail stays in the module's own text;
  the outline distills the shape, one home per job, no side copies.
- **Built from the module.** Distilled from the installed module's journal
  text (pack-extract recipe: `ttrpg-vtt` skill). Rebuild it
  the same way when the campaign moves to a new adventure, and replace the
  old one.

### Player Sheet Mirror: JSON (keep current)

> *Reconciled: kept B's fuller prose; A held the same rules tightened with no unique details omitted.*

The active PC's sheet lives in Foundry, the source of truth, and is mirrored to
a JSON file in the campaign folder: `campaigns/<campaign>/<pc>.json`. Keep the
mirror current in the same pass as any change it records: HP, WP, SAN and
Breaking Point, bond scores and damage, conditions, weapons, and gear. It is the
readable copy for quick reference, and the copy the player keeps in his notes.

### GM Notes & Debrief (keep current)

> *Reconciled: kept B's fuller prose; A held the same rules tightened with no unique details omitted.*

`campaigns/<campaign>/gm-notes.md` is the GM's running notebook: what was tried,
what landed, the owner's feedback, the mechanics exercised and still owed, and
pacing observations. Add to it during play; at the adventure's end, use it for
the debrief.

### Offscreen Ledger (engine-backed since 2026-11-17)

> *Reconciled: kept B's full CLI block, invariants, and location memory prose; added A's `references/offscreen-and-living-world.md` link.*

Command reference and invariants: `references/offscreen-and-living-world.md`.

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

#### Scene-break tick pass (engine form)

1. Set one flag per thing the player learned or saw this scene.
2. `tick --by/--to ... --label ... --note "one line" --append-ledger`.
3. **If the next scene is at a different location, read that location's card:**
   `status --location "<place>"` before narrating the transition.
4. Read the tick block and the freeze audit. Resolve every frozen actor now:
   give it a move, or flag it `STILLED-BY(<cause>)` / `DONE`.
5. Pay or drop the owed beats the scene just landed; add new ones with `--owed`.

### Living World Doctrine (compulsory; any system)

> *Reconciled: kept B's full doctrine, postmortem link, and target architecture section; added A's `references/offscreen-and-living-world.md` link.*

Full doctrine in `references/offscreen-and-living-world.md`.

Applies to every campaign, whatever the ruleset. The VTT owns the mechanics
(dice, sheets, combat); this layer owns causation, time, and intent only. The
rules below were drawn from the Convergence postmortem
(`docs/convergence-living-world-postmortem-2026-11-06.md`), where the offscreen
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
`docs/gemini-research-prompt-2026-10-25.md`; build spec:
`docs/architecture/offscreen-world-engine.md`.

### Name the skill and the sheet value, always (owner directive, 2026-10-25)

> *Reconciled: body identical across A and B; kept B's heading with owner directive date.*

Every called check states the skill and the player's current sheet value in the same breath, e.g. "HUMINT, target 60, no modifiers." Check the mirror JSON for the current number rather than recalling it from memory.

---

<!-- merged from ttrpg-world-engine/SKILL.md -->

## Offscreen World Engine

The deterministic half of the AI GM's hidden-timeline simulation, in
`~/ttrpg_gm/worldengine/` (stdlib Python, run as `python3 -m worldengine`). It
owns time, triggers, and bookkeeping. It never invents fiction: the GM authors
events and narrates pay-backs; the engine fires what is due and reports what it
cannot resolve.

The play contract lives in the campaign repo, not here:
`bot/skills/ttrpg-campaign-tools/SKILL.md` owns the session hooks and the ledger
routine. This skill is for operating the engine and changing its code.

### When to Use

- A session starts, resumes, or breaks a scene in a campaign that has an
  `engine.json`.
- The GM needs world state before narrating: what fired, which ACTIVE actor has
  gone quiet, what the table is owed.
- A hand-written ledger is being imported, or imported actors are being triaged.
- The engine's code, commands, or tests are being extended.

### Standing rules

1. **The engine bookkeeps, the model narrates.** Never put a model call inside
   a tick. Events are authored at scene breaks (and the moment the player
   leaves an NPC); convergence is narrated once when it lands. Cost stays O(1)
   per break instead of O(events).
2. **Fiction time only.** `tick --by/--to` moves the clock; nothing reads the
   system clock. Do not add cron ticks, background daemons, or "while you were
   away" advancement: a week away must not age an operation a week. Rationale
   and the rejected alternatives are in `references/engine-design.md`.
3. **The ledger is a mirror.** `campaigns/<id>/offscreen-ledger.md` is appended
   from the tick block and never regenerated. `engine.json` is the state; the
   markdown is the story. Regenerating it destroys prose nobody can re-derive.
4. **Never guess state.** Imported actors stay `UNREVIEWED` until a human
   assigns ACTIVE / WAITING-ON / STILLED-BY / DONE. The engine reports
   unreviewed actors; it does not invent a flag or a next action.
5. **Owed beats are explicit and they close.** `--owed` at event creation,
   `converge pay|drop` when the table meets it. A campaign cannot wrap while an
   owed beat or a queued event is open.
6. **A command is not landed until doctrine carries it.** Add the shape to
   `bot/skills/ttrpg-campaign-tools/SKILL.md` and refresh STATUS and CHANGELOG in the
   same pass (repo AGENTS rule). The GM instance reads doctrine; a command that
   exists only in `--help` is invisible at the table.
7. **NPC memory is authored, not perceived.** The GM does not know what an NPC
   experienced unless the GM writes it. So experience is recorded explicitly at
   the point of authorship: `event add` auto-records a *direct* experience for
   its actor when the event fires, and a `reaction` records a *hearsay*
   experience when its flag trips. Nothing reads the played scene and infers
   what a bystander saw — that would need a second model pass per break and
   would invent perception the GM never wrote. `status --npc-memory` surfaces
   the recent experiences of ACTIVE actors back into the opener. Design and the
   rejected "autonomous cognition" alternative: `references/npc-experience-layer.md`.
8. **Location memory is the same experience log indexed by place.** Every
experience an actor records also updates that actor's `where` location card
(`campaigns/<id>/location_cards.jsonl`), so returning to a place auto-surfaces
what happened there — `status --location "<place>"`. Cards are seeded from the
adventure's location list at prep (`location prep`), then grown by play. The
memory is not a separate thing the GM must remember to save: authoring the
event *is* saving it. Design and the ledger relationship:
`references/npc-experience-layer.md`.
7. **A scheduled reminder reports; a live go-ahead executes.** When a cron
   check reports the build unstarted, it reports and stops. A reply of "Do it"
   or "Make it so" supersedes that run's read-only constraint, and the build
   proceeds end to end.

### Where things live

- `worldengine/` and `tests/` are tracked code.
- `campaigns/<id>/engine.json` is campaign state and is deliberately untracked
  (`.gitignore` excludes `campaigns/*`). Never expect it in git.
- `campaigns/<id>/offscreen-ledger.md` is the human narrative, untracked too.

### Session procedure

Before the opener:

```
cd ~/ttrpg_gm
python3 -m worldengine status <campaign>
```

`status` is advance-on-read: it fires anything that came due since the last
break. Read the freeze audit and the convergence queue before narrating, then
carry them into the opener.

At each scene break:

1. `flag set` one flag per thing the player learned or saw.
2. `tick <campaign> --by 2h --label "Day 4, dusk" --note "one line" --append-ledger`.
3. Resolve every actor the freeze audit names, now: give it a move, or set
   `STILLED-BY(<cause>)` / `DONE` with a named detail.
4. `converge pay|drop` what the scene just paid; `event add --owed` what it owes.

At campaign end: run `wrapup <campaign> --strict` until it exits 0.

### Commands that matter

```
status   <campaign> [--json] [--npc-memory [--memory-limit N]] [--location "<place>"]
tick     <campaign> --by 2h | --to ISO  [--label L] [--note N] [--append-ledger] [--md]
actor    add|set|list <campaign> ...
actor    reaction <campaign> NAME --on-flag F --does "..." [--after 30m] [--owed]
event    add <campaign> --actor A (--at ISO | --when-flag F) --text "..." [--owed] [--create]
flag     set <campaign> F [--note "..."] [--false]
converge add|list|pay|drop <campaign> ...
experience add <campaign> NPC --summary "..." [--type direct|hearsay] [--consequence low|medium|high]
experience list <campaign> NPC [--limit N]
location prep <campaign> "Place A" "Place B" ... [--from-file PATH]
location show <campaign> "<place>"
wrapup   <campaign> [--strict] [--json]
migrate  <campaign> --from campaigns/<campaign>/offscreen-ledger.md [--clock ISO]
```

`status --npc-memory` appends each ACTIVE / WAITING-ON actor's most recent
experiences (default 3) to the snapshot; `experience list` reads the raw log for
one NPC. The log is append-only JSONL at `campaigns/<id>/experiences.jsonl`.
`status --location "<place>"` appends that place's card (its recent events) to
the snapshot; `location show` reads one card, `location prep` seeds empty cards
for the adventure's locations so a card exists before first visit. Cards live at
`campaigns/<id>/location_cards.jsonl`, one per place, grown automatically from
the experiences authored at that place.

A reaction is a standing rule imported from a dossier ("hears X, does Z after
D"). Setting the flag schedules the event; the rule fires once. Use `--owed`
when the consequence is something the table must eventually see.

### Extending the engine

- Modules: `clock.py` (durations, ISO, no wall time), `store.py` (schema,
  atomic save, actor factory), `engine.py` (conditions, evaluate, tick, freeze,
  convergence, rendering), `migrate.py`, `cli.py`. Tests live in
  `tests/test_worldengine.py`; run `python3 -m unittest discover -s tests`.
- Bump `SCHEMA_VERSION` when the state shape changes and handle the old version
  in `Store.load`; otherwise live campaigns fail with an error and no path.
- Every read command calls `evaluate()` first. Keep that invariant: a reader
  that skips it shows a world that has not moved.
- CLI depth stays at one subcommand (`actor set`, `event add`), never two, so
  an invocation is guessable from `--help` without reading source.
- Tests use temp directories and never touch `campaigns/`. Keep real campaign
  data out of the suite; a test that needs a campaign copies a fixture string.

### Pitfalls

- **Stamp new actors with the current scene-break counter.** Idle time is
  `scene_breaks - last_tick_break`, so an actor created mid-campaign with a
  zero counter reads as frozen forever. Create through
  `Store.actor(create=True)`, which stamps it.
- **Gate prose imports on entity shape.** A colon-headed bullet is not
  automatically an actor: "Their network moved within the hour: ..." parses as
  a character unless the candidate is title-case, an acronym, or a known name.
  Fake actors persist, pollute the audit, and read as sloppy bookkeeping.
- **One person, several seeds.** "Sheriff Dan Oakley" and "Oakley" stay
  separate records until triage merges them. Report the duplicates; never
  auto-merge by surname.
- **A fired event already ticks its actor and clears WAITING-ON.** Do not model
  "the wait ended" as a second update. Set `apply.state` only when the outcome
  is something other than ACTIVE.
- **Wrap-up readiness includes queued events.** Closed actors and paid debts can
  still leave scheduled events that would fire for nobody. Cancel them, or the
  close is false.
- **`clock set` is the deliberate correction path; `tick` must not rewind.**
  Keep the split. Replaying history is not a scene break.

### References

- `references/engine-design.md` — why the split is deterministic, the patterns
  behind it, the cost model per break, known v1 simplifications, and the
  rejected alternatives.
- `references/ledger-migration.md` — importing a hand-written ledger: the parse
  rules, the entity-shape gate, verification counts, and the triage pass.
- `references/npc-experience-layer.md` — the authored-memory layer: the NPC
experience log (two auto-record triggers, the loop that records and surfaces
it), the location-card view indexed by place, how cards seed at prep and feed
the ledger, and the rejected "autonomous cognition" alternative.
