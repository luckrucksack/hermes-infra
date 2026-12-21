#!/usr/bin/env python3
"""L1 memory hygiene pass — 2026-08-03.

Best practices applied (Hindsight / Hy-Memory evolution-chain framework):
  - PROVENANCE: supersede via metadata_json (superseded_by), never delete.
  - MERGE: near-duplicate captures collapse to one canonical record; unique
    tails are appended so no information is lost.
  - SECRETS: live API keys / bot tokens redacted from record content.
  - STAMP: records missing metadata_json get minimal metadata (clears the
    "vector but NO metadata (orphan)" warnings and makes retrieval filterable).

Run: python3 ~/.hermes/scripts/memory-hygiene.py

Secrets policy: no credential is ever hardcoded here. The Discord bot token to
redact is read from DISCORD_BOT_TOKEN (env) or ~/.hermes/.env at runtime.
"""
import json, os, re, sqlite3, shutil, subprocess, sys, datetime

DB = "/Users/chriscoon/.memory-tencentdb/memory-tdai/vectors.db"
BACKUP = DB + ".pre-hygiene-" + datetime.date.today().isoformat() + ".bak"
TODAY = "2026-08-03"

def log(msg): print(msg, flush=True)

# ── 0. Consistent backup (WAL-safe) ────────────────────────────────────────
subprocess.run(["sqlite3", DB, f".backup '{BACKUP}'"], check=True)
log(f"backup -> {BACKUP}")

con = sqlite3.connect(DB, timeout=30)
cur = con.cursor()

def full_ids(prefix):
    """Resolve full record_id from a 24-char prefix."""
    rows = cur.execute(
        "SELECT record_id, content FROM l1_records WHERE record_id LIKE ?", (prefix + "%",)
    ).fetchall()
    return rows

def set_meta(record_id, meta):
    cur.execute(
        "UPDATE l1_records SET metadata_json=? WHERE record_id=?",
        (json.dumps(meta, ensure_ascii=False), record_id),
    )

def append_content(record_id, extra):
    cur.execute(
        "UPDATE l1_records SET content = content || ? WHERE record_id=?",
        (extra, record_id),
    )

stats = {"redacted": 0, "merged": 0, "superseded": 0, "stamped": 0}

# ── 1. Redact secrets across ALL records ───────────────────────────────────
def _discord_token():
    """Token used for redaction — read from env, else ~/.hermes/.env. Never hardcoded."""
    tok = (os.environ.get("DISCORD_BOT_TOKEN") or "").strip()
    if tok:
        return tok
    try:
        with open(os.path.expanduser("~/.hermes/.env"), encoding="utf-8") as fh:
            for line in fh:
                key, _, val = line.partition("=")
                if key.strip() == "DISCORD_BOT_TOKEN":
                    return val.strip().strip('"').strip("'")
    except OSError as exc:
        print("memory-hygiene: cannot read ~/.hermes/.env: %s" % exc, file=sys.stderr)
    return ""

SECRETS = [s for s in (_discord_token(),) if s]
if not SECRETS:
    log("  !! DISCORD_BOT_TOKEN not found in env or ~/.hermes/.env — token redaction SKIPPED")
else:
    log(f"  token loaded for redaction ({len(SECRETS[0])} chars)")
for rec_id, content in cur.execute("SELECT record_id, content FROM l1_records").fetchall():
    new = content
    for s in SECRETS:
        if s in new:
            new = new.replace(s, "[REDACTED]")
            stats["redacted"] += 1
    # Composio API keys (ak_ prefix, 10+ alnum chars)
    new2 = re.sub(r"ak_[A-Za-z0-9]{10,}", "[REDACTED]", new)
    if new2 != new:
        stats["redacted"] += 1
        new = new2
    if new != content:
        cur.execute("UPDATE l1_records SET content=? WHERE record_id=?", (new, rec_id))
        log(f"  redacted secrets in {rec_id[:26]}")

# ── 2. Merge near-duplicate clusters (canonical + supersede) ───────────────
MERGE_PLAN = [
    # (canonical prefix, [dup prefixes], unique-tail-from-dup -> append to canonical)
    (
        "m_1784020989099_8e63",
        ["m_1784020989099_69a3"],
        " 用户需要输入/reset来加载所有77个Composio Google Drive工具。",
    ),
    (
        "m_1784544081474_1204",
        ["m_1784544081474_4351"],
        " The user had set an OpenRouter spending limit which caught the $8 bill and prevented "
        "it from becoming $800. The user asked to check if OpenRouter API is plugged into Hermes "
        "and enable it if not, advising against reinventing the wheel.",
    ),
]
for canon_pfx, dups, tail in MERGE_PLAN:
    canon_rows = full_ids(canon_pfx)
    if not canon_rows:
        log(f"  !! canonical not found: {canon_pfx}")
        continue
    canon_id, canon_content = canon_rows[0]
    if tail.strip() and tail.strip() not in canon_content:
        append_content(canon_id, tail)
    merged_from = []
    for dup_pfx in dups:
        for dup_id, dup_content in full_ids(dup_pfx):
            if dup_id == canon_id:
                continue
            set_meta(dup_id, {
                "superseded_by": canon_id,
                "supersede_reason": "duplicate capture merged into canonical record",
                "superseded_on": TODAY,
            })
            merged_from.append(dup_id)
            stats["merged"] += 1
    if merged_from:
        set_meta(canon_id, {"merged_from": merged_from, "merged_on": TODAY})
        log(f"  merged {len(merged_from)} dup(s) into {canon_id[:26]}")

# DM-system instruction trio: 84f2 (canonical) + 662b + baf0 — three captures
# of the same instruction set where point 7 drifted. Canonical gains points
# 8-9 preserving the other two variants' content.
dm_rows = full_ids("m_1784667310629_84f2")
dm_dups = full_ids("m_1784667310629_662b") + full_ids("m_1784667310629_baf0")
if dm_rows:
    canon_id = dm_rows[0][0]
    dm_tail = (
        " 8) For multi-agent teamwork, subagent file changes should not halt everything — the "
        "parent agent relays changes to the user and other agents so everyone stays aware; the "
        "parent agent is the information hub. 9) Prefer nuanced reasoning over knee-jerk extreme "
        "rule changes (e.g., from ALL to NONE); evaluate each warning type and apply the right "
        "response, not treating all warnings uniformly."
    )
    append_content(canon_id, dm_tail)
    merged_from = []
    for dup_id, _ in dm_dups:
        if dup_id == canon_id:
            continue
        set_meta(dup_id, {
            "superseded_by": canon_id,
            "supersede_reason": "duplicate capture of same instruction set (drifted point 7) — merged",
            "superseded_on": TODAY,
        })
        merged_from.append(dup_id)
        stats["merged"] += 1
    if merged_from:
        set_meta(canon_id, {"merged_from": merged_from, "merged_on": TODAY})
        log(f"  merged {len(merged_from)} DM-instruction dup(s) into {canon_id[:26]}")

# ── 3. Supersede stale / wrong facts (provenance retained) ─────────────────
SUPERSEDE = [
    ("m_1782988804465_f1d5", "", "stale — keys rotated; all current keys verified working 2026-08-03"),
    ("m_1785130188591_3581", "", "stale — Hermes updated to current upstream (v2026.7.30) on 2026-08-03"),
    ("m_1784544081474_119d", "", "stale — version claim outdated; now v2026.7.30-783"),
    ("m_1785746548780_2d9c", "", "superseded — browser.engine=camofox is the ACTIVE default; 'built-in browser disabled' was inaccurate"),
    ("m_1785096228240_9d44", "", "resolved — remote login works via HERMES_WEBUI_PASSWORD"),
    ("m_1785237305537_1c04", "", "scope updated — tables banned in ALL output (hard constraint, reaffirmed Aug 2026), not just iPhone"),
    ("m_1782988804464_30c4", "", "superseded — vision models researched and configured (Jul 20)"),
]
kimi_canon = full_ids("m_1784544081474_1204")
kimi_id = kimi_canon[0][0] if kimi_canon else ""
for pfx, superseded_by, reason in SUPERSEDE:
    for rec_id, _ in full_ids(pfx):
        set_meta(rec_id, {
            "superseded_by": superseded_by or None,
            "supersede_reason": reason,
            "superseded_on": TODAY,
        })
        stats["superseded"] += 1
        log(f"  superseded {rec_id[:26]} — {reason[:60]}")
# Kimi initial-switch record points at the merged canonical
for rec_id, _ in full_ids("m_1784544081474_3db1"):
    set_meta(rec_id, {
        "superseded_by": kimi_id,
        "supersede_reason": "duplicate capture — merged into canonical Kimi K3 billing record",
        "superseded_on": TODAY,
    })
    stats["superseded"] += 1
    log(f"  superseded {rec_id[:26]} -> {kimi_id[:26]}")

# ── 4. Stamp empty metadata_json (clears orphan warnings) ──────────────────
stamped = cur.execute(
    "UPDATE l1_records SET metadata_json=? "
    "WHERE metadata_json IS NULL OR metadata_json='' OR metadata_json='{}'",
    (json.dumps({"backfilled": TODAY, "hygiene": "consolidation"}),),
)
stats["stamped"] = stamped.rowcount

con.commit()

# ── 5. Verify ──────────────────────────────────────────────────────────────
sup = cur.execute("SELECT COUNT(*) FROM l1_records WHERE metadata_json LIKE '%superseded_by%'").fetchone()[0]
active = cur.execute("SELECT COUNT(*) FROM l1_records WHERE metadata_json IS NULL OR metadata_json='' OR metadata_json='{}'").fetchone()[0]
red = cur.execute("SELECT COUNT(*) FROM l1_records WHERE content LIKE '%[REDACTED]%'").fetchone()[0]
total = cur.execute("SELECT COUNT(*) FROM l1_records").fetchone()[0]
con.close()
log(f"\nDONE — stats: {stats}")
log(f"verify — total={total} superseded={sup} active={active} redacted-records={red}")
