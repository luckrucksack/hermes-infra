---
name: backlog-triage
description: "Use when triaging a dump of accumulated backlog items."
version: 1.0.0
author: Hermes Agent
platforms: [macos]
metadata:
  hermes:
    tags: [triage, backlog, orphans, verification, reporting]
    category: productivity
    related_skills: [complete-removal, broken-first-then-fix]
---

# Backlog Triage (dump → done/dead/live → act)

Load when a watchdog job, a weekly digest, or an old checklist dumps a pile of
items at you: messages that arrived while a gateway was down, an abandoned inbox
file, a to-do list nobody opened. The user's ask is usually three words — "TLDR
those, ditch anything no longer salient." **That is a delegation of the triage
decision, not a request for a summary of the pile.** Decide, act, report.

## When to Use

- A scan/watchdog job dumps "orphaned" or "missed" items at you
- The user says "give me the tldr on those", "ditch anything stale", "what's still open"
- You find a stale backlog artifact: an inbox file, a `ready` kanban task from months ago, an old checklist

## The Protocol

1. **Ground the dump before judging it.** Find the state store behind it (e.g.
   `~/.hermes/cron/<name>_state.json`) and read the script that produced it, so you
   know what "new" means and whether anything is still pending. If the store
   already records everything reported, say so — that closes the loop permanently
   and is the most useful sentence in the reply.
2. **Verify every status claim against the LIVE system before it reaches the reply.**
   Never inherit "done" from memory, a prior session summary, or the dump's own text:
   - jobs/schedules/last-run state → `hermes cron list`
   - files that were meant to be moved/deleted → `ls -la <exact path>`
   - dock/shortcut asks → `defaults read com.apple.dock persistent-apps`
   - standing to-do list → `sqlite3 ~/.hermes/kanban.db 'SELECT id,title,status FROM tasks'`
   - config claims → read the key, don't recall it
   Memory drifts; the live system does not. Anything unchecked is "unverified",
   never "done".
3. **Classify in one clause each:** done, superseded (a later decision replaced it —
   provider switch, killed feature), moot (the workflow or question changed), live.
   Dead items get one line, no explanation.
4. **Act on the survivor.** Do the actionable item; do not hand back a menu.
   "Don't ask for permission" on a triage ask means decide and execute. The only
   question worth returning is a destructive one, asked once, with both options
   named (move vs delete).
5. **Reply shape:** TLDR line (count + date range) → ditched (grouped by theme, one
   line each) → live (as short as possible, actionable item first) → anything you
   could not finish, with the reason and the exact click the user owes you. No
   tables — this is read on a phone.

## Pitfalls

- **A pile of prompts is not a pile of tasks.** A down-gateway window replays the
  same ask in fragments and repeats; dedupe to one line per intent before triaging.
- **The dump's own framing is not evidence.** "Never processed" describes the
  gateway, not the work — the same session often ran through another surface
  (WebUI, TUI, another profile) and the asks are already answered.
- **Group by intent, not by timestamp.** Updates, one campaign, permissions,
  provider switches — a themed block reads in seconds; a chronological list does not.
- **Executing the survivor can hit an environment wall. Report the wall, not a workaround.**
  Two that recur on macOS:
  - Files under an iCloud-managed tree (Desktop/Documents with Desktop & Documents
    syncing on) may be dataless placeholders. If `mv`, `cp`, or `ditto` fails with
    `Resource deadlock avoided` (EDEADLK) — even for a single file — stop and
    confirm with `ls -lO` (flags `compressed,dataless`) or
    `find <dir> -flags +dataless | wc -l`. Do not fall back to another copy tool:
    every read fails identically, per file, and a recursive copy prints millions of
    error lines before giving up. The repair is provider-side and needs the user
    (Finder → right-click → Download Now, or turn Desktop & Documents syncing off).
  - Moving files through Finder via `osascript` hangs silently on a TCC Automation
    prompt. Name the exact prompt that is waiting and say the step needs a re-run
    after Allow.
- **A blocked write is a state to report, not a route to find.** Writes to
  agent-instruction files (`AGENTS.md`, `SOUL.md`, repo rule files) are gated by an
  approval prompt; a timeout is not consent — do not retry, do not route through
  `terminal`/`execute_code`. Say it plainly: "still a promise, not a rule."
- **No tables, no process narration.** Short lines, no replay of how you worked,
  no per-item essays.

## References

- `references/orphaned-inbound-messages.md` — detecting messages a down gateway
  never ingested, the scan/state-file assets that already exist, and how to page
  platform history.
