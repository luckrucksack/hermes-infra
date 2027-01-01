#!/usr/bin/env python3
"""Materialise recent Hermes conversations as markdown for readers outside Hermes.

Antigravity (agy) sees none of this chat: it reads files. This writes recent
sessions into ~/.hermes/exports/conversations/ with `hermes sessions export`,
unredacted (no --redact): Chris (2027-01-01) made agy a full team member with
read access to live secrets, so the exported text is what was actually said.

Idempotent. Every session except the newest is exported once and then skipped;
the newest is re-exported every run because it is still growing. Bounded by
AGY_CONTEXT_SESSIONS (default 10).

Usage: agy-context-sync.py [--quiet] [--force]
"""

import os
import re
import subprocess
import sys
from pathlib import Path

HERMES = Path.home() / ".local" / "bin" / "hermes"
OUT = Path.home() / ".hermes" / "exports" / "conversations"
KEEP = int(os.environ.get("AGY_CONTEXT_SESSIONS", "10"))

# session ids look like 20261227_223334_2201e5d9
SID = re.compile(r"(\d{8}_\d{6}_[0-9a-f]{6,})\s*$")


def newest_ids(n):
    r = subprocess.run(
        [str(HERMES), "sessions", "list"],
        capture_output=True, text=True, timeout=120,
    )
    ids = []
    for line in r.stdout.splitlines():
        m = SID.search(line.rstrip())
        if m:
            ids.append(m.group(1))
    return ids[:n]


def main():
    quiet = "--quiet" in sys.argv
    force = "--force" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)

    if not HERMES.exists():
        print("agy-context-sync: %s not found" % HERMES, file=sys.stderr)
        return 1

    ids = newest_ids(KEEP)
    if not ids:
        print("agy-context-sync: no sessions listed", file=sys.stderr)
        return 1

    exported, skipped = [], []
    for i, sid in enumerate(ids):
        already = list(OUT.glob("*%s*.md" % sid))
        # the newest session is still being written, so refresh it every time
        if already and i > 0 and not force:
            skipped.append(sid)
            continue
        # deliberately no --redact: agy reads live secrets (Chris 2027-01-01)
        r = subprocess.run(
            [str(HERMES), "sessions", "export", "--format", "md", "--force",
             "--session-id", sid, str(OUT) + "/"],
            capture_output=True, text=True, timeout=300,
        )
        if r.returncode == 0:
            exported.append(sid)
        else:
            print("agy-context-sync: export failed for %s: %s"
                  % (sid, (r.stderr or "").strip()[:200]), file=sys.stderr)

    if not quiet:
        print("agy-context-sync: %d exported, %d already present, dir %s"
              % (len(exported), len(skipped), OUT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
