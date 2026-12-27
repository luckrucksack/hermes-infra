# Migration ledger — extremophilia2 → extremophilia-actual-play

Run 2026-12-12 23:30–23:45 PST by workstream W1. Source profile `extremophilia2`
was read only: nothing inside it was moved, renamed, edited or deleted.

## Migrated, with read-back proof

1. Campaign corpus. Source `~/ttrpg_gm/campaigns/extremophilia2` (60 files,
   5,492,776 bytes) → `campaign-extremophilia2/` in this directory, byte-identical
   (tree sha256 95e2c6af…). PASS. The live folder stays where it is and is the copy
   the bot reads; this snapshot exists so the nuke cannot take it.
2. Play session. Source `~/.hermes/profiles/extremophilia2/state.db`, session
   `20261211_182927_2d5074` (582 messages, 8 user turns) → `session-20261211_182927_2d5074.md`,
   81,206 bytes, sha256 855ac230… PASS. This session.db was never opened for write.
3. Memory files, pre-import copies. `…/extremophilia2/memories/MEMORY.md` (2,522 B)
   → `source-MEMORY.md`; `…/memories/USER.md` (1,099 B) → `source-USER.md`. PASS.
4. SOUL.md, source. `…/extremophilia2/SOUL.md` (18,643 B) → `source-SOUL.md`. PASS.
5. Config, source. `…/extremophilia2/config.yaml` (14,383 B) → `source-config.yaml`. PASS.
6. Isolated memory store. `~/.memory-tencentdb/ttrpg-memory/{records,conversations,scene_blocks,.metadata}`
   plus `persona.md` and `tdai-gateway.yaml` → `ttrpg-memory-store/`, tree sha256 4796e339…
   PASS. The 19 MB `vectors.db` was deliberately left behind: it is a rebuildable
   embedding index, not content.
7. SOUL.md, merged. `…/extremophilia-actual-play/SOUL.md` now carries this bot's
   identity line, the source's tone paragraph, then Autonomy, Partnership,
   Generalization and Method, then the generated ARCH and FLEET-RULES blocks,
   each exactly once. 18,735 chars. Pre-import copy at `SOUL.md.before-import`. PASS.
8. Skills. All twelve ttrpg skills recreated as symlink shims into
   `~/ttrpg_gm/bot/skills` (23 links), matching the source layout. Every link
   resolves to a readable target. `bot/link-doctrine.py --profile
   extremophilia-actual-play` reports "all profiles read doctrine from the repo",
   exit 0. A fresh `hermes -p extremophilia-actual-play` process lists all twelve
   by name. PASS.
9. `skills.external_dirs` set to `~/ttrpg_gm/bot/skills`; read back through
   `hermes config get`. PASS.
10. `mcp_servers.foundry` written whole (command, args, cwd, env, timeouts); read
    back through `hermes config get`. PASS. Proven live three ways: a standalone
    JSON-RPC handshake against the same binary with the same env authenticated to
    Foundry (`userId RoyCiQQE3VmjCPFO`) and returned 32 tools; a fresh
    `hermes -p extremophilia-actual-play` process listed the `mcp__foundry__*`
    tools; and that same process called `get_world_summary` against the live
    server, which answered "World: Delta Green, System deltagreen 2.0.1, Core
    Version 14, actors 11, scenes 29, journals 10".
11. Foundry credentials. Six keys appended to this profile's `.env`, none of which
    it already had: `MCP_FOUNDRY_PASSWORD`, `FOUNDRY_WRITE_ENABLED`,
    `FOUNDRY_ADMIN_PASSWORD`, `FOUNDRY_GM_PASSWORD`, `FOUNDRY_LICENSE_KEY`,
    `FOUNDRY_LICENSE_KEY_PREV`. PASS.
12. `memories/MEMORY.md` rewritten play-first: 2,552 chars (limit 3,000), the
    campaign path, doctrine path, Foundry schema, MCP caveat, both actor ids and
    vitals, canvas commands, git rule. Pre-import copy kept. PASS.
13. `memories/USER.md` rewritten with the GM rules that were only in the source
    (clock line, no em dashes, show-don't-tell, HP/WP/SAN tracking, time of day,
    "make it so"): 1,315 chars (limit 1,800). Pre-import copy kept. PASS.
14. `~/ttrpg_gm/campaigns/README.md` now names this bot as the one that plays the
    live folder. Committed 5975687 and pushed to origin/main. PASS.
15. Launchd watch paths. `com.hermes.doctrine-links` and `com.hermes.skills-links`
    had `extremophilia2` paths in their WatchPaths; both now point at this profile
    instead, both reloaded, both loaded clean. PASS.

## Not migrated, and why

- **The `:8421` isolated memory store as this bot's live store.** It is configured
  per profile (TDAI_DATA_DIR, ttrpg-memory) but it last wrote 2026-10-27 and its
  gateway is not running. The current play history sits in the shared fleet store
  `memory-tdai` on :8420, which this profile already reads. Repointing would have
  cut the bot off from the history it needs, so the store stayed as it is and only
  its text records were archived.
- **`OLLAMA_BASE_URL`.** Present only in the source `.env`; a local-model leftover
  with nothing in the game that reads it.
- **Cron jobs.** The source profile has no `cron/jobs.json` and no scheduled work.
  Nothing to carry.
- **Plugins.** Source enables google, hermes-mobile-app-connector, qqbot and
  weixin; this profile already runs all four plus five more. Nothing to import.
- **Browser, STT, dashboard, kanban and display settings.** Source values differ,
  none of them touch play.

## Open, needs the user

- The gateway that serves this chat is the default-profile multiplexer, one
  process for every bot, and it has not been restarted since these changes. A
  fresh process for this profile already sees the foundry tools and all twelve
  skills, so the config is proven; the open question is only whether the
  long-running multiplexer hands them to this chat's own turns. Restarting it
  ends every bot's live turn, so it is the user's call, not a step taken here.
- `hermes` warns on every command that a previous update pulled new code without
  restarting running gateways, which affects every bot on the machine, not just
  this one. The same restart clears it.
