#!/usr/bin/env python3
"""Relevance-based prune of ~/.hermes/state.db.

What is deleted (and why):
  1. Superseded duplicate message rows: rows with active=0 AND compacted=0 that are
     byte-identical (every payload column, same role/timestamp) to a visible twin
     (active=1 or compacted=1) carrying the same message_uid in the same session.
     The visible twin holds everything these rows hold; they exist only as the
     soft-archive copies a compaction carry leaves behind. Not deleted: any row
     referenced by a surviving state_meta value (admission results, receipts), rows
     whose content differs from the twin (those hold originals), and rows with no
     visible twin (rewound / "taken back" turns, recoverable).
  2. gateway.local_policy.v1:* receipts whose key session and target session are
     both gone from `sessions` (a deleted session keeps nothing to resume).
  3. system_prompts rows no session references (app's own predicate).
  4. message_rare_rows entries left pointing at deleted messages.

Repoints before delete: tool_attempts.request_row and message_rare_rows.id move to
the visible twin (or drop when the twin already carries the same entry).

Run with --apply to write. Default is a dry run that only reports.
"""
import argparse, base64, gzip, json, os, re, sqlite3, sys, time

DB = os.path.expanduser("~/.hermes/state.db")
ARCHIVE_DIR = os.path.expanduser("~/.hermes/backups/state-db-prune-" + time.strftime("%Y%m%d"))
# (rehearsal runs pass --no-archive)

DEAD_SQL = """
WITH vis AS (
  SELECT session_id, message_uid,
    COALESCE(content,'') c, COALESCE(tool_calls,'') tc, COALESCE(reasoning,'') r,
    COALESCE(reasoning_content,'') rc, COALESCE(reasoning_details,'') rd,
    COALESCE(codex_reasoning_items,'') cri, COALESCE(codex_message_items,'') cmi,
    COALESCE(api_content,'') ac, COALESCE(display_metadata,'') dm,
    COALESCE(tool_name,'') tn, COALESCE(tool_call_id,'') tci, role, timestamp,
    COUNT(*) n, MIN(id) vis_id
  FROM messages WHERE active=1 OR compacted=1 GROUP BY session_id, message_uid HAVING n=1
)
SELECT m.id, v.vis_id, m.session_id
FROM messages m JOIN vis v ON v.session_id=m.session_id AND v.message_uid=m.message_uid
WHERE m.active=0 AND m.compacted=0
  AND COALESCE(m.content,'')=v.c AND COALESCE(m.tool_calls,'')=v.tc AND COALESCE(m.reasoning,'')=v.r
  AND COALESCE(m.reasoning_content,'')=v.rc AND COALESCE(m.reasoning_details,'')=v.rd
  AND COALESCE(m.codex_reasoning_items,'')=v.cri AND COALESCE(m.codex_message_items,'')=v.cmi
  AND COALESCE(m.api_content,'')=v.ac AND COALESCE(m.display_metadata,'')=v.dm
  AND COALESCE(m.tool_name,'')=v.tn AND COALESCE(m.tool_call_id,'')=v.tci
  AND m.role=v.role AND m.timestamp=v.timestamp
"""

ORPHAN_RECEIPT_SQL = """
SELECT key FROM state_meta
WHERE key LIKE 'gateway.local_policy.v1:%'
  AND substr(key, 25) NOT IN (SELECT id FROM sessions)
  AND COALESCE(json_extract(CASE WHEN json_valid(value) THEN value ELSE '{}' END, '$.entry.session_id'), '')
      NOT IN (SELECT id FROM sessions)
"""


def state_meta_protected_ids(con, dead_ids, skip_keys):
    """Message ids any surviving state_meta value mentions (admission results keep
    persisted_turn row ids; local_policy receipts keep request rows)."""
    pat = re.compile(rb"\d{4,7}")
    hit = set()
    for key, val in con.execute("SELECT key, CAST(value AS BLOB) FROM state_meta"):
        if not val or key in skip_keys:
            continue
        for m in pat.finditer(val):
            n = int(m.group(0))
            if n in dead_ids:
                hit.add(n)
    return hit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--no-archive", action="store_true")
    ap.add_argument("--db", default=DB)
    args = ap.parse_args()

    db = os.path.expanduser(args.db)
    con = sqlite3.connect(db, timeout=120, isolation_level=None)
    con.execute("PRAGMA busy_timeout=120000")
    con.row_factory = sqlite3.Row

    before = {
        "file_bytes": os.path.getsize(db),
        "messages": con.execute("SELECT COUNT(*) FROM messages").fetchone()[0],
        "active_messages": con.execute("SELECT COUNT(*) FROM messages WHERE active=1").fetchone()[0],
        "sessions": con.execute("SELECT COUNT(*) FROM sessions").fetchone()[0],
        "state_meta": con.execute("SELECT COUNT(*) FROM state_meta").fetchone()[0],
        "state_meta_bytes": con.execute("SELECT SUM(length(value)) FROM state_meta").fetchone()[0],
        "system_prompts": con.execute("SELECT COUNT(*) FROM system_prompts").fetchone()[0],
    }

    dead = con.execute(DEAD_SQL).fetchall()
    dead_map = {r["id"]: r["vis_id"] for r in dead}
    receipts = [r["key"] for r in con.execute(ORPHAN_RECEIPT_SQL)]
    protected = state_meta_protected_ids(con, set(dead_map), set(receipts))
    deletable = {i: t for i, t in dead_map.items() if i not in protected}
    print(f"dead identical duplicates: {len(dead_map)}  protected by state_meta: {len(protected)}  deletable: {len(deletable)}")
    print(f"orphan local_policy receipts: {len(receipts)}")

    if not args.apply:
        print("dry run — nothing written")
        return

    # ---- archive (undo copy) -------------------------------------------------
    if not args.no_archive:
        os.makedirs(ARCHIVE_DIR, exist_ok=True)
        path = os.path.join(ARCHIVE_DIR, "dead-message-rows.jsonl.gz")
        cols = [r[1] for r in con.execute("PRAGMA table_info(messages)")]
        n = 0
        with gzip.open(path, "wt", compresslevel=6) as fh:
            ids = list(deletable)
            for i in range(0, len(ids), 500):
                chunk = ids[i:i + 500]
                q = f"SELECT * FROM messages WHERE id IN ({','.join('?' * len(chunk))})"
                for row in con.execute(q, chunk):
                    fh.write(json.dumps({c: row[c] for c in cols}, ensure_ascii=False,
                                        default=lambda o: {"__bytes_b64__": base64.b64encode(o).decode()}) + "\n")
                    n += 1
        print(f"archived {n} rows -> {path} ({os.path.getsize(path)/1048576:.1f} MB)")
        with open(os.path.join(ARCHIVE_DIR, "README.md"), "w") as fh:
            fh.write("# state.db prune 2026-12-31\n\n"
                     "dead-message-rows.jsonl.gz holds the superseded duplicate message rows removed from\n"
                     "~/.hermes/state.db (active=0, compacted=0 copies identical to a visible twin).\n"
                     "Each line is one `messages` row; restoring means INSERT back by id.\n")

    # ---- apply in one transaction -------------------------------------------
    t0 = time.time()
    con.execute("BEGIN IMMEDIATE")
    try:
        # recompute the dead set inside the write transaction, keep the intersection
        cur = con.execute(DEAD_SQL).fetchall()
        cur_map = {r["id"]: r["vis_id"] for r in cur if r["id"] in deletable}
        con.execute("CREATE TEMP TABLE dead_ids (id INTEGER PRIMARY KEY, twin INTEGER)")
        con.executemany("INSERT INTO temp.dead_ids VALUES (?,?)", list(cur_map.items()))
        print(f"recomputed inside txn: {len(cur_map)} rows to delete")

        # 1. tool_attempts -> twin (or drop when the twin already has that attempt)
        con.execute("""UPDATE tool_attempts SET request_row = (SELECT twin FROM temp.dead_ids d WHERE d.id = tool_attempts.request_row)
                       WHERE request_row IN (SELECT id FROM temp.dead_ids)
                         AND NOT EXISTS (SELECT 1 FROM tool_attempts t2, temp.dead_ids d
                                         WHERE d.id = tool_attempts.request_row AND t2.request_row = d.twin
                                           AND t2.call_uid = tool_attempts.call_uid AND t2.attempt_uid = tool_attempts.attempt_uid)""")
        con.execute("DELETE FROM tool_attempts WHERE request_row IN (SELECT id FROM temp.dead_ids)")

        # 2. message_rare_rows -> twin (or drop when the twin already has the entry)
        con.execute("""UPDATE message_rare_rows SET id = (SELECT twin FROM temp.dead_ids d WHERE d.id = message_rare_rows.id)
                       WHERE id IN (SELECT id FROM temp.dead_ids)
                         AND NOT EXISTS (SELECT 1 FROM message_rare_rows r2, temp.dead_ids d
                                         WHERE d.id = message_rare_rows.id AND r2.session_id = message_rare_rows.session_id
                                           AND r2.kind = message_rare_rows.kind AND r2.id = d.twin)""")
        con.execute("DELETE FROM message_rare_rows WHERE id IN (SELECT id FROM temp.dead_ids)")

        # 3. the duplicate rows themselves (FTS triggers fire per row)
        con.execute("DELETE FROM messages WHERE id IN (SELECT id FROM temp.dead_ids)")
        deleted_msgs = con.execute("SELECT changes()").fetchone()[0]

        # 4. orphan receipts
        if receipts:
            for i in range(0, len(receipts), 200):
                chunk = receipts[i:i + 200]
                con.execute(f"DELETE FROM state_meta WHERE key IN ({','.join('?' * len(chunk))})", chunk)

        # 5. system prompts nothing references (same predicate as
        #    persistence.sqlite.conversation._store.core._delete_unreferenced_system_prompts)
        sp_before = con.execute("SELECT COUNT(*) FROM system_prompts").fetchone()[0]
        con.execute(
            "DELETE FROM system_prompts WHERE NOT EXISTS ("
            "SELECT 1 FROM sessions WHERE sessions.system_prompt_hash = system_prompts.hash) AND NOT EXISTS ("
            "SELECT 1 FROM sessions WHERE sessions.tool_names = system_prompts.hash)"
        )
        sp_after = con.execute("SELECT COUNT(*) FROM system_prompts").fetchone()[0]

        # 6. any rare rows still pointing nowhere
        con.execute("DELETE FROM message_rare_rows WHERE id NOT IN (SELECT id FROM messages)")

        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise

    print(f"applied in {time.time()-t0:.1f}s: messages deleted={deleted_msgs}, "
          f"receipts deleted={len(receipts)}, system_prompts {sp_before}->{sp_after}")

    after = {
        "file_bytes": os.path.getsize(db),
        "messages": con.execute("SELECT COUNT(*) FROM messages").fetchone()[0],
        "active_messages": con.execute("SELECT COUNT(*) FROM messages WHERE active=1").fetchone()[0],
        "sessions": con.execute("SELECT COUNT(*) FROM sessions").fetchone()[0],
        "state_meta": con.execute("SELECT COUNT(*) FROM state_meta").fetchone()[0],
        "state_meta_bytes": con.execute("SELECT SUM(length(value)) FROM state_meta").fetchone()[0],
        "system_prompts": con.execute("SELECT COUNT(*) FROM system_prompts").fetchone()[0],
        "freelist": con.execute("PRAGMA freelist_count").fetchone()[0],
        "page_count": con.execute("PRAGMA page_count").fetchone()[0],
    }
    print("before:", json.dumps(before))
    print("after :", json.dumps(after))
    print("quick_check:", con.execute("PRAGMA quick_check").fetchone()[0])
    print("rare_orphans:", con.execute("SELECT COUNT(*) FROM message_rare_rows WHERE id NOT IN (SELECT id FROM messages)").fetchone()[0])
    print("fts orphans:", con.execute("SELECT COUNT(*) FROM messages_fts WHERE rowid NOT IN (SELECT id FROM messages)").fetchone()[0])


if __name__ == "__main__":
    main()
