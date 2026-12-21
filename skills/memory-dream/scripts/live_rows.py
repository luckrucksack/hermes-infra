#!/usr/bin/env python3
"""Read-only retrieval over live (non-invalidated) L1 records.

The provider's own search still returns rows that supersede.py has invalidated:
the sidecar has no notion of edge invalidation and we do not patch it (it is
replaced on update). This helper is the retrieval path that respects the edges.

    live_rows.py                       # newest live rows
    live_rows.py --search "model provider pinned"   # FTS5, live rows only
    live_rows.py --id m_1793724196264_f244bb24      # one row + its metadata
    live_rows.py --superseded          # what was invalidated and by what
    live_rows.py --stats               # live / invalidated / drift counts
    live_rows.py --search "..." --json # machine-readable

Always opens the store with mode=ro. Never writes.
Exit: 0 ok, 3 schema/contract failure, 4 query failure.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

DEFAULT_DB = Path.home() / ".memory-tencentdb" / "memory-tdai" / "vectors.db"
REQUIRED = {"record_id", "content", "type", "priority", "scene_name", "metadata_json"}


def die(msg: str, code: int = 3) -> "NoReturn":  # type: ignore[name-defined]
    print(f"live_rows: FAILED: {msg}", file=sys.stderr)
    raise SystemExit(code)


def resolve_db(arg: str | None) -> Path:
    raw = arg or os.environ.get("MEMORY_STORE_DB") or str(DEFAULT_DB)
    p = Path(os.path.expanduser(raw))
    if p.is_dir():
        p = p / "vectors.db"
    if not p.exists():
        die(f"database not found: {p}")
    return p


def connect(db: Path) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=10)
    con.row_factory = sqlite3.Row
    cols = {r[1] for r in con.execute("PRAGMA table_info(l1_records)")}
    if not cols:
        die("table l1_records is missing — not a TDAI store, or schema changed upstream")
    missing = REQUIRED - cols
    if missing:
        die(f"l1_records is missing column(s) {sorted(missing)} — see "
            "references/update-safety.md")
    return con


def meta_of(row: sqlite3.Row) -> dict:
    raw = row["metadata_json"]
    if not raw:
        return {}
    try:
        val = json.loads(raw)
    except json.JSONDecodeError:
        return {"_unparsable": True}
    return val if isinstance(val, dict) else {"_not_an_object": True}


def is_live(meta: dict) -> bool:
    # Any of these keys means the row was invalidated by a newer record.
    return not (meta.get("superseded_by") or meta.get("invalidated_at"))


def fts_query(raw: str) -> str | None:
    toks = [t for t in re.findall(r"[\w]+", raw, flags=re.UNICODE) if len(t) > 1]
    if not toks:
        return None
    return " OR ".join('"' + t.replace('"', "") + '"' for t in toks)


def project(row: sqlite3.Row, meta: dict, width: int) -> dict:
    content = row["content"] or ""
    return {
        "id": row["record_id"],
        "type": row["type"],
        "priority": row["priority"],
        "scene": row["scene_name"],
        "when": row["timestamp_start"],
        "content": content if width <= 0 else content[:width],
        "superseded_by": meta.get("superseded_by"),
        "supersedes": meta.get("supersedes"),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Read-only live-row query helper for TDAI L1 memory.")
    ap.add_argument("--db", help="vectors.db path (default: $MEMORY_STORE_DB or the default store)")
    ap.add_argument("--search", help="keyword query (FTS5, live rows only)")
    ap.add_argument("--id", help="show one record by id")
    ap.add_argument("--superseded", action="store_true", help="list invalidated rows only")
    ap.add_argument("--stats", action="store_true", help="counts: live, invalidated, fts drift")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--width", type=int, default=200, help="content chars per row (0 = full)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    db = resolve_db(args.db)
    con = connect(db)
    try:
        if args.stats:
            rows = con.execute("SELECT record_id, metadata_json FROM l1_records").fetchall()
            metas = [(r["record_id"], meta_of(r)) for r in rows]
            live = [rid for rid, m in metas if is_live(m)]
            dead = [rid for rid, m in metas if not is_live(m)]
            # drift: the FTS shadow copy of metadata_json disagreeing with l1_records
            drift = 0
            try:
                pairs = con.execute(
                    "SELECT r.record_id AS rid, r.metadata_json AS a, f.metadata_json AS b "
                    "FROM l1_records r JOIN l1_fts f ON f.record_id = r.record_id"
                ).fetchall()
                drift = sum(1 for p in pairs if (p["a"] or "") != (p["b"] or ""))
            except sqlite3.Error:
                drift = -1
            out = {
                "db": str(db),
                "total": len(metas),
                "live": len(live),
                "invalidated": len(dead),
                "fts_metadata_drift": drift,
            }
            print(json.dumps(out, indent=1) if args.json else
                  f"{db}\n  total {out['total']}  live {out['live']}  "
                  f"invalidated {out['invalidated']}  fts_metadata_drift {drift}")
            return 0

        if args.id:
            row = con.execute("SELECT * FROM l1_records WHERE record_id = ?", (args.id,)).fetchone()
            if not row:
                die(f"no such record: {args.id}", 2)
            meta = meta_of(row)
            out = project(row, meta, 0)
            out["metadata"] = meta
            out["live"] = is_live(meta)
            print(json.dumps(out, ensure_ascii=False, indent=1) if args.json else
                  f"{out['id']}  {out['type']}  p{out['priority']}  live={out['live']}\n"
                  f"{out['content']}\n  metadata: {json.dumps(meta, ensure_ascii=False)}")
            return 0

        if args.superseded:
            rows = con.execute(
                "SELECT * FROM l1_records ORDER BY timestamp_start DESC"
            ).fetchall()
            items = []
            for r in rows:
                m = meta_of(r)
                if not is_live(m):
                    items.append(project(r, m, args.width))
            items = items[: args.limit]
            if args.json:
                print(json.dumps(items, ensure_ascii=False, indent=1))
            else:
                for it in items:
                    print(f"- {it['id']} -> {it['superseded_by']}  ({it['when']})\n  {it['content']}")
                if not items:
                    print("no invalidated rows")
            return 0

        if args.search:
            q = fts_query(args.search)
            if not q:
                die("query had no usable tokens", 2)
            try:
                cands = con.execute(
                    "SELECT r.* FROM l1_fts f JOIN l1_records r ON r.record_id = f.record_id "
                    "WHERE l1_fts MATCH ? ORDER BY rank LIMIT ?",
                    (q, args.limit * 5),
                ).fetchall()
            except sqlite3.Error as e:
                die(f"FTS query failed ({e}); the l1_fts table may be missing or changed", 4)
            items = []
            for r in cands:
                m = meta_of(r)
                if is_live(m):
                    items.append(project(r, m, args.width))
                if len(items) >= args.limit:
                    break
            if args.json:
                print(json.dumps(items, ensure_ascii=False, indent=1))
            else:
                for it in items:
                    print(f"- [{it['type']}] p{it['priority']} {it['id']} ({it['when']})\n  {it['content']}")
                if not items:
                    print("no live rows matched")
            return 0

        rows = con.execute(
            "SELECT * FROM l1_records ORDER BY timestamp_start DESC LIMIT ?", (args.limit * 3,)
        ).fetchall()
        items = []
        for r in rows:
            m = meta_of(r)
            if is_live(m):
                items.append(project(r, m, args.width))
            if len(items) >= args.limit:
                break
        if args.json:
            print(json.dumps(items, ensure_ascii=False, indent=1))
        else:
            for it in items:
                print(f"- [{it['type']}] p{it['priority']} {it['id']} ({it['when']})\n  {it['content']}")
        return 0
    finally:
        con.close()


if __name__ == "__main__":
    sys.exit(main())
