#!/usr/bin/env python3
"""Repeatable recall eval for the TDAI memory store.

Runs the grounded corpus (references/eval-corpus.json) through the live
retrieval path — the sidecar's POST /search/memories, the same endpoint the
memory_tencentdb search tools use — and scores string match. No LLM judge:
matching is normalized substring, so a run costs $0 and ~0.3 s per question.

Scores
  recall@k    passed / total. A question passes when its expected answer
              appears in any of the top-k results. This is the headline number.
  precision@k mean over questions of (returned rows that carry the expected
              answer) / (rows returned). Rows are mapped back to record ids by
              content, locally.
  mrr         mean reciprocal rank of the first passing result.
  strategy    which retrieval path answered (hybrid / fts / embedding) — if
              this is never "hybrid", the vector half is dead and recall is
              keyword-only.

    python3 scripts/memory_eval.py                 # headline + per-question
    python3 scripts/memory_eval.py --limit 5 --json
    python3 scripts/memory_eval.py --verify-grounding   # corpus vs store only

Exit: 0 ran, 3 sidecar/store/corpus problem.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
CORPUS = SKILL / "references" / "eval-corpus.json"
DEFAULT_DB = Path.home() / ".memory-tencentdb" / "memory-tdai" / "vectors.db"
ENV_FILE = Path.home() / ".hermes" / ".env"
DEFAULT_URL = "http://127.0.0.1:8420"


def die(msg: str, code: int = 3) -> "NoReturn":  # type: ignore[name-defined]
    print(f"memory_eval: FAILED: {msg}", file=sys.stderr)
    raise SystemExit(code)


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "").lower()
    return re.sub(r"\s+", " ", s).strip()


def api_key() -> str:
    key = os.environ.get("TDAI_GATEWAY_API_KEY") or os.environ.get("MEMORY_TENCENTDB_GATEWAY_API_KEY")
    if key:
        return key.strip()
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
            for name in ("TDAI_GATEWAY_API_KEY=", "MEMORY_TENCENTDB_GATEWAY_API_KEY="):
                if line.startswith(name):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def search(url: str, key: str, query: str, limit: int) -> dict:
    body = json.dumps({"query": query, "limit": limit}).encode()
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(f"{url}/search/memories", data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read().decode(errors='replace')[:200]}"
            if e.code in (401, 403):
                break
        except Exception as e:  # noqa: BLE001 - network flake, retry
            last = str(e)
        time.sleep(0.4 * (attempt + 1))
    die(f"search failed for {query!r}: {last}")


def split_blocks(text: str) -> list[str]:
    """The sidecar returns one markdown block per memory ('- **[type]** ...')."""
    parts = re.split(r"\n-\s\*\*\[", text or "")
    return [p.strip() for p in parts[1:]]


def load_records(db: Path) -> dict[str, str]:
    if not db.exists():
        return {}
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return {rid: norm(c) for rid, c in con.execute("SELECT record_id, content FROM l1_records")}
    except sqlite3.Error:
        return {}
    finally:
        con.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Score TDAI memory recall against the grounded corpus.")
    ap.add_argument("--corpus", default=str(CORPUS))
    ap.add_argument("--limit", type=int, default=5, help="results per question (default 5)")
    ap.add_argument("--url", default=os.environ.get("TDAI_GATEWAY_URL", DEFAULT_URL))
    ap.add_argument("--db", default=os.environ.get("MEMORY_STORE_DB") or str(DEFAULT_DB),
                    help="store used only to map results back to record ids")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--verify-grounding", action="store_true",
                    help="check every expected answer against its source record; no search")
    args = ap.parse_args()

    corpus_path = Path(os.path.expanduser(args.corpus))
    if not corpus_path.exists():
        die(f"corpus not found: {corpus_path}")
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    items = corpus.get("items") or die("corpus has no items")

    db = Path(os.path.expanduser(args.db))
    if db.is_dir():
        db = db / "vectors.db"
    records = load_records(db)

    if args.verify_grounding:
        bad = []
        for it in items:
            src = it.get("source_record")
            if src not in records:
                bad.append((it["id"], "source record missing from store"))
            elif norm(it["expect"]) not in records[src]:
                bad.append((it["id"], "expected answer not in source record"))
        print(json.dumps({"items": len(items), "ungrounded": bad}, indent=1) if args.json else
              f"{len(items)} items, {len(bad)} ungrounded")
        for b in bad:
            print(f"  {b[0]}: {b[1]}")
        return 0 if not bad else 3

    key = api_key()
    passed = 0
    precisions: list[float] = []
    rr: list[float] = []
    strategies: dict[str, int] = {}
    rows = []
    for it in items:
        res = search(args.url, key, it["question"], args.limit)
        strategies[res.get("strategy", "?")] = strategies.get(res.get("strategy", "?"), 0) + 1
        blocks = split_blocks(res.get("results") or "")
        wants = [norm(it["expect"])] + [norm(a) for a in it.get("alt") or [] if a]
        rank = None
        relevant = 0
        for i, blk in enumerate(blocks):
            nb = norm(blk)
            hit = any(w and w in nb for w in wants)
            if hit and rank is None:
                rank = i + 1
            if hit:
                relevant += 1
        ok = rank is not None
        passed += ok
        precisions.append(relevant / len(blocks) if blocks else 0.0)
        rr.append(1.0 / rank if rank else 0.0)
        rows.append({
            "id": it["id"],
            "pass": ok,
            "rank": rank,
            "returned": len(blocks),
            "strategy": res.get("strategy"),
            "question": it["question"],
            "expect": it["expect"],
        })

    total = len(rows)
    summary = {
        "date": time.strftime("%Y-%m-%d"),
        "score_recall_at_k": round(100.0 * passed / total, 1),
        "passed": passed,
        "total": total,
        "k": args.limit,
        "precision_at_k": round(sum(precisions) / total, 3),
        "mrr": round(sum(rr) / total, 3),
        "strategies": strategies,
        "cost_usd": 0.0,
    }
    if args.json:
        print(json.dumps({"summary": summary, "items": rows}, ensure_ascii=False, indent=1))
        return 0

    print(f"recall@{args.limit}: {summary['score_recall_at_k']}%  ({passed}/{total})")
    print(f"precision@{args.limit}: {summary['precision_at_k']}   mrr: {summary['mrr']}   "
          f"strategy: {strategies}   cost: $0")
    print("")
    for r in rows:
        mark = "PASS" if r["pass"] else "FAIL"
        where = f"rank {r['rank']}/{r['returned']}" if r["pass"] else f"0/{r['returned']}"
        print(f"  {mark} {r['id']} {where:<10} {r['question']}  -> {r['expect']!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
