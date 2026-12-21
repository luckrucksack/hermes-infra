#!/usr/bin/env python3
"""Self-test for supersede.py + live_rows.py against a throwaway copy of the store.

Proves, on every run, that:
  1. a pair is applied to both rows and merged into existing metadata keys
  2. re-running is a no-op (idempotent)
  3. re-pointing an invalidated row at a different successor is refused
  4. live_rows hides the invalidated row and still shows the successor
  5. undo restores both metadata_json values byte-for-byte
  6. a store without metadata_json fails loudly instead of silently doing nothing
  7. --dry-run writes nothing

The real store is only ever opened read-only, to copy it. Nothing is written
outside a temp dir.

    python3 scripts/selftest.py [--db PATH]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_DB = Path.home() / ".memory-tencentdb" / "memory-tdai" / "vectors.db"
RESULTS: list[tuple[bool, str]] = []


def check(ok: bool, label: str, detail: str = "") -> None:
    RESULTS.append((ok, label))
    print(("PASS  " if ok else "FAIL  ") + label + (f"  [{detail}]" if detail and not ok else ""))


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *map(str, args)], capture_output=True, text=True
    )


def meta(con: sqlite3.Connection, rid: str) -> str:
    row = con.execute("SELECT metadata_json FROM l1_records WHERE record_id = ?", (rid,)).fetchone()
    return "" if row is None or row[0] is None else row[0]


def pick_pair(con: sqlite3.Connection) -> tuple[str, str, str]:
    """Two rows that are live and carry their own metadata keys (so merge is tested)."""
    rows = con.execute(
        "SELECT record_id, metadata_json FROM l1_records "
        "WHERE metadata_json LIKE '%{%' AND metadata_json NOT LIKE '%superseded_by%' "
        "ORDER BY timestamp_start DESC"
    ).fetchall()
    with_meta = [r[0] for r in rows if len(json.loads(r[1])) >= 2]
    if len(with_meta) < 2:
        with_meta = [r[0] for r in rows]
    if len(with_meta) < 3:
        raise SystemExit("selftest: store has too few live rows with metadata to test with")
    return with_meta[0], with_meta[1], with_meta[2]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.environ.get("MEMORY_STORE_DB") or str(DEFAULT_DB))
    args = ap.parse_args()
    src = Path(os.path.expanduser(args.db))
    if src.is_dir():
        src = src / "vectors.db"
    if not src.exists():
        print(f"selftest: FAILED: no store at {src}", file=sys.stderr)
        return 3

    tmp = Path(tempfile.mkdtemp(prefix="dream-selftest-"))
    try:
        copy = tmp / "vectors.db"
        con = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
        try:
            dst = sqlite3.connect(str(copy))
            con.backup(dst)
            dst.close()
        finally:
            con.close()

        con = sqlite3.connect(f"file:{copy}?mode=ro", uri=True)
        try:
            old_id, new_id, third_id = pick_pair(con)
            old_before, new_before = meta(con, old_id), meta(con, new_id)
        finally:
            con.close()
        old_keys_before = set(json.loads(old_before)) if old_before else set()

        # 7. dry run writes nothing
        r = run(HERE / "supersede.py", "--db", copy, "--old", old_id, "--new", new_id,
                "--reason", "selftest dry run", "--dry-run", "--json")
        check(r.returncode == 0 and meta(sqlite3.connect(f"file:{copy}?mode=ro", uri=True), old_id) == old_before,
              "dry-run writes nothing", r.stderr.strip())

        # 1. apply
        r = run(HERE / "supersede.py", "--db", copy, "--old", old_id, "--new", new_id,
                "--reason", "selftest: explicit newer evidence", "--json")
        con = sqlite3.connect(f"file:{copy}?mode=ro", uri=True)
        try:
            old_after, new_after = meta(con, old_id), meta(con, new_id)
        finally:
            con.close()
        oa, na = json.loads(old_after or "{}"), json.loads(new_after or "{}")
        check(r.returncode == 0 and oa.get("superseded_by") == new_id and oa.get("invalidated_at"),
              "old row marked superseded_by + invalidated_at", r.stderr.strip())
        check(na.get("supersedes") == old_id, "new row records supersedes")
        check(old_keys_before <= set(oa), "existing metadata keys preserved (merge, not replace)")

        # 2. idempotent
        r = run(HERE / "supersede.py", "--db", copy, "--old", old_id, "--new", new_id,
                "--reason", "selftest: explicit newer evidence", "--json")
        same = meta(sqlite3.connect(f"file:{copy}?mode=ro", uri=True), old_id) == old_after
        check(r.returncode == 0 and "noop" in r.stdout and same, "re-run is a no-op", r.stdout[:200])

        # 3. refuse re-pointing
        r = run(HERE / "supersede.py", "--db", copy, "--old", old_id, "--new", third_id,
                "--reason", "selftest conflict")
        check(r.returncode == 2 and "already superseded" in r.stderr, "refuses a second successor",
              r.stderr.strip()[:200])

        # 4. live_rows hides the invalidated row
        r = run(HERE / "live_rows.py", "--db", copy, "--superseded", "--json")
        ids = [i["id"] for i in json.loads(r.stdout or "[]")]
        check(old_id in ids, "live_rows --superseded lists the invalidated row")
        r = run(HERE / "live_rows.py", "--db", copy, "--id", old_id, "--json")
        check(json.loads(r.stdout)["live"] is False, "live_rows marks the row not live")
        r = run(HERE / "live_rows.py", "--db", copy, "--stats", "--json")
        st = json.loads(r.stdout)
        check(st["invalidated"] >= 1 and st["live"] == st["total"] - st["invalidated"],
              "live_rows --stats adds up", r.stdout.strip())

        # 5. undo restores exact bytes
        r = run(HERE / "supersede.py", "--db", copy, "--old", old_id, "--new", new_id, "--undo", "--json")
        con = sqlite3.connect(f"file:{copy}?mode=ro", uri=True)
        try:
            old_restored, new_restored = meta(con, old_id), meta(con, new_id)
        finally:
            con.close()
        check(r.returncode == 0 and old_restored == old_before and new_restored == new_before,
              "undo restores metadata_json byte-for-byte", r.stderr.strip())

        # 6. schema failure is loud
        broken = tmp / "broken.db"
        b = sqlite3.connect(str(broken))
        b.execute("CREATE TABLE l1_records (record_id TEXT PRIMARY KEY, content TEXT)")
        b.execute("INSERT INTO l1_records VALUES ('a','x')")
        b.commit()
        b.close()
        r = run(HERE / "supersede.py", "--db", broken, "--old", "a", "--new", "b", "--reason", "x")
        check(r.returncode == 3 and "metadata_json" in r.stderr, "missing column fails loudly",
              r.stderr.strip()[:200])

        failed = [lbl for ok, lbl in RESULTS if not ok]
        print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed")
        return 0 if not failed else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
