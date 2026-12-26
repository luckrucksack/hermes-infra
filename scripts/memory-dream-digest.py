#!/usr/bin/env python3
"""memory-dream digest — the deterministic half of a consolidation pass.

Why this exists: the pass used to spend its budget rediscovering state. A real
run (2026-11-01) burned 698k input tokens mostly re-reading files across a long
tool loop. Everything mechanical here is computed once, for free, and printed as
a compact digest that cron injects into the agent's prompt (hybrid --script
mode). The agent then only judges and applies.

Covers: builtin stores (default + every profile), TDAI L1/L0 counts and
orphans, duplicate clusters, stale relative dates, contradiction flags, and the
guard's due reasons. Read-only. Never writes.

Usage:  memory-dream-digest.py [--max-dupes N]
Exit:   0 always (a digest is informational; the guard decides due-ness).
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
HERMES = HOME / ".hermes"
DREAM = HERMES / "memory-dream"
# Budgets MUST track should-dream.sh (the authority on due-ness): the char
# limits were raised to 3000/1800 on 2026-12-03, so MEMORY.md's 90% line is
# 2700 and USER.md's is 1620. These defaults sat at 2200/1980 after the raise,
# so the digest flagged 8 healthy stores OVER-90% every week while the guard
# said not-due. TRIGGER defaults to BUDGET: flag exactly the line the guard
# dues on, so the two can never disagree.
BUDGET = int(os.environ.get("MEMORY_DREAM_BUDGET_CHARS", "2700"))
USER_BUDGET = int(os.environ.get("MEMORY_DREAM_USER_BUDGET_CHARS", "1620"))
TRIGGER = int(os.environ.get("MEMORY_DREAM_TRIGGER_CHARS", str(BUDGET)))
USER_TRIGGER = int(os.environ.get("MEMORY_DREAM_USER_TRIGGER_CHARS", str(USER_BUDGET)))
TDAI = HOME / ".memory-tencentdb"

TOKEN_RE = re.compile(r"[A-Za-z0-9_]{3,}")
RELATIVE = re.compile(
    r"\b(yesterday|today|tomorrow|last week|next week|last month|next month|"
    r"this week|this month|recently|lately|a few days ago)\b", re.I)


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in TOKEN_RE.findall(text)}


def _stores() -> list[tuple[str, Path, Path]]:
    # default pair + every profile pair, matching should-dream.sh's target set
    # (a USER.md-only profile must not be invisible here).
    out = [("default", HERMES / "memories" / "MEMORY.md",
            HERMES / "memories" / "USER.md")]
    for d in sorted((HERMES / "profiles").glob("*/memories")):
        out.append((d.parent.name, d / "MEMORY.md", d / "USER.md"))
    return [(n, m, u) for n, m, u in out if m.exists() or u.exists()]


def _builtin_report() -> list[str]:
    lines = []
    for name, memo, user in _stores():
        # MEMORY.md and USER.md carry separate budgets; report both so a
        # USER.md overflow cannot hide (the guard watches both pairs).
        for label, path, budget, trigger in (
            ("MEMORY.md", memo, BUDGET, TRIGGER),
            ("USER.md", user, USER_BUDGET, USER_TRIGGER),
        ):
            if not path.exists():
                continue
            text = _read(path)
            entries = [e.strip() for e in text.split("\n§\n") if e.strip()]
            chars = len(text)
            pct = round(chars * 100 / budget) if budget else 0
            flag = " OVER-90%" if chars > trigger else ""
            lines.append(
                f"- {name}/{label}: {chars}/{budget} chars ({pct}%){flag}, "
                f"{len(entries)} entries")

            # near-duplicate entries: same fact captured twice in different words
            toks = [_tokens(e) for e in entries]
            seen = set()
            for i in range(len(entries)):
                for j in range(i + 1, len(entries)):
                    if not toks[i] or not toks[j]:
                        continue
                    jac = len(toks[i] & toks[j]) / len(toks[i] | toks[j])
                    if jac >= 0.45 and (i, j) not in seen:
                        seen.add((i, j))
                        lines.append(
                            f"    dup? [{i}] {entries[i][:70]!r} ~ "
                            f"[{j}] {entries[j][:70]!r} (j={jac:.2f})")

            rel = [e for e in entries if RELATIVE.search(e)]
            for e in rel[:5]:
                m = RELATIVE.search(e)
                lines.append(f"    relative-date: {m.group(0)!r} in {e[:90]!r}")
    return lines


def _db(path: Path) -> sqlite3.Connection | None:
    if not path.exists():
        return None
    try:
        return sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=2.0)
    except sqlite3.Error:
        return None


def _tdai_report(store: Path, label: str, max_dupes: int) -> list[str]:
    db = store / "vectors.db"
    con = _db(db)
    if con is None:
        return [f"- {label}: no vectors.db"]
    try:
        def one(sql: str) -> int:
            try:
                return int(con.execute(sql).fetchone()[0] or 0)
            except sqlite3.Error:
                return -1

        l1 = one("SELECT COUNT(*) FROM l1_records")
        l1f = one("SELECT COUNT(*) FROM l1_fts")
        l0 = one("SELECT COUNT(*) FROM l0_conversations")
        lines = [f"- {label}: L1 records={l1} fts={l1f} · L0 conversations={l0}"]
        # l1_vec/l0_vec are vec0 VIRTUAL tables: counting them needs the
        # sqlite-vec extension, which only the Node store tool loads. Orphan
        # verification therefore stays with `memory-store-tool.ts coverage`.
        lines.append("    vectors/orphans: run memory-store-tool.ts coverage "
                     "(vec0 needs the Node extension)")

        # duplicate clusters among recent records (cheap: token Jaccard)
        try:
            rows = con.execute(
                "SELECT record_id, content FROM l1_records ORDER BY created_time DESC LIMIT 120"
            ).fetchall()
        except sqlite3.Error:
            rows = []
        toks = [(rid, _tokens(c or ""), (c or "")) for rid, c in rows]
        dups = 0
        for i in range(len(toks)):
            for j in range(i + 1, len(toks)):
                if not toks[i][1] or not toks[j][1]:
                    continue
                jac = len(toks[i][1] & toks[j][1]) / len(toks[i][1] | toks[j][1])
                if jac >= 0.6:
                    dups += 1
                    if dups <= max_dupes:
                        lines.append(
                            f"    dup? {toks[i][0]} ~ {toks[j][0]} (j={jac:.2f}): "
                            f"{toks[i][2][:60]!r}")
        if dups > max_dupes:
            lines.append(f"    ... {dups - max_dupes} more duplicate pairs")
        return lines
    finally:
        con.close()


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--max-dupes", type=int, default=6)
    args = ap.parse_args()

    out: list[str] = []
    out.append("## MEMORY DREAM DIGEST (deterministic, precomputed)")
    out.append("")

    # guard state
    state = {}
    try:
        state = json.loads((DREAM / "state.json").read_text(encoding="utf-8"))
    except Exception as exc:
        print("memory-dream-digest: no readable %s (%s: %s); reporting the guard as never-run"
              % (DREAM / "state.json", type(exc).__name__, exc), file=sys.stderr)
    last = int(state.get("last_consolidated_at") or 0)
    age = int((time.time() - last) // 86400) if last else None
    out.append(f"last pass: {f'{age}d ago' if age is not None else 'never recorded'}"
               f" · due.flag: {'yes' if (DREAM / 'due.flag').exists() else 'no'}")
    # the guard is the authority on due-ness; print its verdict verbatim
    guard = HERMES / "skills" / "memory-dream" / "scripts" / "should-dream.sh"
    try:
        r = subprocess.run([str(guard), "check"], capture_output=True, text=True, timeout=20)
        verdict = (r.stdout or "").strip() or (r.stderr or "").strip() \
            or ("due" if r.returncode == 0 else "not-due")
        out.append(f"guard: {verdict}")
    except Exception as exc:
        out.append(f"guard: cannot check ({type(exc).__name__}: {exc})")
    out.append("")

    out.append("### builtin stores")
    out.extend(_builtin_report() or ["- none found"])
    out.append("")

    out.append("### TDAI stores")
    stores = [("memory-tdai", TDAI / "memory-tdai")]
    for p in sorted(TDAI.glob("*-memory")):
        stores.append((p.name, p))
    for label, path in stores:
        if (path / "vectors.db").exists():
            out.extend(_tdai_report(path, label, args.max_dupes))
    out.append("")

    # contradiction scan results (produced by memory-contradiction-scan.py)
    cpath = DREAM / "contradictions.json"
    try:
        c = json.loads(cpath.read_text(encoding="utf-8"))
        flags = c.get("flags", [])
        out.append(f"### contradiction scan ({c.get('scanned_at', '?')})")
        if not flags:
            out.append("- no flags")
        for f in flags[:8]:
            out.append(f"- {f.get('a_id')} vs {f.get('b_id')} "
                       f"(conf {f.get('confidence', '?')}, {f.get('kind', '?')}): "
                       f"{(f.get('reason') or '')[:100]}")
        out.append("")
    except Exception:
        out.append("### contradiction scan: no output file (run memory-contradiction-scan.py)")
        out.append("")

    out.append("### what the agent should do")
    out.append("- Apply merges for dup? pairs above (one batch for builtin, supersede for L1).")
    out.append("- Resolve relative dates to absolute.")
    out.append("- Review contradiction flags; ignore false positives, fix real ones at the source.")
    out.append("- Run `should-dream.sh mark` only after the pass is actually applied.")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
