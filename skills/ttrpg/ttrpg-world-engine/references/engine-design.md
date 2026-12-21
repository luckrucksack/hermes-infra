# Engine design decisions

Why the offscreen world runs on deterministic bookkeeping with the model
outside the loop, and what was rejected.

## The split

Time, triggers, and state are arithmetic. The GM authors each event once, at
authoring time, and narrates convergence once, when it lands. Nothing in the
tick calls a model, so a tick over a long skip costs the same as a tick over a
minute: the clock jumps, due events pop, done.

This is what makes long time skips affordable. Per-event judging multiplies
cost by the number of events a skip matures, which is exactly the case a slow
investigation produces.

## Patterns behind it

- **Event sourcing.** State is a fold over an append-only log; snapshots bound
  replay cost. Corrections are appended (void, then restate), never edited in
  place, so "what did we believe on day 3" stays answerable.
- **Discrete-event simulation.** Nothing changes between events, so time jumps
  to the next due event rather than stepping. A three-month gap is one pop.
- **Advance-on-read.** The world catches up when it is read, not on a timer.
  No rigorous treatment for narrative worlds was found; treat it as a policy
  layered on discrete-event simulation, not as an established pattern.
- **Quality-based narrative / storylets.** Content with preconditions and
  effects. The convergence queue is the storylet selector: surface a thread
  when its predicate over player-observable facts is true and the fiction can
  pay it.

## Rejected alternatives

- **Per-NPC LLM agents.** Cost scales with population, latency with each tick,
  and world state becomes model output instead of a record.
- **ECS.** Ceremony at thirty actors; systems-per-frame buys nothing here.
- **Wall-clock daemon or cron ticks.** In-game time is the only clock. A week
  away must not age an operation a week.
- **Continuous background simulation.** Nothing needs to move while nothing
  changes; advance-on-read covers the idle case for free.
- **Natural-language-only state.** Prose is a rendering, never the source of
  truth.

## Cost model

One model pass per scene break for authoring, one per convergence for narration.
Bound the authoring context: fixed system prompt, the dossier slice, the last
few events on the thread, and the scene facts. Send a digest, not the log. If
the provider supports prompt caching, the system and dossier prefix is the part
to cache.

## Convergence

- The queue ranks by owed age, stakes, and due time, and surfaces only at scene
  boundaries, where a pay-back can cost the player something.
- Every thread needs a time-based fallback as well as a knowledge condition. A
  player who never learns the fact would otherwise never meet the thread.
- The wrap-up pass closes every open actor and every owed beat. The finale is
  where a living world either pays off or is exposed.

## Known v1 simplifications

- Flags are global evidence flags, not per-actor knowledge. The target design
  has `knows(actor, fact, learned_at, source)` so a faction cannot act on what
  it never sensed. Revisit if a faction starts behaving omnisciently.
- The store is one JSON document per campaign, saved whole. Fine at this size;
  move to SQLite if event volume or concurrent readers ever justify it.
- No snapshot/replay command. The JSON is the snapshot; the log inside it is
  the audit trail.
