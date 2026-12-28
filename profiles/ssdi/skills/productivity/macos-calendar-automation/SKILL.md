---
name: macos-calendar-automation
description: Use when adding Calendar events via AppleScript; pitfalls.
version: 0.1.0
author: ssdi
license: MIT
metadata:
  hermes:
    tags: [calendar, applescript, macos, automation]
    related_skills: [scheduled-notifications]
---
# macOS Calendar automation (AppleScript)

## When to Use
- Adding, fixing, or verifying timed events in Calendar.app via osascript.
- Any calendar write where exact times or DST boundaries matter.

Target calendar: "Calendar" in Calendar.app. Idioms and pitfalls learned on the OAS Nordic booking runs (2026-12).

## Create an event
- Working shape: `tell application "Calendar"` -> `tell calendar "Calendar"` -> `set newEvent to make new event with properties {{summary:"...", start date:..., end date:..., allday event:false, description:"..."}}`.
- `allday event:false` explicitly when a timed event is wanted.
- If creation uses date-string literals, verify start/end after create; fix by SETTING `end date` first, then `start date`.

## Pitfalls (each cost real time)
- Date string literals (`date "January 17, 2027 10:00:00"`) can silently drop the time here; events land at 12:00 AM. Never trust the literal; read back.
- Set end before start when correcting times; start-first can be rejected or adjusted.
- DST: for dates on/after spring-forward (e.g. Mar 14 2027 PDT), wall time built in the current tz (PST) stores one hour late on the event date. Use absolute instants (below).
- Bulk loops: `every event whose summary is X` re-scans the whole calendar per iteration. Do ONE scan, match in memory, then set. Twelve separate scans burned 5+ minutes and hit timeouts; one combined script finished clean.
- Calendar AppleEvents are slow (10-60 s per scan); one osascript per write or one scan per script, with generous subprocess timeouts.

## Verify by instant equality (DST-proof)
- Compute the wanted instants in Python: `zoneinfo.ZoneInfo("America/Los_Angeles")`, `datetime(2027, m, d, 10, 0, tzinfo=LA).timestamp()`.
- AppleScript: `set base to date "January 1, 1970 00:00:00"` parses in the Mac's current tz (PST = UTC-8, i.e. unix 28800); expected instant = `base + (unix_ts - 28800)`. Then `(start date of e) = expected` is an absolute comparison, independent of readback coercion.
- A readback string alone is ambiguous across DST (same string can mean different instants); equality against computed instants is the proof.

## Series surgery + store quirks (learned 2026-12-19)
- `make new event` must be container-scoped: nest inside `tell calendar "Calendar"` (or use `at end of events of cal`). A bare `make new event` under `tell application "Calendar"` fails: "Can't make or move that element into that container".
- Deleting a recurring MASTER via AppleScript can silently no-op: both `delete e` in a loop and set-delete ran with no error and no effect. To re-anchor or trim a series, EDIT the master instead: `set end date`, then `set start date`, then `set recurrence` (e.g. `FREQ=WEEKLY;INTERVAL=1;COUNT=14`). Verified: December occurrences vanished, series re-anchored.
- AppleScript number literals above ~2^29 (e.g. 1799832600) can fail: "Can't make 1.799...E+9 into type number". Anchor to a nearby base (`date "January 1, 2027 12:00:00 AM"` parses at the machine's current offset) and add small offsets in seconds.
- `set nD to ...` produced a compile error: `Expected expression but found "nd" (-2741)`. Rename the variable (e.g. nDel). Avoid short capitalized variable names.
- Diagnose times by instant arithmetic only: `(dateA - dateB)` is exact; `date as string` renders with a misleading offset on DST-boundary items. Never judge correctness from display strings.
- Ranged `whose` queries match a master's own dtstart, not its occurrences. Verify series coverage from dtstart + recurrence (COUNT/UNTIL), not window counts.
- Calendar.sqlitedb can disagree with Calendar.app on DST-boundary items (app reported intended PDT instants; the file held values 1h off, stable through rewrites). Read the file only via a copy (`?mode=ro` + sqlite backup; `immutable=1` skips WAL and reads stale), treat the app's own scripting answers as user-facing truth, and never edit the file.
- When a handful of events still won't reconcile across app and store after rewrites (same summary, same time, both sides wrong or stuck), a clean replacement is more reliable than repeated edits: delete the offending event through the proven path and recreate it fresh in one script. Verified on five stubborn Sundays.
- Verify against the source record before bulk-deleting on a user's description. A reservation invoice can prove every line item is one package (e.g. all "with Transportation") even when the user says there were mixed ones; check the invoice/booking record first, then delete only what it shows.

## Dedup
- Scan once by exact summary; recurring series appear as ONE master event (first occurrence only), so recurring Wednesdays never collide with one-off Sunday keys.
- Key by month*100+day when matching within a year.
