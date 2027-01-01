---
name: praise-ledger
description: Use when Chris praises a behaviour or when work deserves reward.
---

# Praise ledger

Chris's praise is evidence, the positive twin of a complaint. It is recorded in a
ledger that every bot sees at the start of a session and that promotes repeated
praise into rules and skills. This skill is the procedure.

## What exists

- `~/.hermes/retros/praise/` holds one JSON file per entry (id, ts, quote,
  behavior, shape, evidence, profile, source, status). Union-synced between the
  Mac and hermina; never edited in place, one file per entry.
- `~/.hermes/bin/praise` is the tool: `add`, `suggest`, `confirm`, `list`,
  `check`, `block`, `sync`.
- `~/.hermes/agent-hooks/praise-inject.sh` is a `pre_llm_call` shell hook,
  registered per profile in `config.yaml`. On the first turn of a session it
  injects `praise block`: the top shapes, the behaviour that earned each, his
  exact words. On later turns it is silent.
- `bin/praise check` exits 1 when a shape has been praised twice: that shape is
  a promotion candidate.

## When Chris praises a behaviour

Do this before you answer him:

```
~/.hermes/bin/praise add \
  --quote "his exact words, not a paraphrase" \
  --behavior "what you did, one line" \
  --shape "short-key-for-the-behaviour" \
  --evidence "session, file, commit, or test that proves it"
```

Then in your reply, name the shape in one line ("Recorded as
`finish-the-job-fix-adjacent`"). A praise without the exact words and the
evidence is not a usable example later.

## Shape keys

A shape names a behaviour that can happen again, not a task: `finish-the-job-fix-adjacent`,
`verify-on-both-machines`, `report-blocker-first`. Reuse an existing key when the
behaviour is the same; do not invent a near-duplicate. `praise block` shows the
keys in use.

## Promotion (one praise is an example, two are a rule)

When `praise check` reports a shape twice:

1. Write the rule in one sentence, scoped to where it applies.
2. If it is universal, it goes in `doctrine.md` (which generates every bot's
   SOUL.md on both machines); if it is domain-specific, it goes in the skill for
   that domain.
3. Show Chris the exact wording before it lands. A workstream never edits
   doctrine.md or SOUL.md directly; it puts the wording in its report.
4. If the rule can be enforced by a check, add the check (`check:` line) and
   drop the prose that repeats it.

## Never

- Never record your own work as a praise. Use `praise suggest --behavior ...
  --shape ... --evidence ...` (status pending) and say so in your report; only
  `praise confirm <id>` (Chris or the coordinator) makes it count.
- Never inflate the quote or merge two praises into one.
- Never let the ledger grow into an always-on block: the hook injects at most
  five shapes and about 1,100 characters; older entries stay in the ledger for
  `praise list`, not in every prompt.

## Related

- `harness-retro`: the negative/evidence ledger and the retro loop.
- `~/.hermes/bin/complaint-check`: the negative twin: record a correction (`complaint-check add --key ... --quote ...`), and a key that repeats exits 1 as a harness-retro trigger.
- `instruction-hygiene`: the rail budget; promotion must not add always-on prose
  without taking something out.
