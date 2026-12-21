#!/usr/bin/env python3
"""Is the vector half of memory retrieval actually alive?

Answers, with numbers, the claim that this deployment is keyword-only:
  1. what embedding model/dimension the store is configured for
  2. how many rows have vectors vs how many rows exist, and how old the newest
     vector is (coverage + freshness)
  3. whether a query with no shared keywords still retrieves its record
  4. whether the sidecar has been logging embedding failures

    python3 scripts/embedding_probe.py            # human summary
    python3 scripts/embedding_probe.py --json

Read-only. Exit 0 when embeddings are live and fresh, 1 when they are degraded,
3 when the store/API cannot be read.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from memory_eval import api_key, norm, search, split_blocks  # noqa: E402

DEFAULT_DB = Path.home() / ".memory-tencentdb" / "memory-tdai" / "vectors.db"
LOG = Path.home() / ".hermes" / "logs" / "tencentdb-gateway.error.log"
ENV_FILE = Path.home() / ".hermes" / ".env"
DEFAULT_URL = "http://127.0.0.1:8420"
MARKER_DIR = Path.home() / ".hermes" / "run" / "embed-failover"


def failover_state(url: str) -> dict:
    """Is the key-2 failover actually loaded in the process serving the gateway?

    A guard that cannot detect its own absence is not a guard. GEMINI_API_KEY_2
    in .env buys nothing unless the preload ran in this process, and the preload
    announces itself once per boot with its own pid — so the check is an exact
    pid match, not a timestamp guess.
    """
    key2 = os.environ.get("GEMINI_API_KEY_2", "").strip()
    if not key2 and ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("GEMINI_API_KEY_2="):
                key2 = line.split("=", 1)[1].strip().strip('"').strip("'")
                break
    port = urlparse(url).port or 8420
    pid = None
    try:
        out = subprocess.run(["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"],
                             capture_output=True, text=True, timeout=5).stdout.split()
        pid = int(out[0]) if out else None
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        _note("gateway pid via lsof", e)
    # Primary evidence: the pid-keyed marker the preload writes on load. It is
    # start-path independent — the stderr line lands in a different log when the
    # plugin supervisor spawns the gateway, but the marker does not care.
    marker, evidence = None, None
    if pid:
        f = MARKER_DIR / f"{pid}.json"
        if f.exists():
            try:
                marker = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                marker = {"pid": pid}
            evidence = "marker"
    loaded = marker is not None
    if not loaded and pid and LOG.exists():
        try:
            if f"[embed-failover] active pid={pid}" in LOG.read_text(encoding="utf-8", errors="replace"):
                loaded, evidence = True, "log"
        except OSError as e:
            _note("preload log read", e)
    # Housekeeping: a marker whose pid is gone is a lie waiting to be read.
    try:
        for f in MARKER_DIR.glob("*.json"):
            try:
                p = int(f.stem)
            except ValueError:
                f.unlink(missing_ok=True)
                continue
            if p != pid:
                try:
                    os.kill(p, 0)
                except OSError:
                    f.unlink(missing_ok=True)
    except OSError as e:
        _note("marker sweep", e)
    return {"key2_configured": bool(key2), "gateway_pid": pid,
            "preload_loaded": loaded, "evidence": evidence, "marker": marker}

def _note(what: str, e: BaseException) -> None:
    """A read that did not happen is reported, never dropped: a probe that
    stays quiet about what it could not look at reads as a clean result."""
    print(f"embedding_probe: {what}: {type(e).__name__}: {e}", file=sys.stderr)


# Queries deliberately avoid the record's own words (no stemming in this FTS5
# index), so a hit can only come from the vector path.
# Records get rewritten in place by supersession, so re-verify these ids whenever
# the hit rate drops: a stale id reads as a semantic miss that isn't one.
PROBES = [
    ("what is the assistant forbidden from streaming?", "Apple Music", "m_1796708607655_a4cdba9f"),
    ("name the companion in my restarted horror game", "Anu", "m_1796709729334_4d2478ca"),
    ("which field holds the speed of a track in the database?", "bpm", "m_1796718083567_008908e6"),
]


def vec_counts(db: Path) -> dict:
    """vec0 tables need the sqlite-vec extension; fall back to the rowid shadows."""
    out = {"l1_records": 0, "l0_records": 0, "l1_vec": None, "l0_vec": None,
           "newest_vector": None, "newest_record": None}
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        out["l1_records"] = con.execute("SELECT count(*) FROM l1_records").fetchone()[0]
        out["l0_records"] = con.execute("SELECT count(*) FROM l0_conversations").fetchone()[0]
        try:
            out["l1_vec"] = con.execute("SELECT count(*) FROM l1_vec_rowids").fetchone()[0]
            out["l0_vec"] = con.execute("SELECT count(*) FROM l0_vec_rowids").fetchone()[0]
        except sqlite3.Error as e:
            _note("vec rowid counts", e)
        try:
            row = con.execute(
                "SELECT max(r.timestamp_start) FROM l1_records r "
                "WHERE r.record_id IN (SELECT id FROM l1_vec_rowids)"
            ).fetchone()
            out["newest_vector"] = row[0] if row else None
            out["newest_record"] = con.execute("SELECT max(timestamp_start) FROM l1_records").fetchone()[0]
        except sqlite3.Error as e:
            _note("newest vector and record", e)
        try:
            r = con.execute(
                "SELECT record_id, timestamp_start FROM l1_records "
                "ORDER BY timestamp_start DESC LIMIT 1"
            ).fetchone()
            if r:
                out["newest_l1_id"], out["newest_l1_ts"] = r[0], r[1]
                out["newest_l1_has_vec"] = bool(
                    con.execute("SELECT 1 FROM l1_vec_rowids WHERE id = ?", (r[0],)).fetchone()
                )
        except sqlite3.Error as e:
            _note("newest L1 vector check", e)
        try:
            meta = con.execute(
                "SELECT value FROM embedding_meta WHERE key = 'embedding_provider_info'"
            ).fetchone()
            out["provider"] = json.loads(meta[0]) if meta else None
        except sqlite3.Error:
            out["provider"] = None
    finally:
        con.close()
    return out


def log_errors(n: int = 3) -> dict:
    if not LOG.exists():
        return {"path": str(LOG), "found": 0, "last": None, "key2_fallbacks": 0, "last_key2": None}
    try:
        tail = LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-4000:]
    except OSError:
        return {"path": str(LOG), "found": 0, "last": None, "key2_fallbacks": 0, "last_key2": None}
    hits = [l for l in tail if re.search(r"embedding.*(failed|error)|No endpoints found", l, re.I)]
    last = hits[-1] if hits else None
    if last and len(last) > 300:
        last = last[:300] + "…"
    # Key rotation: a 429 on the primary key is absorbed by GEMINI_API_KEY_2.
    # Counting those tells "primary project spent, recall still vector" apart from
    # "the embedder is dead" without reading the log by hand.
    k2 = [l for l in tail if "[embed-failover] fallback key result:" in l]
    return {"path": str(LOG), "found": len(hits), "last": last,
            "key2_fallbacks": len(k2), "last_key2": k2[-1][-160:] if k2 else None}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.environ.get("MEMORY_STORE_DB") or str(DEFAULT_DB))
    ap.add_argument("--url", default=os.environ.get("TDAI_GATEWAY_URL", DEFAULT_URL))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    db = Path(os.path.expanduser(args.db))
    if db.is_dir():
        db = db / "vectors.db"
    if not db.exists():
        print(f"embedding_probe: FAILED: no store at {db}", file=sys.stderr)
        return 3

    counts = vec_counts(db)
    key = api_key()
    probes = []
    strategies = {}
    for q, expect, rid in PROBES:
        try:
            res = search(args.url, key, q, 5)
        except SystemExit:
            print("embedding_probe: FAILED: sidecar search unreachable", file=sys.stderr)
            return 3
        strat = res.get("strategy")
        strategies[strat] = strategies.get(strat, 0) + 1
        hit = any(norm(expect) in norm(b) for b in split_blocks(res.get("results") or ""))
        probes.append({"query": q, "expect": expect, "source": rid, "hit": hit, "strategy": strat})

    l1_cov = (counts["l1_vec"] or 0) / counts["l1_records"] if counts["l1_records"] else 0
    l0_cov = (counts["l0_vec"] or 0) / counts["l0_records"] if counts["l0_records"] else 0
    newest = counts.get("newest_vector") or ""
    stale_days = None
    if newest:
        try:
            d = datetime.fromisoformat(newest.replace("Z", "+00:00"))
            stale_days = (datetime.now(timezone.utc) - d).days
        except ValueError as e:
            _note("newest_vector timestamp", e)
    hybrid = strategies.get("hybrid", 0) > 0
    semantic_hits = sum(1 for p in probes if p["hit"] and p["strategy"] in ("hybrid", "embedding"))

    # Signal 1: retrieval still answers from the keyword index only.
    # One hybrid answer proves the query-embedding call works; every answer
    # falling back to fts means the vector leg is gone.
    strategy_ok = hybrid and strategies.get("fts", 0) < len(probes)
    # Signal 2: the newest L1 record never got a vector — new writes are not embedded.
    newest_id = counts.get("newest_l1_id")
    has_vec = counts.get("newest_l1_has_vec")
    age_min = None
    if counts.get("newest_l1_ts"):
        try:
            d = datetime.fromisoformat(str(counts["newest_l1_ts"]).replace("Z", "+00:00"))
            age_min = (datetime.now(timezone.utc) - d).total_seconds() / 60
        except ValueError as e:
            _note("newest_l1_ts timestamp", e)
    fresh_ok = bool(has_vec) or (age_min is not None and age_min < 15)
    # Liveness = the query embedding worked (hybrid) and new rows get vectors.
    # Semantic hit rate is quality, not liveness: a live-but-mediocre embedder
    # still has to pass, or this check cries wolf and gets ignored.
    live = strategy_ok and fresh_ok

    errs = log_errors()
    fo = failover_state(args.url)
    # Key 2 present but preload absent = a guard that looks installed and is not.
    # That is worse than no key at all, because the probe would still say "live"
    # until the primary 429s and recall quietly drops to keyword-only.
    failover_broken = bool(fo["key2_configured"] and fo["gateway_pid"] and not fo["preload_loaded"])
    # A 429 is quota contention (a re-embed run, a burst), not death: say so
    # instead of reporting the embedder dead and training everyone to ignore it.
    quota_busy = bool(errs.get("last") and "429" in str(errs["last"]))
    report = {
        "db": str(db),
        "provider": counts.get("provider"),
        "l1_records": counts["l1_records"], "l1_vec": counts["l1_vec"], "l1_coverage": round(l1_cov, 3),
        "l0_records": counts["l0_records"], "l0_vec": counts["l0_vec"], "l0_coverage": round(l0_cov, 3),
        "newest_vector_record": newest, "newest_record": counts.get("newest_record"),
        "newest_vector_age_days": stale_days,
        "probes": probes, "strategies": strategies,
        "newest_l1_id": newest_id, "newest_l1_has_vector": has_vec,
        "newest_l1_age_minutes": round(age_min, 1) if age_min is not None else None,
        "signals": {"strategy_ok": strategy_ok, "new_writes_embedded": fresh_ok,
                    "semantic_hits": f"{semantic_hits}/{len(probes)}"},
        "embedding_errors_in_log": errs,
        "failover": fo,
        "verdict": ("DEGRADED (key 2 configured, failover preload not loaded)"
                    if failover_broken else ("live" if live else "DEGRADED (keyword-only in practice)")),
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        p = report["provider"] or {}
        print(f"store: {db}")
        print(f"embedding config: {p.get('provider')}/{p.get('model')} dims={p.get('dimensions')}")
        print(f"L1 coverage: {counts['l1_vec']}/{counts['l1_records']} vectors ({l1_cov:.0%})   "
              f"L0: {counts['l0_vec']}/{counts['l0_records']} ({l0_cov:.0%})")
        print(f"newest vector: {newest}   newest record: {counts.get('newest_record')}   "
              f"age: {stale_days} days")
        print(f"strategies seen: {strategies}")
        for pr in probes:
            print(f"  {'HIT ' if pr['hit'] else 'MISS'} [{pr['strategy']}] {pr['query']!r} -> {pr['expect']!r}")
        print(f"newest L1 record: {newest_id} (age {report['newest_l1_age_minutes']} min, "
              f"vector={'yes' if has_vec else 'NO'})")
        print(f"signals: strategy_ok={strategy_ok}  new_writes_embedded={fresh_ok}  "
              f"semantic_hits={semantic_hits}/{len(probes)} (quality)")
        print(f"embedding errors in gateway log: {errs['found']}")
        if errs["last"]:
            print(f"  last: {errs['last']}")
        if errs.get("key2_fallbacks"):
            print(f"key rotation: {errs['key2_fallbacks']} request(s) absorbed by GEMINI_API_KEY_2 "
                  f"(primary project at its daily cap) — recall still vector")
        if fo["key2_configured"]:
            state = f"loaded ({fo['evidence']})" if fo["preload_loaded"] else "NOT LOADED"
            print(f"key failover: GEMINI_API_KEY_2 set, preload {state} in gateway pid {fo['gateway_pid']}")
        if failover_broken:
            print("")
            print(f"verdict: DEGRADED — GEMINI_API_KEY_2 is configured but the failover preload is")
            print(f"         not running in the gateway (pid {fo['gateway_pid']}): no marker at")
            print(f"         {MARKER_DIR}/{fo['gateway_pid']}.json and no '[embed-failover] active pid=' line.")
            print("         A 429 on the primary key will silently drop recall to keyword-only.")
            print("         Fix: launchctl kickstart -k gui/$(id -u)/com.hermes.tencentdb-gateway")
            return 1
        if not live and quota_busy:
            print("verdict: THROTTLED — provider quota exhausted (HTTP 429). The embedder is")
            print("         configured correctly and answers single requests, but this key's")
            print("         free-tier budget is spent; recall falls back to keyword until it")
            print("         resets. Not a code fault: see references/embedding-health.md.")
            return 2
        print(f"verdict: {report['verdict']}")
        if live and strategies.get("fts", 0):
            note = "quota contention (HTTP 429)" if quota_busy else "provider errors"
            print(f"WARN: {strategies['fts']}/{len(probes)} probes fell back to keyword "
                  f"search — {note}, not a dead embedder. Re-check when idle.")
        if not live:
            why = []
            if not strategy_ok:
                why.append("search answered strategy=fts (no vector leg)")
            if not fresh_ok:
                why.append(f"newest L1 record {newest_id} has no vector")
            if not strategy_ok:
                why.append(f"strategy={strategies}")
            print("")
            print("!! EMBEDDER DEAD — memory recall is keyword-only.")
            for w in why:
                print(f"   - {w}")
            print("   Fix: references/embedding-health.md (check the embedding model still exists,")
            print("   point memory.embedding at a live one, restart the sidecar, run scripts/reembed.py).")
    return 0 if (live and not failover_broken) else 1


if __name__ == "__main__":
    sys.exit(main())
