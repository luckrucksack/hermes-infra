# Campaign memory, session logs, and the timeline index

Topic depth for `ttrpg-campaign-tools`; the always-on rules stay in the skill body. What the campaign's memory stores hold, the shape of a session log, and the running timeline index.

## Memory Architecture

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

## Session Log Format

After each session, the GM Bot writes a structured log:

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

## Campaign Timeline Index (per campaign, keep current)

`campaigns/<campaign>/timeline.md` is the running chronological index —
always-on answer sheet for "when did X happen / what did we believe on date
Y". It is campaign data (gitignored), one block per session, newest last:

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

## Between-Session Routines

Run via cron in the ttrpg profile:

1. **Session Log Compaction** (weekly). Compresses finished sessions
   into durable scene blocks in TencentDB. Removes redundant logs.

2. **Offscreen freeze review** (weekly, optional). Read
   `python3 -m worldengine status <campaign>`. Any ACTIVE actor the freeze audit
   names gets resolved before it hardens into a gap. The world advances on the
   in-game clock, never on wall time — there is no weekly agenda tick.

3. **World State Snapshot** (after each session). Save Foundry's world
   state to TencentDB as a reference snapshot.
