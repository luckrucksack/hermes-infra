#!/usr/bin/env python3
"""Inbox capture collector.

Pulls the last N hours of USER messages from the Hermes session store
(state.db) and prints them as bounded markdown. Designed to run as the
--script of the daily "Inbox capture" cron: its stdout is injected into
the miner agent's prompt, which extracts idea / open-loop candidates and
appends them to ~/workspace/inbox.md (deduped).

Stdlib only. The marker file advances to the newest message reported to
the agent (never to run time), so if the agent run fails after collection
the window is re-collected next run; a 1h overlap window guards against
missed messages between runs (the agent dedupes against inbox.md, so
overlap is harmless).

Compression forks copy the preserved conversation tail into the child
session, so one logical message can sit in both a session and its
continuation. Rows are collapsed on (timestamp, content) before printing
so a continued conversation never double-reports to the miner.

ttrpg-profile sessions live in a separate profile DB, so default-profile
state.db never surfaces campaign content — the isolation rule holds by
construction.
"""

import json
import os
import sqlite3
import time
from datetime import datetime, timezone

DB = os.path.join(os.path.expanduser("~"), ".hermes", "state.db")
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".inbox-collector-state.json")
WINDOW_HOURS = 24
MAX_MSGS = 40
MAX_CHARS = 600


def load_state():
    try:
        with open(STATE) as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(s):
    with open(STATE, "w") as f:
        json.dump(s, f)


def main():
    now = time.time()
    st = load_state()
    last_ts = st.get("last_ts")
    if not last_ts:
        last_ts = now - WINDOW_HOURS * 3600 - 3600  # first run: full window + margin
    since = last_ts - 3600  # 1h overlap for safety

    if not os.path.exists(DB):
        print("state.db not found at %s" % DB)
        return

    db = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    db.row_factory = sqlite3.Row
    rows = db.execute(
        """
        SELECT m.id, m.content, m.timestamp, s.source
        FROM messages m JOIN sessions s ON s.id = m.session_id
        WHERE m.role = 'user' AND m.timestamp > ? AND s.source != 'cron'
        ORDER BY m.timestamp ASC LIMIT ?
        """,
        (since, MAX_MSGS),
    ).fetchall()
    db.close()

    # Collapse fork duplicates: identical content at the same instant is the
    # same logical message (parent session + compression continuation, or
    # every link of a fork chain). Order is preserved, so rows[-1] below is
    # still the newest message.
    seen = set()
    unique = []
    for r in rows:
        key = (r["timestamp"], (r["content"] or "").strip())
        if key not in seen:
            seen.add(key)
            unique.append(r)
    rows = unique

    if not rows:
        save_state({"last_ts": now})
        print("No user messages in the window.")
        return

    since_str = datetime.fromtimestamp(since, timezone.utc).isoformat()
    print("# User messages since %sZ (%d shown)\n" % (since_str, len(rows)))
    for r in rows:
        c = (r["content"] or "").strip().replace("\n", " ")
        if len(c) > MAX_CHARS:
            c = c[:MAX_CHARS] + "\u2026"
        ts = datetime.fromtimestamp(r["timestamp"], timezone.utc).strftime("%Y-%m-%d %H:%M")
        print("- [%s] %sZ\n  %s" % (r["source"], ts, c))

    # Advance the marker only to the newest message reported above — never to
    # "now". If the agent run fails after collection (e.g. provider offline),
    # the same window is re-collected next run; on success the re-served tail
    # is deduped against inbox.md by the agent, same as the 1h overlap.
    save_state({"last_ts": rows[-1]["timestamp"]})


if __name__ == "__main__":
    main()
