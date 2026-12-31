---
name: macos-activity-forensics
description: Use when answering what happened on the Mac from records.
version: 1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [forensics, sqlite, callhistory, logs]
    related_skills: [gui-harness-speed]
---

# macOS activity forensics

## When to Use

Use when a question like "did I get that call", "when did the job run", or
"what happened this morning" must be answered from what the machine actually
recorded: CallHistoryDB, per-app SQLite stores, or profile/application logs.

Answer "what actually happened on this Mac" from the system's own records, not from
memory or user recollection. The user's description and the log usually disagree;
the log wins.

## Procedure

1. **Find the store.** Most state lives in per-app SQLite CoreData stores under
   `~/Library/Application Support/`. Open read-only:
   `sqlite3.connect(f"file:{path}?mode=ro", uri=True)` — never open live app
   databases read/write.
2. **Inspect schema first.** `PRAGMA table_info(<table>)` before writing any query;
   CoreData column names are cryptic (`Z*` prefixed) and semantics must be inferred
   from the data, not guessed.
3. **Convert timestamps.** Apple CoreData timestamps are seconds since 2001-01-01:
   `unix = value + 978307200`. Report times in the user's local zone (PST = UTC−8):
   convert BEFORE matching dates, not after — a UTC-vs-local slip shifts every
   result by 8 hours and produces wrong days.
4. **Validate semantics against known data.** Flag columns like `answered`/
   `originated` may not mean what the name suggests. Check a record you can
   sanity-check (duration > 0 but flag says unanswered = flag is unreliable for
   that direction) before trusting it. State the ambiguity in the report instead
   of silently picking an interpretation.
5. **Join participant handles via link tables.** Records store participants in
   `Z_2REMOTEPARTICIPANTHANDLES`-style link tables joined on `Z_PK`; `group_concat`
   the handle values per record.
6. **Identify unknown numbers or addresses.** Resolve against the local Contacts
   database FIRST (the AddressBook store under `~/Library/Application
   Support/AddressBook/`) — contacts naming beats a web guess. Web-search the
   raw value only when Contacts misses (quoted, both dashed and unspaced
   forms); require multiple independent listings to agree before naming the
   business in the report.
7. **Report facts, not interpretations.** One line per record: local time,
   duration, direction as recorded, number. Give tallies (connected vs short)
   with the cutoff you used (e.g. ≥30 s = connected) stated plainly.

## Cross-checking app logs

Application logs under `~/.hermes/profiles/*/logs/` carry timestamps in UTC. When
combining with CoreData timestamps, convert both to one zone first. Grep for the
specific event string, then grep error lines (`ERROR|fail|exce`) for the same
time window to get the *why*, not just the what.

## Pitfalls

- Double-applying the epoch offset (adding 978307200 to an already-unix timestamp)
  yields zero rows; if a windowed query returns empty for dates you know exist,
  suspect the epoch math before suspecting the data.
- A session-level record showing zero messages or a state stuck on "in progress"
  is evidence of a failure to run, not proof an event did or did not happen — say
  "no record" rather than "did not occur".

## References

- `references/callhistory-db.md` — CallHistoryDB schema, joins, and field semantics
  for phone-call forensics.
- `~/.hermes/scripts/notify/daily-call-report.py` — working example: builds the daily
  call report from CallHistoryDB + Contacts + Hermes call logs, with `--dry-run`
  and `--send` (delivery in the scheduled-notifications skill).
