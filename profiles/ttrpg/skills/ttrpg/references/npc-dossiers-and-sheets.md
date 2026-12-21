# NPC dossiers, adventure outline, sheet mirror, and GM notes

Topic depth for `ttrpg-campaign-tools`; the always-on rules stay in the skill body. Where the NPC dossiers and the adventure outline live, and how the player sheet mirror and GM notebook are kept.

## NPC Dossiers: Foundry (bots retired 2026-10-11; single home)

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

## Adventure Outline: Foundry (GM-only; keep on hand, 2026-10-14)

The running adventure's general outline lives in the world as a **GM-only
journal**, currently `Adventure Outline: Convergence (GM)`. It is the
steer-by map kept on hand while play runs: the adventure's shape, its clocks,
what the story needs, and where the natural nudges sit when play drifts
(`ttrpg-narrator.md` → "Adventure Stewardship & Executive Direction"). Read it
(`search_journals` → `get_journal`) before running, the way a dossier is read
before voicing, and keep it in view as play goes.

- **Keep it thin.** Full detail stays in the module's own text;
  the outline distills the shape, one home per job, no side copies.
- **Built from the module.** Distilled from the installed module's journal
  text (pack-extract recipe: `foundry-vtt-gm-operations` skill). Rebuild it
  the same way when the campaign moves to a new adventure, and replace the
  old one.

## Player Sheet Mirror: JSON (keep current)

The active PC's sheet lives in Foundry, the source of truth, and is mirrored to
a JSON file in the campaign folder: `campaigns/<campaign>/<pc>.json`. Keep the
mirror current in the same pass as any change it records: HP, WP, SAN and
Breaking Point, bond scores and damage, conditions, weapons, and gear. It is the
readable copy for quick reference, and the copy the player keeps in his notes.

## GM Notes & Debrief (keep current)

`campaigns/<campaign>/gm-notes.md` is the GM's running notebook: what was tried,
what landed, the owner's feedback, the mechanics exercised and still owed, and
pacing observations. Add to it during play; at the adventure's end, use it for
the debrief.

## Name the skill and the sheet value, always (owner directive, 2026-10-25)

Every called check states the skill and the player's current sheet value in the same breath, e.g. "HUMINT, target 60, no modifiers." Check the mirror JSON for the current number rather than recalling it from memory.
