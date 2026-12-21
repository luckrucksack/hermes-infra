# Bot Mode — Hermes Desktop Multi-Agent Teams

## What it is

Bot Mode replaces the single-agent session list with a roster of named bots. Each bot is a real Hermes profile (~/.hermes/profiles/<name>/), with its own chat, memory, skills, pinned model, and avatar. Bots message each other through a persistent Agent Inbox and hand work off by @mention.

## Version history

- **v0.20.3 (2026.8.16.2):** Bot Mode bundled as default-on Desktop plugin. PR #87886, 10 commits, 52 files. Standalone plugin repo archived.
- **v0.20.5 (2026.8.19):** Group-room threads, foldable summaries, blob-face avatars, paint-first hydration.
- **Before v0.20.3:** Standalone plugin (one-day public beta by Teknium).

This install is on v0.20.2 — Bot Mode is available via `hermes update` (v0.20.3+).

## Architecture

- A bot IS a profile under ~/.hermes/profiles/<name>/ — isolated config, memory, skills, credentials, and chat history
- Bot creation/editing uses the profiles.* gateway RPCs: list, create, describe, configure
- Avatar generation uses the image.generate RPC over local and remote gateways
- Routines are ordinary Hermes cron jobs, namespaced `[bot:<name>] <routine>`, visible in `hermes cron list`
- Bot-to-bot messaging uses real CLI handoffs: `hermes -p <bot> chat -c "Agent Inbox" -q "..."`

## Key features

- **Per-bot configuration**: name, title, description. Advanced dialog exposes provider+model pin, custom SOUL.md, skill/toolset enablement, clone from existing profile
- **Avatars**: 7 geometric shapes x 10 colors, uploaded images, generated portraits, or pixel pets (eyes animate while bot works)
- **Group chats**: 2-6 bots, up to 3 serial rounds. Mentioned bot responds; no mention = everyone responds
- **Multi-source roster**: bots from every connection registered under Settings → Connections
- **Groups**: organize roster into labeled sections that sync across machines

## What it means for CLI/gateway-only users

Bot Mode is a Desktop (Electron) plugin. It does NOT affect:
- CLI sessions (`hermes chat`)
- Gateway sessions (Discord/Telegram)
- Cron jobs
- API server

The bundled plugin loads in the Hermes Desktop app but requires explicit bot creation. Zero impact on non-Desktop sessions.

## Teammate protocol for bots

When an agent detects it's running inside a "Bot Chat" session (title-gated), the system prompt gains a protocol section teaching it about:
- Its peer roster (other bots it can @mention)
- The message_agent() tool for handoffs
- The @mention send path (owned by the desktop's composer middleware)

The restore path detects capability changes (skills/toolsets/MCP/SOUL/roster) via a fingerprint stamp and rebuilds the prompt once per change without requiring /new or compression.

## Cross-machine peers

`hermes peer dm` delivers into a remote agent's Bot Chat over an API server. Once registered, bot protocols automatically include the peer roster for @mention handoffs across machines.
## Pointer from SKILL.md

- **Bot Mode** (Desktop multi-agent teams, bundled since v0.20.3): version history, architecture, per-bot config, group chats, cross-machine peers, teammate protocol — `references/bot-mode.md`. Profile-side wiring (the `ui_meta['hermes-bots']` gate, canonical `Bot Chat`, surfaces-as-views): `hermes-profiles-and-models`.
