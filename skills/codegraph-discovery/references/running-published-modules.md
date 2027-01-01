# Running a published module through Foundry

Owner directive. The core rule is stated in the SKILL.md body; this file carries
the scene procedure and the invention policy in full.

## Running a published module through Foundry (owner directive 2026-11-22)

Foundry is the table, not a reference library. The owner's standing instruction:
follow the written adventure literally, add detail inside it, invent no
characters, and use Foundry at every junction where it does something real.

Forbidden without a specific reason: running a scene from a summary file. Read
the actual page for the scene you are about to run, from Foundry, in full,
before you narrate it. Page-level reads are affordable; whole-module reads are
not. The mirror in `campaigns/<campaign>/research/module/` exists for offline
recovery only.

### Before every scene: the four-step open

1. **Read the page.** Pull the exact section from the module journal. Not last
   session's notes. The printed facts, names, skill targets and possibilities.
2. **Activate the scene.** `Scenes` in the world holds the module's maps
   (floorplans, the county, the pit, the tower, the green box interior, and the
   handout scenes). Switch to the right one so the player's screen matches the
   fiction.
3. **Place the tokens.** The module's actors exist as world actors. Put the ones
   present into the scene. An NPC who is in the room has a token in the room.
4. **Open the clock.** Note the in-game date and time, and whether any printed
   timeline event falls in this scene.

### During the scene

- Every roll is composed from the sheet, posted with its arithmetic visible,
  and open to the table unless a reason makes it secret. See **Dice** in the
  SKILL.md body. Never invent a target number when the actor has the skill.
- The player rolls his own and reports the number; you roll yours (NPCs, NPC
  reactions, offscreen events) through the bridge and read the result back.
- Handouts are pushed, not described. The module's Handouts journal holds the
  dashboard footage, the tape, notes, the sandstone chunk, the green box
  contents. When the fiction hands one over, put it in front of the player.
- Every stat change (HP, WP, SAN, conditions) is written to the actor sheet in
  the same scene it happens.
- If combat starts, it runs in the tracker: `start_combat`, initiative,
  `next_turn`, damage on the sheet.

### Tokens move when the mechanic needs them

- Entering a location: activate the scene, place tokens for everyone present.
- Out of combat: move tokens whenever position matters, so the map answers the
  question "who is near the door, who can see that."
- In combat: move the token every turn. Distance is the rules. Update positions
  before resolving an attack and again after it.
- Never batch a scene's movement at the end. A stale map is a lie, and the
  player is looking at it.

### After the scene

- Advance the offscreen ledger in the campaign folder.
- Update the in-game clock.

### Cast and content: as written first, invention as bridge

The written material is followed as written whenever it can be. That is the
default and it is not negotiable for convenience: printed names, printed
sequence, printed facts, printed possibilities. If the module says the coroner
is named Holsey and is out sick, then he is, and that is what the scene contains.

The reason it does not hold is player choice, which is expected and fine. When
the player goes somewhere the text does not cover, the GM invents. That
invention has one job: to bring play back inside the bounds of the written
adventure. So it is bridge material, not a parallel story.

Every invented thing names what it attaches to. A deputy the module never named
attaches to the sheriff's office. A clerk attaches to the motel the module
names. A detour scene attaches to the node it interrupted. If an invention
cannot name its tether, it is drift, and drift is what we are avoiding.

Practical shape of a bridge invention: the smallest thing that satisfies the
moment (a name, a job, one habit, one want), knowledge bounded by the job, and
a note in the campaign folder so the next session keeps it consistent.
