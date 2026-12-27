---
name: session-recovery
description: Reconstruct conversational context across sessions — answering "where were we", "what was the last thing", "what's unfinished", and re-entering project state after a break. Uses session_search, memory search, and project-file inspection to build a compact situational awareness picture.
category: research
---

# Session Recovery / Context Re-Entry

When the user asks "where were we", "look back at logs", "what's
unfinished", or "pick up where we left off", the goal is to rebuild
situational awareness as efficiently as possible — without re-reading
every message or dumping full session transcripts into context.

## Trigger

Load this skill when the user says any of:
- "Where were we?"
- "Look back at the logs to see what we've been doing"
- "What things did we start and not finish?"
- "Pick up where we left off"
- "What was the last thing we were working on?"

## Workflow

### Step 1: Browse recent sessions

```python
session_search()  # no args = browse mode
```

Returns the last N sessions with title, source, message count, and
a preview snippet. Review these to identify which sessions are
relevant — look for matching topics, large message counts (long
sessions), and session titles that hint at project work.

### Step 2: Discover relevant sessions by topic

If the user names a specific project or area:

```python
session_search(query="keyword1 keyword2 keyword2", limit=3)
```

FTS5 search across all sessions. Each result includes bookend_start
(how the session kicked off), the match window (±5 around the hit),
and bookend_end (how it wrapped up). This is enough to reconstruct
goal → progress → resolution without reading the whole transcript.

### Step 3: Scroll into key sessions

For the most relevant session from Step 1 or 2:

```python
# Read the session end — how did it finish?
session_search(session_id="...")

# If needed, scroll around a specific anchor message:
session_search(session_id="...", around_message_id=N, window=10)
```

### Step 4: Cross-reference with memory

```python
memory_tencentdb_memory_search(query="project name")
```

The four-layer memory system (L0-L3) may have structured facts and
scenes that session_search (raw FTS5) won't surface as well.

### Step 5: Compile the recovery summary

Deliver a compact report in this shape:

1. **Last thing we did** — the most recent action or outcome
2. **Current state** — what's running, what's configured, what's verified
3. **Unresolved / unfinished items** — mentioned but not completed
4. **Open question** — the last thing the user was about to decide

Use compact bullet blocks (no tables — user preference). For long
lists of unfinished projects, use a numbered list with one sentence
per item.

## Pitfalls

- **Don't re-read every session** — browse + discover + scroll gives
  you bookended context without dumping full transcripts. Trust the
  FTS5 snippet + message window.
- **Don't fabricate state** — session_search tells you what was *said*,
  not what the *current system state* is. After you reconstruct what
  was being discussed, verify critical state (is the gateway running?
  is the file still there? is the config still correct?) with terminal
  or file tools before reporting it as fact.
- **Don't ask the user to repeat themselves** — the whole point of
  recovery is they shouldn't have to re-explain. If you find a clear
  trail, present it; only ask for clarification when the trail is
  ambiguous or contradictory.
- **Beware the "shared" session mismatch** — session IDs differ
  between Discord, WebUI, CLI, and desktop. The browse view shows
  source (discord, webui, desktop, cli). Use that to filter.
- **FTS5 zero-hit doesn't mean the term isn't there** — the index can
  miss words that exist in a session (e.g. a keyword that appears only
  in an artifact written mid-session, or a phrase the user quoted from
  another surface). Fallback chain: browse recent sessions
  (`session_search()` with no args), pick by source (discord/webui) +
  title, then READ that session — its tail holds the "how it wrapped
  up" state even when keyword search fails. "We left a list there" →
  browse → read session end → the list is in the final assistant
  message or a workspace artifact it references.
- **Huge session READ dumps are single-line JSON** — a 200K+ session
  saved to a temp file has ZERO newlines, so `read_file` pagination and
  line-based grep are useless against it. Parse it instead:
  `python3 -c "import json; d=json.load(open('<path>')); [print(m['id'], m['role'], (m.get('content') or '')[:800]) for m in d['messages'][-12:]]"`
  The persisted dump's `messages` list is complete; slice the tail
  directly. The READ shape returns first-20 + last-10, so the last
  entry IS the session's true final message — check its timestamp
  against `last_active` to confirm you have the real end.
- **READ output truncated mid-response? Skip the dump — hit state.db
  directly.** When a session READ returns a tool result so large it's
  truncated (e.g. ~250K chars, "full output could not be saved"), the
  tail never reaches you and there's no temp file to parse. Fastest
  ground truth is the SQLite store behind session_search itself
  (`~/.hermes/state.db`, tables `sessions` + `messages`):
  ```bash
  sqlite3 ~/.hermes/state.db "SELECT id, role, substr(content,1,600) FROM messages WHERE session_id='<SESSION_ID>' AND role IN ('user','assistant') AND content != '' ORDER BY id DESC LIMIT 12;"
  ```
  Returns the true session tail in one call — no truncation, no temp
  file, and you can filter roles or widen the substring. Use it
  whenever the browse/read path leaves you without the ending.

## Recovering Messages the Agent Never Saw (Orphan Scan)

When the user says "things I sent while you were disconnected",
"messages that never got a reply", or "things that got left by the
wayside" — platform channels can hold messages that were NEVER
ingested. Discord stores DMs even while the gateway is down, but the
gateway only ingests messages **while connected** and does NOT
backfill unread history on reconnect. The messages sit in the channel
forever, visible to the user, invisible to the agent.

Workflow (full recipe + scripts: `references/discord-orphan-scan.md`):

1. **Pull full channel history via Discord REST API** — token from
   `~/.hermes/.env` (`DISCORD_BOT_TOKEN`), header
   `Authorization: Bot <token>`. REQUIRED: send a real `User-Agent`
   (e.g. `DiscordBot (https://..., 1.0)`) — urllib's default UA gets
   Cloudflare-blocked with HTTP 403 error code 1010. Paginate with
   `before` snowflake, limit=100, write the raw dump to a JSON file.
   Do NOT page 100-at-a-time through the discord tool into context —
   it floods the window.
2. **Build the set of processed message IDs** — query `state.db`
   `messages` table for role='user' content and regex
   `Triggering message id: `(\d+)``. PITFALL: the `platform_message_id`
   column exists but is NOT populated on this stack — do not rely on
   it. (The regex matches the wrapper prefix "Triggering message id:"
   followed by a backtick-delimited snowflake.)
3. **Diff channel user messages vs processed IDs → orphans.** Then
   split by era (first session date in the `sessions` table) and
   classify THREE ways: true orphan (no bot msg ~6h), notice-only
   (only a system line like "Session reset"/"Gateway online"/cron
   response — effectively lost too), soft (substantive reply = fine).
4. **Check Hermex/webui too** — scan `~/.hermes/webui/sessions/*.json`
   for non-null `pending_user_message` and unanswered transcript tails
   (user msg with no assistant msg in next 3). Healthy stack: zero.
   An `HTTP 400 ... empty array` reply = agent SAW it but errored (the
   upstream tool_calls bug), not a lost message.
5. **Session-table gap analysis** — `sessions` rows carry
   `started_at`/`ended_at`; long dead windows explain orphan clusters
   (e.g. a 5.7-day gap produced 10 orphans).
6. **Deliver a compact report** and save a durable artifact in
   `~/workspace/` (user convention: research/analysis lives there).
7. **Offer to build the watchdog** — `scripts/discord_orphan_scan.py`
   + a `no_agent=true` weekly cron job reports only NEW orphans and
   stays silent otherwise. Seed its state file with known orphan IDs
   before first run or it re-reports all history.

Pitfalls specific to this:

- **Naive "next message isn't a bot message" over-flags every message
  in a burst** — group consecutive same-author messages into *runs*
  first, then check the run's successor.
- **`~/.hermes/gateway/discord_nonconversational_messages.json` is NOT
  the orphan list.** It records message IDs the gateway flagged as
  non-conversational — mostly the bot's own status/self-improvement
  messages. Do not mistake it for user-message orphans.
- **Bot replies ≠ real answers.** A "Session reset" or "Gateway
  online" message after a user burst means the message was *seen* at
  most, not *processed*. Cross-reference against the DB, not the channel.
- **cronjob `script` param takes a bare filename** relative to
  `~/.hermes/scripts/` — absolute paths are rejected.
