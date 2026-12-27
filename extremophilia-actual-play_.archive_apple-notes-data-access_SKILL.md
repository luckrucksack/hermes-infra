---
name: apple-notes-data-access
description: "Use when Apple Notes access hangs: memo cache, TCC walls."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [Notes, Apple, macOS, TCC, memo, data-access]
    related_skills: [apple-notes, macos-desktop-automation]
---

# Apple Notes Data Access

Use when you need to inventory, search, or extract content from Apple Notes from the terminal and the standard path (`memo`, AppleScript) is slow, hanging, or permission-blocked. Complements the bundled `apple-notes` skill (which covers memo CLI usage but predates the cache/TCC knowledge here).

## When to Use

- Research task across the Notes corpus (e.g. "find all my notes about X").
- `memo` or `osascript` hangs on macOS.
- Need a fast title-level inventory without waiting on AppleScript automation.
- Diagnosing whether macOS TCC privacy is blocking Notes access.

## When NOT to Use

- Quick single-note CRUD → use `memo` directly (bundled `apple-notes` skill).
- Obsidian vault → `obsidian` skill.

## Workflow

1. **Title inventory via cache (fast, no automation).** Read `~/.cache/memo/notes_cache.json` directly:
   - Keys: `timestamp` (unix float), `note_map` (dict `"1"` → `["x-coredata://.../ICNote/pNNN", title]`), `notes_list` (list of titles; order = `memo notes -v N` index, 1-based).
   - **Titles only — no bodies in the cache.**
   - Filter with regex over titles, e.g. `(?i)(dungeon|AI[- ]?DM|\bGM\b|master prompt|ttrpg)`.
2. **Body extraction attempt.** `memo notes -v N` (N = cache index). If it returns quickly, done.
3. **TCC wall diagnosis.** If `memo notes -v N` AND `osascript -e 'tell application "Notes" to get name of every note'` both hang, and `ls ~/Library/Group\ Containers/group.com.apple.notes/` returns "Operation not permitted", the process lacks the Automation/Full-Disk-Disk entitlement. This is NOT fixable by the agent — hand the user the one step:
   - System Settings → Privacy & Security → Automation → allow the terminal app to control Notes (or grant Full Disk Access to the terminal).
   - There may be a silently pending permission prompt on screen.
4. **Presence check via Spotlight (not extraction).** `mdfind -count "phrase"` hits Notes content (Spotlight indexes it), but `-attr kMDItemTextContent` returns null for Notes items and results are file paths. Use mdfind only to confirm a phrase exists in Notes, never to extract bodies.
5. **Check accessible mirrors before escalating permissions.** The same content often lives unblocked elsewhere: iCloud Mobile Documents (`~/Library/Mobile Documents/com~apple~CloudDocs/` — PDFs/exports), workspace artifacts, project dirs, past Discord/chat exports. Extract architecture/analysis from those; note the Notes-side gap explicitly.

## Pitfalls

- `memo notes -s` is a **bare interactive flag** — `memo notes -s "query"` errors with "Got unexpected extra argument". The bundled apple-notes skill's example is wrong on this.
- `memo notes` (full listing) and `memo notes -v N` can hang 60s+ on first cache build or when automation is stalled — the cache read in step 1 avoids this entirely.
- Do NOT record "memo is broken" as a lasting fact — it is TCC/environment state; the fix is the user-side permission step.
- No tables in chat/artifacts for this user (iPhone rendering) — use lists.

## Verification

- Cache read returns `len(notes_list)` and title count matches expectations.
- Regex filter count cross-checked against `mdfind -count` for a distinctive title phrase.

## References

- `references/memo-cache-and-tcc.md` — cache schema details, symptom transcript, extraction pattern from the 2026-08-07 session.
