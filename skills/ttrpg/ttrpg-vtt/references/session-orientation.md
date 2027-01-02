# Session orientation — arriving already briefed

Use at the start of every GM session (or restart). Setup work happens between
sessions through the ops line; the GM is expected to arrive knowing it. Read
the actual records **fully** — skimmed greps miss the facts the session
depends on, and the user will call out both re-derivation and
wheel-reinvention.

## Where the trail lives

1. **The ops thread** — the user's Discord DM with the *default*-profile bot
   is the operational line (world surgery, installs, verification, decisions).
   It lives in the default profile's state DB, NOT this profile's:
   - `~/.hermes/state.db` (default profile) and
     `~/.hermes/profiles/<name>/state.db` (this profile) both hold `sessions`
     and `messages` (full text in `messages.content`).
   - Ops DM session ids look like `agent:main:discord:dm:<chat_id>`.
   - Compaction splits a session mid-stream; the newest split carries the tail.
   - Dump user+assistant rows to a scratch file, then read the whole file:
     `sqlite3 ~/.hermes/state.db "SELECT id||' ['||role||'] '||content FROM messages WHERE session_id='<id>' AND role IN ('user','assistant') AND length(content)>0 ORDER BY id;" > dump.txt`
   - Read-only — never write another profile's data.
2. **The campaign repo** (`~/ttrpg_gm/`) — `AGENTS.md` (binding rules),
   `docs/status.md` (current state), and the newest `docs/foundry-live-session-*.md`
   (the read-this-first handoff: world state, seat/auth mechanics, world-bounce
   and DB-write recipes). `bot/skills/` carries the AI GM core
   (`ttrpg-ai-gm.md` — identity, doctrine index, owner feedback ledger; read
   it first) plus the narrator, prohibitions, and campaign-tools conventions —
   living documents the owner extends over time, usually appending items
   verbatim under clear headings. Read them before narrating; extend them in
   place; never paraphrase or regenerate; fold owner feedback into the owning
   file and the core's ledger in the same pass.
3. **Campaign memory** — the store's on-disk records stay readable even when
   the memory gateway is down: scene blocks under
   `~/.memory-tencentdb/<store>/scene_blocks/*.md` summarize the campaign arc,
   player preferences, and pending threads.
4. **This profile's own recent sessions** — WebUI chats leave `sessions` and
   `messages` rows in `~/.hermes/profiles/<name>/state.db`; the dump recipe
   above works unchanged, and `session_search` browses the newest ids. Prior
   sessions also leave trail files in the scratch dir (session dumps,
   scenario extracts) — read them before re-deriving. When MCP/seat
   questions are in the air, `~/.hermes/profiles/<name>/logs/` (`agent.log`,
   `mcp-stderr.log`) is part of the trail.
5. **GM reference material in the world itself** — the NPC dossiers and the
   running adventure's outline are GM-only journals in the Foundry world
   (governed by `bot/skills/ttrpg-campaign-tools.md` → *NPC Dossiers* /
   *Adventure Outline*). Pull them through the bridge (`search_journals` →
   `get_journal`) before voicing NPCs or running the adventure.

## Mechanics that save time

- Long single-line files (module text extracts) truncate in `read_file`; wrap
  first: `fold -s -w 110 in.txt > out.txt`, then read the wrapped file.
- macOS: reverse lines with `tail -r` (`tac` does not exist).
- The bridge is scriptable from the shell even when your session lacks its
  tools: `bash bridge/check.sh`; `hermes mcp test foundry --profile ttrpg`.
- Scenario text for a purchased module: check scratch dirs before
  regenerating — an extract may already exist (though scratch prunes idle
  entries). Quick probe first: `strings` the pack's `.ldb`/`.log` files and
  grep for keywords — the `.log` carries whole records as plaintext JSON
  (see SKILL.md *Pitfalls*). Full dump pattern: copy the module's LevelDB
  pack, read it with classic-level, strip HTML; sections arrive as one long
  line each, so fold before reading.
