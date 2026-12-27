#!/usr/bin/env python3
"""
Discord orphan watchdog — weekly scan of the DM channel for user messages
that were never ingested into a Hermes session.

Pattern: user sends messages while the gateway is down -> Discord stores them,
gateway never backfills -> they sit in the channel unprocessed forever.

This script finds user messages in the channel whose ID does NOT appear in
state.db (the session store), and reports only NEW ones since the last run.
Silent (empty stdout) when there is nothing new -> no message is delivered
(the cronjob no_agent watchdog pattern).

Deploy: copy to ~/.hermes/scripts/, then create a cron job:
  cronjob(action='create', no_agent=true, script='discord_orphan_scan.py',
          schedule='0 10 * * 0', deliver='origin', name='Discord orphan scan')
NOTE: cronjob 'script' must be a bare filename relative to ~/.hermes/scripts/
(absolute paths are rejected). Before first run, seed the state file with all
currently-known orphan IDs so the job doesn't re-report history:
  run this once with SEED_MODE=1, or write the state file directly from the
  full-history JSON (see references/discord-orphan-scan.md Step 2/3).

State: ~/.hermes/cron/discord_orphan_state.json  (list of reported message IDs)
"""
import json, os, re, sys, time, urllib.request, urllib.error

HOME = os.path.expanduser("~")
CHANNEL_ID = "1476404590986661999"
USER_ID = "549719514170785797"          # stardoggie101
STATE_FILE = os.path.join(HOME, ".hermes", "cron", "discord_orphan_state.json")
MAX_PAGES = 15                          # up to ~1500 messages back
DISCORD_EPOCH = 1420070400000

# ---------- token ----------
token = None
env_path = os.path.join(HOME, ".hermes", ".env")
if os.path.exists(env_path):
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("DISCORD_BOT_TOKEN="):
                token = line.split("=", 1)[1].strip().strip('"').strip("'")
                break
if not token:
    print("⚠️ Discord orphan scan: DISCORD_BOT_TOKEN not found in .env")
    sys.exit(1)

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

# ---------- pull recent channel history ----------
all_msgs = []
before = None
for _ in range(MAX_PAGES):
    try:
        batch = fetch(before)
    except urllib.error.HTTPError as e:
        break
    if not batch:
        break
    all_msgs.extend(batch)
    before = batch[-1]["id"]
    if len(batch) < 100:
        break
    time.sleep(0.25)

if not all_msgs:
    sys.exit(0)  # nothing fetched, stay silent

# ---------- ingested IDs from state.db ----------
db_ids = set()
db_path = os.path.join(HOME, ".hermes", "state.db")
if os.path.exists(db_path):
    import sqlite3
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("SELECT content FROM messages WHERE role='user'")
    pat = re.compile(r"Triggering message id: `(\d+)`")
    for (c,) in cur.fetchall():
        for m in pat.finditer(c or ""):
            db_ids.add(m.group(1))
    con.close()

# ---------- previously reported ----------
reported = set()
if os.path.exists(STATE_FILE):
    try:
        with open(STATE_FILE) as f:
            reported = set(json.load(f))
    except Exception:
        reported = set()

# ---------- find new orphans ----------
def ts(snowflake):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(((int(snowflake) >> 22) + DISCORD_EPOCH) / 1000, tz=timezone.utc)

new_orphans = []
for m in all_msgs:
    if m["author"]["id"] != USER_ID:
        continue
    mid = m["id"]
    if mid in db_ids or mid in reported:
        continue
    new_orphans.append(m)

# ---------- update state (also folds in everything fetched, not just new) ----------
all_orphan_ids = [m["id"] for m in all_msgs if m["author"]["id"] == USER_ID and m["id"] not in db_ids]
combined = reported | set(all_orphan_ids)
os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
with open(STATE_FILE, "w") as f:
    json.dump(sorted(combined), f)

# ---------- report new orphans only ----------
if not new_orphans:
    sys.exit(0)  # silent watchdog

lines = []
for m in sorted(new_orphans, key=lambda x: int(x["id"])):
    t = ts(m["id"]).isoformat()
    c = (m.get("content") or "").replace("\n", " ⏎ ")
    if len(c) > 400:
        c = c[:400] + "…"
    att = m.get("attachments") or []
    astr = f" [{len(att)} attachment(s)]" if att else ""
    lines.append(f"• {t}{astr}\n  {c}")

print(f"⚠️ {len(new_orphans)} new orphaned Discord message(s) — sent while the gateway was down, never processed:\n")
print("\n".join(lines))
print("\n(Reply here to action any of them, or ask me to look.)")
