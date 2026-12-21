---
name: ttrpg-world-engine
description: "Use when ticking or extending the offscreen world engine."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [ttrpg, ai-gm, world-simulation, campaign-state, python]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# Offscreen World Engine

The deterministic half of the AI GM's hidden-timeline simulation, in
`~/ttrpg_gm/worldengine/` (stdlib Python, run as `python3 -m worldengine`). It
owns time, triggers, and bookkeeping. It never invents fiction: the GM authors
events and narrates pay-backs; the engine fires what is due and reports what it
cannot resolve.

The play contract lives in the campaign repo, not here:
`bot/skills/ttrpg-campaign-tools.md` owns the session hooks and the ledger
routine. This skill is for operating the engine and changing its code.

## When to Use

- A session starts, resumes, or breaks a scene in a campaign that has an
  `engine.json`.
- The GM needs world state before narrating: what fired, which ACTIVE actor has
  gone quiet, what the table is owed.
- A hand-written ledger is being imported, or imported actors are being triaged.
- The engine's code, commands, or tests are being extended.

## Standing rules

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
   `bot/skills/ttrpg-campaign-tools.md` and refresh STATUS and CHANGELOG in the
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

## Where things live

- `worldengine/` and `tests/` are tracked code.
- `campaigns/<id>/engine.json` is campaign state and is deliberately untracked
  (`.gitignore` excludes `campaigns/*`). Never expect it in git.
- `campaigns/<id>/offscreen-ledger.md` is the human narrative, untracked too.

## Session procedure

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

## Commands that matter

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

## Extending the engine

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

## Pitfalls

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

## References

- `references/engine-design.md` — why the split is deterministic, the patterns
  behind it, the cost model per break, known v1 simplifications, and the
  rejected alternatives.
- `references/ledger-migration.md` — importing a hand-written ledger: the parse
  rules, the entity-shape gate, verification counts, and the triage pass.
- `references/npc-experience-layer.md` — the authored-memory layer: the NPC
experience log (two auto-record triggers, the loop that records and surfaces
it), the location-card view indexed by place, how cards seed at prep and feed
the ledger, and the rejected "autonomous cognition" alternative.
