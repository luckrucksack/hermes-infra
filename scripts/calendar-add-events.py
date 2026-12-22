#!/usr/bin/env python3
"""Add Chris's appointments to Calendar.app, idempotently.

Run with no arguments to create whatever is missing, and print one line per
action. Every event is checked against the calendar's own database first, so a
second run creates nothing.

Needs macOS Automation permission for the calling process to control Calendar.
If that permission is missing the AppleScript call blocks on a dialog; this
script turns that into a non-zero exit with a plain reason rather than hanging
forever.
"""
from __future__ import annotations

import datetime as dt
import os
import sqlite3
import subprocess
import sys

CAL_DB = os.path.expanduser(
    "~/Library/Group Containers/group.com.apple.calendar/Calendar.sqlitedb")
TARGET_CAL = "Calendar"
APPLE = 978307200
PST = dt.timezone(dt.timedelta(hours=-8))


def existing_titles(lo: dt.datetime, hi: dt.datetime) -> list[tuple[str, dt.datetime]]:
    con = sqlite3.connect(f"file:{CAL_DB}?mode=ro", uri=True, timeout=10)
    a = (lo - dt.datetime(2001, 1, 1)).total_seconds()
    b = (hi - dt.datetime(2001, 1, 1)).total_seconds()
    rows = con.execute(
        "SELECT summary, start_date FROM CalendarItem WHERE start_date >= ? AND start_date < ?",
        (a, b)).fetchall()
    con.close()
    return [(s or "",
             (dt.datetime(2001, 1, 1) + dt.timedelta(seconds=float(t))).replace(
                 tzinfo=dt.timezone.utc).astimezone(PST))
            for s, t in rows]


def run(script: str) -> tuple[bool, str]:
    try:
        r = subprocess.run(["osascript", "-e", script], capture_output=True,
                           text=True, timeout=45)
    except subprocess.TimeoutExpired:
        return False, "osascript timed out — Calendar permission dialog is unanswered"
    if r.returncode != 0:
        return False, (r.stderr or "").strip()[:300] or "osascript failed"
    return True, (r.stdout or "").strip()


def applescript_date(when: dt.datetime) -> str:
    return f'date "{when:%B} {when.day}, {when.year} {when:%H:%M:%S}"'


def create(title: str, start: dt.datetime, end: dt.datetime | None = None,
           note: str = "", weekly: bool = False, all_day: bool = False) -> tuple[bool, str]:
    props = [f'summary:"{title}"',
             f'start date:{applescript_date(start)}',
             f'end date:{applescript_date(end or start + dt.timedelta(hours=1))}',
             f'allday event:{"true" if all_day else "false"}']
    if note:
        props.append(f'description:"{note}"')
    parts = [
        'tell application "Calendar"',
        f'  tell calendar "{TARGET_CAL}"',
        '    set newEvent to make new event with properties {' + ', '.join(props) + '}',
    ]
    if weekly:
        parts.append('    set recurrence of newEvent to "FREQ=WEEKLY;INTERVAL=1"')
    parts += ['    return uid of newEvent', '  end tell', 'end tell']
    return run("\n".join(parts))


def main() -> int:
    actions = []
    existing = existing_titles(dt.datetime(2026, 12, 17), dt.datetime(2027, 3, 1))

    def have(title_fragment: str, day: dt.date | None = None) -> bool:
        for s, t in existing:
            if title_fragment.lower() in s.lower():
                if day is None or t.date() == day:
                    return True
        return False

    # 1a. The two one-off Nordic center entries are the same ski day; remove them.
    script = '\n'.join([
        'tell application "Calendar"',
        '  tell calendar "Calendar"',
        '    set doomed to (every event whose summary contains "Nordic" '
        'and start date > date "January 12, 2027 00:00:00" '
        'and start date < date "January 21, 2027 00:00:00")',
        '    set n to count of doomed',
        '    repeat with e in doomed',
        '      delete e',
        '    end repeat',
        '    return n as text',
        '  end tell',
        'end tell'])
    ok_del, del_detail = run(script)
    actions.append(("Remove the two Jan 13/20 Nordic one-offs",
                    (ok_del, f"deleted {del_detail}" if ok_del else del_detail)))

    # 1. Recurring Wednesday skiing with OAS, 9:30–11:30 starting Wed Dec 23.
    if not have("skiing with oas"):
        actions.append(("Skiing with OAS (weekly, Wed 9:30)", create(
            "Skiing with OAS", dt.datetime(2026, 12, 23, 9, 30),
            dt.datetime(2026, 12, 23, 11, 30), weekly=True,
            note="Weekly adaptive ski day with Oregon Adaptive Sports.")))
    else:
        actions.append(("Skiing with OAS (weekly, Wed 9:30)", (True, "already there")))

    # 2. D&D group, Jan 8 (all day: no time given).
    if not have("d&d", dt.date(2027, 1, 8)):
        start = dt.datetime(2027, 1, 8, 0, 0)
        actions.append(("D&D group, Jan 8", create(
            "D&D group", start, start + dt.timedelta(days=1), all_day=True,
            note="Time not set — add it when the group picks one.")))
    else:
        actions.append(("D&D group, Jan 8", (True, "already there")))

    # 3. Call Steven at E3 Card store, tomorrow.
    if not have("steven", dt.date(2026, 12, 18)):
        start = dt.datetime(2026, 12, 18, 0, 0)
        actions.append(("Call Steven (E3 Card store), Dec 18", create(
            "Call Steven at E3 Card store", start, start + dt.timedelta(days=1),
            all_day=True, note="Owner of E3 Card store.")))
    else:
        actions.append(("Call Steven (E3 Card store), Dec 18", (True, "already there")))

    # 4. Chelsea Jan 7 2pm exists; add the Abilitree purpose to its note.
    if have("chelsea", dt.date(2027, 1, 7)):
        script = '\n'.join([
            'tell application "Calendar"',
            '  tell calendar "Calendar"',
            '    set matches to (every event whose summary contains "Chelsea" '
            'and start date > date "January 7, 2027 00:00:00" '
            'and start date < date "January 8, 2027 00:00:00")',
            '    if (count of matches) is 0 then return "none"',
            '    set e to item 1 of matches',
            '    set description of e to "Appointment Time: Starts at 14:00" '
            '& linefeed & "Talk with Chelsea about Abilitree, then make a three-way call to them."',
            '    return "updated"',
            '  end tell',
            'end tell'])
        actions.append(("Chelsea Jan 7 2pm — add Abilitree purpose", run(script)))
    else:
        actions.append(("Chelsea Jan 7 2pm", (False, "event not found — create it")))

    # 5. DCBH Jan 14 1pm: report whether the existing 1pm event is there.
    if have("carmel", dt.date(2027, 1, 14)):
        actions.append(("DCBH Jan 14 1pm", (True, "already there as 'Virtual Visit with Carmel A'")))
    else:
        actions.append(("DCBH Jan 14 1pm", create(
            "DCBH appointment", dt.datetime(2027, 1, 14, 13, 0),
            dt.datetime(2027, 1, 14, 14, 0), note="Deschutes County Behavioral Health.")))

    ok = True
    for label, (success, detail) in actions:
        print(f"{'OK  ' if success else 'FAIL'} {label}: {detail}")
        ok = ok and success
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
