---
name: ttrpg-npc-dossiers
description: "Use when adding or voicing a campaign NPC in play."
version: 2.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [ttrpg, npc, dossiers, foundry, delta-green, ai-gm]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# TTRPG NPC dossiers — Foundry is the only home

Significant NPCs are **not** bots and have **no files on disk**. Each one's
Literary Build dossier is a GM-only journal inside the Foundry world; the GM
searches for it and voices the character from it. Owner call 2026-10-11, in two
steps: the NPC-bot system was retired (profiles, maker, `message_agent`
delegation, caret voice-marker — all deleted), then the duplicate repo-side
copies were deleted too, so there is exactly one copy of every NPC sheet and it
lives in the world. Do not rebuild either half; if a session proposes bots or a
repo copy, point here first.

## When to Use

- Adding a new NPC, or updating an existing sheet (both happen in Foundry now).
- Running a scene where a significant NPC matters — this is the lookup protocol.
- Anything that would have touched `~/.hermes/profiles/npc-*`, `bot/npc-maker/`,
  or `campaigns/*/npcs/` (all gone; see *Retired* below).

## Finding dossiers in the world

Search, do not index: `search_journals` with the NPC's name, then `get_journal`
with the id it returns. The authoring standard and blank sheet are found the
same way, under `NPC Dossier` and `Writing Standard`.

Campaign-specific IDs, journal names, and the world name live with the campaign,
in `campaigns/<campaign>/npc-dossiers.md` (private, gitignored). Never hard-code
a world id or a campaign name into this skill.

## Hard rules (always on)

1. **Ground every answer** in the published module + recorded play. Play canon
   is binding; character depth beyond the module is the job, invented *plot*
   never is. Keep the Appendix's knows / fears-but-doesn't-know / does-not-know
   split intact.
2. **Owner-dictated content goes in verbatim** — his dossier standard, the
   Prohibited Clichés registry, table doctrines. Never paraphrase, merge, or
   "clean up" his lists. NPC voice obeys the same prohibitions as narration.
3. **Knowledge boundaries are hard.** Nothing under "does not know" ever
   surfaces — not as a hint, not as narration, not as an NPC slip.
4. **GM-only means the player never sees the journal.** Private reference: never
   read aloud, never quoted as text, never acknowledged in the fiction's
   framing. Only lines the player has already heard (the Appendix's play canon)
   come back when the table needs them.
5. **Play canon is appended in the journal, in the same sitting the scene ends**
   — the Appendix page. There is no second copy to keep in sync; drift is
   impossible by construction. Don't reintroduce it.
6. **Drafts iterate in chat** before they land in the journal — the owner
   reviews conversationally and reads on mobile: bullets and prose, never tables
   (hard rule, in chat and in anything written for him).
7. **Every dossier carries a reaction function the world engine can import:**
   "if they hear X, they do Z by time T," plus what they will not do. The engine
   turns it into a standing rule (`actor reaction --on-flag ... --does ...`); a
   dossier without one leaves its NPC frozen offscreen, which is exactly the
   failure the Convergence postmortem records. See `ttrpg-world-engine`.

## Voicing an NPC at the table

- Look the NPC up before voicing them: `search_journals` with the name, then
  `get_journal` with the id it returns. Never voice a significant NPC from
  memory of the last scene alone.
- Sections 7 (embodied behavior) and 8 (voice and perception) drive delivery —
  posture, hands, cadence, verbal habits. Sections 1–6 carry the interiority
  the scene presses on; section 9 (arc) is what the GM plays toward, never
  scripts.
- All NPC voice is the GM's, woven into the narration, with no marker of any
  kind.

## Foundry mechanics that matter

- `create_journal_entry` takes `name`, `pages` (array of `{name, content}`,
  content = HTML or plain text), optional `folder`, and `visibility`
  (`gm-only` default | `observer` | `owner`).
- **No update path — an edit is delete + recreate.** The bridge has
  `create_journal_entry` and `delete_journal_entry` (the delete is a local
  patch; upstream ships neither update nor delete); nothing edits a page in
  place. So: read the entry first (`get_journal` returns full pages on this
  bridge), apply the change, delete, recreate with the same name and page
  structure. Never recreate without deleting — that leaves a duplicate.
  `foundry-call.py --file calls.json` runs the whole sequence in one session;
  that is exactly how the stale bot-era lines inside three dossiers were fixed
  (2026-10-11).
- **No `create_actor` either** — actors come from Foundry's UI or an import.
  The dossiers are narrative, so journals are the right container.
- `generate_npc` is a d20-style random generator (level/race/class) and invents
  content — never use it for campaign NPCs.
- Verify by reading back (`search_journals` / `get_journal`) — a create call
  echoing success is not proof the page content landed.
- **No toolseat in this session?** Use `bridge/foundry/foundry-call.py` in the
  repo (the `foundry-vtt-gm-operations` skill names it too): same stdio
  bridge, callable from a plain shell, and it prefers the vendored patched
  build automatically (full pages — the stock server truncates at 500 chars).
- **Backups:** Foundry keeps no automatic world backups here —
  `~/Library/Application Support/FoundryVTT/Data/worlds/deltagreen/` copied
  while Foundry is stopped *is* the backup. The journals live in that dir, so
  it is now the only copy of every NPC sheet.

## Retired (do not resurrect)

- Six `npc-*` Hermes profiles — deleted 2026-10-11 (the export tarballs were
  deleted too, once the retirement was settled); nothing to restore.
- `bot/npc-maker/` and the caret voice-marker convention — deleted.
- Repo-side dossiers (`campaigns/*/npcs/`), the push script, and the file
  template — deleted the same day; the world is the single home.
- The machinery of that era — `message_agent` delegation, "Bot Chat"
  reachability, model re-pins — is moot. History:
  `docs/archive/npc-bot-base-structure-v2-2026-10-09.md` (carries a superseded banner).

## Related

- `foundry-vtt-gm-operations` — the world/bridge side (tool set, the shell
  client script, bridge failure modes, backups caveat).
- `ttrpg-world-engine` — the offscreen engine that ticks these NPCs between
  scenes; its reaction import is why every dossier needs a reaction function.
- The repo's `bot/skills/ttrpg-campaign-tools.md` → *NPC Dossiers — Foundry* is
  the GM's own copy of these rules; this skill is the working summary.
