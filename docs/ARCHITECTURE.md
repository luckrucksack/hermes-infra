# Hermes Architecture — Chris's Setup

> For any LLM reading this: everything here is current and real. Read it, then act.
> Last verified: 2026-11-02 (full audit + update against live runtime: launchd,
> listening ports, config.yaml, cron/jobs.json, gateway yaml, profile .env).
> Supersedes the 2026-08-03 audit.

## System
- macOS 26.6, user `chriscoon`, home `/Users/chriscoon`
- Hermes git-installed at `~/.hermes/`, stable **v0.22.5 (2026.9.24)** · `local bf0203a794a0`
- Profiles: `default` (this one), `ttrpg` (AI-GM, active), `ssdi` (advocacy bot)

## Services (launchd, all verified live 2026-11-02)

| Service | Port | Role |
|---|---|---|
| `ai.hermes.gateway` | 8642 | Discord / Telegram / API / WebUI connectivity |
| `ai.hermes.webui` (+ `.deploy-once`) | 8787 | Hermex web UI; iPhone via Tailscale 100.116.128.73 |
| `ai.hermes.dashboard` | 9119 | `hermes dashboard --host 0.0.0.0 --port 9119` |
| `com.hermes.tencentdb-gateway` | 8420 | default-profile memory store gateway (Bearer auth, KeepAlive) |
| `com.hermes.llm-router` | 8430 | free-tier LLM chain for TDAI extraction (see Model stack) |
| `com.hermes.camofox` | 9377 | stealth browser (node wrapper, not Docker) |
| `com.hermes.searxng` | 8080 | self-hosted search (uwsgi); ddgs fallback |
| `com.hermes.foundryvtt` | 30000 | Foundry VTT (ttrpg profile) |
| `com.hermes.memory-dream` | — | boot-time `should-dream.sh flag` → due.flag writer |
| `com.hermes.webui-watchpaths` | — | WebUI stale watchdog (**launchd WatchPaths, not cron**) |

## Model stack (verified against config.yaml + router plist, 2026-11-02)
- **Chat default:** `deepseek/deepseek-v4-flash-0731` via **openrouter** (1M ctx)
- Aliases: `v4-flash` → v4-flash-0731 · `v4-pro` → deepseek-v4-pro-0813 ·
  `v41-flash` → deepseek-v4.1-flash · `v4-pro-0423` → deepseek-v4-pro
- **Chat fallback_providers:** groq `openai/gpt-oss-120b` → mistral `mistral-small-latest` (free tiers)
- **LLM router (:8430)** — used by memory extraction, not chat — chain env
  `LLM_ROUTER_CHAIN`:
  `groq:openai/gpt-oss-120b,mistral:mistral-small-latest,gemini:gemini-3.5-flash,openrouter:openrouter/free`
  — `gemini-3.5-flash` is the Gemini slot (~2s); `gemini-3.8-flash` is banned in
  the router code (`BANNED_GEMINI_MODELS`, ~30s/token on the free key; other
  Gemini models stay allowed). Chain verified live via router /health 2026-11-02.
  All-providers-failed drops a JSON event to `~/.hermes/events` for the watchdog.
- **Embeddings:** openrouter `nvidia/llama-nemotron-embed-vl-1b-v2:free`, **2048-dim**,
  deliberately single-provider (a different model changes vector dims and corrupts the
  store) — guarded by a health probe, not a fallback chain. In
  `~/.memory-tencentdb/memory-tdai/tdai-gateway.yaml` (`${OPENROUTER_API_KEY}`,
  env-expanded, no key in yaml).
- **OCR:** mistral-ocr-latest (curl) with local pymupdf fallback
- Weather/vision aux models live under `platform_toolsets` providers (not part of the
  reasoning default).

## Memory (single pipeline, verified 2026-11-02)
- **Provider:** `memory_tencentdb`, gateway `127.0.0.1:8420` (launchd
  `com.hermes.tencentdb-gateway`, wrapper `~/.hermes/scripts/start-tencentdb-gateway.sh`,
  sources `~/.hermes/.env`; Bearer via `TDAI_GATEWAY_API_KEY`)
- **Stores per profile:** `~/.memory-tencentdb/memory-tdai/` (default),
  `ttrpg-memory/` (gateway :8421, spawns with ttrpg profile),
  `ssdi-memory/` (gateway :8422, spawns with ssdi profile) — deliberately isolated
- **Extraction now rides the LOCAL LLM router, not a Direct-API model:** default store
  via `tdai-gateway.yaml` `llm.baseUrl http://127.0.0.1:8430/v1`, `model openai/gpt-oss-120b`,
  `maxTokens 8192`; ttrpg/ssdi via their profile `.env`
  (`MEMORY_TENCENTDB_LLM_BASE_URL=http://127.0.0.1:8430/v1`, model gpt-oss-120b).
  Legacy: was `deepseek-v4-flash` direct via `TDAI_LLM_MODEL` (2026-08-03 entry) — superseded.
- **Recall:** hybrid (FTS keyword + embeddings). Store holds L0 raw conversation rows,
  L1 extracted records, and `scene_blocks/` scene summaries with heat ranking; persona +
  scene index auto-inject each session.
- **Consolidation:** `memory-dream` skill — `should-dream.sh` (>90% of MEMORY.md budget
  or 24h interval); triggers layered: boot launchd flag + session-start check + weekly
  cron fallback (Sun 6am). Sets `~/.hermes/memory-dream/state.json`.
- **Built-in memory:** `~/.hermes/memories/MEMORY.md` (2200-char cap) + `USER.md` —
  injected every session; complementary to the store.
- **No other memory systems** — Obsidian, Mem0, Zep, Letta, Graphiti checked absent
  (options re-reviewed 2026-11-02; none adopted).

## Key config (config.yaml)
- `gateway_timeout: 1800` · `clarify_timeout: 1200` · `agent.api_max_retries: 3`
- `browser.engine: camofox` · `memory.memory_char_limit: 2200` · session reset 24h idle / 4am
- `composio MCP: ENABLED` — Drive bridge `~/.hermes/scripts/composio_drive.py`
  (account `luckyrucksack@gmail.com`, key from env)

## Cron (default profile — `~/.hermes/cron/jobs.json`, verified 2026-11-02)
1. **memory-dream weekly fallback** — `0 6 * * 0` (Sunday 6am); event-driven triggers are primary
2. **failure watchdog** — every 15m: gated free shell probe on `event-watch.sh`;
   an agent run (and Discord report) only fires when a failure event drops or the
   TDAI embedding health probe degrades
Retired (NOT in roster, do not recreate): unfinished-projects check-in, inbox miner
(2026-10-01), searxng updater, discord orphan scan, log-truncate watchdog, Qwen re-check.
WebUI stale watchdog is launchd `com.hermes.webui-watchpaths`, not cron.

## Browser
- **Camofox is the primary browser engine** (`browser.engine: camofox`) — node server
  wrapping Camoufox (stealth Firefox), NOT Docker. `com.hermes.camofox`, :9377,
  idle-shutdown enabled (service up with browser idle is healthy), managed persistence
  in `~/.camofox/profiles/`.
- Pre-flight rule: load `hermes-browser-setup` skill + check `browser.engine` + health
  before browser work.

## Platforms
- Discord: connected (primary messaging) · Telegram: connected · API server: connected ·
  WebUI/Hermex: `ai.hermes.webui` :8787, Tailscale `100.116.128.73:8787`

## TTRPG / AI-GM (`ttrpg` profile)
- Design docs + doctrine live in `~/ttrpg_gm/docs/` — **`index.md` → current architecture
  (v4+) is authoritative for the TTRPG product**; repo `AGENTS.md` is the binding contract
  (verify against the live runtime; never invent content).
- Foundry VTT :30000 (launchd `com.hermes.foundryvtt`), world `deltagreen`; GM = Hermes
  `ttrpg` profile on deepseek.
- Bridge: `foundryvtt-mcp@1.5.2` pinned, 33 `mcp_foundry_*` tools, cwd pinned to
  `~/ttrpg_gm/bridge/` (dotenv cwd trap), cred `${env:MCP_FOUNDRY_PASSWORD}` in the
  ttrpg profile .env (and WebUI's own env for phone play).
- Memory: `ttrpg-memory` store :8421, provider `memory_tencentdb` (extraction via
  router :8430).
- **NPC dossiers are Foundry GM-only journals the GM reads and voices.** NPC bot
  profiles retired 2026-10-11 (design sketch + v2 structure kept in docs as history) —
  `message_agent` delegation is not used for NPCs.
- DM memory-consolidation tooling removed 2026-09-14 by request — **do not recreate**.

## SSDI (`ssdi` profile)
- Advocate SOUL + `ssdi-advocacy` skill; case folder `~/ssdi_case`; memory store
  `ssdi-memory` :8422 (gateway spawns on profile use), extraction via router :8430
  (model gpt-oss-120b).

## Recent maintenance
- **2026-11-02** — full architecture audit (this doc). llm-router gemini incident fixed
  (stale script default had named `gemini-3.8-flash`, ~30s on the free key): router now bans
  that model, script default + plist chain agree; event→watchdog loop proved live.
- **2026-11-01/11-02** — free-tier fallback stack validated (chat: groq→mistral;
  router: groq→mistral→gemini-3.5-flash→openrouter/free). Measured: ~2M tokens ≈ $1.37.
- **2026-10-01** — cron cleanup (inbox system retired; roster trimmed to 2 jobs).
- **2026-09-24** — Hermes updated to v0.22.5 (2026.9.24).
- **2026-08-03** — Hermes +2158 commits → current; camofox 1.13.1; memory hygiene
  (91 junk deleted, 51 solid remain, full re-embed); keys centralized in `~/.hermes/.env`;
  removed Docker Desktop, pm2, `.composio/`, `.mem0/`, dead launchd plists + cron jobs.

## User Preferences (for interaction)
- ADHD — context drift aware. Hand tremor — typos expected.
- No tables in chat (iPhone overflow). Correct technical word misuse immediately.
- Push back when misunderstood. Discord mobile: can only copy full messages.
- Structured troubleshooting: stop→assess→test→iterate. Don't plow through 3+ failed attempts.
- Artifact-first: durable markdown in ~/workspace/ for research/plans/audits.
- Cost-first: zero-SaaS; free-tier fallbacks default; explicit transition signals, no silent failures.