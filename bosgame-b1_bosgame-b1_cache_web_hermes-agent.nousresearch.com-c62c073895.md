# llms.txt
URL: https://hermes-agent.nousresearch.com/docs/llms.txt

# Hermes Agent

> The self-improving AI agent built by Nous Research. A built-in learning loop that creates skills from experience, improves them during use, and remembers across sessions.

Install: \`curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash\` (Linux, macOS, WSL2)

Repo: https://github.com/NousResearch/hermes-agent

Full text: https://hermesagent.com/docs/llms-full.txt. Append .md to an article URL for Markdown.

## Getting Started

- [Installation](https://hermesagent.com/docs/getting-started/installation): Install Hermes Agent with desktop bundles, source installers, Docker, Nix, or the Termux APT package
- [Hermes Agent Quickstart](https://hermesagent.com/docs/getting-started/quickstart): Your first conversation with Hermes Agent — from install to chatting in under 5 minutes
- [Learning Path](https://hermesagent.com/docs/getting-started/learning-path): Choose your learning path through the Hermes Agent documentation based on your experience level and goals.
- [Updating & Uninstalling](https://hermesagent.com/docs/getting-started/updating): How to update Hermes Agent to the latest version or uninstall it
- [Nix & NixOS Setup](https://hermesagent.com/docs/getting-started/nix-setup): Install and deploy Hermes Agent with Nix — from quick \`nix run\` to fully declarative NixOS module with container mode
- [Your First Week](https://hermesagent.com/docs/getting-started/first-week): Turn notes into a daily brief, save a preference and draft a message when plans change.
- [Memory in Plain English](https://hermesagent.com/docs/getting-started/memory-explained): What Hermes Agent remembers, where each profile keeps its memory files, when a saved entry reaches the system prompt, how write approval works, and when to add an external memory provider.
- [Official Domains & Phishing Safety](https://hermesagent.com/docs/getting-started/official-domains): How to verify you are using genuine Hermes Agent resources, and how to spot impersonation scams.
- [Platform Support](https://hermesagent.com/docs/getting-started/platform-support): Which operating systems, distribution methods, and features Hermes Agent supports.
- [Android / Termux](https://hermesagent.com/docs/getting-started/termux): Install Hermes Agent on Android from its signed Termux APT repository

## Using Hermes

- [CLI Interface](https://hermesagent.com/docs/user-guide/cli): Master the Hermes Agent terminal interface — commands, keybindings, personalities, and more
- [TUI](https://hermesagent.com/docs/user-guide/tui): Launch the modern terminal UI for Hermes — mouse-friendly, rich overlays, and non-blocking input.
- [Hermes Agent Configuration](https://hermesagent.com/docs/user-guide/configuration): Configure Hermes Agent — config.yaml, providers, models, API keys, and more
- [Configuring Models](https://hermesagent.com/docs/user-guide/configuring-models): Hermes uses two kinds of model slots:
- [Sessions](https://hermesagent.com/docs/user-guide/sessions): Session persistence, resume, search, management, and per-platform session tracking
- [Agents: Running Multiple Agents](https://hermesagent.com/docs/user-guide/profiles): Run multiple independent Hermes agents on the same machine — each with its own config, API keys, memory, sessions, skills, and gateway state.
- [Git Worktrees](https://hermesagent.com/docs/user-guide/git-worktrees): Run multiple Hermes agents safely on the same repository using git worktrees and isolated checkouts
- [Hermes Docker Setup](https://hermesagent.com/docs/user-guide/docker): Running Hermes Agent in Docker and using Docker as a terminal backend
- [Security](https://hermesagent.com/docs/user-guide/security): Security model, dangerous command approval, user authorization, container isolation, and production deployment best practices
- [Checkpoints and /rollback](https://hermesagent.com/docs/user-guide/checkpoints-and-rollback): Filesystem safety nets for destructive operations using shadow git repos and automatic snapshots
- [Backup & Transfer](https://hermesagent.com/docs/user-guide/backup-and-transfer): Back up your whole agent, or copy your agents into your Hermes Cloud machine, from Settings
- [Agents](https://hermesagent.com/docs/user-guide/bot-mode): Turn your Hermes agents into a roster of named teammates — each with its own chat, role, model, memory, skills, and avatar. Agents run routines, share group chats, and message each other.
- [Hermes Desktop](https://hermesagent.com/docs/user-guide/desktop): The native Hermes desktop app and browser Webapp — chat with streaming tool output, side-by-side previews, a file browser, voice, cron, agents, skills, and settings on macOS, Windows, and Linux.
- [Egress proxy](https://hermesagent.com/docs/user-guide/egress): Optional outbound credential-injection firewall for remote terminal sandboxes. The sandbox only ever holds opaque proxy tokens; real API keys never leave the host.
- [Egress credential-injection proxy (iron-proxy)](https://hermesagent.com/docs/user-guide/egress/iron-proxy): When Hermes runs your agent inside a Docker terminal sandbox, that sandbox normally holds your real upstream API keys (OPENROUTER_API_KEY, OPENAI_API_KEY, etc.). A prompt-injected agent in that sandbox can cat ~/.config/openrouter/auth.json or printenv | grep -i key and exfiltrate them.
- [Network Egress Isolation (Docker)](https://hermesagent.com/docs/user-guide/egress/network-isolation): Segment Docker networks so the agent sandbox can only reach allowlisted hosts
- [Import from Other Agents](https://hermesagent.com/docs/user-guide/import-from-other-agents): One-command import of an OpenClaw (~/.openclaw), Claude Code (~/.claude), OpenAI Codex CLI (~/.codex), Cursor (~/.cursor), Grok Bot or OpenBot setup into Hermes — instructions, rules, allowlists, MCP servers, skills, memories and Grok Bot / OpenBot routines.
- [Local Models](https://hermesagent.com/docs/user-guide/local-models): Run models entirely on your own machine — no account, no API key, nothing leaves your computer.
- [Managed Scope](https://hermesagent.com/docs/user-guide/managed-scope): Administrator-pinned, user-immutable config and secrets via a system-level managed directory
- [Hermes Mobile](https://hermesagent.com/docs/user-guide/mobile): Connect the Hermes Mobile app to your self-hosted Hermes gateway over Tailscale Serve or Cloudflare Tunnel with Nous Portal OAuth and end-to-end encrypted push notifications.
- [Connecting Desktop to Many Hermes Instances](https://hermesagent.com/docs/user-guide/multi-connection-desktop): Register every Hermes backend you own — the local runtime, remote machines on your LAN or VPS, SSH hosts, and Hermes Cloud instances — in one desktop app, and use the agents on all of them side by side. Every registered machine is connected all the time: Desktop dials each one when it starts, keeps its connection open, and redials it if it drops, so there is no switching cost and background agents keep streaming whichever machine you are looking at.
- [Running Many Gateways at Once](https://hermesagent.com/docs/user-guide/multi-profile-gateways): Operate multiple agents — each with its own bot tokens, sessions, and memory — as managed services on a single machine. This page covers the operational concerns: starting them all together, viewing logs across agents, preventing the host from sleeping, and recovering from common launchd/systemd quirks.
- [Agent Distributions: Share a Whole Agent](https://hermesagent.com/docs/user-guide/profile-distributions): An agent distribution packages a complete Hermes agent — personality, skills, cron jobs, MCP connections, config — as a git repository. Anyone with access to the repo can install the whole agent with one command, update it in place, and keep their own memories, sessions, and API keys untouched.
- [Remote Config](https://hermesagent.com/docs/user-guide/remote-config): Serve each agent's config from the config plane instead of config.yaml
- [Secrets](https://hermesagent.com/docs/user-guide/secrets): Hermes can pull API keys from external secret managers at process startup instead of storing them in ~/.hermes/.env. The bootstrap token for the secret manager lives in .env; every other provider key (OpenAI, Anthropic, OpenRouter, etc.) can stay in the manager and rotate centrally.
- [Bitwarden Secrets Manager](https://hermesagent.com/docs/user-guide/secrets/bitwarden): Pull API keys from Bitwarden Secrets Manager at process startup instead of storing them in plaintext inside ~/.hermes/.env. One bootstrap secret (a machine-account access token) replaces N per-provider keys, and rotating a credential becomes a single change in the Bitwarden web app.
- [Command Helper Secret Source](https://hermesagent.com/docs/user-guide/secrets/command): Resolve credentials by running your own helper command at startup — any secret store with a CLI works: keepassxc-cli, secret-tool (GNOME Keyring), pass, gpg, Vaultwarden's CLI, or a script that cats a tmpfs env file. The helper prints KEY=VALUE lines on stdout; Hermes applies them through the same orchestrator as Bitwarden and 1Password, so you can enable any combination of sources simultaneously.
- [1Password](https://hermesagent.com/docs/user-guide/secrets/onepassword): Resolve provider API keys from 1Password at process startup instead of storing them in plaintext inside ~/.hermes/.env. You keep your keys as 1Password items and reference them by op://vault/item/field; rotating a credential becomes a single change in 1Password.
- [Session Storage Recovery](https://hermesagent.com/docs/user-guide/session-storage-recovery): What to do when Hermes says another process holds an old copy of the session database's write-ahead log, and what the files beside state.db are
- [Google Workspace — Gmail, Calendar, Drive, Sheets & Docs](https://hermesagent.com/docs/user-guide/skills/google-workspace): Send email, manage calendar events, search Drive, read/write Sheets, and access Docs — all through OAuth2-authenticated Google APIs
- [Switching to a Source Install](https://hermesagent.com/docs/user-guide/switching-to-source): Run a separate source checkout without overwriting packaged files or losing track of user data
- [Which File Does What?](https://hermesagent.com/docs/user-guide/which-file-does-what): SOUL.md vs USER.md vs MEMORY.md vs AGENTS.md — a one-page map of the agent's files, who writes each one, and when the agent actually sees them
- [Windows (Native) Guide](https://hermesagent.com/docs/user-guide/windows-native): Run Hermes Agent natively on Windows 10 / 11 — install, feature matrix, UTF-8 console, Git Bash, gateway as a Scheduled Task, editor handling, PATH, uninstall, and common pitfalls
- [Windows (WSL2) Guide](https://hermesagent.com/docs/user-guide/windows-wsl-quickstart): Run Hermes Agent on Windows via WSL2 — setup, filesystem access between Windows and Linux, networking, and common pitfalls

## Core Features

- [Features Overview](https://hermesagent.com/docs/user-guide/features/overview): Hermes Agent includes a rich set of capabilities that extend far beyond basic chat. From persistent memory and file-aware context to browser automation and voice conversations, these features work together to make Hermes a powerful autonomous assistant.
- [Tools & Toolsets](https://hermesagent.com/docs/user-guide/features/tools): Overview of Hermes Agent's tools — what's available, how toolsets work, and terminal backends
- [Skills System](https://hermesagent.com/docs/user-guide/features/skills): On-demand knowledge documents — progressive disclosure, agent-managed skills, and the Skills Hub
- [Curator](https://hermesagent.com/docs/user-guide/features/curator): Background maintenance for agent-created skills — usage tracking, staleness, archival, and LLM-driven review
- [Persistent Memory](https://hermesagent.com/docs/user-guide/features/memory): How Hermes Agent remembers across sessions — MEMORY.md, USER.md, and session search
- [Memory Providers](https://hermesagent.com/docs/user-guide/features/memory-providers): External memory provider plugins — Honcho, OpenViking, Mem0, Hindsight, Holographic, Supermemory, ByteRover, RetainDB
- [Context Files](https://hermesagent.com/docs/user-guide/features/context-files): Project context files — .hermes.md, AGENTS.md, CLAUDE.md, global SOUL.md, and .cursorrules — automatically injected into every conversation
- [Context References](https://hermesagent.com/docs/user-guide/features/context-references): Inline @-syntax for attaching files, folders, git diffs, and URLs directly into your messages
- [Personality & SOUL.md](https://hermesagent.com/docs/user-guide/features/personality): Customize Hermes Agent's personality with a global SOUL.md, built-in personalities, and custom persona definitions
- [Plugins](https://hermesagent.com/docs/user-guide/features/plugins): Extend Hermes with custom tools, hooks, and integrations via the plugin system
- [Built-in Plugins](https://hermesagent.com/docs/user-guide/features/built-in-plugins): Plugins shipped with Hermes Agent that run automatically via lifecycle hooks — disk-cleanup and friends
- [Agent Screen](https://hermesagent.com/docs/user-guide/features/bot-screen): On a headless Linux machine (a server, a cloud VM, Hermes Cloud) each agent gets its own desktop: an Xfce screen the agent's computer_use and headed browser act on, streamed live into Hermes Desktop. Watch what the agent does, take over when it hits a login, 2FA prompt, CAPTCHA or payment step, then hand control back and let it continue with the session you just signed in to. The agent keeps working after you close the app or turn off your laptop; the screen lives on that machine, not on your laptop. If the gateway runs its terminal in a sandbox (terminal.backend: docker, ssh, or a streaming plugin backend such as singularity), the screen lives inside that sandbox instead, alongside the shell, so the agent's computer_use and browser never act outside the boundary you drew (see Where the screen runs).
- [Codex App-Server Runtime (optional)](https://hermesagent.com/docs/user-guide/features/codex-app-server-runtime): Hermes can optionally hand openai/*, openai-codex/* and named custom provider turns to the Codex CLI app-server instead of running its own tool loop. When enabled, terminal commands, file edits, sandboxing, and MCP tool calls all execute inside Codex's runtime — Hermes becomes the shell around it (sessions DB, slash commands, gateway, memory and skill review).
- [Computer Use](https://hermesagent.com/docs/user-guide/features/computer-use): Hermes Agent can click, type, scroll and drag on macOS, Windows and Linux. Notebook programs use the foreground by default and can move your pointer or change focus. Individual actions try background delivery first, which lets you keep working when the application supports it.
- [Passwords & Logins](https://hermesagent.com/docs/user-guide/features/credential-vault): The agent signs into sites, pays and fills addresses for you without ever seeing a password.
- [Deliverable Mode (Artifacts in Chat)](https://hermesagent.com/docs/user-guide/features/deliverable-mode): How the agent ships generated charts, PDFs, spreadsheets, and other files as native attachments in messaging platforms.
- [Document Extraction](https://hermesagent.com/docs/user-guide/features/document-extraction): How read_file converts PDFs, Office documents, and notebooks to text — and what to do when a PDF is scanned images
- [Execution on This Computer](https://hermesagent.com/docs/user-guide/features/execution-on-this-computer): Let a remote or Hermes Cloud agent run commands and read and edit files on the computer where the Hermes Desktop app is open.
- [Extending the Dashboard](https://hermesagent.com/docs/user-guide/features/extending-the-dashboard): Deprecated — build themes and plugins for the legacy Hermes web dashboard; new extensions should target the Desktop Plugin SDK
- [Session Heartbeats](https://hermesagent.com/docs/user-guide/features/heartbeat): /heartbeat retired into /loop: /heartbeat every 10m X is now /loop 10m X --later --forever.
- [Kanban Multi-Gateway Deployment](https://hermesagent.com/docs/user-guide/features/kanban-multi-gateway): How one dispatcher serves a shared Kanban board and which gateway sends notifications
- [Kanban worker lanes](https://hermesagent.com/docs/user-guide/features/kanban-worker-lanes): A worker lane is a class of process that the kanban dispatcher can route tasks to. Each lane has an identity (the assignee string), a spawn mechanism, and a contract for what it must do with the task once spawned.
- [Language Packs](https://hermesagent.com/docs/user-guide/features/language-packs): Add or override UI languages for the CLI, gateway, TUI and Desktop with a plugin or a personal overlay
- [Recurring Loops](https://hermesagent.com/docs/user-guide/features/loops): Re-run a prompt on a recurring interval inside your session — Hermes' take on Claude Code's /loop.
- [LSP — Semantic Diagnostics](https://hermesagent.com/docs/user-guide/features/lsp): Real language servers (ty, tsrs, gopls, rust-analyzer, …) wired into the post-write lint check used by write_file and patch.
- [Mixture of Agents](https://hermesagent.com/docs/user-guide/features/mixture-of-agents): Create named MoA presets that appear as selectable models under the Mixture of Agents provider
- [Pets (Petdex Mascots)](https://hermesagent.com/docs/user-guide/features/pets): Adopt an animated mascot that reacts to agent activity across the CLI, TUI, and desktop app
- [Plugin Catalog](https://hermesagent.com/docs/user-guide/features/plugin-catalog): Give Hermes new powers with reviewed plugins you can install in one click
- [Skins & Themes](https://hermesagent.com/docs/user-guide/features/skins): Customize the Hermes CLI with built-in and user-defined skins
- [Spotify](https://hermesagent.com/docs/user-guide/features/spotify): Hermes can control Spotify — playback, queue, search, playlists, saved tracks/albums, and listening history — through the official spotify plugin from the plugin catalog. It uses Spotify's Web API with PKCE OAuth. The plugin is maintained by Nous Research in NousResearch/hermes-official-plugins and is not part of Hermes core. Tokens are stored in ~/.hermes/auth.json and refreshed automatically on 401; you only log in once per machine (refresh tokens expire after ~6 months; re-run hermes spotify login when they do).
- [Subscription Proxy](https://hermesagent.com/docs/user-guide/features/subscription-proxy): Use your Nous Portal subscription (or other OAuth provider) as an OpenAI-compatible endpoint for external apps
- [Nous Tool Gateway](https://hermesagent.com/docs/user-guide/features/tool-gateway): One subscription, every tool. Web search, image generation, TTS, and cloud browsers — all routed through Nous Portal with no extra API keys.
- [Tool Search](https://hermesagent.com/docs/user-guide/features/tool-search): When you have many MCP servers or non-core plugin tools attached to a session, their JSON schemas can consume a substantial fraction of the context window on every turn — even when only a few of them are relevant to what the user actually asked for.
- [Wake Word](https://hermesagent.com/docs/user-guide/features/wake-word): Hands-free 'Hey Hermes' wake word — start a voice session by speaking, the 'Hey Siri' way
- [Hermes Web Dashboard](https://hermesagent.com/docs/user-guide/features/web-dashboard): Deprecated browser-based administration panel — replaced by the gateway Webapp (hermes webapp) and Hermes Desktop
- [Web Search & Extract](https://hermesagent.com/docs/user-guide/features/web-search): Search the web and extract page content with multiple backend providers — including free self-hosted SearXNG.
- [Webapp Authentication](https://hermesagent.com/docs/user-guide/features/webapp-auth): Configure remote sign-in for the Hermes gateway Webapp and remote Desktop connections — Nous Portal OAuth, 

[Showing characters 0 to 19989. Call web_fetch_exa with this URL and offset=19989 to read more.]