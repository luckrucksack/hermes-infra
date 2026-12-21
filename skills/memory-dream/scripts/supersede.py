#!/usr/bin/env python3
"""Edge invalidation for TDAI L1 memory records (supersede, never overwrite).

A superseded fact keeps its row and its content. The pair is marked in
metadata_json, which is free-form and read by the provider — so every write
MERGES into the existing object and touches exactly two rows.

    old.metadata_json += {"superseded_by": new_id,
                          "superseded_reason": reason,
                          "invalidated_at": <iso>,
                          "superseded_date": <YYYY-MM-DD>}
    new.metadata_json += {"supersedes": old_id, "supersedes_at": <iso>}

Usage
  supersede.py --old m_123 --new m_456 --reason "later evidence: ..."
  supersede.py --old m_123 --new m_456 --reason "..." --dry-run
  supersede.py --old m_123 --new m_456 --undo          # exact restore
  supersede.py --old m_123 --new m_456 --undo --from <backup.json>

Safety
  * read-only inspection first; schema is checked at runtime (fail loudly)
  * row-level backup of both rows before every write (undo uses it verbatim)
  * --full-backup additionally snapshots the whole DB with `sqlite3 .backup`
  * idempotent: re-running an applied pair changes nothing
  * refuses to re-point a row that is already superseded by a different id
  * never invents columns, ids, or row counts

Exit codes: 0 ok/unchanged, 2 usage or bad input, 3 schema/contract failure,
4 write failed, 5 undo needs a backup.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB = Path.home() / ".memory-tencentdb" / "memory-tdai" / "vectors.db"
BACKUP_DIR = Path.home() / ".hermes" / "memory-dream" / "supersession" / "backups"
REQUIRED_COLUMNS = {"record_id", "metadata_json"}
SUPERSEDED_KEYS = ("superseded_by", "superseded_reason", "invalidated_at", "superseded_date")


def die(msg: str, code: int) -> "NoReturn":  # type: ignore[name-defined]
    print(f"supersede: FAILED: {msg}", file=sys.stderr)
    raise SystemExit(code)


def resolve_db(arg: str | None) -> Path:
    raw = arg or os.environ.get("MEMORY_STORE_DB") or str(DEFAULT_DB)
    p = Path(os.path.expanduser(raw))
    if p.is_dir():  # tolerate MEMORY_STORE_DB=<store dir>/vectors.db
        p = p / "vectors.db"
    if not p.exists():
        die(f"database not found: {p}", 3)
    return p


def check_schema(con: sqlite3.Connection) -> None:
    """Read table_info at runtime; never assume the schema."""
    cols = {r[1] for r in con.execute("PRAGMA table_info(l1_records)")}
    if not cols:
        die("table l1_records is missing — this is not a TDAI store, or the "
            "schema changed upstream. Read references/update-safety.md.", 3)
    missing = REQUIRED_COLUMNS - cols
    if missing:
        die(f"l1_records is missing column(s) {sorted(missing)} (found {sorted(cols)}). "
            "Upstream schema changed — do not write; re-verify with "
            "scripts/verify-contract.sh and update references/update-safety.md.", 3)


def load_meta(raw: str | None) -> dict:
    if raw is None or raw.strip() == "":
        return {}
    try:
        val = json.loads(raw)
    except json.JSONDecodeError as e:
        die(f"metadata_json is not valid JSON ({e}); refusing to merge", 3)
    if not isinstance(val, dict):
        die("metadata_json is not a JSON object; refusing to merge", 3)
    return val


def fetch(con: sqlite3.Connection, rid: str) -> tuple[str, str, dict] | None:
    """Return (content, raw metadata_json text, parsed metadata)."""
    row = con.execute(
        "SELECT content, metadata_json FROM l1_records WHERE record_id = ?", (rid,)
    ).fetchone()
    if not row:
        return None
    return row[0], row[1] if row[1] is not None else "", load_meta(row[1])


def backup_rows(db: Path, old_id: str, new_id: str, rows: dict, full: bool) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = BACKUP_DIR / f"{stamp}__{old_id}__{new_id}.json"
    payload = {
        "db": str(db),
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "old_id": old_id,
        "new_id": new_id,
        "rows": rows,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    if full:
        raw = BACKUP_DIR / f"{stamp}__vectors.db"
        con = sqlite3.connect(str(db))
        try:
            con.execute("VACUUM INTO ?", (str(raw),))
        finally:
            con.close()
        gz = raw.with_suffix(".db.gz")
        with open(raw, "rb") as fin, gzip.open(gz, "wb", compresslevel=9) as fout:
            shutil.copyfileobj(fin, fout)
        raw.unlink()
        print(f"supersede: full DB snapshot -> {gz} ({gz.stat().st_size / 1e6:.1f} MB gz; "
              f"restore: gunzip -c '{gz}' > vectors.db)")
    return path


def sync_fts(con: sqlite3.Connection, rid: str, raw_meta: str) -> None:
    """Keep the FTS shadow copy of metadata_json in step.

    l1_fts stores metadata_json as an UNINDEXED passthrough column, so the
    keyword index itself is untouched by a metadata edit. Only content changes
    need a rebuild; this is a plain row update. Non-fatal by design: the
    l1_records row is the source of truth, and a failed sync is reported loudly
    rather than aborting a correct supersession.
    """
    try:
        con.execute("UPDATE l1_fts SET metadata_json = ? WHERE record_id = ?", (raw_meta, rid))
    except sqlite3.Error as e:
        print(f"supersede: WARNING: could not sync l1_fts for {rid} ({e}); "
              "l1_records is authoritative, re-run scripts/verify-contract.sh", file=sys.stderr)


def write_pair(db: Path, old_id: str, new_id: str, old_meta: dict, new_meta: dict) -> None:
    raw_old = json.dumps(old_meta, ensure_ascii=False)
    raw_new = json.dumps(new_meta, ensure_ascii=False)
    con = sqlite3.connect(str(db), timeout=15)
    try:
        con.execute("PRAGMA busy_timeout = 15000")
        with con:  # one transaction, both rows or neither
            cur = con.execute(
                "UPDATE l1_records SET metadata_json = ? WHERE record_id = ?", (raw_old, old_id)
            )
            if cur.rowcount != 1:
                die(f"expected to update 1 row for {old_id}, updated {cur.rowcount}", 4)
            cur = con.execute(
                "UPDATE l1_records SET metadata_json = ? WHERE record_id = ?", (raw_new, new_id)
            )
            if cur.rowcount != 1:
                die(f"expected to update 1 row for {new_id}, updated {cur.rowcount}", 4)
            sync_fts(con, old_id, raw_old)
            sync_fts(con, new_id, raw_new)
    finally:
        con.close()


def find_backup(old_id: str, new_id: str, explicit: str | None) -> Path:
    if explicit:
        p = Path(os.path.expanduser(explicit))
        if not p.exists():
            die(f"backup not found: {p}", 5)
        return p
    cands = sorted(BACKUP_DIR.glob(f"*__{old_id}__{new_id}.json"))
    if not cands:
        die(f"no backup recorded for {old_id} -> {new_id} in {BACKUP_DIR}; "
            "undo needs the pre-write snapshot (or pass --from)", 5)
    return cands[-1]


def main() -> int:
    ap = argparse.ArgumentParser(description="Mark one L1 record superseded by another (edge invalidation).")
    ap.add_argument("--old", help="record_id of the fact being invalidated")
    ap.add_argument("--new", help="record_id of the newer fact that supersedes it")
    ap.add_argument("--reason", help="why the old fact is no longer true (required unless --undo)")
    ap.add_argument("--db", help="vectors.db path (default: $MEMORY_STORE_DB or the default store)")
    ap.add_argument("--undo", action="store_true", help="restore both rows from the recorded backup")
    ap.add_argument("--from", dest="from_path", help="explicit backup file for --undo")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, write nothing")
    ap.add_argument("--full-backup", action="store_true", help="also snapshot the whole DB before writing")
    ap.add_argument("--json", action="store_true", help="machine-readable summary")
    ap.add_argument("--sync-fts", metavar="RECORD_ID",
                    help="copy l1_records.metadata_json into the l1_fts shadow row for this id")
    args = ap.parse_args()

    if args.sync_fts:
        db = resolve_db(args.db)
        con = sqlite3.connect(str(db), timeout=15)
        try:
            check_schema(con)
            row = con.execute("SELECT metadata_json FROM l1_records WHERE record_id = ?",
                              (args.sync_fts,)).fetchone()
            if row is None:
                die(f"old record not found: {args.sync_fts}", 2)
            with con:
                sync_fts(con, args.sync_fts, row[0] or "")
        finally:
            con.close()
        print(f"supersede: l1_fts metadata synced for {args.sync_fts}")
        return 0

    if not args.sync_fts and not (args.old and args.new):
        die("--old and --new are required (or use --sync-fts ID)", 2)
    if args.old == args.new:
        die("--old and --new are the same record", 2)
    db = resolve_db(args.db)

    # ---- read-only inspection -------------------------------------------------
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        check_schema(con)
        old = fetch(con, args.old)
        new = fetch(con, args.new)
    finally:
        con.close()
    if old is None:
        die(f"old record not found: {args.old}", 2)
    if new is None:
        die(f"new record not found: {args.new}", 2)

    old_meta, new_meta = old[2], new[2]

    # ---- undo: exact restore --------------------------------------------------
    if args.undo:
        bpath = find_backup(args.old, args.new, args.from_path)
        payload = json.loads(bpath.read_text(encoding="utf-8"))
        saved = payload["rows"]
        con = sqlite3.connect(str(db), timeout=15)
        try:
            con.execute("PRAGMA busy_timeout = 15000")
            with con:
                for rid in (args.old, args.new):
                    cur = con.execute(
                        "UPDATE l1_records SET metadata_json = ? WHERE record_id = ?",
                        (saved[rid]["metadata_json"], rid),
                    )
                    if cur.rowcount != 1:
                        die(f"expected to restore 1 row for {rid}, got {cur.rowcount}", 4)
                    sync_fts(con, rid, saved[rid]["metadata_json"])
        finally:
            con.close()
        out = {"action": "undo", "old": args.old, "new": args.new, "from": str(bpath)}
        print(json.dumps(out) if args.json else f"supersede: restored {args.old} and {args.new} from {bpath.name}")
        return 0

    if not args.reason or not args.reason.strip():
        die("--reason is required (state the explicit evidence, not an inference)", 2)

    now = datetime.now(timezone.utc)
    iso = now.isoformat().replace("+00:00", "Z")

    # ---- idempotency + conflict guards ---------------------------------------
    already = old_meta.get("superseded_by")
    if already == args.new and new_meta.get("supersedes") == args.old:
        msg = f"already applied: {args.old} is superseded by {args.new} — no change"
        print(json.dumps({"action": "noop", "detail": msg}) if args.json else f"supersede: {msg}")
        return 0
    if already and already != args.new:
        die(f"{args.old} is already superseded by {already}; refusing to re-point it "
            f"to {args.new} (undo that pair first if it was wrong)", 2)
    if new_meta.get("supersedes") and new_meta.get("supersedes") != args.old:
        die(f"{args.new} already supersedes {new_meta.get('supersedes')}; "
            f"refusing to record a second edge", 2)

    # Fill what is missing; never rewrite history that is already recorded
    # (a half-marked pair keeps its original reason and date).
    merged_old = dict(old_meta)
    merged_old["superseded_by"] = args.new
    merged_old.setdefault("superseded_reason", args.reason.strip())
    merged_old.setdefault("invalidated_at", iso)
    merged_old.setdefault("superseded_date", now.date().isoformat())
    merged_new = dict(new_meta)
    merged_new.update({"supersedes": args.old, "supersedes_at": iso})

    plan = {
        "action": "apply",
        "db": str(db),
        "old": {"id": args.old, "metadata_before": old_meta, "metadata_after": merged_old},
        "new": {"id": args.new, "metadata_before": new_meta, "metadata_after": merged_new},
    }
    if args.dry_run:
        print(json.dumps(plan, ensure_ascii=False, indent=1) if args.json else
              f"supersede: DRY RUN — would invalidate {args.old} -> {args.new}\n"
              f"  old metadata: {json.dumps(merged_old, ensure_ascii=False)}\n"
              f"  new metadata: {json.dumps(merged_new, ensure_ascii=False)}")
        return 0

    bpath = backup_rows(
        db,
        args.old,
        args.new,
        {
            args.old: {"content": old[0], "metadata_json": old[1]},
            args.new: {"content": new[0], "metadata_json": new[1]},
        },
        full=args.full_backup,
    )
    write_pair(db, args.old, args.new, merged_old, merged_new)

    # ---- verify by reading back ----------------------------------------------
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        back_old = fetch(con, args.old)
        back_new = fetch(con, args.new)
    finally:
        con.close()
    assert back_old and back_new
    ok = (
        back_old[2].get("superseded_by") == args.new
        and back_new[2].get("supersedes") == args.old
    )
    if not ok:
        die("write did not read back as expected — inspect the store", 4)

    result = {
        "action": "applied",
        "old": args.old,
        "new": args.new,
        "reason": args.reason.strip(),
        "invalidated_at": iso,
        "backup": str(bpath),
        "undo": f"python3 {Path(__file__).resolve()} --old {args.old} --new {args.new} --undo",
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    else:
        print(f"supersede: {args.old} invalidated by {args.new} ({iso})")
        print(f"  backup: {bpath}")
        print(f"  undo:   python3 {Path(__file__).name} --old {args.old} --new {args.new} --undo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
