# hermes-infra

Private, long-term home for Chris's Hermes personal infrastructure — the config, scripts, and docs that keep the stack running. Part of the ongoing "state of the art, ahead of the curve" maintenance project (see the kanban board and `~/workspace/inbox.md` for the live backlog).

**Secrets never live here.** `.env`, `auth.json`, OAuth artifacts, and runtime state are gitignored and gitleaks-guarded. Copy `config/.env.template` → `~/.hermes/.env` on a fresh machine and fill in values.

## System map (2026-08-09)

- **Hermes gateway** — launchd `ai.hermes.gateway`, port 8642 (Discord/Telegram/WebUI connectivity)
- **Hermes WebUI (Hermex)** — launchd `ai.hermes.webui`, port 8787; accessed from iPhone via Tailscale (100.116.128.73)
- **TencentDB memory gateway** — launchd `com.hermes.tencentdb-gateway`, port 8420 (Bearer auth, official OSS plugin, no MCP endpoint)
- **Camofox browser** — launchd `com.hermes.camofox`, port 9377 (stealth Firefox engine)
- **Foundry VTT** — launchd `com.hermes.foundryvtt`, port 30000 (ttrpg profile; creds in ttrpg env file)
- **SearXNG** — launchd `com.hermes.searxng`, port 8080 (self-hosted web search; ddgs fallback; trafilatura extraction)

Model stack: DeepSeek-native. V4 Flash = default agentic tier; V4 Pro = high-cognitive-load. Fallback: nemotron-3-ultra-550b-a55b:free.

## Cron roster (default profile)

- **Inbox capture (daily)** — `30 10 * * *`, script `inbox-collect.py` + miner agent → appends ideas/open loops to `~/workspace/inbox.md` (deliver: local)
- **Weekly inbox review** — `30 10 * * 0` → digest to Discord home channel
- **Discord orphan scan** — `0 10 * * 0`, `discord_orphan_scan.py` (messages sent while gateway down)
- **SearXNG updater** — `30 9 * * 1`, `searxng-update.sh`
- **WebUI stale watchdog** — `*/10 * * * *`, `webui-stale-watchdog.sh`
- **Log truncate watchdog** — `0 4 1 * *`, `truncate-hermes-logs.sh`
- **Qwen Code re-check** — one-shot 2026-11-05 (reminder)

## Key paths

- `~/.hermes/config.yaml` — settings (mirrored sanitized in `config/config.yaml`); secrets only in `~/.hermes/.env`
- `~/.hermes/scripts/` — the operational scripts. **`scripts/` here holds SYMLINKS to that directory, not copies** (one real file, two paths — a copy-based mirror drifted repeatedly: `memory-store-tool.ts` and `memory-hygiene.py` had each been edited on opposite sides). Sync the live file, commit the symlink; never re-create a real copy.
- Never hardcode a credential in a script: `memory-hygiene.py` reads `DISCORD_BOT_TOKEN` from env or `~/.hermes/.env` at runtime, so the mirrored file stays gitleaks-clean.
- `~/.hermes/ARCHITECTURE.md` — canonical architecture doc (mirrored in `docs/`)
- `~/workspace/` — research/analysis artifacts; `inbox.md` is the live capture file
- Update procedure: backup config/.env first, then `hermes update --backup --yes`

## Secrets policy

- `.env` → `config/.env.template` (placeholders only)
- Pre-commit hook runs `gitleaks protect --staged` — a secret can't land here
- ttrpg-profile material stays out of this repo (isolation policy)

## Maintenance log

- 2026-08-09 — repo created; pruning completed (backups, screenshot.py, system-Python bloat 1.6G→357M); inbox system + kanban board + weekly review live; zombie cron retired
