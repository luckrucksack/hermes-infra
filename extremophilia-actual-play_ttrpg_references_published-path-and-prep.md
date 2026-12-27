# The published path, the playkit contract, and two layers of prep

Topic depth for `ttrpg-campaign-tools`; the always-on rules stay in the skill body. How play is steered back to the written adventure, what the playkit engine enforces, and the outline-and-page prep model.

## Staying on the published path (owner directive 2026-11-22)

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
   urgency, or a new reward. Do not block the detour; make it expensive or
   make it run dry.
3. **Use the world's own logic.** Jurisdiction, weather, warrants, chain of
   custody, a phone call, a person who refuses. Let the setting say no, not
   the narrator.
4. **Let the detour pay something small first.** A dead end that yields
   nothing feels like punishment. A dead end that yields one true fact he
   could not have learned elsewhere buys goodwill for the turn.
5. **Never announce the correction.** No "are you sure," no summary of the
   plot he is missing. He should feel the world leaning, not the GM herding.

## Fidelity with flexibility: the playkit contract (owner directive 2026-11-22)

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

## Two layers of prep: outline and page (owner directive 2026-11-22)

Running a published scenario needs two documents, and they do different jobs.

**The outline** is the campaign-level one-pager: the spine as nodes, what each
node yields, the routes into each, and the conspiracy's shape. Read it at the
start of a session so the scene in front of you sits inside the whole. Without
it, every scene is a reaction and the campaign has no direction. Keep it short
enough to read in a minute, and append to it as play creates new threads.

**The page** is the printed text for the scene you are about to run, read in
full from Foundry, before you narrate. The outline must never substitute for
it: an outline is a map, and a map is not the ground.

Both live in `campaigns/<campaign>/`, and each scenario in a campaign gets its
own outline section rather than a rewrite.

### Stolen wholesale, with credit

- **The Three Clue Rule** (Justin Alexander, thealexandrian.net). For any
  conclusion the players must reach, provide at least three clues. Published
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
