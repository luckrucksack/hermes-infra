# Kanban board & workspace notes

The kanban board is where triaged items LIVE — the durable, queryable task store
(visible in Hermex, the webui, and `hermes kanban`).

## Board semantics

- **Statuses encode ownership, not progress theatre:**
  - `ready` + UNASSIGNED = parked to-do. The dispatcher never spawns an
    unassigned card, so nothing runs and nothing is spent — the correct resting
    state for "someday / on my word" items. Callers have mistaken the resulting
    quiet for a bug; it is the design.
  - `blocked` = waiting on the owner (his decision, his toggle, his data). Put the
    ask in a comment as `Waiting on the owner: <action>`; unblocking returns it to `ready`.
  - `done`/archived = history, permanently queryable.
- **Executing a parked card later:** assign a profile
  (`hermes kanban assign <id> <profile>`) then dispatch — or let him do it from
  Hermex (native Kanban since v1.5, with a confirmed "Run Dispatcher" action).
  Assigning a ready card makes it run and spend; never assign without his go.
- **Boards** are separate workstreams (`hermes kanban boards`); rename is
  display-name only (slug immutable), and the default board cannot be archived.
- **Verified in Hermex:** the phone app renders this board natively (entry:
  Sessions list → "Kanban", columns icon) — no build work is needed to make a
  list visible there; compatibility receipts live in `hermes-webui-maintenance`
  → its `client-surface-feature-triage` reference.
- **CLI quirks:** `--priority` is an INT (not high/medium); `hermes kanban stats`
  gives per-status counts plus `oldest_ready_age_seconds` (a big number = parked
  cards rotting); `complete`/`block`/`edit`/`comment` are the housekeeping verbs.
- **Prune passes are required maintenance, not an emergency.** A capture backlog
  accretes 50+ open items over months while a digest keeps reporting them and
  retires nothing. Periodically deep-audit: migrate live items to cards
  (parked/blocked as above), delete done/moot items with one-line evidence,
  collapse the remainder. Check anything dated before believing it — several
  apparent todos were already satisfied in the live system.
- **Parallel sessions:** if another live agent session may be editing the same
  artifacts (board, scripts, config) — e.g. the user says another instance is
  running — do not execute the same consolidation in both. Stop the second
  instance and write a dated handoff to `~/workspace/` (audit results +
  ready-to-run plan, sectioned) so resumption is one pass, not a
  re-investigation. Check what other sessions are doing read-only first
  (sessions/messages tables), then say plainly what you did and did not touch.

## Mining conversation history (state.db)

To extract user messages from a time window (any "review what happened" job):

```sql
SELECT m.id, m.content, m.timestamp, s.source
FROM messages m JOIN sessions s ON s.id = m.session_id
WHERE m.role='user' AND m.timestamp > ? AND s.source != 'cron'
ORDER BY m.timestamp ASC LIMIT 40
```

Open state.db read-only (`file:...?mode=ro`). Bound the window (LIMIT) and dedupe
against whatever you already captured — compression-forked sessions keep a copy of
the preserved tail, so the same user message can appear twice. Isolation: each
profile has its own state.db, so default-profile mining never surfaces ttrpg
campaign content by construction.

## Config repo (secrets-guarded)

`github.com/luckrucksack/hermes-infra` — PRIVATE. Contents: sanitized
`config/config.yaml`, `config/.env.template` (key names only), `scripts/` (symlink
mirror of `~/.hermes/scripts` — see SKILL.md), `docs/`. `.gitignore` excludes
`.env`/`auth.json`/`state.db`/backups/profiles/runtime dirs.

**Pre-commit hook runs `gitleaks protect --staged`** — it caught two real leaks:

- An `x-api-key:` line in config.yaml — grep patterns like
  `(api[_-]?key|token|secret)` MISS it; rely on the hook, not grep.
- A Discord bot token hardcoded in `memory-hygiene.py`'s redaction list.

## Notes access (Apple Notes TCC)

Granted 2026-08-09 (595 notes readable via osascript). Pre-grant fallbacks:
`~/.cache/memo/notes_cache.json` (titles only) + `mdfind` (Spotlight content search).
