# (no title)
URL: https://hermes-agent.nousresearch.com/docs/llms.txt

# Hermes Agent

> The self-improving AI agent built by Nous Research. A terminal-native autonomous coding and task agent with persistent memory, agent-created skills, and a messaging gateway that lives on 21+ messaging platforms — 19 native to the gateway plus IRC and Microsoft Teams via plugins (Telegram, Discord, Slack, SMS, Matrix, ...). Runs on local, Docker, SSH, Daytona, Modal, Vercel Sandbox or plugin backends. Works with Nous Portal, OpenRouter, OpenAI, Anthropic, Google, or any OpenAI-compatible endpoint.

Install: `curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash` (Linux, macOS, WSL2)

Repo: https://github.com/NousResearch/hermes-agent

## Getting Started

- [Installation](https://hermesagent.com/docs/getting-started/installation): Install Hermes Agent with desktop bundles, source installers, Docker, Nix, or the Termux APT package
- [Quickstart](https://hermesagent.com/docs/getting-started/quickstart): Your first conversation with Hermes Agent — from install to chatting in under 5 minutes
- [Learning Path](https://hermesagent.com/docs/getting-started/learning-path): Choose your learning path through the Hermes Agent documentation based on your experience level and goals.
- [Updating](https://hermesagent.com/docs/getting-started/updating): How to update Hermes Agent to the latest version or uninstall it
- [Nix Setup](https://hermesagent.com/docs/getting-started/nix-setup): Install and deploy Hermes Agent with Nix — from quick `nix run` to fully declarative NixOS module with container mode
- [Official Domains & Phishing Safety](https://hermesagent.com/docs/getting-started/official-domains): How to verify you are using genuine Hermes Agent resources, and how to spot impersonation scams.
- [Platform Support](https://hermesagent.com/docs/getting-started/platform-support): Which operating systems, distribution methods, and features Hermes Agent supports.
- [Android / Termux](https://hermesagent.com/docs/getting-started/termux): Install Hermes Agent on Android from its signed Termux APT repository

## Using Hermes

- [CLI](https://hermesagent.com/docs/user-guide/cli): Master the Hermes Agent terminal interface — commands, keybindings, personalities, and more
- [TUI (Ink terminal UI)](https://hermesagent.com/docs/user-guide/tui): Launch the modern terminal UI for Hermes — mouse-friendly, rich overlays, and non-blocking input.
- [Configuration](https://hermesagent.com/docs/user-guide/configuration): Configure Hermes Agent — config.yaml, providers, models, API keys, and more
- [Configuring Models](https://hermesagent.com/docs/user-guide/configuring-models)
- [Sessions](https://hermesagent.com/docs/user-guide/sessions): Session persistence, resume, search, management, and per-platform session tracking
- [Profiles](https://hermesagent.com/docs/user-guide/profiles)
- [Git Worktrees](https://hermesagent.com/docs/user-guide/git-worktrees): Run multiple Hermes agents safely on the same repository using git worktrees and isolated checkouts
- [Docker Backend](https://hermesagent.com/docs/user-guide/docker): Running Hermes Agent in Docker and using Docker as a terminal backend
- [Security](https://hermesagent.com/docs/user-guide/security): Security model, dangerous command approval, user authorization, container isolation, and production deployment best practices
- [Checkpoints & Rollback](https://hermesagent.com/docs/user-guide/checkpoints-and-rollback): Filesystem safety nets for destructive operations using shadow git repos and automatic snapshots
- [Backup & Transfer](https://hermesagent.com/docs/user-guide/backup-and-transfer): Back up your whole agent, or replace a Hermes Cloud agent with it, from Settings
- [Agents](https://hermesagent.com/docs/user-guide/bot-mode): Turn your Hermes agents into a roster of named teammates — each with its own chat, role, model, memory, skills, and avatar. Agents run routines, share group chats, and message each other.
- [Hermes Desktop](https://hermesagent.com/docs/user-guide/desktop): The native Hermes desktop app and browser Webapp — chat with streaming tool output, side-by-side previews, a file browser, voice, cron, agents, skills, and settings on macOS, Windows, and Linux.
- [Egress proxy](https://hermesagent.com/docs/user-guide/egress)
- [Egress credential-injection proxy (iron-proxy)](https://hermesagent.com/docs/user-guide/egress/iron-proxy)
- [Network Egress Isolation (Docker)](https://hermesagent.com/docs/user-guide/egress/network-isolation): Segment Docker networks so the agent sandbox can only reach allowlisted hosts
- [Import from Other Agents](https://hermesagent.com/docs/user-guide/import-from-other-agents): One-command import of an OpenClaw (~/.openclaw), Claude Code (~/.claude), OpenAI Codex CLI (~/.codex), Cursor (~/.cursor), Grok Bot or OpenBot setup into Hermes — instructions, rules, allowlists, MCP servers, skills, memories and Grok Bot / OpenBot routines.
- [Local Models](https://hermesagent.com/docs/user-guide/local-models): Run models entirely on your own machine — no account, no API key, nothing leaves your computer.
- [Managed Scope](https://hermesagent.com/docs/user-guide/managed-scope): Administrator-pinned, user-immutable config and secrets via a system-level managed directory
- [Connecting Desktop to Many Hermes Instances](https://hermesagent.com/docs/user-guide/multi-connection-desktop)
- [Running Many Gateways at Once](https://hermesagent.com/docs/user-guide/multi-profile-gateways)
- [Agent Distributions: Share a Whole Agent](https://hermesagent.com/docs/user-guide/profile-distributions)
- [Remote Config](https://hermesagent.com/docs/user-guide/remote-config): Serve each agent's config from the config plane instead of config.yaml
- [Secrets](https://hermesagent.com/docs/user-guide/secrets)
- [Bitwarden Secrets Manager](https://hermesagent.com/docs/user-guide/secrets/bitwarden)
- [Command Helper Secret Source](https://hermesagent.com/docs/user-guide/secrets/command)
- [1Password](https://hermesagent.com/docs/user-guide/secrets/onepassword)
- [Session Storage Recovery](https://hermesagent.com/docs/user-guide/session-storage-recovery): What to do when Hermes says another process holds an old copy of the session database's write-ahead log, and what the files beside state.db are
- [Google Workspace — Gmail, Calendar, Drive, Sheets & Docs](https://hermesagent.com/docs/user-guide/skills/google-workspace): Send email, manage calendar events, search Drive, read/write Sheets, and access Docs — all through OAuth2-authenticated Google APIs
- [Switching to a Source Install](https://hermesagent.com/docs/user-guide/switching-to-source): Run a separate source checkout without overwriting packaged files or losing track of user data
- [Which File Does What?](https://hermesagent.com/docs/user-guide/which-file-does-what): SOUL.md vs USER.md vs MEMORY.md vs AGENTS.md — a one-page map of the agent's files, who writes each one, and when the agent actually sees them
- [Windows (Native) Guide](https://hermesagent.com/docs/user-guide/windows-native): Run Hermes Agent natively on Windows 10 / 11 — install, feature matrix, UTF-8 console, Git Bash, gateway as a Scheduled Task, editor handling, PATH, uninstall, and common pitfalls
- [Windows (WSL2) Guide](https://hermesagent.com/docs/user-guide/windows-wsl-quickstart): Run Hermes Agent on Windows via WSL2 — setup, filesystem access between Windows and Linux, networking, and common pitfalls

## Core Features

- [Features Overview](https://hermesagent.com/docs/user-guide/features/overview)
- [Tools](https://hermesagent.com/docs/user-guide/features/tools): Overview of Hermes Agent's tools — what's available, how toolsets work, and terminal backends
- [Skills System](https://hermesagent.com/docs/user-guide/features/skills): On-demand knowledge documents — progressive disclosure, agent-managed skills, and the Skills Hub
- [Curator](https://hermesagent.com/docs/user-guide/features/curator): Background maintenance for agent-created skills — usage tracking, staleness, archival, and LLM-driven review
- [Memory](https://hermesagent.com/docs/user-guide/features/memory): How Hermes Agent remembers across sessions — MEMORY.md, USER.md, and session search
- [Memory Providers](https://hermesagent.com/docs/user-guide/features/memory-providers): External memory provider plugins — Honcho, OpenViking, Mem0, Hindsight, Holographic, Supermemory, ByteRover, RetainDB
- [Context Files](https://hermesagent.com/docs/user-guide/features/context-files): Project context files — .hermes.md, AGENTS.md, CLAUDE.md, global SOUL.md, and .cursorrules — automatically injected into every conversation
- [Context References](https://hermesagent.com/docs/user-guide/features/context-references): Inline @-syntax for attaching files, folders, git diffs, and URLs directly into your messages
- [Personality & SOUL.md](https://hermesagent.com/docs/user-guide/features/personality): Customize Hermes Agent's personality with a global SOUL.md, built-in personalities, and custom persona definitions
- [Plugins](https://hermesagent.com/docs/user-guide/features/plugins): Extend Hermes with custom tools, hooks, and integrations via the plugin system
- [Built-in Plugins](https://hermesagent.com/docs/user-guide/features/built-in-plugins): Plugins shipped with Hermes Agent that run automatically via lifecycle hooks — disk-cleanup and friends
- [Agent Screen](https://hermesagent.com/docs/user-guide/features/bot-screen)
- [Codex App-Server Runtime (optional)](https://hermesagent.com/docs/user-guide/features/codex-app-server-runtime)
- [Computer Use](https://hermesagent.com/docs/user-guide/features/computer-use)
- [Passwords & Logins](https://hermesagent.com/docs/user-guide/features/credential-vault): The agent signs into sites, pays and fills addresses for you without ever seeing a password.
- [Deliverable Mode (Artifacts in Chat)](https://hermesagent.com/docs/user-guide/features/deliverable-mode): How the agent ships generated charts, PDFs, spreadsheets, and other files as native attachments in messaging platforms.
- [Document Extraction](https://hermesagent.com/docs/user-guide/features/document-extraction): How read_file converts PDFs, Office documents, and notebooks to text — and what to do when a PDF is scanned images
- [Execution on This Computer](https://hermesagent.com/docs/user-guide/features/execution-on-this-computer): Let a remote or Hermes Cloud agent run commands and read and edit files on the computer where the Hermes Desktop app is open.
- [Extending the Dashboard](https://hermesagent.com/docs/user-guide/features/extending-the-dashboard): Deprecated — build themes and plugins for the legacy Hermes web dashboard; new extensions should target the Desktop Plugin SDK
- [Session Heartbeats](https://hermesagent.com/docs/user-guide/features/heartbeat): /heartbeat retired into /loop: /heartbeat every 10m X is now /loop 10m X --later --forever.
- [Kanban Multi-Gateway Deployment](https://hermesagent.com/docs/user-guide/features/kanban-multi-gateway): Running one kanban board across several per-agent gateways: single dispatcher, agent-owned delivery
- [Kanban worker lanes](https://hermesagent.com/docs/user-guide/features/kanban-worker-lanes)
- [Language Packs](https://hermesagent.com/docs/user-guide/features/language-packs): Add or override UI languages for the CLI, gateway, TUI and Desktop with a plugin or a personal overlay
- [Recurring Loops](https://hermesagent.com/docs/user-guide/features/loops): Re-run a prompt on a recurring interval inside your session — Hermes' take on Claude Code's /loop.
- [LSP — Semantic Diagnostics](https://hermesagent.com/docs/user-guide/features/lsp): Real language servers (ty, tsrs, gopls, rust-analyzer, …) wired into the post-write lint check used by write_file and patch.
- [Mixture of Agents](https://hermesagent.com/docs/user-guide/features/mixture-of-agents): Create named MoA presets that appear as selectable models under the Mixture of Agents provider
- [Pets (Petdex Mascots)](https://hermesagent.com/docs/user-guide/features/pets): Adopt an animated mascot that reacts to agent activity across the CLI, TUI, and desktop app
- [Plugin Catalog](https://hermesagent.com/docs/user-guide/features/plugin-catalog): Give Hermes new powers with reviewed plugins you can install in one click
- [Skins & Themes](https://hermesagent.com/docs/user-guide/features/skins): Customize the Hermes CLI with built-in and user-defined skins
- [Spotify](https://hermesagent.com/docs/user-guide/features/spotify)
- [Subscription Proxy](https://hermesagent.com/docs/user-guide/features/subscription-proxy): Use your Nous Portal subscription (or other OAuth provider) as an OpenAI-compatible endpoint for external apps
- [Nous Tool Gateway](https://hermesagent.com/docs/user-guide/features/tool-gateway): One subscription, every tool. Web search, image generation, TTS, and cloud browsers — all routed through Nous Portal with no extra API keys.
- [Tool Search](https://hermesagent.com/docs/user-guide/features/tool-search)
- [Wake Word](https://hermesagent.com/docs/user-guide/features/wake-word): Hands-free 'Hey Hermes' wake word — start a voice session by speaking, the 'Hey Siri' way
- [Hermes Web Dashboard](https://hermesagent.com/docs/user-guide/features/web-dashboard): Deprecated browser-based administration panel — replaced by the gateway Webapp (hermes webapp) and Hermes Desktop
- [Web Search & Extract](https://hermesagent.com/docs/user-guide/features/web-search): Search the web and extract page content with multiple backend providers — including free self-hosted SearXNG.
- [Webapp Authentication](https://hermesagent.com/docs/user-guide/features/webapp-auth): Configure remote sign-in for the Hermes gateway Webapp and remote Desktop connections — Nous Portal OAuth, username/password, deployment session tokens, and self-hosted OIDC
- [X (Twitter) Search](https://hermesagent.com/docs/user-guide/features/x-search): Search X (Twitter) posts and threads from within the agent using xAI's built-in x_search Responses tool — works with either a SuperGrok OAuth login or an XAI_API_KEY.

## Automation

- [Cron Jobs](https://hermesagent.com/docs/user-guide/features/cron): Schedule automated tasks with natural language, manage them with one cron tool, and attach one or more skills
- [Delegation](https://hermesagent.com/docs/user-guide/features/delegation): Spawn isolated child agents for parallel workstreams with delegate_task
- [Kanban Multi-Agent](https://hermesagent.com/docs/user-guide/features/kanban): Durable SQLite-backed task board for coordinating multiple Hermes agents
- [Kanban Tutorial](https://hermesagent.com/docs/user-guide/features/kanban-tutorial)
- [Persistent Goals](https://hermesagent.com/docs/user-guide/features/goals): Set a standing goal and let Hermes keep working across turns until it's done. Our take on the Ralph loop.
- [Code Execution](https://hermesagent.com/docs/user-guide/features/code-execution): Programmatic Python execution with RPC tool access — collapse multi-step workflows into a single turn
- [Hooks](https://hermesagent.com/docs/user-guide/features/hooks): Run custom code at key lifecycle points — log activity, send alerts, post to webhooks
- [Batch Processing](https://hermesagent.com/docs/user-guide/features/batch-processing): Generate agent trajectories at scale — parallel processing, checkpointing, and toolset distributions

## Media & Web

- [Voice Mode](https://hermesagent.com/docs/user-guide/features/voice-mode): Real-time voice conversations with Hermes Agent — CLI, Telegram, Discord (DMs, text channels, and voice channels)
- [Browser](https://hermesagent.com/docs/user-guide/features/browser): Drive a real browser with browser_exec — Hermes-launched Chromium, cloud browsers, Lightpanda, or your own Chrome via CDP — for web interaction, form filling, scraping, and more.
- [Vision](https://hermesagent.com/docs/user-guide/features/vision): Paste images from your clipboard into the Hermes CLI for multimodal vision analysis.
- [Image Generation](https://hermesagent.com/docs/user-guide/features/image-generation): Generate images via FAL.ai — 11 models including FLUX 2, GPT Image (1.5 & 2), Nano Banana Pro, Ideogram, Recraft V4 Pro, Krea 2, and more, selectable via `hermes tools`.
- [Text-to-Speech](https://hermesagent.com/docs/user-guide/features/tts): Text-to-speech and voice message transcription across all platforms

## Messaging Platforms

- [Overview](https://hermesagent.com/docs/user-guide/messaging): Chat with Hermes from Telegram, Discord, Slack, WhatsApp, Signal, SMS, Email, Home Assistant, Mattermost, Matrix, DingTalk, Yuanbao, Microsoft Teams, LINE, Raft, Webhooks, or any OpenAI-compatible frontend via the API server — architecture and setup overview
- [Telegram](https://hermesagent.com/docs/user-guide/messaging/telegram): Set up Hermes Agent as a Telegram bot
- [Discord](https://hermesagent.com/docs/user-guide/messaging/discord): Set up Hermes Agent as a Discord bot
- [Slack](https://hermesagent.com/docs/user-guide/messaging/slack): Set up Hermes Agent as a Slack bot using Socket Mode
- [WhatsApp](https://hermesagent.com/docs/user-guide/messaging/whatsapp): Set up Hermes Agent as a WhatsApp bot via the built-in Baileys bridge
- [Signal](https://hermesagent.com/docs/user-guide/messaging/signal): Set up Hermes Agent as a Signal messenger bot via signal-cli daemon
- [Email](https://hermesagent.com/docs/user-guide/messaging/email): Set up Hermes Agent as an email assistant via IMAP/SMTP
- [SMS](https://hermesagent.com/docs/user-guide/messaging/sms): Set up Hermes Agent as an SMS chatbot via Twilio
- [Matrix](https://hermesagent.com/docs/user-guide/messaging/matrix): Set up Hermes Agent as a Matrix bot
- [Mattermost](https://hermesagent.com/docs/user-guide/messaging/mattermost): Set up Hermes Agent as a Mattermost bot
- [Home Assistant](https://hermesagent.com/docs/user-guide/messaging/homeassistant): Control your smart home with Hermes Agent via the Home Assistant plugin from the plugin catalog.
- [Webhooks](https://hermesagent.com/docs/user-guide/messaging/webhooks): Receive events from GitHub, GitLab, and other services to trigger Hermes agent runs
- [A2A (Agent-to-Agent)](https://hermesagent.com/docs/user-guide/messaging/a2a)
- [BlueBubbles (iMessage)](https://hermesagent.com/docs/user-guide/messaging/bluebubbles)
- [Buzz](https://hermesagent.com/docs/user-guide/messaging/buzz)
- [DingTalk](https://hermesagent.com/docs/user-guide/messaging/dingtalk): DingTalk moved out of Hermes core into the dingtalk Hermes Labs plugin
- [Feishu / Lark](https://hermesagent.com/docs/user-guide/messaging/feishu): Feishu / Lark moved out of Hermes core into the official feishu plugin
- [Google Chat](https://hermesagent.com/docs/user-guide/messaging/google_chat): Set up Hermes Agent as a Google Chat bot using Cloud Pub/Sub
- [IRC](https://hermesagent.com/docs/user-guide/messaging/irc)
- [LINE](https://hermesagent.com/docs/user-guide/messaging/line): Set up Hermes Agent as a LINE Messaging API bot
- [Microsoft Graph Webhook Listener](https://hermesagent.com/docs/user-guide/messaging/msgraph-webhook): Receive Microsoft Graph change notifications (meetings, calendar, chat, etc.) in Hermes
- [ntfy](https://hermesagent.com/docs/user-guide/messaging/ntfy)
- [Open WebUI](https://hermesagent.com/docs/user-guide/messaging/open-webui): Connect Open WebUI to Hermes Agent via the OpenAI-compatible API server
- [Photon iMessage](https://hermesagent.com/docs/user-guide/messaging/photon)
- [QQ Bot](https://hermesagent.com/docs/user-guide/messaging/qqbot): QQ Bot moved out of Hermes core into the official qqbot plugin, installed by default
- [Raft](https://hermesagent.com/docs/user-guide/messaging/raft): Connect Hermes Agent to Raft as an external agent via wake-channel bridge
- [Hermes Relay](https://hermesagent.com/docs/user-guide/messaging/relay): Connect Hermes to messaging platforms through a relay connector that owns the platform 

[Showing characters 0 to 19999. Call web_fetch_exa with this URL and offset=19999 to read more.]