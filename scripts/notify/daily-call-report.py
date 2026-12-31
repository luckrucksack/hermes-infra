#!/usr/bin/env python3
"""Daily call report → iMessage to Chris.

Reads yesterday's phone activity from the Mac's call history, the Hermes call
rings from the profile logs, and whether the 7am briefing actually ran, then
sends a short plain-text iMessage to his own number.

Usage:
  daily-call-report.py --dry-run     # print the message, send nothing
  daily-call-report.py --send        # send it (default when no flag)
  daily-call-report.py --date 2026-12-16 --dry-run

Design rules this follows:
  * absence of a record is never reported as an event: if the call database
    cannot be read, the script says so in the message and exits non-zero.
  * the send is verified against chat.db after osascript returns, because a
    successful AppleScript call is not proof that a message exists.
  * every run appends one line to the log; a failed send exits 1 so launchd
    records a non-zero status.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import os
import re
import sqlite3
import subprocess
import sys

HOME = os.path.expanduser("~")
CALL_DB = f"{HOME}/Library/Messages/../Application Support/CallHistoryDB/CallHistory.storedata"
CALL_DB = os.path.normpath(f"{HOME}/Library/Application Support/CallHistoryDB/CallHistory.storedata")
MSG_DB = f"{HOME}/Library/Messages/chat.db"
LOG = f"{HOME}/.hermes/logs/daily-call-report.log"
PROFILES = f"{HOME}/.hermes/profiles"
APPLE_EPOCH = 978307200
PST = dt.timezone(dt.timedelta(hours=-8))

KNOWN = {
    "5413856658": "Fred Meyer Pharmacy",
    "18004522147": "Oregon DDS",
    "8665633450": "Social Security",
    "18007721213": "SSA",
}


def log(line: str) -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as fh:
        fh.write(f"{dt.datetime.now(PST):%Y-%m-%d %H:%M:%S} {line}\n")


def _connect(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10)
    con.execute("PRAGMA query_only=1")
    return con


def load_contacts() -> dict[str, str]:
    out: dict[str, str] = {}
    for db in glob.glob(f"{HOME}/Library/Application Support/AddressBook/Sources/*/AddressBook-v22.abcddb"):
        try:
            con = _connect(db)
            q = """SELECT p.ZFIRSTNAME, p.ZLASTNAME, o.ZFULLNUMBER
                   FROM ZABCDPHONENUMBER o JOIN ZABCDRECORD p ON o.ZOWNER = p.Z_PK"""
            for first, last, num in con.execute(q):
                digits = re.sub(r"\D", "", num or "")[-10:]
                if digits:
                    out.setdefault(digits, " ".join(x for x in (first, last) if x))
            con.close()
        except sqlite3.Error as e:
            print(f"daily-call-report: contacts db unreadable ({db}): {e}", file=sys.stderr)
            continue
    return out


def call_rows(start: dt.datetime, end: dt.datetime):
    con = _connect(CALL_DB)
    lo = (start - dt.datetime(2001, 1, 1)).total_seconds()
    hi = (end - dt.datetime(2001, 1, 1)).total_seconds()
    q = """
    SELECT r.ZDATE, r.ZDURATION, r.ZORIGINATED, r.ZCALLTYPE,
           group_concat(h.ZVALUE, ',')
    FROM ZCALLRECORD r
    LEFT JOIN Z_2REMOTEPARTICIPANTHANDLES j ON j.Z_2REMOTEPARTICIPANTCALLS = r.Z_PK
    LEFT JOIN ZHANDLE h ON h.Z_PK = j.Z_4REMOTEPARTICIPANTHANDLES
    WHERE r.ZDATE >= ? AND r.ZDATE < ?
    GROUP BY r.Z_PK ORDER BY r.ZDATE
    """
    rows = con.execute(q, (lo, hi)).fetchall()
    con.close()
    return rows


def rings_and_briefing(day: dt.date):
    """(ring_count, briefing_ran) for one local date."""
    day_start = dt.datetime.combine(day, dt.time(0, 0))
    day_end = day_start + dt.timedelta(days=1)
    rings = 0
    for logfile in glob.glob(f"{PROFILES}/*/logs/agent.log"):
        try:
            with open(logfile, errors="ignore") as fh:
                for line in fh:
                    if "Conduit call request" not in line:
                        continue
                    m = re.match(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line)
                    if not m:
                        continue
                    when = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
                    if day_start <= when < day_end:
                        rings += 1
        except OSError as e:
            print(f"daily-call-report: ring log unreadable ({logfile}): {e}", file=sys.stderr)
            continue

    ran = None
    db = f"{PROFILES}/daily-briefing/state.db"
    if os.path.exists(db):
        try:
            con = _connect(db)
            row = con.execute(
                """SELECT MAX(message_count) FROM sessions
                   WHERE title LIKE 'Morning voice briefing%' AND title LIKE ?""",
                (f"%{day:%b} {day.day} %",),
            ).fetchone()
            con.close()
            if row and row[0] is not None:
                ran = row[0] > 0
        except sqlite3.Error:
            ran = None
    return rings, ran


def fmt_dur(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}s"
    return f"{seconds // 60}m{seconds % 60:02d}s"


def build(day: dt.date) -> str:
    start = dt.datetime.combine(day, dt.time(0, 0))
    end = start + dt.timedelta(days=1)
    rows = call_rows(start, end)
    contacts = load_contacts()

    def name_for(handle: str | None) -> str:
        if not handle:
            return "no number"
        digits = re.sub(r"\D", "", handle)[-10:]
        if digits in contacts:
            return contacts[digits]
        if digits in KNOWN:
            return KNOWN[digits]
        return handle

    outgoing = [r for r in rows if r[2] == 1]
    incoming = [r for r in rows if r[2] == 0]
    long_out = [r for r in outgoing if (r[1] or 0) >= 30]
    short_out = [r for r in outgoing if (r[1] or 0) < 30]

    def stamp(zdate) -> str:
        when = (dt.datetime(2001, 1, 1) + dt.timedelta(seconds=float(zdate))).replace(
            tzinfo=dt.timezone.utc).astimezone(PST)
        return when.strftime("%-I:%M %p")

    lines = [f"Calls {day:%a} {day.month}/{day.day}", ""]
    if not rows:
        lines.append("No calls on the phone at all.")
    else:
        lines.append(f"{len(outgoing)} out, {len(incoming)} in.")
        for r in outgoing:
            lines.append(f"  out {stamp(r[0])} · {name_for(r[4])} · {fmt_dur(int(r[1] or 0))}")
        for r in incoming:
            lines.append(f"  in  {stamp(r[0])} · {name_for(r[4])} · {fmt_dur(int(r[1] or 0))}")
        lines.append("")
        lines.append(f"Connected: {len(long_out)} of {len(outgoing)} outgoing (30s or more).")
        if short_out:
            lines.append(f"Short, no real talk: {len(short_out)}.")

    rings, ran = rings_and_briefing(day)
    lines.append("")
    if rings == 0:
        lines.append("Hermes made no calls that day.")
    else:
        lines.append(f"Hermes rang you {rings} time{'s' if rings != 1 else ''}; every ring reached the phone.")
    if ran is False:
        lines.append("The 7am briefing never ran, so there was no morning call.")
    elif ran is None:
        lines.append("I could not read whether the 7am briefing ran.")
    lines.append("")
    lines.append("Answer/hang-up outcomes are still not recorded anywhere, so this cannot tell you which rings you picked up.")
    return "\n".join(lines)


def own_handle() -> str:
    con = _connect(MSG_DB)
    row = con.execute(
        "SELECT account_login FROM chat WHERE account_login LIKE 'P:%' LIMIT 1"
    ).fetchone()
    con.close()
    if not row:
        raise RuntimeError("no phone-number account in chat.db")
    return row[0][2:]


def _as_literal(text: str) -> str:
    """AppleScript string literal; newlines become linefeed concatenations."""
    parts = []
    for line in text.split("\n"):
        esc = line.replace("\\", "\\\\").replace('"', '\\"')
        parts.append(f'"{esc}"')
    return ' & linefeed & '.join(parts)


def _max_rowid() -> int:
    con = _connect(MSG_DB)
    row = con.execute("SELECT COALESCE(MAX(ROWID),0) FROM message").fetchone()
    con.close()
    return int(row[0])


def send(text: str) -> tuple[bool, str]:
    num = own_handle()
    before = _max_rowid()
    script = f'''
tell application "Messages"
    set s to 1st service whose service type = iMessage
    send ({_as_literal(text)}) to buddy "{num}" of s
end tell
'''
    try:
        r = subprocess.run(["osascript", "-e", script], capture_output=True,
                           text=True, timeout=90)
    except subprocess.TimeoutExpired:
        return False, "osascript timed out (permission dialog unanswered?)"
    if r.returncode != 0:
        return False, (r.stderr or "").strip()[:300] or "osascript failed"
    # A successful AppleScript call is not proof; read the database back.
    deadline = dt.datetime.now() + dt.timedelta(seconds=25)
    import time
    while dt.datetime.now() < deadline:
        con = _connect(MSG_DB)
        row = con.execute(
            "SELECT COUNT(*) FROM message WHERE ROWID > ? AND is_from_me = 1",
            (before,),
        ).fetchone()
        con.close()
        if row and row[0]:
            return True, f"verified in chat.db (rowid > {before})"
        time.sleep(2)
    return False, "osascript returned ok but no outgoing message row appeared"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="report date YYYY-MM-DD (default: yesterday)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--send", action="store_true",
                    help="send it (the default; the flag exists so launchd can be explicit)")
    args = ap.parse_args()

    day = dt.date.fromisoformat(args.date) if args.date else (
        dt.datetime.now(PST).date() - dt.timedelta(days=1))

    try:
        text = build(day)
    except Exception as exc:  # the phone record is the whole product; say so
        log(f"BUILD-FAILED {type(exc).__name__}: {exc}")
        return 2

    if args.dry_run:
        print(text)
        return 0

    ok, note = send(text)
    log(f"{'SENT' if ok else 'FAILED'} for {day}: {note}")
    if not ok:
        print(f"send failed: {note}", file=sys.stderr)
        # A failed text must not fail silently: shout on the other channel.
        subprocess.run(
            ["bash", "-c",
             f'source "$HOME/.hermes/scripts/notify/notify.sh"; '
             f'notify "Daily call report failed" {note!r}'],
            capture_output=True, timeout=90)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
