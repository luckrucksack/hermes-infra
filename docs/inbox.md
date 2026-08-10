# 📥 Inbox — Ideas & Open Loops

Living capture file. Maintained automatically: the **daily capture cron** appends new items mined from our conversations; the **weekly review cron** (Sunday 10:30 → Discord) digests it. You can edit freely — the miner dedupes against what's here.

Format: one bullet per item. Status tags: `[new]` `[researching]` `[decided]` `[waiting]` `[done]`.

## 💡 Ideas worth looking into

- 2026-08-09 — **Secrets hygiene** — `memory-hygiene.py` hardcodes the Discord bot token in its redaction list; move to env var. `[new]`
- 2026-08-09 — **Important-email cron** — alert on important mail. Options: himalaya (IMAP, self-hosted) vs composio/Gmail API. Watchdog pattern (silent unless something matches). `[waiting]` — needs Chris: account(s), what counts as important, delivery channel.
- 2026-08-09 — **Verbatim AI-DM prohibition catalog** — Notes TCC permission now granted (595 notes readable). Extract exact prohibition wording from canonicals (GM MASTER PROMPT 14.0, DM Master Prompt 2.7, SF2E 5.0 FINAL, Unified 6.0, GM Master Prompt Annex). `[new]`
- 2026-08-09 — **DM bridge / built-in AI modules options** — Chris wants both of us hip to all current AI-DM module options before deciding. `[new]`
- 2026-08-09 — **WebUI stale-guard Layers 1+2** — WatchPaths watchdog (seconds-wide window vs current 10-min polling) + update-path restart hook. Analysis exists: `~/workspace/webui-stale-guard-analysis-2026-08-06.md`. → kanban.
- 2026-08-09 — **state.db retention policy** — 162M + 147M state-snapshots, growing. Research modern retention/archive answer. → kanban.
- 2026-08-07 — **Qwen Code re-check** — already scheduled as cron reminder (2026-11-05). No action until then.
- 2026-08-05 — **Foundry VTT learning** — licensed, running on :30000; Chris wants help learning it; eventually human-DM'd games on Discord.
- 2026-07-09 — **Sleep/power settings** — Mac shouldn't log out / sleep too eagerly when idle.

## 🔄 Started but not finished

- 2026-08-09 — **Drive upload scripts consolidation** — `[progress]` broken google-lib scripts (`upload_to_drive.py`, `upload_drivethru_to_drive.py`) retired to Trash 2026-08-10; `composio_drive.py` (stdlib-only) is the keeper. Remaining: README + verify composio route. → kanban.
- 2026-08-09 — **System Python 3.14 bloat** — `[done]` pruned Aug 7; framework 357M; freeze record kept in backups.
- 2026-08-09 — **Update backups** — `[done]` old zips pruned; newest (Aug 6, 294M) kept.
- 2026-08-09 — **Git pack gc** (hermes-agent, 519M pack) — running 2026-08-09.
- 2026-08-07 — **Launchd label consistency** (com.hermes vs ai.hermes) — cosmetic; revisit when next touching launchd.

## ⚰️ Dead ends (don't re-litigate)

- **Graphiti** — 2026-08-06: already have temporal memory via TencentDB; shipped contradiction-age flags instead.
- **Brave search** — paid, rejected; self-hosted searxng + ddgs fallback.
- **hy3 model** — dead; fallback is nemotron-3-ultra-550b-a55b:free.
- **Google beta (Disco) sign-in** — abandoned after 3 browsers + mTLS cert picker.
