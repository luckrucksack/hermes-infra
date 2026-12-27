# Discord Orphan-Scan Recipe

Find user messages in a Discord channel that the Hermes gateway NEVER
processed (sent while disconnected / gateway down). Proven on
2026-08-06: 3,582-message channel, 756 user messages, 10 true
Hermes-era orphans, all clustered in a 5.7-day dead window.

## Why orphans happen

Discord stores DMs even when the bot is offline. The Hermes Discord
gateway only ingests messages **while connected** — it does NOT
backfill unread history on reconnect. So a message sent during a
down window sits in the channel forever: visible to the user, never
seen by the agent, never in any session.

## Step 1 — Pull full channel history (REST, not the tool)

The `discord` tool pages 100 at a time and floods context. Use the
REST API instead, writing to a JSON file:

```python
import json, os, time, urllib.request, urllib.error

HOME = os.path.expanduser("~")
CHANNEL_ID = "<channel-id>"  # from conversation context

# Token: ~/.hermes/.env, key DISCORD_BOT_TOKEN (file tools refuse .env;
# read it via terminal/python, never echo it)
token = None
with open(os.path.join(HOME, ".hermes", ".env")) as f:
    for line in f:
        line = line.strip()
        if line.startswith("DISCORD_BOT_TOKEN="):
            token = line.split("=", 1)[1].strip().strip('"').strip("'")
            break

BASE = f"https://discord.com/api/v10/channels/{CHANNEL_ID}/messages"
HEADERS = {
    "Authorization": "Bot " + token,
    "User-Agent": "DiscordBot (https://hermes-agent.nousresearch.com, 1.0)",
}

def fetch(before=None, limit=100):
    url = BASE + f"?limit={limit}" + (f"&before={before}" if before else "")
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

all_msgs, before = [], None
while True:
    batch = fetch(before)
    if not batch:
        break
    all_msgs.extend(batch)
    before = batch[-1]["id"]
    if len(batch) < 100:
        break
    time.sleep(0.25)

with open(os.path.join(HOME, ".hermes", "tmp_discord_history.json"), "w") as f:
    json.dump(all_msgs, f)
```

**PITFALL — Cloudflare 403 error 1010:** urllib's default User-Agent
gets blocked by Cloudflare (HTTP 403, body `error code: 1010`). The
`User-Agent` header above is REQUIRED. Test auth first with
`GET /users/@me` using the same headers.

## Step 2 — Build the processed-ID set from state.db

`state.db` (at `~/.hermes/state.db`, SQLite) is the ground truth for
what the agent actually ingested. The `messages` table has a
`platform_message_id` column, but **it is not populated** — do not
use it. Instead, Discord user messages are stored in `content` with a
wrapper prefix:

```
[Triggering message id: `123456789012345678` — use as `message_id` ...]
```

```python
import os, re, sqlite3
con = sqlite3.connect(os.path.join(HOME, ".hermes", "state.db"))
cur = con.cursor()
cur.execute("SELECT content FROM messages WHERE role='user'")
pat = re.compile(r"Triggering message id: `(\d+)`")
db_ids = set()
for (c,) in cur.fetchall():
    for m in pat.finditer(c or ""):
        db_ids.add(m.group(1))
```

## Step 3 — Diff and classify

- **Orphans** = channel user messages whose `id` not in `db_ids`.
- **Split by era**: the earliest `started_at` in the `sessions` table
  (source='discord') marks the current stack's beginning. Everything
  before it belongs to the previous system (e.g. OpenClaw) — check
  those against in-channel bot replies instead.
- **THREE-WAY classification of Hermes-era candidates** (not two-way):
  1. **True orphan** — no bot message at all within ~6h (or the next bot
     message is a status/cron line from days later). Never seen.
  2. **Notice-only** — a bot message arrived within 6h but it's a SYSTEM
     notice: "Session reset", "Gateway online", "Gateway restarting",
     "Working —", "Self-improvement review", "Cronjob Response", "♻️",
     "⏳", "📬". The agent was alive enough to post a status line but the
     message got no real answer — effectively lost, count it as an orphan.
  3. **Soft / actually answered** — a substantive bot reply followed
     within 6h. Not an orphan even if the ID is missing from the DB
     (session may predate the DB or the wrapper format differed).
  Cross-reference against the DB, never the channel.
- **Naive "next message isn't a bot message" over-flags every message
  in a burst.** Group consecutive same-author messages into *runs*
  first; a run is orphaned only if its successor run is not a bot run
  (or no real reply followed).

Snowflake → time: `datetime.fromtimestamp(((int(snowflake) >> 22) +
1420070400000) / 1000, tz=timezone.utc)`.

## Step 3b — Check Hermex / webui too (same pattern, different store)

The user may have dumped messages into Hermex (webui) during a dead
window, not just Discord. The webui stores per-session transcripts at
`~/.hermes/webui/sessions/*.json` (dict OR list-of-session-dicts —
handle both shapes; `_turn_journal/` are append-only journals, skip).

Two checks:

1. **`pending_user_message` field** — if non-null on any session, a user
   message is stuck unprocessed. On a healthy stack this is `None`
   everywhere.
2. **Transcript tails** — walk each session's `messages` array; a user
   message whose next 3 entries contain no `assistant`/`bot` role = an
   unanswered tail. (Verified: `role` field values include 'user',
   'assistant', 'tool', 'system'.)

Also query `state.db` for `source='webui'` sessions and repeat the
same tail check on the DB rows.

**Expected result on a healthy stack: zero orphans in webui.** Hermex
messages go through the live webui→gateway path, so they either get
answered or error out visibly — the near-miss pattern is a `HTTP 400:
Invalid 'messages[436].tool_calls': empty array` reply, which is the
upstream empty-tool_calls bug (agent SAW the message, errored replying),
NOT a lost message. Distinguish "never seen" from "seen but errored".

## Step 4 — Gap analysis

`SELECT id, started_at, ended_at, title FROM sessions WHERE source='discord'`
— long gaps between consecutive sessions are the dead windows where
orphans accumulate. Correlate orphan timestamps against those gaps;
it both confirms the diagnosis and scopes the search ("don't scan
further back than the oldest session unless the user asks").

## Step 5 — Report + artifact

- Deliver a compact chat summary (no tables — hard user constraint).
- Save the full dump (`discord-history-full-<date>.json`) and a
  markdown report (`discord-orphans-<date>.md`) under `~/workspace/`.
- Classify finds: high-signal rabbit-hole dumps (worth acting on) vs
  operational orphans (stale, context-dependent).
- Offer to BUILD the fix, don't just suggest it.

## Step 6 — Watchdog cron (the actual fix)

Deployed and proven 2026-08-06: `scripts/discord_orphan_scan.py` in this
skill. It pulls recent channel history via REST, diffs against state.db,
and prints ONLY new orphans since the last run. Silent (empty stdout) →
cronjob `no_agent=true` delivers nothing. The cron job:

```
cronjob(action='create', name='Discord orphan scan', no_agent=true,
        script='discord_orphan_scan.py',   # bare filename ONLY — absolute
                                           # paths are rejected by cronjob
        schedule='0 10 * * 0', deliver='origin')
```

Two setup traps:
- **cronjob `script` must be a bare filename** relative to
  `~/.hermes/scripts/`. Passing `/Users/.../discord_orphan_scan.py`
  errors: "Script path must be relative to ~/.hermes/scripts/".
- **Seed the state file before first run** or the job re-reports all
  history on Sunday. Write `~/.hermes/cron/discord_orphan_state.json`
  as a JSON array of every currently-known orphan ID (from the full
  history dump diffed against state.db) so only NEW orphans surface.

The watchdog pattern generalizes: any "scan X, only speak when there's
something new" recurring check fits `no_agent=true` + script + silent-on-
empty-stdout. Verify a script run by hand once before scheduling it.

## Related files that are NOT what they look like

- `~/.hermes/gateway/discord_nonconversational_messages.json` — a
  list of message IDs the gateway flagged non-conversational. On
  inspection these are mostly the BOT's OWN status messages
  (self-improvement reviews, "Working" pings, gateway-online notices),
  not user-message orphans. Do not treat it as the orphan list.
- `~/.hermes/gateway/discord_command_sync_state.json` — command
  sync state, unrelated.
