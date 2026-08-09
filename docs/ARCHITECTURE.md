# Hermes Architecture — Chris's Setup

> For any LLM reading this: everything here is current and real. Read it, then act.
> Last verified: 2026-08-03 (full audit + update).

## System
- macOS 26.6, user `chriscoon`, home `/Users/chriscoon`
- Hermes git-installed at `~/.hermes/`, **current** as of 2026-08-03: `v2026.7.30-783-g636d4e643` (updated from 2158 behind; backup zips in `~/.hermes/backups/`)
- Active profile: `default` | Other profile: `ttrpg` (D&D, kept but dormant)

## Model Stack
- **Primary:** `deepseek-v4-flash` via `deepseek` provider (official 0731 build; 1M ctx, thinking default). Aliases: `/model v4-flash`, `/model v4-pro` (`deepseek-v4-pro` for high-cognitive-load DM work)
- **Fallback:** `nvidia/nemotron-3-ultra-550b-a55b:free` via `openrouter` (set 2026-08-05; replaces dead tencent/hy3:free; 1M ctx, tool-capable, $0 — free-tier models are ephemeral by nature, re-verify if it dies)
- **Vision aux:** `google/gemini-3-flash-preview` via openrouter
- Retries: 1 (`agent.api_max_retries`)

## Memory (single pipeline)
- **Provider:** `memory_tencentdb` — gateway on port 8420, **launchd-managed** (`com.hermes.tencentdb-gateway`, wrapper `~/.hermes/scripts/start-tencentdb-gateway.sh`, KeepAlive, logs `~/.hermes/logs/tencentdb-gateway.{log,error.log}`)
- **Gateway auth:** Bearer via `TDAI_GATEWAY_API_KEY` in `~/.hermes/.env` (plugin sends it automatically; loopback-bound)
- **Embedding:** openrouter `nvidia/llama-nemotron-embed-vl-1b-v2:free`, **2048-dim** (config `~/.memory-tencentdb/memory-tdai/tdai-gateway.yaml`). **Single source of truth:** the yaml references `${OPENROUTER_API_KEY}` (env-expanded at gateway start from `~/.hermes/.env` — no key copy in the yaml). Verified working 2026-08-03 (hybrid strategy). Old key died ~Jul 10 → embeddings silently fell back to keyword; fixed + full re-embed done
- **LLM (extraction/consolidation):** `deepseek-v4-flash` via `MEMORY_TENCENTDB_LLM_MODEL` / `TDAI_LLM_MODEL` (upgraded from retired `deepseek-chat` slug on 2026-08-03)
- **DB:** `~/.memory-tencentdb/memory-tdai/vectors.db` (21MB) + conversations/records/scene_blocks dirs
- **Built-in memory:** `~/.hermes/memories/MEMORY.md` + `USER.md` (complementary)
- **TTRPG memory:** `~/.memory-tencentdb/ttrpg-memory/` (separate instance, `TDAI_DATA_DIR` in ttrpg profile, gateway port 8421, dormant until ttrpg profile active)
- **No other memory systems** — Obsidian, Mem0, Letta, Zep, Graphiti all checked and absent

## Key Config
- `gateway_timeout: 1800` (30min — generous for slow DeepSeek)
- `clarify_timeout: 1200` (20min — doubled from 600 to fix cron model timeouts)
- `terminal.timeout: 180` (default)
- `fallback_providers: [{"provider":"openrouter","model":"tencent/hy3:free"}]`
- `composio MCP: ENABLED` (deferred tool loading; bridge script `~/.hermes/scripts/composio_drive.py` for Drive)
- `platform_toolsets.teams` removed (retired toolset)
- `browser.engine: camofox` (primary browser — see Browser)
- Session reset: 24h idle or 4am

## Cron Jobs (default profile)
1. **Unfinished Projects Check-in** (`3bd00e1c893a`) — every 5 days, `session-recovery` skill, **pinned to deepseek-v4-flash** (drift guard would skip unpinned jobs)
2. **Log truncate watchdog** (`e39d638db494`) — monthly no-agent script `truncate-hermes-logs.sh` (truncates gateway/camofox logs >50MB)
- **DM Memory Consolidation** lives in the **ttrpg profile** cron (weekly Mon 10am, job `92947a87cc31`, `dm-consolidate.py`; contradiction flags carry `flagged_since` age across runs)

## D&D DM Project
- Consolidation pipeline working (daily sweep via ttrpg profile cron). Entity tagging, decay scoring, dedup clustering, contradiction detection.
- Campaign: DE#2 adventure ingested, Sanguine Slant tower
- Pending: 1 contradiction flagged (blood donation mechanic). Review at `~/.hermes/cache/dm-consolidate-report.md`. Contradictions aren't auto-applied — could be plot revelations.
- Not yet built: area loader, campaign brief

## Google Drive
- Composio MCP enabled. Bridge: `~/.hermes/scripts/composio_drive.py` — direct HTTP to composio API.
- Account: `luckyrucksack@gmail.com`

## Browser
- **Camofox is the primary browser engine** (`browser.engine: camofox` in config.yaml) — Node server wrapping Camoufox (stealth Firefox), NOT Docker. Launchd `com.hermes.camofox` (wrapper `start-camofox.sh`), v1.13.1, health at :9377, managed persistence in `~/.camofox/profiles/`, idle-shutdown enabled
- Pre-flight rule: load `hermes-browser-setup` skill + check `browser.engine` + health before browser work

## Platforms
- Discord: Connected (primary, DM with StarDoggie, channel `1476404590986661999`)
- Telegram: Connected
- API server: Connected
- WebUI: `ai.hermes.webui` launchd service, port 8787, Tailscale `100.116.128.73:8787` (Hermex on iPhone)
- No home channel set on Discord (`/sethome` needed)

## Recent Maintenance (2026-08-03)
- Hermes updated 2158 commits → current; config migrated; npm vulns 0/0; cua-driver 0.10.0 → 0.17.0
- Camofox updated 1.13.0 → 1.13.1 (security fixes)
- TencentDB gateway: moved from ad-hoc spawn to launchd-managed; Bearer auth enabled; embedding key refreshed; LLM slug modernized; 102MB request-log truncated
- Memory hygiene (Aug 3): secrets scrubbed (L1+L0+FTS), 4 merges + 13 supersedes, then **91 junk records deleted** (DM/PAL/research/resolved/stale/dup — 51 solid records remain), 5 orphan vectors removed, full L1+L0 re-embed (100% vector coverage), stale jsonl archives cleared, redundant embedding check-in cron removed
- **API keys: single source = `~/.hermes/.env`** — removed BROWSERBASE (dead), OPENAI/OLLAMA/BLUEBUBBLES (bunk), dashboard `2222` (dead config); `composio_drive.py` now reads `COMPOSIO_API_KEY` from env; gateway yaml uses `${OPENROUTER_API_KEY}`; keys in Apple Notes locked notes (user's encrypted vault)
- Removed: dead launchd plists (com.hermes.webui, com.hermes.tencentdb-gateway old copy), stale `platform_toolsets.teams`
- July 26 cleanup (prior): removed Docker Desktop, pm2, `.composio/` + `.mem0/`, installer DMGs, hy3 profile; 58MB freed; ~1.44GB experimental pip packages left in system Python (risky bulk removal)

## User Preferences (for interaction)
- ADHD — context drift aware. Hand tremor — typos expected.
- No tables in chat (iPhone overflow). Correct technical word misuse immediately.
- Push back when misunderstood. Discord mobile: can only copy full messages.
- Structured troubleshooting: stop→assess→test→iterate. Don't plow through 3+ failed attempts.
- Artifact-first: durable markdown in ~/workspace/ for research/plans/audits.
