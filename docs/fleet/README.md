# The fleet, as measured

Four working documents from the two-machine build, published so an outside
reader sees the whole picture rather than a summary. Each was measured on the
machines it describes, and each carries the readings that produced it.

- **placement-map.md** — where every function of the fleet runs, which machine
  holds it, and why; written when the split was decided.
- **migration-plan.md** — the decided shape (two independent Hermes homes, never
  one shared home, linked as peers), the stages with their rollbacks, the
  credential map, the point of no return, and the measured cost of standing the
  second machine up.
- **audit-2026-12-25.md** — what the two machines actually are to each other,
  with the eight fragilities ranked by what would hurt first, each with a fix,
  its cost and whether it is reversible.
- **research-two-node-fleets.md** — what the outside world does with always-on
  agent nodes: the documented machinery, what is newest and shipping, what
  people got wrong (cost, drift, silent death), and what a two-node fleet should
  measure. Claims are tagged documented, common practice or folklore, with
  sources.

Two things to know while reading. These describe a fleet mid-migration: the
second machine exists, the cutover has not run, and the audit says so plainly.
And the numbers are readings rather than estimates; where a document corrects an
earlier claim it names the claim and why it was stale.
