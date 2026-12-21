# Session continuity triage: queries and snippets

Asked "which conversation should I get back into" or "should I compress and start
fresh?", answer from the stores, not from the session's age.

Recipes behind the "Session continuity triage" section of SKILL.md. Everything
here is read-only; nothing needs a webui restart. For the compression state
machine and its writers, see `session-compression-2026-08.md`.

## Candidate list from one profile's DB

```bash
DB=~/.hermes/profiles/<name>/state.db      # default profile: ~/.hermes/state.db
sqlite3 -header -column "$DB" "
SELECT substr(id,1,22) AS id, source,
       CASE WHEN title IS NULL THEN '(null)' ELSE substr(title,1,45) END AS title,
       message_count, substr(COALESCE(parent_session_id,''),1,22) AS parent,
       end_reason,
       datetime(last_activity_at,'unixepoch','localtime') AS last_act
FROM sessions
WHERE source IS NOT 'subagent' AND source IS NOT 'oneshot'
ORDER BY last_activity_at DESC LIMIT 25;"
```

- PK is `id`, not `session_id`; the message timestamp column is `timestamp`.
- `title IS NULL` with a non-null `title_source` is the superseded compaction
  ancestor: its name was transferred to the live continuation.
- An empty `profiles/<name>/sessions/` directory is normal — sessions live in the
  DB, not there.

## Sidecars with headroom (the resume-vs-compress read)

One JSON per session, ALL profiles in `~/.hermes/webui/sessions/`.

```python
import json, glob, os, datetime
rows = []
for p in glob.glob(os.path.expanduser("~/.hermes/webui/sessions/*.json")):
    d = json.load(open(p))
    if not isinstance(d, dict) or d.get("profile") != "<name>":
        continue                       # a stray sidecar can be a list, not a dict
    rows.append((d.get("updated_at") or 0, os.path.basename(p), d.get("title"),
                 len(d.get("messages") or []), d.get("last_prompt_tokens"),
                 d.get("threshold_tokens"), d.get("pre_compression_snapshot"),
                 str(d.get("parent_session_id"))[:12]))
for r in sorted(rows, reverse=True):
    ts = datetime.datetime.fromtimestamp(r[0]).strftime("%Y-%m-%d %H:%M") if r[0] else "?"
    head = f"{r[4]:,}/{r[5]:,} ({100*r[4]//r[5]}% used)" if r[4] and r[5] else "?"
    print(f"{ts} | {r[1][:30]:30} | {r[2]!r} | msgs={r[3]} | {head} | snapshot={r[6]} | parent={r[7]}")
```

Reading it:

- `last_prompt_tokens` vs `threshold_tokens` → headroom. Under ~50% used, resume
  in place; do not propose compaction.
- `pre_compression_snapshot: true` → the frozen copy. Its twin (same title,
  `parent_session_id` set, far lower token count) is the live tip to open.
- `created_at` / `updated_at` are epoch floats; the live tip holds the later
  stamp, and list order follows it.

## Reconstructing a conversation for a recap

To reconstruct "what has happened so far": drop `role == "tool"` rows, drop assistant rows that carry `tool_calls` (those are preambles), and drop any message in the tens of thousands of characters (replayed prior-context dumps). What remains is the chronology.

```python
import json, os
d = json.load(open(os.path.expanduser(f"~/.hermes/webui/sessions/{sid}.json")))

def txt(m):
    c = m.get("content")
    if isinstance(c, list):
        c = " ".join(x.get("text", "") for x in c if isinstance(x, dict))
    return c or ""

for i, m in enumerate(d["messages"]):
    if m.get("role") == "tool":
        continue                       # tool payloads first
    t = txt(m)
    if m.get("role") == "assistant" and m.get("tool_calls"):
        continue                       # preambles, not answers
    if len(t) > 20000:
        continue                       # replayed prior-context dump
    print(f"[{i}] {m['role']}: {' '.join(t.split())}")
```

First do a lightweight pass printing `role`, length and the first ~150 chars per
kept row to locate the beats, then dump only those indices in full — a whole
transcript printed at once buries the chronology in noise.

The LAST narrative turn of the target session is the strongest evidence of where
to pick up; report that situation plus the dangling threads, not the session id.

## Judgement rules (when the numbers are not enough)

- **Enumerate from the profile that owns the work.** Sessions are per-profile in
  `state.db` (`~/.hermes/profiles/<name>/state.db`; the default profile's at the
  root). The sidecars in `~/.hermes/webui/sessions/` are the one directory where
  ALL profiles meet — filter on each sidecar's `profile` field. In the DB, exclude
  `source IN ('subagent','oneshot')`: real rows, not conversations the user resumes.
- **Headroom decides, not age.** Auto-compaction fires at the threshold, so a
  manual compaction only spends the working context early; in a narrative/advisory
  chat the transcript IS the working state. Start new only when the tail is
  unrelated noise, when the user asks, or when the UI is already prompting to
  compact.
- **The live tip is the later of the twins.** A compacted chat leaves an ancestor
  with `pre_compression_snapshot: true` and a token count at/above the threshold,
  plus a continuation with `parent_session_id` set and a count far below. Same
  title on both; listings sort by last activity, so "the top entry" is a workable
  tiebreaker when a client shows both.
- **Titles mislead in both directions.** They are LLM-generated from the opening
  prompt, so they inherit its typos and arrive run-together; and in a profile that
  mixes a project with its own maintenance, the maintenance sessions read like the
  project. Identify by content (a distinctive substring, `session_search`) and
  confirm by reading each candidate's first user message and last assistant
  message — the session whose tail IS the activity is the keeper.
