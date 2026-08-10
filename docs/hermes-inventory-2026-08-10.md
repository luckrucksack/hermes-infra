# Hermes Inventory — 2026-08-10

Point-in-time snapshot of the Hermes system Chris runs. **Probe live state
before acting** (config.yaml, launchctl, cron lists are the source of truth,
not this file). Maintained in the hermes-infra repo because it IS
infrastructure documentation.

## Core

- **Agent runtime** — Hermes Agent v2026.7.30-783 on macOS. Profiles: `default` + `ttrpg`.
- **Model stack** — DeepSeek-native: V4 Flash (operational default, cheap agentic tier); V4 Pro (high-cognitive-load, switched via aliases). Native keys; no OpenRouter / Nous Portal.
- **Surfaces** — Hermex/WebUI primary (hermes-webui on Tailscale `100.116.128.73:8787`, launchd `ai.hermes.webui`); Discord bot (home channel 1476404590986661999) and Telegram for push/chat; CLI/TUI.

## Memory

- **Four-layer TencentDB** (L0→L3): default store :8420; ttrpg store :8421 (isolated — campaign knowledge never crosses). Scene blocks, persona synthesis, automatic capture.

## Research & automation

- **Browser** — Camofox stealth Firefox :9377 (launchd). Preflight skill check before browser work.
- **Search** — self-hosted SearXNG :8080 (launchd) + ddgs fallback; extract via trafilatura. Keyless by design.
- **Cron (default profile, scheduler live)** — inbox capture daily 10:30; weekly inbox review Sun 10:30 → Discord; webui-stale watchdog (10-min polling) + watchpaths layer; SearXNG updater Mon 09:30; Discord orphan scan Sun 10:00; log truncate 1st-of-month 04:00; Qwen Code re-check 2026-11-05.
- **Cron (ttrpg profile)** — DM memory consolidation weekly Mon 10:00 (fires when the ttrpg gateway runs).
- **Guard scripts** — system-probe.sh, fragment-sweep.py, truncate-hermes-logs.sh, webui-stale-watchdog.sh, discord_orphan_scan.py, inbox-collect.py.

## Services (launchd)

`ai.hermes.gateway`, `ai.hermes.webui`, `com.hermes.webui-watchpaths`, `com.hermes.camofox`, `com.hermes.searxng`, `com.hermes.tencentdb-gateway`, `com.hermes.foundryvtt` (:30000 — Foundry VTT, Delta Green world live).

## Git / backup

- **GitHub luckrucksack** — `hermes-infra` (this repo: config, scripts, docs, backlog); `ttrpg-gm` (private: AI-GM system — layered `gm_core/` / `systems/` / `campaigns/` / `integrations/`, under construction, final architecture TBD by Foundry); forks of `hermes-agent` + `hermes-webui` for upstream PRs. gh authed via keyring.

## Skills

55+ curated skills across categories (devops, research, creative, mlops, software-development, productivity, …). Custom skills are the procedural memory layer; versioned like code.

## Tools

computer-use (cua-driver background desktop control), composio MCP (Google Drive — loaded on demand), TTS, vision, subagent delegation, kanban board.

## Workspace

- `~/workspace` — durable artifacts (research, evals, surveys, analyses).
- `inbox.md` — ideas & open loops, maintained by the daily capture cron; weekly review → Discord.
- `hermes-infra` clone — this repo.

## Isolation boundary

The `ttrpg` profile is a separate product surface: own TencentDB (:8421), own cron, own git (`~/ttrpg_gm` → private GitHub), Foundry integration. TTRPG/campaign knowledge must not re-enter the default store.
