# Ledger migration

A campaign with a hand-written `offscreen-ledger.md` and no `engine.json` gets
imported once. After that the engine owns the state and the ledger is appended
from tick blocks, never rewritten.

## Run

```
cd ~/ttrpg_gm
python3 -m worldengine migrate <campaign> \
  --from campaigns/<campaign>/offscreen-ledger.md \
  [--clock 1995-06-12T13:00] [--force]
python3 -m worldengine status <campaign>
```

`--force` overwrites an existing `engine.json`. Migration does not merge, so do
not force it on a live campaign without a copy.

## Parse rules

- `## <time label>` starts a section. The label is kept verbatim, because in a
  hand-written ledger it is often the only timestamp the fiction has ("Day 3,
  2:30 a.m.").
- `- ` bullets are entries; indented continuation lines join the entry above.
- A bold lead (`- **Name**: ...`) always names an actor. That is the ledger's
  own convention.
- A plain `Name: ...` lead names an actor only when it looks like a noun
  phrase: title-case words, name connectors (of, the, at, de, van), an acronym,
  or a single capitalised word. Clause leads stay unattributed text.
- No date is invented. Without `--clock` the clock gets a label and no time,
  and `tick` refuses until `clock set` supplies one.

## Verify

- The command prints sections, entries, and actors. Compare entries against the
  file's bullet count (`grep -c '^- '`); a mismatch means a heading or
  continuation rule did not match.
- Every imported actor is `UNREVIEWED` by design. Triage is a human-judged pass:
  assign state flags, merge name variants of one person, then `wrapup`.
- A finished campaign imported for the record can stay `UNREVIEWED`. Say so
  plainly instead of inventing closing states.
