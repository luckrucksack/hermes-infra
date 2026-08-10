Hermes Inventory — 2026-08-10

My Hermes is made up of:

Agent core — Hermes Agent (v2026.7.30-783) on macOS; the runtime that runs me — profiles, tools, skills, cron, sessions.

Model stack — DeepSeek-native: V4 Flash (default, cheap agentic tier) and V4 Pro (heavy lifting, switched via aliases); no intermediaries.

Memory system — four-layer TencentDB (L0→L3): default store (:8420), isolated ttrpg store (:8421), scene blocks, persona synthesis, automatic capture.

Hermex + WebUI — hermes-webui on Tailscale (:8787), my primary interface, driven from your iPhone via the Hermex app.

Messaging surfaces — Discord bot (home channel) and Telegram for push/chat, plus the API server and local files.

Browser & research stack — Camofox stealth Firefox (:9377), self-hosted SearXNG search (:8080), trafilatura extraction — no third-party search keys.

Skills — procedural memory: 55+ curated skills across devops, research, creative, mlops, and more.

Services (launchd) — Foundry VTT (:30000), TencentDB, Camofox, WebUI, and gateways — all self-hosted and managed.

Automation — cron jobs: inbox scans, daily/weekly briefings, watchdogs (probe/sweep scripts), ttrpg dm-consolidate.

GitHub — luckrucksack: hermes-infra (config, scripts, backlog), ttrpg-gm (private), forks of hermes-agent/hermes-webui for upstream PRs.

Workspace — ~/workspace: durable research artifacts and plans; chat stays summarized.

ttrpg profile — isolated D&D/TTRPG workspace with its own memory store, cron, and git; campaign knowledge never crosses into the default store.

Tools & plugins — computer-use (background desktop control via cua-driver), composio MCP (Google Drive), TTS, vision, subagent delegation.
