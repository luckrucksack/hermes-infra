#!/usr/bin/env python3
"""Memory contradiction scan — read-only pass feeding memory-dream Phase 2.

Candidates: FTS5 overlap between L1 records (local, free, mirrors how
recall actually surfaces records). Verdicts: the Gemini Decisions API
(gemini-decision-1) answers two atomic questions per pair — contradicts
(noul) and relation (choice) — 40 pairs per call, gated at P >= 0.70.

Read-only on the store. Flags are written to
~/.hermes/memory-dream/contradictions.json (overwrite per pass) and printed.
Exit codes: 0 ok (flags may be empty), 1 usage/env error (no GEMINI_API_KEY),
2 judge unavailable (every retry failed — a dead judge never reads as clean).

Target store: default unless MEMORY_STORE_DB=<store>/vectors.db (profiles).
"""
import json
import math
import os
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

OUT = Path.home() / ".hermes" / "memory-dream" / "contradictions.json"
STOPWORDS = {
    "a", "an", "the", "of", "on", "in", "at", "to", "for", "with", "and",
    "or", "is", "was", "were", "are", "be", "been", "it", "its", "he", "she",
    "they", "them", "this", "that", "these", "those", "user", "agent",
    "asked", "said", "says", "from", "have", "has", "had", "not", "no",
    "but", "by", "as", "so", "if", "then", "what", "when", "who", "does",
    "did", "can", "could", "would", "should", "will", "about",
}
TOKEN_RE = re.compile(r"[A-Za-z0-9_]{3,}")

def db_path() -> Path:
    p = os.environ.get("MEMORY_STORE_DB")
    if p:
        return Path(p)
    return Path.home() / ".memory-tencentdb" / "memory-tdai" / "vectors.db"


def load_records(path: Path) -> list[dict]:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT record_id, content, type, timestamp_str, scene_name, session_id "
        "FROM l1_records ORDER BY created_time"
    ).fetchall()
    return [dict(r) for r in rows]


def tokens(content: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(content) if t.lower() not in STOPWORDS]


def _idf(records: list[dict]) -> dict[str, float]:
    """Inverse document frequency per token. A shared RARE token is evidence
    two entries discuss the same specific thing; a shared common token is not."""
    df: dict[str, int] = {}
    for rec in records:
        for t in set(tokens(rec["content"])):
            df[t] = df.get(t, 0) + 1
    n = max(1, len(records))
    return {t: math.log((n + 1) / (c + 0.5)) for t, c in df.items()}


def candidate_pairs(records: list[dict], cap: int) -> list[tuple[dict, dict, float]]:
    """Pairs sharing specific vocabulary, ranked by IDF specificity.

    Two filters matter more than the ranking:
      * Jaccard >= 0.75 is a DUPLICATE — that is a merge candidate for the
        dream's dedup phase, not a contradiction, and judging it wastes calls;
      * at least one shared token must be specific (IDF floor), otherwise the
        pair only shares boilerplate ('user', 'session') and cannot contradict.
    """
    idf = _idf(records)
    con = sqlite3.connect(f"file:{db_path()}?mode=ro", uri=True)
    pairs: dict[frozenset, tuple[dict, dict, float]] = {}
    for rec in records:
        toks = sorted(set(tokens(rec["content"])), key=lambda t: -idf.get(t, 0))[:8]
        q = " OR ".join(f'"{t}"' for t in toks) if toks else None
        if not q:
            continue
        try:
            rows = con.execute(
                "SELECT record_id, bm25(l1_fts, 0) AS s FROM l1_fts "
                "WHERE l1_fts MATCH ? ORDER BY s LIMIT 6",
                (q,),
            ).fetchall()
        except sqlite3.OperationalError as exc:
            print("memory-contradiction-scan: FTS query failed for %s: %s"
                  % (rec["record_id"], exc), file=sys.stderr)
            continue
        for r in rows:
            if r[0] == rec["record_id"] or r[0] is None:
                continue
            other = next((x for x in records if x["record_id"] == r[0]), None)
            if other is None:
                continue
            a, b = set(tokens(rec["content"])), set(tokens(other["content"]))
            if not a or not b:
                continue
            jac = len(a & b) / len(a | b)
            if jac >= 0.75:          # near-duplicate: dedup work, not a conflict
                continue
            shared = a & b
            if not shared:
                continue
            if max(idf.get(t, 0.0) for t in shared) < 1.2:
                continue             # only boilerplate in common
            spec = sum(idf.get(t, 0.0) for t in shared)
            pairs.setdefault(frozenset((rec["record_id"], other["record_id"])),
                             (rec, other, spec))
    return sorted(pairs.values(), key=lambda x: -x[2])[:cap]


CONFIDENCE_FLOOR = 0.7
# One Decisions call carries every pair's two questions; 40 pairs (80 questions)
# keeps a single failure from costing the whole pass while staying ~10k tokens.
PAIRS_PER_CALL = 40
DECISIONS_API = "https://generativelanguage.googleapis.com/v1beta/decisions"
DECISIONS_MODEL = "gemini-decision-1"
PRICE_PER_TOKEN = 0.10 / 1_000_000


def _ordered(rec: dict, other: dict) -> tuple[dict, dict]:
    """Earlier entry first, so the judge can reason about which claim supersedes
    which instead of guessing from unordered prose."""
    a_ts = rec.get("timestamp_str") or ""
    b_ts = other.get("timestamp_str") or ""
    return (rec, other) if a_ts <= b_ts else (other, rec)


def judge(pairs: list[tuple[dict, dict, float]]) -> tuple[list[dict], int]:
    """Judge in Decisions-API calls, gate on P(contradicts).

    Swapped in 2026-11-21 after the 60-pair confirmation: 1 true flag the
    gpt-oss-120b judge missed, 0.9s vs 351s for the same candidate set. The
    noul's false_description carries the adversarial 'both could be true'
    reading the old verify pass provided, so the router path is gone.
    """
    key = _api_key()
    if not key:
        print("GEMINI_API_KEY missing — Decisions judge unavailable", file=sys.stderr)
        raise SystemExit(1)
    flags: list[dict] = []
    dropped = 0
    total = len(pairs)
    for start in range(0, total, PAIRS_PER_CALL):
        chunk = pairs[start : start + PAIRS_PER_CALL]
        out = _ask_decisions(chunk, key)
        ans = out.get("answers") or {}
        toks = int((out.get("usage") or {}).get("total_input_tokens") or 0)
        TOKENS[0] += toks
        for i, (rec, other, score) in enumerate(chunk):
            verdict = ans.get(f"p{i}_contradicts")
            try:
                prob = float(verdict["noul"])
            except (KeyError, TypeError, ValueError):
                global UNJUDGED
                UNJUDGED += 1
                continue
            if prob < CONFIDENCE_FLOOR:
                if prob >= 0.5:
                    dropped += 1
                continue
            rel = ans.get(f"p{i}_relation") or {}
            earlier, later = _ordered(rec, other)
            flags.append(
                {
                    "a_id": earlier["record_id"],
                    "a": earlier["content"][:200],
                    "a_ts": earlier.get("timestamp_str"),
                    "b_id": later["record_id"],
                    "b": later["content"][:200],
                    "b_ts": later.get("timestamp_str"),
                    "reason": f"relation={rel.get('choice', '?')}",
                    "kind": rel.get("choice", ""),
                    "confidence": round(prob, 2),
                    "relation_confidence": round(float(rel.get("confidence") or 0), 2),
                    "verify": "decisions-noul",
                    "judge": "decisions",
                    "specificity": round(score, 2),
                }
            )
        print(f"  judged {min(start + PAIRS_PER_CALL, total)}/{total}", flush=True)
    return flags, dropped


UNJUDGED = 0
TOKENS = [0]

DECISIONS_QUESTIONS_NOTE = "Judge each numbered pair independently."


def _api_key() -> str:
    """GEMINI_API_KEY from the environment, else ~/.hermes/.env (never printed)."""
    key = os.environ.get("GEMINI_API_KEY")
    if key:
        return key.strip()
    env = Path.home() / ".hermes" / ".env"
    if env.exists():
        for line in env.read_text(errors="replace").splitlines():
            m = re.match(r'\s*GEMINI_API_KEY\s*=\s*["\']?([^"\'#\n]+)', line)
            if m:
                return m.group(1).strip()
    return ""


def _ssl_context():
    """macOS framework pythons ship no CA bundle; fall back to the system one."""
    import ssl
    for cafile in ("/etc/ssl/cert.pem", "/private/etc/ssl/cert.pem"):
        if os.path.exists(cafile):
            try:
                return ssl.create_default_context(cafile=cafile)
            except Exception as exc:
                print("memory-contradiction-scan: %s did not load: %s" % (cafile, exc),
                      file=sys.stderr)
                continue
    return ssl.create_default_context()


def _questions(n: int) -> dict:
    """Two atomic questions per pair. The false_description IS the adversarial
    'both could be true' reading the old verify pass asked a second model for."""
    q: dict = {}
    for i in range(n):
        q[f"p{i}_contradicts"] = {
            "type": "noul",
            "instructions": (
                f"In pair {i}, do the two statements make mutually impossible claims about "
                "the same subject and the same attribute? Near-duplicate rephrasings, explicit "
                "updates ('previously X, now Y'), different subjects or scopes, and a general "
                "statement plus a compatible specific instance are NOT contradictions."
            ),
            "criteria": {
                "true_description": "The later claim invalidates the earlier one and does not "
                                    "acknowledge the change; both cannot be true at once.",
                "false_description": "Both can hold at the same time, or the pair is a "
                                     "rephrasing, an explicit update, or about different things.",
            },
        }
        q[f"p{i}_relation"] = {
            "type": "choice",
            "instructions": f"What is the relation between the two statements in pair {i}?",
            "criteria": {
                "duplicate": "They state the same fact in different words.",
                "refinement": "The later one adds detail to, or explicitly supersedes, the earlier one.",
                "contradicts": "They make mutually impossible claims about the same thing.",
                "unrelated": "They are about different subjects or attributes.",
            },
        }
    return q


def _chunk_input(chunk: list[tuple[dict, dict, float]]) -> str:
    lines = []
    for i, (rec, other, _score) in enumerate(chunk):
        a, b = _ordered(rec, other)
        lines.append(f"[{i}] A ({a.get('timestamp_str') or '?'}): {a['content']}")
        lines.append(f"    B ({b.get('timestamp_str') or '?'}): {b['content']}")
    return DECISIONS_QUESTIONS_NOTE + "\n\n" + "\n".join(lines)


def _ask_decisions(chunk: list[tuple[dict, dict, float]], key: str) -> dict:
    """One Decisions call for this chunk, with backoff. Raises SystemExit(2)
    when every attempt fails — a dead judge must never read as a clean store."""
    body = json.dumps({
        "model": DECISIONS_MODEL,
        "input": _chunk_input(chunk),
        "questions": _questions(len(chunk)),
    }).encode()
    req = urllib.request.Request(
        DECISIONS_API, data=body,
        headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    last: Exception | None = None
    for wait in (3, 10, 30):
        try:
            with urllib.request.urlopen(req, timeout=180, context=_ssl_context()) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            # 401/403 will never succeed on retry — a revoked key must fail in
            # one second, not burn 43s of backoff and look like an outage.
            if exc.code in (401, 403):
                print(f"GEMINI_API_KEY rejected ({exc.code}) — key invalid or revoked; "
                      f"replace it in ~/.hermes/.env", file=sys.stderr)
                raise SystemExit(1) from exc
            last = exc
            print(f"  decisions retry in {wait}s: HTTP {exc.code}", flush=True)
            time.sleep(wait)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            last = exc
            print(f"  decisions retry in {wait}s: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
            time.sleep(wait)
    raise SystemExit(2) from last


def main() -> int:
    cap = 2000   # effectively all: a full pass is ~$0.11, coverage beats sampling
    if len(sys.argv) > 1 and sys.argv[1] == "--cap" and len(sys.argv) > 2:
        cap = int(sys.argv[2])
    path = db_path()
    if not path.exists():
        print(f"store not found: {path}", file=sys.stderr)
        return 1
    records = load_records(path)
    all_pairs = candidate_pairs(records, 10**6)
    total_pairs = len(all_pairs)
    pairs = all_pairs[:cap]
    if total_pairs:
        print(f"  coverage {len(pairs)}/{total_pairs} candidate pairs "
              f"({100.0 * len(pairs) / total_pairs:.1f}%)" + ("" if len(pairs) >= total_pairs else " — CAPPED, blind spot"),
              flush=True)
    print(f"records={len(records)} candidate_pairs={len(pairs)}")
    if not pairs:
        out = {"scanned_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "records": len(records), "flags": []}
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(out, indent=2))
        print("no candidate pairs — clean store, nothing to judge")
        return 0
    flags, dropped = judge(pairs)
    out = {
        "scanned_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "records": len(records),
        "pairs_judged": len(pairs),
        "flags_dropped_by_gate": dropped,
        "flags": flags,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2))
    if UNJUDGED and UNJUDGED >= len(pairs):
        print(f"all {len(pairs)} pairs unjudged — the router is down or the free "
              f"pool is unusable; scan skipped, not clean", file=sys.stderr)
        return 2
    print(f"flags={len(flags)} (dropped by confidence/verification gate: {dropped}, "
          f"unjudged: {UNJUDGED})")
    for f in flags:
        print(f"- [{f['a_ts'] or '?'}] {f['a']}")
        print(f"  vs [{f['b_ts'] or '?'}] {f['b']}")
        print(f"  -> {f['reason']}")
    print(f"details: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
