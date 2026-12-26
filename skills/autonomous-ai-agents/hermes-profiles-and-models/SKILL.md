---
name: hermes-profiles-and-models
description: "Use when creating a profile or wiring its models and auth."
license: MIT
metadata:
  hermes:
    tags: [autonomous-ai-agents, hermes, profiles, models]
version: 1.0.0
author: Hermes Agent
related_skills:
  - hermes-agent
---

# Hermes Profiles and Model Configuration

## When to Use

Use when creating a profile or wiring its models and auth.

Hermes supports **profiles**, fully isolated agent configurations with their own model, provider, sessions, skills, and memory. This skill covers creating profiles, authenticating providers, setting primary + fallback models, and troubleshooting common pitfalls.

## Core Pattern: Profile + Model + Auth

The three-step flow for putting a new model behind a profile:

1. Create the profile: `hermes profile create <name> --description "..."`
   - ALWAYS use `hermes profile create`, never hand-make the folder. The command scaffolds `config.yaml`, `profile.yaml`, `SOUL.md`, and creates the wrapper alias at `~/.local/bin/<name>`.
   - `--clone` copies the active profile's `config.yaml`, `.env`, `SOUL.md`, and all skills; messaging channels (bot tokens, allowlists) are deliberately left behind so two profiles never fight over one bot token. Use it when the new profile needs working provider credentials: a fresh profile with an empty `.env` has no API key and cannot call a model at all.
   - **Post-clone, check the memory keys `--clone` copied.** `--clone` copies the source's `.env` verbatim, so the new profile starts holding the source's `MEMORY_TENCENTDB_GATEWAY_PORT` / `TDAI_DATA_DIR`. The plugin now derives a store and a port per profile (verified 2026-12-24: 11 profiles, 11 distinct stores and 11 distinct ports), and an explicit value in `.env` acts as a declaration that is refused when another profile already holds it, so a copied literal is a contradiction that gets believed later. Clear the copied keys with `hermes -p <name> config unset MEMORY_TENCENTDB_GATEWAY_PORT TDAI_DATA_DIR`, and pin them only for data that must never mix (medical, legal, personal case data).
   - **Verify it actually runs** with a one-shot turn: `hermes -p <name> chat -q "In two lines: your role, and your two hardest rules"`. A profile can scaffold perfectly and still fail on credentials or a broken `.env`; a reply that proves it read its own `SOUL.md` is the cheap end-to-end check (~15s).
   - **Do not rename to get a nicer display title.** `hermes profile rename <old> <new>` changes the profile id (directory + wrapper alias) for every profile except `default` it breaks every `-p <name>` reference, script, and cron entry. Friendly titles and avatars are set in the Bot Mode UI.
2. Set the model: write `config.yaml` inside the profile directory:
   ```yaml
   model:
     default: <provider/model-slug>
     provider: <provider-name>
     context_length: <optional-integer>
   fallback_providers:
     - provider: <fallback-provider>
       model: <fallback-model-slug>
   ```
3. Authenticate: `hermes auth add <provider>` from within the profile context. OAuth providers (Nous Portal, OpenAI Codex, xAI, Qwen) open a browser for device-code flow.

## Session Types

| Type | How to start | Use case |
|------|-------------|----------|
| Default profile | `hermes` or gateway chat | Main agent |
| Named profile | `hermes --profile hy3` or `hy3` wrapper alias | Dedicated model |
| One-off override | `hermes -m tencent/hy3:free -p nous` | Quick test without creating a profile |

## Multi-Profile Isolation Architecture (gateway + memory + surfaces)

When a profile must be **hermetically isolated** (e.g. a D&D/TTRPG agent with its own memory, bot, and cron), the isolation boundary is the *profile*, and it must be wired at every layer, a profile directory alone does nothing until its gateway runs.

- Memory: per-profile TencentDB instance (own port + `TDAI_DATA_DIR` in the profile's `.env`; e.g. default 8420, ttrpg 8421). The plugin spawns it on demand via `MEMORY_TENCENTDB_GATEWAY_CMD` when the profile is active. Full API + purge details: the `hermes-memory-config` skill's `v2-admin-api.md` reference.
- Gateway: one gateway process per profile. Install the profile's gateway as its own launchd service (`hermes gateway install` honors `--profile`; the wrapper script sources ONLY the default profile's `.env`, so a second instance needs its own service). A profile gateway serves all platforms for that profile: including its OWN Discord bot (token in the profile's `.env`, not the default's).
- One gateway can serve many profiles instead: `hermes gateway migrate` moves per-profile gateways onto one multiplexed default gateway: the cheaper path, and the one that gives a profile working cron/routines without its own launchd service. **Check this blocker first**: a platform credential duplicated across profiles (two profiles holding one bot token) makes the gateway park that profile, and `hermes gateway migrate --multiplex` refuses until the duplicate is gone. `hermes profile list` prints the warning and names the offending profiles: resolve it before planning any multiplex migration.
- **Bot Mode is a UI over profiles, not a new primitive.** A "Bot" = a profile, so everything in this section applies: a Bot's routines are that profile's cron jobs (namespaced `[bot:<name>]`), and its canonical Bot Chat is a session in that profile's DB. A Bot whose profile is served by no gateway displays routines that never fire.
- Dormant-profile gotcha: cron jobs live per-profile (`profiles/<name>/cron/jobs.json`) and fire ONLY while that profile's gateway process runs. A dormant profile = empty `cron/executions.db` (the diagnostic) + refused memory-port + untouched store. Moving a job to the default profile's cron works when the job is a plain script (its env can point at the other profile's store directly): do that if you don't want to run a second gateway.
- Per-profile webui/Hermex surface: a second webui instance bound to the profile via `HERMES_HOME=~/.hermes/profiles/<name>` + `HERMES_WEBUI_PORT=<other>` (default 8787), under its own launchd label. Gives phone access to the isolated agent with no message-length limits.
- Message-length limits are platform constraints, not Hermes settings: Discord hard-caps at 2000 chars/message (the adapter reports `max_message_length_for_chat`; the gateway chunks output to fit). No config lifts it: pick surfaces by need: long inputs → webui/CLI, table play → Discord.
- Filesystem is shared: profiles isolate stores/sessions/cron, not disk. Keep per-profile artifacts in the profile's own `workspace/` if cross-reads must be prevented.

Concrete instance (ttrpg profile, verified 2026-08-05): `references/profile-gateway-isolation.md`.

## Writing a key into a profile's `.env`

The agent's file tools refuse `.env` in any Hermes home: `agent/file_safety.py` treats every `~/.hermes` home as a credential-store directory and `.env` / `.op.env` as credential files, so `write_file` and `patch` are denied on them. No config key disables it (`config_schema.py` has no write-safety key, and `HERMES_WRITE_SAFE_ROOT` only narrows writes and is checked after the credential deny). That is the guard working, not a bug to patch around.

The supported door is the CLI, and it accepts any valid name, registered or not:

```bash
hermes config set KEY VALUE            # writes KEY into ~/.hermes/.env
hermes -p <name> config set KEY VALUE  # writes it into that profile's .env
hermes config unset KEY                # removes it
```

Verified 2026-12-24: an unregistered probe key landed in `.env` and not in `config.yaml`, the per-profile form landed in `profiles/ssdi/.env`, both `unset` calls restored the files byte-identical, and the writer publishes the value to the running process rather than waiting for a restart.

## Bot Mode: making a profile a first-class Bot

A Bot is a profile with one extra marker. The desktop roster renders profiles whether or not they are marked, but everything that makes it *behave* like a Bot hangs off that marker, so set it when the bot is created, not when something doesn't work.

- **The gate is `ui_meta['hermes-bots']` in the profile's `profile.yaml`.** Without it, the canonical chat never receives the "Messaging other agents" protocol section and the `message_agent` tool never appears. The desktop writes this block when you create a Bot from the New Agent dialog; a profile made with `hermes profile create` does NOT get it: add it by hand:
  ```yaml
  ui_meta:
    hermes-bots:
      title: <roster row label>       # shape/color optional; the default face derives from the name
      created: <epoch milliseconds>   # sort key for a bot with no messages yet
  ```
  The roster row's subtitle comes from the profile.yaml **top-level** `description:`
  key (set `description_auto: false` to stop it being auto-filled). Both live in the
  same file; check the file exists at all before debugging a row, a profile with no
  `profile.yaml` renders as a bare handle with no description.
  Write it through a YAML round-trip, then re-read the file and assert the parse: the roster probe swallows every error, so a malformed `profile.yaml` reads as "no bots" rather than as a broken file.
- **The canonical chat is a title contract.** Only a session titled exactly `Bot Chat` gets the messaging protocol; the desktop creates it (hidden, pinned) the first time the row is opened. Don't hand-create a session with that title: let the app own it.
- **Every surface is a view over ONE profile, never a copy.** Desktop roster, the WebUI profile switcher (a per-request profile cookie), and `hermes -p <name> chat` all resolve the same directory: same SOUL, skills, memory store, and session DB. When the user asks for the same bot "everywhere", point each surface at the one profile; duplicating a profile to reach a second surface forks memory and skills, which is the exact failure they are asking you to avoid.
- **The desktop is a local-mode client that enumerates profiles off disk.** With the default `mode: local` connection there is no gateway to wire, and title/avatar metadata rides `profiles.list`.
- **The GUI is a separate build artifact from the CLI.** A long-running app predates anything shipped after it launched, so a feature that is simply *absent* from the window (no Bots tab at all) means the running process is older than the build on disk: compare the process start time against the bundle's mtime, then have the user quit and reopen the app. Nothing on disk needs fixing, and no config change will conjure the tab.
- **"Do we have an <X> bot?" is a three-part check, not one.** (1) the profile exists and `hermes profile list` shows it; (2) `ui_meta['hermes-bots']` is present in its `profile.yaml` without the marker the roster still renders the row, but that profile never receives the messaging protocol or `message_agent`; (3) the surface you are promising runs a build newer than the profile. The desktop roster resolves `profiles.list` live, so a new profile shows on the next open, but a desktop process that predates the plugin has no Bots pane at all, and only a quit/reopen loads it: compare process start time against the bundle mtime and grep the built bundle for `hermes-bots`. State that one-step fix and let him trigger it (he may be mid-turn in that window); do not quit his GUI unasked.  On the phone, Bot Mode is a CLIENT feature: date it against the Hermex repo's release tags (the `hermes-webui-maintenance` skill's `client-surface-feature-triage.md`) rather than promising a Bots tab no shipped build contains.
- **Resolve the launchable bundle from the running process path, not from `/Applications`.** On macOS `/Applications/<Product>.app` can be a setup/installer stub (`CFBundleExecutable: <Product>-Setup`) rather than the app: read the live process's path and hand the user *that* bundle to reopen, or you send them to a launcher that does something else entirely.
- **`--clone` inherits the source's entire skill library.** A cloned specialist starts with every bundled skill in its prompt index (hundreds of entries, ~10+ KB per turn) plus the source's memory port. Trim to the bot's actual job before first use: procedure in `hermes-maintenance`, context-budget section.

## Model Aliases (Quick Switching)

Model aliases let you switch models with `/model <alias>` cleaner than remembering full provider/model slugs. They show up in the WebUI/TUI model picker alongside catalog entries.

```bash
# Short form (provider/model):
hermes config set model.aliases.v4-pro deepseek/deepseek-v4-pro
hermes config set model.aliases.v4-flash deepseek/deepseek-v4-flash

# Make an alias the permanent default:
# /model v4-flash --global
```

The alias resolution checks user aliases BEFORE the built-in catalog table, so a user alias like `deepseek` shadows the built-in catalog alias for that name.

Aliases also work in the full YAML form with explicit provider/model/base_url fields (see the providers-and-models reference in `hermes-agent`).

### Changing the Default Model

To switch the model used for new sessions, set `model.default`:

```bash
hermes config set model.default deepseek/deepseek-v4-flash
```

This is different from `/model v4-flash` the slash command switches within the CURRENT session only. `model.default` changes what future sessions start with.

### Pitfalls

**DO NOT disable the entire catalog to hide one stale entry.** This is a blunt instrument, it nukes every curated model across all providers. The standard Hermes approach is `model_catalog.excluded_providers` (targeted exclusion) or simply ignoring entries that live under providers you don't use.

Model catalog entries may not work with native providers.
- The Hermes model catalog (`model_catalog.enabled: true`) provides curated model lists for the WebUI/TUI picker
- These entries use OpenRouter-slugged names (e.g. `deepseek/deepseek-v4-flash`) that include a provider prefix
- When the catalog includes a frozen/dated snapshot (e.g. `deepseek-v4-flash-0731`, tagged "dated snapshot"), that model likely does NOT exist on the native provider's API. It lives under `openrouter` and `nous` provider sections in the catalog, NOT in a native `deepseek` section.
- Selecting a catalog entry that doesn't match the current provider's actual model list causes failures
- Fix for native providers: verify the provider's actual models first (`curl -s https://api.<provider>.com/v1/models`), then use `excluded_providers` to hide the catalog sections that serve stale or irrelevant entries:
  ```bash
  hermes config set model_catalog.excluded_providers '["openrouter", "nous"]'
  ```
This keeps the catalog enabled but filters out providers whose curated entries pollute the picker. Your native provider models still show, they come from the provider's API, not the catalog. Fallback providers and auxiliary models (vision, compression) are unaffected, those are configured directly, not through the catalog.
- **A model name missing from `/v1/models` is NOT proof it is invalid.** Providers accept retired names as aliases and normalize them server-side: a request for `deepseek-v4-flash` succeeds and returns `"model": "deepseek-flash"`. The list endpoint advertises canonical ids only. So before "fixing" a model name in a working config, send one real completion call with that exact name and read the `model` field in the response; changing a working alias is churn, and the reasoning that justified it was wrong.
- The catalog is most useful for OpenRouter and Nous Portal; native providers (deepseek, anthropic, openai, etc.) are better served by model aliases or the provider's own model discovery

Version-specific aliases can silently point to the same slug as an older alias.
When creating an alias for a new model version (e.g. `v41-flash: deepseek/deepseek-v4.1-flash`),
update both the key name AND the value, copying an existing alias line and only changing the
name means both shortcuts invoke the same model. Verify against the provider's model page
release date (OpenRouter lists it per slug) before declaring the alias active.
A common trap: `v41-flash: deepseek/deepseek-v4-flash` both the old and new aliases
point to the OLD slug, so `/model v41-flash` gives the old model despite the name
suggesting otherwise.

**Hermex WebUI model dropdown is populated from the OpenRouter catalog, not from config
aliases.** The config aliases (`v4-flash: deepseek/deepseek-v4-flash`) are shortcuts for
`/model` commands and the Hermes CLI, they do NOT control which entries appear in the
WebUI model picker. The WebUI fetches `/api/models` which builds groups from provider
probes + the OpenRouter model catalog cache. To make a model visible there, it must exist
in the OpenRouter catalog (it auto-appears when the catalog refreshes). The hardcoded
`<select id="modelSelect">` in `static/index.html` and the `getModelLabel()` static label
map in `static/ui.js` are fallbacks for the initial HTML render, they don't gate catalog
visibility either.

When a model IS in the catalog but shows an ambiguous name (e.g. two Pro variants both
rendering as "DeepSeek V4 Pro"), fix the display names in TWO places:
1. `static/index.html` the `<select id="modelSelect">` option labels
2. `static/ui.js` the `getModelLabel()` static `STATIC_LABELS` map
Label versioned models with their release dates: "DeepSeek V4 Pro (0423)" vs "DeepSeek V4
Pro (0813)" so the user can tell them apart at a glance.

The `/api/models` endpoint has a TTL cache. To force a refresh after a config change,
delete `~/.hermes/cache/openrouter_model_metadata.json` and
`~/.hermes/cache/model_catalog.json`, then restart the Hermex WebUI server.
`hermes config set` changes also need the Hermex process to reload config: a server
restart is the cleanest path (`kill` + restart).

The `:free` suffix is critical for promotional/free tiers.
- Nous Portal free tiers use a colon suffix: `tencent/hy3:free` (NOT `tencent/hy3` which is the paid meter)
- Using the bare slug gives "requires available credits" errors
- The suffix is provider-specific: check the provider's model catalog

OAuth is profile-scoped.
- `hermes auth add nous` under the default profile stores creds in `~/.hermes/auth.json`
- A new profile's credentials go in `~/.hermes/profiles/<name>/auth.json`
- Credentials are NOT shared between profiles: each profile that needs OAuth must authenticate independently
- The auth flow gives a URL + user code; the user opens it in a browser and approves
- When doing auth for a user on mobile (iPhone via Discord), send the URL and code as **separate one-per-message Discord messages** (user can only copy entire messages on iPhone)

Gateway restart after config changes.
- Model/provider config changes take effect on the NEXT session, not mid-session.
- The running gateway RE-READS `config.yaml` when the file changes: its raw-yaml cache is mtime-keyed (`hermes_cli.config.read_raw_config` → `gateway.run._load_gateway_config` → `_resolve_gateway_model`), so a `model.default` edit needs NO gateway restart for new sessions (verified in source 2026-09-14). Do not preemptively schedule one.
- The agent CANNOT restart the gateway from the inside, and shouldn't try: the terminal guard blocks `launchctl submit/bootstrap` and backgrounded kickstart scripts; the cron `lifecycle_guard` blocks jobs/scripts containing `hermes gateway restart` or `launchctl kickstart` of the gateway label; and `hermes gateway restart` refuses to run when the `_HERMES_GATEWAY` env marker is set (self-restart loop guard). Three independent rails = deliberate policy.
- Human paths for a real restart: `/restart` in a chat (drains active turns first; the new process posts a "gateway restarted" notice), or `hermes gateway restart` from a shell OUTSIDE the gateway.

References:
- `references/model-slugs.md` known provider model slug patterns.
- `references/catalog-cleanup.md` removing stale/dated catalog entries for native provider setups using `excluded_providers`.
