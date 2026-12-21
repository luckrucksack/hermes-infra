#!/usr/bin/env python3
"""Rebuild the L1/L0 vector tables with the configured embedding model.

The sidecar drops `l1_vec`/`l0_vec` itself when `memory.embedding` changes, but
nothing in the package calls `reindexAll` — so after an embedding-model change
the tables are empty until this script fills them. Vectors from a previous
model are a different space and are worthless: this script replaces, never
appends (it skips a row only when the same model already vectorized it, unless
--force).

    python3 scripts/reembed.py --dry-run          # plan + token estimate, no writes
    python3 scripts/reembed.py                    # L1 then L0, batched
    python3 scripts/reembed.py --layer l1 --limit 50

Config comes from ~/.memory-tencentdb/memory-tdai/tdai-gateway.yaml
(`memory.embedding`); the API key is read from the file and never printed.
Exit 0 done, 3 config/store/API problem, 4 partial (some rows failed).
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
import urllib.error
import re
import urllib.request
from pathlib import Path

DEFAULT_DB = Path.home() / ".memory-tencentdb" / "memory-tdai" / "vectors.db"
DEFAULT_CFG = Path.home() / ".memory-tencentdb" / "memory-tdai" / "tdai-gateway.yaml"
ENV_FILE = Path.home() / ".hermes" / ".env"


def _second_key() -> str:
    """GEMINI_API_KEY_2: same model, a different Google Cloud project.

    The free-tier daily counter is per project, so this is a second budget, not
    a backup credential. Empty when unset — the caller then behaves as before.
    """
    if os.environ.get("GEMINI_API_KEY_2"):
        return os.environ["GEMINI_API_KEY_2"].strip()
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("GEMINI_API_KEY_2="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""
VEC_LIB = Path.home() / ".memory-tencentdb" / "node_modules" / "sqlite-vec-darwin-arm64" / "vec0.dylib"
MAX_CHARS = 6000
COST_PER_MTOK = 0.15  # gemini-embedding-001, USD per 1M input tokens (paid tier)

# Google's free tier counts EVERY input text as one request (measured 2026-12-05:
# a 100-text call on gemini-embedding-2 returns "limit: 100", and a 5-text call
# succeeds right before it). gemini-embedding-001 allows 1000/day, and the
# counter resets at midnight Pacific, not UTC. This ledger makes a partial run
# resumable instead of blind: it records how much of today's budget is spent.
LEDGER = Path.home() / ".memory-tencentdb" / "memory-tdai" / ".embed_spend.json"
FREE_TIER_RPD = {"gemini-embedding-001": 1000, "gemini-embedding-2": 100}


class QuotaExhausted(Exception):
    """The provider's daily request budget is gone — waiting it out is pointless."""

    def __init__(self, retry_s: float, detail: str = "", reason: str = ""):
        self.retry_s = retry_s
        self.detail = detail
        self.reason = reason
        super().__init__(reason or f"daily quota exhausted, resets in {retry_s / 3600:.1f}h")


def quota_day() -> str:
    """The date the provider's daily counter rolls over (midnight Pacific)."""
    try:
        from zoneinfo import ZoneInfo
        from datetime import datetime
        return datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d")
    except Exception:  # noqa: BLE001 — no tzdata: fall back to UTC-8
        return time.strftime("%Y-%m-%d", time.localtime(time.time() - 8 * 3600))


def spent_today(model: str) -> int:
    try:
        d = json.loads(LEDGER.read_text())
    except (OSError, ValueError):
        return 0
    if d.get("date") != quota_day() or d.get("model") != model:
        return 0
    return int(d.get("requests") or 0)


def add_spend(model: str, n: int) -> int:
    d: dict = {}
    try:
        d = json.loads(LEDGER.read_text())
    except (OSError, ValueError) as e:
        print(f"reembed: spend ledger unreadable, starting a fresh one: {e}", file=sys.stderr)
    if d.get("date") != quota_day() or d.get("model") != model:
        d = {"date": quota_day(), "model": model, "requests": 0}
    d["requests"] = int(d.get("requests") or 0) + n
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(d, indent=1) + "\n")
    return d["requests"]



def die(msg: str, code: int = 3) -> "NoReturn":  # type: ignore[name-defined]
    print(f"reembed: FAILED: {msg}", file=sys.stderr)
    raise SystemExit(code)


def read_cfg(path: Path) -> dict:
    """Tiny YAML reader for the memory.embedding block (no PyYAML dependency)."""
    if not path.exists():
        die(f"config not found: {path}")
    out: dict[str, str] = {}
    in_block = False
    for line in path.read_text().splitlines():
        if line.strip().startswith("#") or not line.strip():
            continue
        if line.startswith("  embedding:"):
            in_block = True
            continue
        if in_block:
            if line.startswith("  ") and not line.startswith("    "):
                in_block = False
                continue
            if line.startswith("    ") and ":" in line:
                k, v = line.strip().split(":", 1)
                out[k] = v.strip().strip('"').strip("'")
    for k in ("provider", "model", "baseUrl", "apiKey", "dimensions"):
        if not out.get(k):
            die(f"memory.embedding.{k} missing from {path} — see references/update-safety.md")
    out["dimensions"] = int(out["dimensions"])
    out["apiKey2"] = _second_key()
    return out


_PACE = {"next": 0.0, "interval": 60.0 / 90}


def _throttle() -> None:
    """Keep under the provider's requests-per-minute quota (free tier: 100 RPM)."""
    now = time.time()
    if now < _PACE["next"]:
        time.sleep(_PACE["next"] - now)
    _PACE["next"] = time.time() + _PACE["interval"]


def embed_batch(cfg: dict, texts: list[str], retries: int = 8,
                timeout: int = 120) -> tuple[list[list[float]], int]:
    body = json.dumps({"model": cfg["model"], "input": texts, "dimensions": cfg["dimensions"]}).encode()
    rate_limited = 0
    for attempt in range(retries + 1):
        _throttle()
        req = urllib.request.Request(
            f"{cfg['baseUrl'].rstrip('/')}/embeddings", data=body, method="POST",
            headers={"Authorization": f"Bearer {cfg['apiKey']}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = json.loads(resp.read().decode())
            break
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")
            if e.code == 429:
                # A spent primary project is not a spent budget: switch once to
                # the second key before calling this run exhausted. Only the
                # fallback's own 429 (or a missing key) ends the run.
                if cfg.get("apiKey2") and cfg["apiKey"] != cfg["apiKey2"]:
                    cfg["apiKey"] = cfg["apiKey2"]
                    print("  429 on primary key — switching to GEMINI_API_KEY_2 "
                          "(second Google Cloud project)", flush=True)
                    continue
                # "Please retry in 21h51m43.02s." means the DAILY counter is
                # spent: sleeping and retrying burns nothing but wall clock.
                rate_limited += 1
                m = re.search(r"retry in (?:(\d+)h)?(?:(\d+)m)?([\d.]+)s", detail)
                wait = (int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60
                        + float(m.group(3))) if m else 30.0 * (attempt + 1)
                if wait > 600:
                    raise QuotaExhausted(wait, detail[:400])
                # Two rate-limited tries on one call is the whole budget. A 429
                # that answers twice is a spent counter, not a burst, and every
                # further attempt spends a request to re-prove a known failure.
                if rate_limited >= 2:
                    raise QuotaExhausted(
                        0, detail[:400],
                        "still rate-limited after 2 tries — stopping instead of "
                        "re-proving it (the daily counter is likely spent)")
                if attempt < retries:
                    # back off the whole run, not just this call
                    _PACE["interval"] = min(_PACE["interval"] * 1.5, 5.0)
                    print(f"  429 rate limit; sleeping {wait:.0f}s (pacing now "
                          f"{60 / _PACE['interval']:.0f} rpm)", flush=True)
                    time.sleep(wait)
                    continue
            raise

    vecs = [d["embedding"] for d in payload.get("data", [])]
    if len(vecs) != len(texts):
        die(f"asked for {len(texts)} embeddings, got {len(vecs)}")
    dims = cfg["dimensions"]
    if any(len(v) != dims for v in vecs):
        die(f"model returned {len(vecs[0])}-dim vectors but the store expects {dims} — "
            "check memory.embedding.dimensions and whether sendDimensions is true")
    used = int((payload.get("usage") or {}).get("prompt_tokens") or 0)
    if not used:
        used = sum(len(t) for t in texts) // 4  # Google's compat layer omits usage
    return vecs, used


def chunk_by_tokens(rows: list[tuple], max_count: int, max_tokens: int) -> list[list[tuple]]:
    """Pack rows into requests bounded by both item count and estimated tokens.

    The free tier caps tokens per minute as well as requests, and one 100-text
    request of long L0 messages blows the token cap on its own.
    """
    out: list[list[tuple]] = []
    cur: list[tuple] = []
    toks = 0
    for r in rows:
        t = max(1, len(r[1]) // 4)
        if cur and (len(cur) >= max_count or toks + t > max_tokens):
            out.append(cur)
            cur, toks = [], 0
        cur.append(r)
        toks += t
    if cur:
        out.append(cur)
    return out


def ensure_extension_support() -> None:
    """Re-exec under an interpreter whose sqlite3 can load sqlite-vec.

    The default `python3` on this Mac is a build compiled without
    SQLITE_OMIT_LOAD_EXTENSION off, so `enable_load_extension` is missing. Pick
    any interpreter that has it rather than pinning a path that an update moves.
    """
    if hasattr(sqlite3.Connection, "enable_load_extension"):
        return
    import glob
    import shutil

    candidates = [shutil.which("python3"), "/opt/homebrew/bin/python3",
                  "/usr/local/bin/python3", "/usr/bin/python3"]
    candidates += sorted(glob.glob(str(Path.home() / ".hermes/tools/python-*/bin/python3")), reverse=True)
    probe = ("import sqlite3; assert hasattr(sqlite3.Connection, 'enable_load_extension')")
    for cand in candidates:
        if not cand or Path(cand).resolve() == Path(sys.executable).resolve() or not os.access(cand, os.X_OK):
            continue
        if os.system(f"'{cand}' -c \"{probe}\" 2>/dev/null") == 0:
            os.execv(cand, [cand, str(Path(__file__).resolve()), *sys.argv[1:]])
    die("no python3 on this machine can load sqlite-vec (enable_load_extension missing); "
        "install a python with extension loading, or set PYTHON to one")


def main() -> int:
    ensure_extension_support()
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.environ.get("MEMORY_STORE_DB") or str(DEFAULT_DB))
    ap.add_argument("--config", default=str(DEFAULT_CFG))
    ap.add_argument("--layer", choices=["l1", "l0", "both"], default="both")
    ap.add_argument("--batch", type=int, default=100, help="texts per request (provider max 100)")
    ap.add_argument("--rpm", type=int, default=90, help="requests per minute cap")
    ap.add_argument("--tpm", type=int, default=25000,
                    help="tokens per minute cap (free tier is the binding limit, not RPM)")
    ap.add_argument("--max-tokens", type=int, default=8000, help="estimated tokens per request")
    ap.add_argument("--ipm", type=int, default=0,
                    help="input items per minute (Google free tier counts each text as a request; "
                         "60 is the measured safe ceiling). Overrides --tpm pacing.")
    ap.add_argument("--limit", type=int, default=0, help="rows per layer (0 = all)")
    ap.add_argument("--daily-cap", type=int, default=-1,
                    help="provider requests per day for this model (each input text = 1 request). "
                         "-1 = known free-tier number for the configured model, 0 = no cap")
    ap.add_argument("--reserve", type=int, default=150,
                    help="requests to leave unspent for live memory queries")
    ap.add_argument("--budget", type=int, default=0,
                    help="hard cap on texts embedded this run (0 = whatever today allows)")

    ap.add_argument("--force", action="store_true", help="re-embed rows that already have a vector")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    db = Path(os.path.expanduser(args.db))
    if db.is_dir():
        db = db / "vectors.db"
    if not db.exists():
        die(f"no store at {db}")
    cfg = read_cfg(Path(os.path.expanduser(args.config)))
    _PACE["interval"] = 60.0 / max(1, args.rpm)
    print(f"model {cfg['provider']}/{cfg['model']} dims={cfg['dimensions']} "
          f"via {cfg['baseUrl']}")

    if args.daily_cap < 0:
        cap = next((v for k, v in FREE_TIER_RPD.items() if k in cfg["model"]), 0)
    else:
        cap = args.daily_cap
    room = 0
    if cap:
        used = spent_today(cfg["model"])
        room = max(0, cap - used - args.reserve)
        if args.budget:
            room = min(room, args.budget)
        print(f"quota: {used}/{cap} requests spent today ({quota_day()}), "
              f"{room} available this run, {args.reserve} held for queries")
        if room == 0:
            print("reembed: today's budget is spent — nothing to do. Re-run after "
                  "midnight Pacific, or raise --daily-cap once billing is on.")
            return 5
    elif args.budget:
        room = args.budget

    if not VEC_LIB.exists():
        die(f"sqlite-vec not found at {VEC_LIB} — the sidecar install moved; "
            "update VEC_LIB in this script")

    con = sqlite3.connect(str(db), timeout=30)
    con.execute("PRAGMA busy_timeout = 30000")
    con.enable_load_extension(True)
    con.load_extension(str(VEC_LIB))
    total_tokens = total_rows = failures = 0
    try:
        meta = dict(con.execute("SELECT key, value FROM embedding_meta").fetchall())
        saved = json.loads(meta.get("embedding_provider_info") or "{}")
        if saved and (saved.get("model") != cfg["model"] or saved.get("dimensions") != cfg["dimensions"]):
            die(f"store meta says {saved.get('model')}/{saved.get('dimensions')} but config says "
                f"{cfg['model']}/{cfg['dimensions']} — restart the sidecar so it rebuilds the vec "
                "tables first, then re-run")
        jobs = []
        if args.layer in ("l1", "both"):
            jobs.append(("l1", "l1_records", "record_id", "content", "updated_time", "l1_vec"))
        if args.layer in ("l0", "both"):
            jobs.append(("l0", "l0_conversations", "record_id", "message_text", "recorded_at", "l0_vec"))

        total_tokens = 0
        total_rows = 0
        failures = 0
        streak = 0
        for label, table, idcol, textcol, tcol, vectab in jobs:
            have = {r[0] for r in con.execute(f"SELECT record_id FROM {vectab}")} if not args.force else set()
            rows = con.execute(
                f"SELECT {idcol}, {textcol}, {tcol} FROM {table} ORDER BY {tcol} DESC"
            ).fetchall()
            todo = [(r[0], (r[1] or "").strip()[:MAX_CHARS], r[2]) for r in rows
                    if (r[1] or "").strip() and r[0] not in have]
            if args.limit:
                todo = todo[: args.limit]
            pending = len(todo)
            if cap and len(todo) > room:
                todo = todo[:room]
            est = sum(len(t) for _, t, _ in todo) // 4
            print(f"{label}: {len(rows)} rows, {pending} to embed, {len(todo)} this run "
                  f"(~{est:,} tokens, ~${est / 1e6 * COST_PER_MTOK:.3f})")
            if cap and pending > len(todo):
                print(f"  {label}: {pending - len(todo)} rows wait for tomorrow's budget")
            if args.dry_run or not todo:
                continue
            t0 = time.time()
            chunks = chunk_by_tokens(todo, args.batch, args.max_tokens)
            for bi, chunk in enumerate(chunks):
                texts = [t for _, t, _ in chunk]
                chunk_toks = max(1, sum(len(t) for t in texts) // 4)
                # hold the token budget as well as the request budget
                if args.ipm:
                    _PACE["next"] = max(_PACE["next"], time.time() + len(texts) / args.ipm * 60.0)
                else:
                    _PACE["next"] = max(_PACE["next"], time.time() + chunk_toks / args.tpm * 60.0)
                try:
                    vecs, used = embed_batch(cfg, texts)
                except urllib.error.HTTPError as e:
                    detail = e.read().decode(errors="replace")[:200]
                    if e.code == 400 and len(texts) > 1:
                        # batch too large for this endpoint: split and retry once
                        half = len(texts) // 2
                        vecs, used = embed_batch(cfg, texts[:half])
                        vecs2, used2 = embed_batch(cfg, texts[half:])
                        vecs += vecs2
                        used += used2
                    else:
                        print(f"  batch {bi} failed: HTTP {e.code} {detail}", file=sys.stderr)
                        failures += len(chunk)
                        streak += 1
                        if streak >= 3:
                            raise QuotaExhausted(
                                0, detail[:400],
                                f"stopped after 3 consecutive failed batches (HTTP {e.code}) — "
                                "a fourth would only re-prove the failure")
                        continue
                except QuotaExhausted:
                    raise
                except Exception as e:  # noqa: BLE001
                    print(f"  batch {bi} failed: {e}", file=sys.stderr)
                    failures += len(chunk)
                    streak += 1
                    if streak >= 3:
                        raise QuotaExhausted(
                            0, str(e)[:400],
                            "stopped after 3 consecutive failed batches — "
                            "a fourth would only re-prove the failure")
                    continue
                with con:
                    for (rid, _, ts), vec in zip(chunk, vecs):
                        con.execute(f"DELETE FROM {vectab} WHERE record_id = ?", (rid,))
                        con.execute(
                            f"INSERT INTO {vectab}(record_id, embedding, {tcol}) VALUES (?, ?, ?)",
                            (rid, _blob(vec), ts),
                        )
                total_tokens += used
                total_rows += len(chunk)
                streak = 0
                if cap:
                    room -= len(chunk)
                    add_spend(cfg["model"], len(chunk))
                done = min(sum(len(c) for c in chunks[: bi + 1]), len(todo))
                print(f"  {label} {done}/{len(todo)}  {time.time() - t0:.0f}s  "
                      f"{total_tokens:,} tok  ${total_tokens / 1e6 * COST_PER_MTOK:.4f}", flush=True)
                if cap and room <= 0:
                    print(f"  {label}: daily budget spent — stopping here (resumable)")
                    break

        print(f"\nembedded {total_rows} rows, {total_tokens:,} tokens, "
              f"est ${total_tokens / 1e6 * COST_PER_MTOK:.4f}, {failures} failure(s)")
        return 0 if not failures else 4
    except QuotaExhausted as e:
        print(f"\nreembed: STOPPED — {e}. {total_rows} rows embedded this run; "
              f"re-running resumes exactly where this left off.")
        # 5 = the daily budget is spent (wait for the reset, then resume);
        # 4 = a run that stopped for any other reason, so the caller looks at it.
        return 4 if e.reason.startswith("stopped after") else 5
    finally:
        con.close()



def _blob(vec: list[float]) -> bytes:
    import struct
    return struct.pack(f"<{len(vec)}f", *vec)


if __name__ == "__main__":
    sys.exit(main())
