#!/usr/bin/env python3
"""Gemini-allowance usage meter for the Hermes fleet.

Reads `session_model_usage` from every profile's state.db (read-only) and reports how much
of the fleet's inference actually ran on Gemini. Two modes:

  --month   (default) print the current month's summary: calls + token share per provider,
            the Gemini share, and per-model burn for the Gemini rail. Exit 0.
  --drift   exit 1 with a one-line alarm when Gemini usage has been ZERO for the last N days
            (config drift: something silently took Gemini out of the routing). Exit 0 silent
            when healthy, so a cron job that runs it stays quiet unless it has news.

Never reads or prints API keys. Read-only on every database it touches.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sqlite3
import sys

HERMES = os.path.expanduser("~/.hermes")
GEMINI_PROVIDERS = {"gemini", "google", "solstice", "solstice-oauth", "vertex"}
# Free-tier daily request caps per model, as measured on this key (see audits/gemini-probe-latest.json).
# Only used to show burn as a percentage; unknown models print no cap.
FREE_RPD = {
    "gemini-3-flash-preview": 20, "gemini-3.6-flash": 20, "gemini-3.1-flash-lite": 20,
    "gemini-3.1-flash-lite-preview": 20, "gemini-3.5-flash-lite": 20,
    "gemini-flash-lite-latest": 20, "gemini-3.8-flash": 20, "gemini-4-hydrogen": 20,
}


def profile_dbs():
    out = []
    root = os.path.join(HERMES, "profiles")
    for name in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        p = os.path.join(root, name, "state.db")
        if os.path.isfile(p):
            out.append((name, p))
    shared = os.path.join(HERMES, "state.db")
    if os.path.isfile(shared):
        out.append(("default", shared))
    return out


def rows(db):
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
    except sqlite3.Error:
        return []
    try:
        cur = con.execute(
            "SELECT session_id, model, billing_provider, task, api_call_count, "
            "input_tokens, output_tokens, first_seen, last_seen FROM session_model_usage"
        )
        return cur.fetchall()
    except sqlite3.Error:
        return []
    finally:
        con.close()


def session_date(sid, first_seen):
    """Session start date from the id prefix (YYYYMMDD_HHMMSS), else from first_seen."""
    try:
        return dt.datetime.strptime(str(sid)[:8], "%Y%m%d").date()
    except Exception:
        if first_seen:
            return dt.datetime.fromtimestamp(float(first_seen)).date()
    return None


def collect():
    recs = []
    for prof, db in profile_dbs():
        for sid, model, prov, task, calls, tin, tout, fseen, lseen in rows(db):
            recs.append({
                "profile": prof, "session": sid, "model": model or "",
                "provider": (prov or "").lower(), "task": task or "",
                "calls": int(calls or 0), "in": int(tin or 0), "out": int(tout or 0),
                "date": session_date(sid, fseen),
            })
    return recs


def is_gemini(r):
    if r["provider"] in GEMINI_PROVIDERS:
        return True
    # OpenRouter-served Gemini is paid OpenRouter traffic, not the Google allowance.
    return False


def month_report(recs, today):
    first = today.replace(day=1)
    m = [r for r in recs if r["date"] and first <= r["date"] <= today]
    tot_calls = sum(r["calls"] for r in m)
    g = [r for r in m if is_gemini(r)]
    g_calls = sum(r["calls"] for r in g)
    g_tok = sum(r["in"] + r["out"] for r in g)
    tot_tok = sum(r["in"] + r["out"] for r in m)
    share = (100.0 * g_calls / tot_calls) if tot_calls else 0.0
    print(f"Gemini allowance — {first:%Y-%m-%d} → {today:%Y-%m-%d} "
          f"(month {today:%B %Y}, {len({r['profile'] for r in m})} profiles active)")
    print(f"  total calls {tot_calls:,} | gemini calls {g_calls:,} | "
          f"gemini share {share:.1f}% | gemini tokens {g_tok:,} of {tot_tok:,}")
    by = {}
    for r in m:
        k = r["provider"] or "?"
        by[k] = by.get(k, 0) + r["calls"]
    print("  calls by provider: " + ", ".join(f"{k} {v:,}" for k, v in sorted(by.items(), key=lambda x: -x[1])))
    if g:
        print("  gemini rail by model/task:")
        per = {}
        for r in g:
            k = (r["model"], r["task"] or "main")
            per[k] = per.get(k, 0) + r["calls"]
        for (model, task), n in sorted(per.items(), key=lambda x: -x[1]):
            print(f"    {model:34s} {task:18s} {n:5d} calls")
    else:
        print("  gemini rail: NO CALLS this month")
    # per-profile split — the "fair amount every month" question is per profile, not just fleet-wide
    per_prof = {}
    for r in m:
        d = per_prof.setdefault(r["profile"], [0, 0])
        d[0] += r["calls"]
        if is_gemini(r):
            d[1] += r["calls"]
    if per_prof:
        print("  by profile (calls / on gemini):")
        for prof, (allc, gem) in sorted(per_prof.items(), key=lambda x: -x[1][0]):
            print(f"    {prof:18s} {allc:6d} / {gem:5d}" + (f"  ({100*gem//allc}%)" if allc else ""))
    # daily buckets for today, against the free-tier per-model caps
    tod = [r for r in m if r["date"] == today and is_gemini(r)]
    if tod:
        per = {}
        for r in tod:
            per[r["model"]] = per.get(r["model"], 0) + r["calls"]
        print("  today's gemini burn (free-tier caps are per model, per day):")
        for model, n in sorted(per.items(), key=lambda x: -x[1]):
            cap = FREE_RPD.get(model)
            print(f"    {model:34s} {n:3d} calls" + (f" / {cap} cap ({100*n/cap:.0f}%)" if cap else ""))
    return {"month": f"{today:%Y-%m}", "total_calls": tot_calls, "gemini_calls": g_calls,
            "gemini_share_pct": round(share, 2), "gemini_tokens": g_tok, "total_tokens": tot_tok}


def drift_check(recs, today, days):
    since = today - dt.timedelta(days=days - 1)
    win = [r for r in recs if r["date"] and since <= r["date"] <= today]
    g = sum(r["calls"] for r in win if is_gemini(r))
    if g == 0:
        print(f"GEMINI DRIFT: 0 Gemini calls in the last {days} days ({since:%b %d}→{today:%b %d}) "
              f"across {len({r['profile'] for r in win})} active profiles — the Gemini-first auxiliary "
              f"chains in ~/.hermes/profiles/*/config.yaml are not being used. Check auxiliary.*.provider "
              f"and the gemini credential (hermes auth list).")
        return 1
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--drift", action="store_true", help="exit 1 when the last N days had zero Gemini calls")
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    today = dt.date.today()
    recs = collect()
    if a.drift:
        sys.exit(drift_check(recs, today, a.days))
    summary = month_report(recs, today)
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(summary, fh, indent=1)


if __name__ == "__main__":
    main()
