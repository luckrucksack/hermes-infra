# Hermes Architecture — Fleet Setup

> **GENERATED FILE — do not hand-edit.** Rebuilt from live probes by
> `~/.hermes/scripts/gen-architecture.py` the moment anything it describes changes
> (`com.hermes.arch-watch`), and after every update (`com.hermes.update-watch`).
>
> What this is, in the trade's words: a **CMDB** — a configuration management
> database. Not the design of the system (an architecture document) and not the
> record of why a choice was made (an ADR, architecture decision record): the live
> inventory of what exists, where it runs, what version it is, and who updates it.
> Generated 2026-12-21 14:51 PST on MacBookAir.
> Every fact below was read from the running machine, not from memory.
> Hand-maintained content is limited to what a probe cannot know: the one-line
> purpose under each bot, and each component's source/updater line.

## System

- macOS 27.0.1 on arm64, host `<host>`, user `<user>`
- Hermes Agent **v1.0.8 (2026.9.24)** · stable · local `a6a705983d77`
- Install: `$HOME/.hermes/hermes-agent` (git)
- Disk: 69Gi used of 108Gi, 11Gi available (87%) — read 14:51 PST; free space moves on its own (purgeable), so this is a reading, not a budget
- **12 bot profiles** (see the roster below)

## Bot roster

Each row is a profile directory. `model` is what that bot actually resolves to in its
own `config.yaml`; `inherited` means it uses the root profile's model.

### `default`
Root profile and the main chat surface. Owns the shared services (gateway, webui, dashboard, memory store, LLM router, camofox, searxng) and the fleet-wide cron roster.

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 108 · .env keys: 53 · SOUL.md: yes
- Session store: 1.7G
- Plugins on: `camofox`, `conduit_push`, `disk-cleanup`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `ai-study-research-and-tutoring`

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 102 · .env keys: 41 · SOUL.md: yes
- Session store: 11M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `book-editor`

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 103 · .env keys: 41 · SOUL.md: yes
- Session store: 121M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `bosgame-b1`

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 105 · .env keys: 41 · SOUL.md: yes
- Session store: 12M
- Plugins on: `camofox`, `conduit_push`, `disk-cleanup`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `daily-briefing`
Calls the user every morning at 07:00 Pacific with a spoken briefing built from Calendar, agent conversations, Gemini and Messages. Honesty rules run as automated pre-speech checks.

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 93 · .env keys: 43 · SOUL.md: yes
- Session store: 23M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `eberron-campaign`

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 118 · .env keys: 42 · SOUL.md: yes
- Session store: 2.6M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `extremophilia-actual-play`
Delta Green GM, the live play bot for the Extremophilia campaign. Fidelity first, Foundry as table, owner directives.

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 116 · .env keys: 47 · SOUL.md: yes
- Session store: 74M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `machinery`
Small-engine, hydraulic and wood/farm processing equipment: identify, spec, maintain, repair. Owns the splitter reference material.

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 57 · .env keys: 8 · SOUL.md: yes
- Session store: 2.2M
- Plugins on: `google`, `hermes-mobile-app-connector`, `qqbot`, `weixin`

### `machinery-2`

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 56 · .env keys: 8 · SOUL.md: yes
- Session store: 452K
- Plugins on: `google`, `hermes-mobile-app-connector`, `qqbot`, `weixin`

### `music`
DJ set maker and mashup products (~/workspace/dj-set-maker) plus the YouTube Music bridge. Apple Music is permanently banned here.

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 108 · .env keys: 41 · SOUL.md: yes
- Session store: 271M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `case-support`
Case-support profile: structured claim documentation, forms, evidence tracking, and deadline management.

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 29 · .env keys: 33 · SOUL.md: yes
- Session store: 30M
- Plugins on: `google`, `hermes-mobile-app-connector`, `qqbot`, `web-trafilatura`, `weixin`

### `ttrpg`
AI Game Master for the TTRPG campaign. Foundry VTT bridge on :30000, campaign repo ~/ttrpg_gm, isolated memory store.

- Model: `deepseek/deepseek-v4.1-flash-1017` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 63 · .env keys: 40 · SOUL.md: yes
- Session store: 159M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

## Services

Probed live at generation time. `down` is not automatically a fault — several are
spawned on demand (the ttrpg and case-support memory stores start when their profile runs).

- **:8080** — UP — searxng self-hosted search
- **:8420** — UP — memory store gateway (default profile)
- **:8421** — UP — memory store gateway (ttrpg)
- **:8422** — down — memory store gateway (case-support)
- **:8430** — UP — LLM router — 3-deep chain for memory extraction
- **:8642** — UP — gateway (Discord / API / WebUI connectivity)
- **:8787** — UP — webui — Hermex, reachable from the iPhone over Tailscale
- **:9119** — UP — dashboard — xterm PTY chat served from `hermes_cli/web_dist` (the Webapp bundle is NOT served here) — primary daily chat surface
- **:9377** — UP — camofox stealth browser
- **:30000** — UP — Foundry VTT (ttrpg)

Launchd jobs matching the stack (running pid, or last exit status):

- `ai.hermes.daily-call-report` — loaded, last exit 0
- `ai.hermes.dashboard` — running (pid 52136)
- `ai.hermes.gateway` — running (pid 90086)
- `ai.hermes.webui` — running (pid 40007)
- `com.hermes.arch-watch` — running (pid 19445)
- `com.hermes.bedit-view` — running (pid 98149)
- `com.hermes.camofox` — running (pid 2180)
- `com.hermes.disk-guard` — loaded, last exit 0
- `com.hermes.doctrine-links` — loaded, last exit 0
- `com.hermes.event-notify` — loaded, last exit 0
- `com.hermes.fleet-sync` — loaded, last exit 0
- `com.hermes.foundryvtt` — running (pid 36597)
- `com.hermes.gh-ci-discover` — loaded, last exit 0
- `com.hermes.gh-ci-handle` — loaded, last exit 0
- `com.hermes.gh-ci-watch` — running (pid 98164)
- `com.hermes.llm-router` — running (pid 13813)
- `com.hermes.memory-dream` — loaded, last exit 0
- `com.hermes.reliability-page` — loaded, last exit 0
- `com.hermes.searxng` — running (pid 73803)
- `com.hermes.skills-links` — running (pid 19872)
- `com.hermes.stack-update` — loaded, last exit 1
- `com.hermes.tencentdb-gateway` — running (pid 2183)
- `com.hermes.ttrpg-events` — running (pid 48147)
- `com.hermes.update-watch` — loaded, last exit 0
- `com.hermes.webui-watchpaths` — loaded, last exit 0

## Software inventory — every moving part, and who updates it

Installed versions are probed live. The verdict under each is that
component's own last check; the newest check was **2026-12-20 05:20 PST** (apply mode).

- **Hermes core** — installed `v1.0.8 (2026.9.24)` · latest `v1.0.8` · **FAILED** — hermes update exit 1 (see stack-update.log) · **re-check needed** — the verdict was measured on `v1.0.7`; the live probe reads `v1.0.8 (2026.9.24)` — re-check before acting on the stored verdict
  - source: git checkout `~/.hermes/hermes-agent`, stable channel · updater: `hermes update` (landing owned by post-update-land)
- **Plugins** — installed `11 installed` · **re-check needed** — the verdict was measured on `old`; the live probe reads `11 installed` — re-check before acting on the stored verdict
  - source: `~/.hermes/plugins`, catalog/git provenance where recorded · updater: `hermes plugins update` (native 24h auto-apply is off: one updater, and it verifies)
- **Memory gateway** — installed `1.0.3` · latest `1.0.3` · **current**
  - source: npm `@tencentdb-agent-memory/memory-tencentdb` in `~/.memory-tencentdb` · updater: `npm update` + gateway restart + rollback
- **MarkItDown** — installed `0.1.10` · latest `0.1.10` · **current**
  - source: uv tool (`~/.local/bin/markitdown`) · updater: `uv tool upgrade markitdown`
- **SearXNG** — installed `d32e8c0b9` · latest `d32e8c0b9` · **re-check needed** — the verdict was measured on `24d2ed53d`; the live probe reads `d32e8c0b9` — re-check before acting on the stored verdict
  - source: git `~/.hermes/searxng-src`, tracks origin/master · updater: `scripts/searxng-update.sh` (pull + reinstall + health check)
- **camofox browser** — installed `v1.19.0 (31376c2)` · **current**
  - source: git `~/.hermes/camofox-browser` + npm, hand-tuned config · updater: fast-forward + npm install + restart; rollback on unhealthy
- **Hermex webui** — installed `980712054` · latest `abf27bf75` · **needs a human** — 29 behind, 6 local commit(s) — needs a merge decision · **re-check needed** — the verdict was measured on `8fe4dfe18`; the live probe reads `980712054` — re-check before acting on the stored verdict
  - source: git `~/hermes-webui`, fork of nesquena/hermes-webui · updater: fast-forward only; a merge with local commits is a human decision
- **Homebrew formulae** — installed `15 outdated` · **re-check needed** — the verdict was measured on `14 outdated`; the live probe reads `15 outdated` — re-check before acting on the stored verdict
  - source: Homebrew (formulae only — casks can prompt); pinned by hand: node@24 · updater: `brew upgrade`
- **Foundry VTT** — installed `14.365.0` · **manual** — a GUI app with a GUI updater — the one thing here no script can apply
  - source: `/Applications/FoundryVTT.app`, run by `com.hermes.foundryvtt` on :30000 · updater: its own in-app updater

Installed desktop clients (third-party, own update path — probed from `/Applications`):

- **Conduit** — installed `1.2.0` · `dev.conduit.desktop` · `/Applications/Conduit.app`
  - Conduit for desktop — the notifier client on this Mac; the iPhone app pairs to the same relay

Plugin installs (`~/.hermes/plugins/.install-metadata.json`). Currency against the LIVE
catalog is `hermes plugins check`, a network call this generator does not make, so what is
recorded here is the install's own revision and whether it still matches its install pin.
An `update available` line in the software inventory above is the last stack-update run's
claim and can be one run old; treat `hermes plugins check` as the authority:

- `camofox` — https://github.com/NousResearch/hermes-official-plugins · `29d4315d151f` — matches its install pin `29d4315d151f`
- `conduit_push` — https://github.com/kaishi00/hermes-conduit-notifier.git · `b8644469866e` — unpinned install (no catalog pin recorded)
- `google` — https://github.com/NousResearch/hermes-official-plugins · `035163ebd1e1` — matches its install pin `035163ebd1e1`
- `hermes-mobile-app-connector` — https://github.com/NousResearch/hermes-official-plugins · `104633dfa7e0` — matches its install pin `104633dfa7e0`
- `hermes-session-reset-policy` — https://github.com/fastfinge/hermes-session-reset-policy · `45b94a09f553` — matches its install pin `45b94a09f553`
- `qqbot` — https://github.com/NousResearch/hermes-official-plugins · `29d4315d151f` — matches its install pin `29d4315d151f`
- `weixin` — https://github.com/NousResearch/hermes-official-plugins · `29d4315d151f` — matches its install pin `29d4315d151f`

- last recorded `hermes plugins check` (`pm_20261221T064616Z-plugin-check-90090-157753c8ec9343a08b0f8809c9d416ab.json`) ran 2026-12-21T06:46:16.053698+00:00 (10 plugins, outcome `updates-available`); updates available at that moment: `conduit_push`
  - the check pipeline writes this receipt; running the command by hand does not, so an update landed since that timestamp will not show here.

## Update pipeline — `~/.hermes/bin/stack-update`

- Scheduled by `com.hermes.stack-update`: **Sundays 04:00**, launchd (not cron).
  Default mode is check-only; the job runs `--apply`.
- One pass per component: read the real source (registry, git remote, live process),
  apply, then PROVE the service answers. A service that does not answer is rolled
  back to the version it came from, not left broken.
- Reconnect sweep: any dead port in the Services list is kickstarted once and
  re-probed. `:8642` is delegated to `scripts/post-update-land.sh`, launched
  detached so it outlives the gateway it replaces; it waits for the fleet to be
  idle before restarting — one owner for that restart, and it never cuts a turn.
- Stale-process sweep: a port that answers can still be running old code — a
  long-lived Python process keeps the modules it imported at start, so an update
  that lands new files leaves it broken on the next turn that touches a moved
  symbol. Any process that started before the code it loads landed is restarted
  and re-probed. `:8642` is excluded by design: the lifecycle guard forbids
  restarting the gateway from inside it, and the update path already owns that.
- Fast-forward only for git checkouts. A fork that is both ahead and behind
  (the webui today) is reported as **needs a human**; merging upstream into local
  commits is a decision, not a timer.
- Last run: 4 changed · 2 failed · 1 needing a human.

## Bespoke add-ons (hand-built — an update can break these silently)

Not part of Hermes core: nothing here is restored by an update, so each line is probed.

- **:8420 embedding-key failover** — LOADED
  - module: `$HOME/.hermes/scripts/tencentdb-embed-failover.mjs` · NODE_OPTIONS declared in: `start-tencentdb-gateway.sh`
  - proof: marker `~/.hermes/run/embed-failover/<pid>.json` for a live gateway pid (gateway pids 2183, 2459, 55571, 78839; markers 2183, 2459, 2510)
- **Auxiliary rail** — 14 aux slots in the default profile on nous/upstage/solar-mini-4-5:free (3), openrouter/deepseek/deepseek-v4.1-flash (11); google provider plugin: `$HOME/.hermes/plugins/google`. The declared rail and any profile that differs: `fleet-check --only rail`
- **Dashboard chat routing** — `dashboard.sessions: legacy`
- **Plugins on:** `camofox`, `conduit_push`, `disk-cleanup`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`
- **Plugins off:** none

Local patch series (`~/.hermes/patches`, re-applied after an update by `apply-local-patches.sh` — a patch with no `Hermes-Patch-Marker` is a hard failure there):

- `0001-cron-fail-loud.patch` — 6 file(s) — **applied**
  - marker: `cron/scheduler.py` ← `def _script_failure_result(`
- `0002-pytest-tmp-retention.patch` — 1 file(s) — **applied**
  - marker: `pyproject.toml` ← `tmp_path_retention_policy = "none"`
- `0003-composer-draft-ios-flush.patch` — 2 file(s) — **applied**
  - marker: `apps/desktop/src/app/chat/composer/hooks/use-composer-draft.ts` ← `document.addEventListener('visibilitychange', flushWhenHidden)`
- `0004-payload-probe-home.patch` — 3 file(s) — **applied**
  - marker: `pm/environments.py` ← `def _inside_path(`
- `0005-session-cost-includes-aux.patch` — 1 file(s) — no `Hermes-Patch-Marker` trailer — the applier will refuse it

Scripts in `~/.hermes/scripts`:

- `apply-local-patches.sh` — put this checkout's local fixes back after `hermes update`.
- `arch-watch.sh` — keep ~/.hermes/ARCHITECTURE.md true without anyone remembering.
- `calendar-add-events.py` — Add user appointments to Calendar.app, idempotently.
- `camofox-account-probe.mjs` — no description line
- `camofox-headed-login.mjs` — no description line
- `camofox-library-fetch.mjs` — no description line
- `check-model-retired.sh` — is a model id fragment really gone from this machine?
- `check-tracks.py` — check-tracks.py — the check behind the track-numbering rule.
- `composio_drive.py` — Direct Composio MCP Google Drive bridge.
- `daily-call-report.py` — Daily call report → iMessage to user.
- `discord_orphan_scan.py` — Discord orphan watchdog — weekly scan of the DM channel for user messages
- `disk-guard.sh` — keep the Data volume off the floor.
- `drift-check` — Drift alarm — how far this Hermes stack has drifted from upstream.
- `event-notify.sh` — raised by launchd WatchPaths when timeouts.log changes.
- `fleet-idle.sh` — is any bot mid-turn? Exit 0 idle, 1 busy, 2 cannot look.
- `fleet_check.py` — fleet-check — the fleet's declared shape, diffed against the live machine.
- `fragment-sweep.py` — Fragment sweep — reference-integrity check after deletions/refactors.
- `gateway-restart-deferred.sh` — One-shot deferred gateway restart so a config change (model.default ->
- `gen-architecture.py` — gen-architecture.py — regenerate ~/.hermes/ARCHITECTURE.md from the live machine.
- `gh-ci-discover.py` — gh-ci-discover — find the pull requests worth watching, when a local ref moves.
- `gh-ci-fixrun.sh` — one headless triage-and-fix run, started by gh-ci-handle.py.
- `gh-ci-handle.py` — gh-ci-handle — decide what a new GitHub event means, and act.
- `gh-ci-watchd.py` — gh-ci-watchd — keep one live GitHub event stream per watched pull request.
- `gh_ci_events.py` — Pure decision logic for the event-driven GitHub CI watcher.
- `llm-router.py` — llm-router — OpenAI-compatible fallback router for the TDAI memory gateway.
- `memory-contradiction-scan.py` — Memory contradiction scan — read-only pass feeding memory-dream Phase 2.
- `memory-dream-digest.py` — memory-dream digest — the deterministic half of a consolidation pass.
- `memory-dream-monitor.sh` — Deterministic gate for the weekly memory-dream cron: "DUE" when the guard
- `memory-gateway-launch.sh` — Launch the memory-tencentdb gateway for a Hermes profile.
- `memory-hygiene.py` — L1 memory hygiene pass — 2026-08-03.
- `memory-store-tool.ts` — no description line
- `mistral-ocr.py` — mistral-ocr — free OCR via the Mistral API key, local fallback.
- `mobile-webapp-finish.sh` — one-shot: wait for the Webapp listener, then point the
- `mobile-webapp-kick.sh` — one-shot: hand the gateway a restart through launchd so it
- `mobile-webapp-setup.sh` — mobile-webapp-setup.sh
- `notify-push.py` — Send one notification to user's phone through the Conduit relay.
- `notify.sh` — one short line to his phone, or a macOS banner if that path is down.
- `oas-book-nordic.py` — Book all Wed/Sun OAS Community Nordic (Mt Bachelor, with Transportation) dates
- `oas-nordic-sundays-calendar.py` — Add the 2027 booked OAS Nordic Sundays to Calendar.app (calendar 'Calendar').
- `post-update-land.sh` — land a restarted gateway on the new code WITHOUT cutting a
- `safari-cookies-to-state.py` — no description line
- `searxng-update.sh` — SearXNG updater watchdog — silent when current, reports when updated.
- `skills-convert.py` — One-shot: seed the canonical skills tree from the cluster decisions, then write the register.
- `skills-links.py` — skills-links.py — one canonical skills tree, symlinked into every profile, repaired on change.
- `start-camofox.sh` — Camofox browser server launcher wrapper
- `start-llm-router.sh` — Launch the LLM fallback router with the provider keys from ~/.hermes/.env.
- `start-searxng.sh` — Start SearXNG (self-hosted metasearch) under launchd.
- `start-tencentdb-gateway.sh` — TencentDB Agent Memory Gateway launcher wrapper (launchd-managed).
- `system-probe.sh` — canonical LIVE state dump.
- `tencentdb-embed-failover.mjs` — Embedding-key failover for the TencentDB memory gateway (W62).
- `test-leg3-30k.sh` — can a candidate provider actually carry a full agent turn?
- `truncate-hermes-logs.sh` — Watchdog: truncate Hermes gateway/camofox logs that outgrow 50MB.
- `update-watch.sh` — run the post-update check the moment the install's version changes.
- `webui-stale-watchdog.sh` — webui-stale-watchdog.sh
- `weekly-maintenance.sh` — the weekly chores that ride on the memory-dream cron.

Helpers in `~/.hermes/bin`:

- `agy-run` — hand a self-contained brief to Google Antigravity (agy) and report back.
- `apply-local-patches` — apply-local-patches.sh — put this checkout's local fixes back after `hermes update`.
- `ask` — ask - ask ChatGPT or Gemini a question and read the answer.
- `bws` — no description line
- `canary` — canary — does the fleet *work*, not just listen.
- `ci-decide` — ci-decide - turn a real GitHub Actions failure into one routing decision.
- `ci-gate-install` — point every checkout of YOUR repos that has CI at its versioned .githooks.
- `ci-pre-push` — run a repo's own CI command in a throwaway git worktree before a push lands.
- `code-guard` — code-guard — flag code that hides a failure instead of reporting it.
- `code-guard-hook` — code-guard — the check itself, one copy; each repo's pre-commit stub runs it.
- `code-guard-hook-install` — code-guard-hook-install — put the code-guard pre-commit gate into every repo of ours.
- `code-guard-selftest` — code-guard-selftest — prove what code-guard flags, and what it must not.
- `cost-check` — cost-check — what the fleet spent, on what, and whether the token-saving levers work.
- `drift-check` — drift-check — how far has this Hermes stack drifted from upstream?
- `fleet-check` — pick an interpreter that can read YAML, then run the checker.
- `fleet-idle-gate-check` — Does the update gate ask the right question before it restarts the gateway?
- `fleet-sync` — Keep one block of rules identical in every bot's SOUL.md.
- `gemini-door` — gemini-door - read the user's Gemini app conversations from the command line.
- `gh-ci-triage` — gh-ci-triage - survey GitHub Actions across your repos and extract real error signatures.
- `gh-ci-watch` — the one door to the event-driven CI watcher.
- `gui-ready` — can this machine be driven through the GUI right now?
- `hermes-restart` — hermes-restart — restart Hermes services from a phone session, unattended.
- `hermes-voice-stt` — Hermes STT command provider: transcribe a voice note with whisper.cpp on Metal.
- `key-form` — key-form — paste a secret into a local web page; it lands in .env.
- `leak-scan` — what grew, what is unbounded, what leaked.
- `low-resource` — low-resource - shed load on purpose, and bring it back.
- `mac-banner` — the one place this machine posts a macOS banner.
- `no-chat-timeout-guard` — keep every Hermes chat window from ever timing out or
- `post-update-check` — run this right after `hermes update`. Exits non-zero and prints
- `prose-lint` — prose-lint — flag advertising-copy tells in a drafted reply.
- `prove-arch-watch-block.sh` — Does the code-guard block in arch-watch.sh speak exactly when it should?
- `prove-hook-missing.sh` — What the gate does when the thing it points at is gone, and whether a copy that
- `prove-hook.sh` — Proof for the real code-guard pre-commit hook (shell script, not a copy of code-guard).
- `prove-shellcheck.sh` — Proof for the shellcheck class, end to end in a real repo with the real hook:
- `prove-silent-swallow` — end-to-end proof for the silent-swallow commit gate.
- `prune-credential-backups` — Prune stale backup copies of credential and config files under ~/.hermes.
- `push-delivery-check` — push-delivery-check — does every bespoke phone-push call site read its answer?
- `rail-apply` — make every profile's auxiliary rail match its declaration.
- `rail-apply.py` — rail-apply — make every profile's auxiliary rail match its declaration.
- `recovery-backup` — the encrypted recovery copy for this MacBook.
- `recovery-drill` — restore the configuration layer out of the encrypted
- `recovery-status` — recovery-status - the machine-readable answer to "is the backup current and
- `reliability-page` — The reliability page: seven questions about this machine, answered by real
- `repo-flyover` — repo-flyover — mechanical, high-signal sweep of a git repository.
- `screencap.sh` — Screenshot helper - once this script gets screen recording permission,
- `set-key` — set-key — install a secret into a .env var straight from the macOS clipboard.
- `skill-layer` — which layer does this skill or file live in: update-managed or bespoke?
- `stack-update` — one pass over every moving part on this machine: check, apply,
- `timeout` — gtimeout with exit-124 event logging.
- `tirith` — no description line
- `uv` — no description line
- `uvx` — no description line

## Cron roster — every profile

### `default`

- **memory-dream weekly fallback** — `0 6 * * 0`
  - script: `weekly-maintenance.sh` · delivers to `discord:REPLACE_WITH_DISCORD_CHANNEL_ID`
  - last run 2026-12-20T09:11 → error
- **Hermes Mobile: kick gateway for the Webapp** — `once in 9m` (DISABLED; script only, no LLM)
  - script: `mobile-webapp-kick.sh` · delivers to `origin`
  - last run 2026-12-19T19:39 → ok
- **Hermes Mobile: point Tailscale at the Webapp** — `once in 13m` (DISABLED; script only, no LLM)
  - script: `mobile-webapp-finish.sh` · delivers to `origin`
  - last run 2026-12-19T19:43 → ok

### `daily-briefing`

- **Morning voice briefing** — `0 7 * * *`
  - script: `morning-brief.sh` · delivers to `bot-chat`
  - last run 2026-12-21T07:01 → ok

### `music`

- **Model usage — monthly meter** — `0 9 1 * *` (script only, no LLM)
  - script: `gemini_usage.py` · delivers to `bot-chat:music`
  - last run 2026-12-07T01:41 → ok
- **Memory store — embedding key + vector coverage** — `0 8 * * 1` (script only, no LLM)
  - script: `gemini_drift.py` · delivers to `bot-chat:music`
  - last run 2026-12-21T08:01 → error

## Skills and plugins

- Root skills: 108
- `ai-study-research-and-tutoring`: 102
- `book-editor`: 103
- `bosgame-b1`: 105
- `daily-briefing`: 93
- `eberron-campaign`: 118
- `extremophilia-actual-play`: 116
- `machinery`: 57
- `machinery-2`: 56
- `music`: 108
- `case-support`: 29
- `ttrpg`: 63
- Plugin directories: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `memory_tencentdb`, `model-providers`, `qqbot`, `web-trafilatura`, `weixin`
- Desktop clients: Conduit 1.2.0
- Last recorded `hermes plugins check` (2026-12-21T06:46:16.053698+00:00): 10 plugin(s) checked, updates available then: `conduit_push`

## How this file stays true

- It is **generated**, never edited. Editing it by hand is a bug, not a shortcut.
- `com.hermes.arch-watch` fires on WatchPaths (config.yaml, .env, cron rosters,
  plugin/script/skill/profile directories) and regenerates it once the inputs go
  quiet; `com.hermes.update-watch` regenerates it after every install change. No
  timer: the weekly cron version was tried and stopped firing while the laptop slept.
- `com.hermes.stack-update` (Sundays 04:00) keeps the versions current and writes
  `~/.hermes/run/stack-update/state.json`, which this file reads for latest-known.
- Every profile carries a copy, and each `SOUL.md` carries a pointer to it, so any
  bot can find it without being told.
- If a probe fails, that line reads `unavailable` and the run still succeeds — the
  gap stays visible instead of silently freezing old values in place.
