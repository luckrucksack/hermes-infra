#!/usr/bin/env python3
"""Tool-call usage from ~/.hermes/state.db: frequency, session kind, duplicate storms."""
import sys
import sqlite3, json, collections, time, os

DB = os.path.expanduser(os.environ.get("HERMES_STATE_DB", "~/.hermes/state.db"))
db = sqlite3.connect(DB)
db.row_factory = sqlite3.Row
cur = db.cursor()
cut = time.time() - 30 * 86400

rows = cur.execute("SELECT session_id, timestamp, tool_calls FROM messages "
                   "WHERE role='assistant' AND tool_calls IS NOT NULL AND tool_calls != ''").fetchall()
src = {r["id"]: (r["source"], r["parent_session_id"]) for r in cur.execute("SELECT id, source, parent_session_id FROM sessions")}

calls = []
for r in rows:
    try:
        tcs = json.loads(r["tool_calls"])
    except Exception as e:
        print(f"usage_audit: unparseable tool_calls, row skipped: {e}", file=sys.stderr)
        continue
    for c in (tcs if isinstance(tcs, list) else [tcs]):
        fn = c.get("function") or {}
        args = fn.get("arguments") or ""
        if isinstance(args, dict):
            args = json.dumps(args, sort_keys=True)
        calls.append((r["session_id"], r["timestamp"], fn.get("name") or c.get("name"), args))

print(f"parsed calls: {len(calls)}")
print(f"{'tool':38s} {'all':>6s} {'30d':>6s} {'sess':>5s}")
by = collections.Counter(c[2] for c in calls)
by30 = collections.Counter(c[2] for c in calls if c[1] > cut)
sess = collections.defaultdict(set)
for c in calls:
    sess[c[2]].add(c[0])
for n, v in by.most_common():
    print(f"{n:38s} {v:6d} {by30.get(n,0):6d} {len(sess[n]):5d}")

kind = collections.Counter("subagent" if (src.get(c[0]) or (0, None))[1] else (src.get(c[0]) or ("?", None))[0] for c in calls)
print("\ncalls by session kind:", {k: f"{v} ({100*v/len(calls):.1f}%)" for k, v in kind.most_common()})

bysess = collections.defaultdict(list)
for c in calls:
    bysess[c[0]].append(c)
dup = collections.Counter()
for lst in bysess.values():
    seen = {}
    for i, (_, _, n, a) in enumerate(lst):
        if (n, a) in seen and i - seen[(n, a)] <= 5:
            dup[n] += 1
        seen[(n, a)] = i
print("\nrepeat pairs (same name+args within 5 calls):", sum(dup.values()))
for n, v in dup.most_common(10):
    print(f"  {n:36s} {v}")
