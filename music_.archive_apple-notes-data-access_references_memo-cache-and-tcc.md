# memo cache schema & macOS TCC walls — session detail

Session-proven 2026-08-07 (Apple Notes research task: inventoried 82/573 notes on AI-DM/GM prompts). memo v0.6.0, macOS 26.6.

## memo CLI facts (v0.6.0)

- `memo notes -s` is a bare interactive fuzzy-search flag. `memo notes -s "query"` fails with:
  `Usage: memo notes [OPTIONS] ... Error: Got unexpected extra argument (query)`.
- `memo notes` (full listing) and `memo notes -v N` (view note N) can hang >60 s when AppleScript automation to Notes.app is stalled (first-run cache build, or a TCC prompt silently pending). Foreground timeout 60 s expired; process was still alive at 153 s.
- Cache file: `~/.cache/memo/notes_cache.json`
  - Keys: `timestamp` (unix float), `note_map`, `notes_list`.
  - `notes_list`: array of titles ONLY (573 entries in this session). No bodies, no dates, no folders.
  - `note_map`: dict keyed by 1-based index string → `["x-coredata://<UUID>/ICNote/p<NNN>", title]`. Index order matches `memo notes -v N` numbering.
- Title inventory is fully servable from the cache: `python3 -c` JSON read + regex filter over `notes_list`. No automation involved, returns instantly.

## TCC (privacy) wall — symptom triad

1. `memo notes -v N` hangs.
2. Direct `osascript -e 'tell application "Notes" to get name of every note'` also hangs (90 s timeout).
3. `ls "/Users/<user>/Library/Group Containers/group.com.apple.notes/"` → `Operation not permitted` even as the owning user (TCC protects the container; the dir exists and is owned by the user — `ls -ld` works, contents don't).

Root cause: the terminal/agent process lacks the Automation (Apple Events → Notes) and/or Full Disk Access entitlement. Notes.app itself may be running fine.

Fix (user action, cannot be scripted — do not attempt to click permission dialogs yourself):
- System Settings → Privacy & Security → Automation → allow the terminal app to control Notes, OR
- Privacy & Security → Full Disk Access → add the terminal app.
- After granting, retry `memo notes -v N`. The memo cache from before the wall remains readable (it is in `~/.cache`, not TCC-protected).

## mdfind / Spotlight — presence check only

- `mdfind -count "GM MASTER PROMPT"` returned 41 — Spotlight DOES index Notes content.
- But `mdfind -attr kMDItemTextContent "..."` returns `kMDItemTextContent = (null)` for Notes items, and result paths are regular file paths (iCloud PDFs, workspace files, project dirs), not note URIs. mdfind confirms a phrase exists somewhere; it cannot extract note bodies.

## Extraction pattern that worked (titles → architecture)

1. Read `notes_cache.json` → full title inventory (fast).
2. Regex-filter titles; classify hits by role (draft / iteration N / canonical / annex / operational doc / agent spec).
3. `memo notes -v N` for bodies → hung → confirmed TCC wall via symptom triad.
4. Before escalating permissions, searched accessible mirrors of the same content:
   - `~/Library/Mobile Documents/com~apple~CloudDocs/` — "GM Master Prompt Annex.pdf" (16.5 KB) found here.
   - `~/workspace/` — prior artifacts (ai-dm-landscape) and a 4.2 MB Discord history JSON containing pasted prompts.
   - `~/ttrpg_gm/` — project README + agents/ implementing the same architecture in code.
5. Synthesized the architecture from title-level + implementation-level evidence; stated the Notes-body gap and the exact user-side unlock step in the final answer.

Lesson: for "research my notes" tasks, title-level lineage (version numbers, named subsystems, adaptation branches) plus accessible mirrors often carry the full architecture — full body extraction can be deferred behind a single user permission step.
