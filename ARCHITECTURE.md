# Hermes Architecture — Chris's Setup

> **GENERATED FILE — do not hand-edit.** Rebuilt from live probes by
> `~/.hermes/scripts/gen-architecture.py` the moment anything it describes changes
> (`com.hermes.arch-watch`), and after every update (`com.hermes.update-watch`).
>
> What this is, in the trade's words: a **CMDB** — a configuration management
> database. Not the design of the system (an architecture document) and not the
> record of why a choice was made (an ADR, architecture decision record): the live
> inventory of what exists, where it runs, what version it is, and who updates it.
> Generated 2026-12-25 16:43 PST on Chriss-MacBook-Air.
> Every fact below was read from the running machine, not from memory.
> Hand-maintained content is limited to what a probe cannot know: the one-line
> purpose under each bot, and each component's source/updater line.

## System

- macOS 27.0.1 on arm64, host `Chriss-MacBook-Air`, user `chriscoon`
- Hermes Agent **v1.1.1 (2026.9.24)** · stable · local `4f19896848cf`
- Install: `/Users/chriscoon/.hermes/hermes-agent` (git)
- Disk: 71Gi used of 108Gi, 8.4Gi available (90%) — read 16:43 PST; free space moves on its own (purgeable), so this is a reading, not a budget
- **11 bot profiles** (see the roster below)

## Peer host

The second machine in the fleet, probed from here over SSH. Its own live
inventory is the `ARCHITECTURE.md` in its own `~/.hermes`.

- `192.168.86.181` — hermina, Linux 6.8.0-163-generic, up 23 hours, 57 minutes
- Disk: 18G of 468G, 427G free (4% used)
- Hermes: Hermes Agent v1.1.1 (2026.9.24) · stable · local 4f19896848cf
- Gateway `:8642` **up** · DNS `:53` **up** · Logged out.

## Bot roster

Each row is a profile directory. `model` is what that bot actually resolves to in its
own `config.yaml`; `inherited` means it uses the root profile's model.

### `default`
Root profile and the main chat surface. Owns the shared services (gateway, webui, dashboard, memory store, LLM router, camofox, searxng) and the fleet-wide cron roster.

- Model: `deepseek/deepseek-v4.1-flash` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 114 · .env keys: 54 · SOUL.md: yes
- Session store: 940M
- Plugins on: `camofox`, `conduit_push`, `disk-cleanup`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `reply-comments`, `session-handoff`, `web-trafilatura`, `weixin`

### `ai-study-research-and-tutoring`

- Model: `deepseek/deepseek-v4.1-flash` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 107 · .env keys: 40 · SOUL.md: yes
- Session store: 11M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `book-editor`

- Model: `deepseek/deepseek-v4.1-flash` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 108 · .env keys: 40 · SOUL.md: yes
- Session store: 121M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `bosgame-b1`

- Model: `deepseek/deepseek-v4.1-flash` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 112 · .env keys: 40 · SOUL.md: yes
- Session store: 75M
- Plugins on: `camofox`, `conduit_push`, `disk-cleanup`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `daily-briefing`
Calls Chris every morning at 07:00 Pacific with a spoken briefing built from Calendar, agent conversations, Gemini and Messages.

- Model: `deepseek/deepseek-v4.1-flash` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 98 · .env keys: 42 · SOUL.md: yes
- Session store: 27M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `eberron-campaign`

- Model: `deepseek/deepseek-v4.1-flash` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 120 · .env keys: 41 · SOUL.md: yes
- Session store: 2.6M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `extremophilia-actual-play`
Delta Green GM, the live play bot for the Extremophilia campaign. Fidelity first, Foundry as table, owner directives.

- Model: `deepseek/deepseek-v4.1-flash` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 118 · .env keys: 46 · SOUL.md: yes
- Session store: 74M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `machinery`
Small-engine, hydraulic and wood/farm processing equipment: identify, spec, maintain, repair. Owns the splitter reference material.

- Model: `deepseek/deepseek-v4.1-flash` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 62 · .env keys: 8 · SOUL.md: yes
- Session store: 2.2M
- Plugins on: `google`, `hermes-mobile-app-connector`, `qqbot`, `weixin`

### `music`
DJ set maker and mashup products (~/workspace/dj-set-maker) plus the YouTube Music bridge. Apple Music is permanently banned here.

- Model: `deepseek/deepseek-v4.1-flash` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 113 · .env keys: 40 · SOUL.md: yes
- Session store: 268M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

### `ssdi`
SSDI/SSI advocate: claim and appeal strategy, SSA forms, medical evidence, deadline tracking, hearing prep.

- Model: `deepseek/deepseek-v4.1-flash` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 34 · .env keys: 33 · SOUL.md: yes
- Session store: 30M
- Plugins on: `google`, `hermes-mobile-app-connector`, `qqbot`, `web-trafilatura`, `weixin`

### `ttrpg`
AI Game Master for the TTRPG campaign. Foundry VTT bridge on :30000, campaign repo ~/ttrpg_gm, isolated memory store.

- Model: `deepseek/deepseek-v4.1-flash` via `openrouter`
- Fallbacks: `upstage/solar-mini-4-5:free via nous` → `gemini-3.1-flash-lite via gemini` → `nvidia/nemotron-3.5-lightning-30b-a3b via nvidia` → `nvidia/nemotron-3.5-lightning:free via openrouter` → `openai/gpt-oss-120b via groq`
- Memory caps: MEMORY 3000 / USER 1800 chars
- Skills: 67 · .env keys: 38 · SOUL.md: yes
- Session store: 158M
- Plugins on: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `web-trafilatura`, `weixin`

## Services

Probed live at generation time. `down` is not automatically a fault: several are
spawned on demand. The per-profile memory gateways have their own section below.

- **:8080** — UP — searxng self-hosted search
- **:8430** — UP — LLM router — 3-deep chain for memory extraction
- **:8642** — UP — gateway (Discord / API / WebUI connectivity)
- **:8787** — UP — webui — Hermex, reachable from the iPhone over Tailscale
- **:9119** — UP — dashboard — xterm PTY chat served from `hermes_cli/web_dist` (the Webapp bundle is NOT served here) — Chris's daily chat surface
- **:9377** — UP — camofox stealth browser
- **:30000** — UP — Foundry VTT (ttrpg)

### Memory stores — 11 profiles, one gateway and one store each

Read from the store directories under `~/.memory-tencentdb` and each store's own
`.gateway-port` record: the file the memory plugin writes beside the store it
names and treats as that profile's own fact, ahead of any configured port. A new
profile or a moved port shows up here with no edit, which is why the ports are
not listed above.

3 of 11 up right now.

- `default` — `memory-tdai` — **:8420** UP
- `ai-study-research-and-tutoring` — `ai-study-research-and-tutoring-memory` — **:8431** down
- `book-editor` — `book-editor-memory` — **:8433** down
- `bosgame-b1` — `bosgame-b1-memory` — **:8434** UP
- `daily-briefing` — `daily-briefing-memory` — **:8435** down
- `eberron-campaign` — `eberron-campaign-memory` — **:8436** down
- `extremophilia-actual-play` — `extremophilia-actual-play-memory` — **:8437** down
- `machinery` — `machinery-memory` — **:8423** down
- `music` — `music-memory` — **:8438** down
- `ssdi` — `ssdi-memory` — **:8422** down
- `ttrpg` — `ttrpg-memory` — **:8421** UP

Launchd jobs matching the stack (running pid, or last exit status):

- `ai.hermes.dashboard` — running (pid 54950)
- `ai.hermes.gateway` — running (pid 74663) · last exit 75 (EX_TEMPFAIL by design: the gateway's own restart request, not a fault)
- `ai.hermes.inline-comments` — running (pid 8785) · last exit -15 (SIGTERM by design: a staleness restart, not a fault)
- `ai.hermes.webui` — running (pid 84716)
- `com.hermes.arch-watch` — running (pid 85793)
- `com.hermes.bedit-view` — running (pid 98149)
- `com.hermes.camofox` — running (pid 9843)
- `com.hermes.daily-digest` — loaded, last exit 0
- `com.hermes.disk-guard` — loaded, last exit 0
- `com.hermes.doctrine-gate` — loaded, last exit 0
- `com.hermes.doctrine-links` — loaded, last exit 0
- `com.hermes.foundryvtt` — running (pid 36597)
- `com.hermes.gh-ci-discover` — loaded, last exit 0
- `com.hermes.gh-ci-handle` — loaded, last exit 0
- `com.hermes.gh-ci-watch` — running (pid 98164)
- `com.hermes.llm-router` — running (pid 13813) · last exit -15 (SIGTERM by design: a staleness restart, not a fault)
- `com.hermes.memory-dream` — loaded, last exit 0
- `com.hermes.peer-health` — loaded, last exit 1
- `com.hermes.searxng` — running (pid 73803)
- `com.hermes.skills-links` — loaded, last exit 0
- `com.hermes.stack-update` — loaded, last exit 1
- `com.hermes.tencentdb-gateway` — running (pid 2858) · last exit 1
- `com.hermes.ttrpg-events` — running (pid 48147) · last exit -15 (SIGTERM by design: a staleness restart, not a fault)
- `com.hermes.update-watch` — loaded, last exit 0
- `com.hermes.webui-watchpaths` — loaded, last exit 0

## Software inventory — every moving part, and who updates it

Installed versions are probed live. The verdict under each is that
component's own last check; the newest check was **2026-12-23 04:28 PST** (check mode).

- **Hermes core** — installed `v1.1.1 (2026.9.24)` · **re-check needed** — the verdict was measured on `v1.0.8`; the live probe reads `v1.1.1 (2026.9.24)` — re-check before acting on the stored verdict
  - source: git checkout `~/.hermes/hermes-agent`, stable channel · updater: `hermes update` (landing owned by post-update-land)
- **Plugins** — installed `13 installed` · **update available** — behind:default:conduit_push; linked:ai-study-research-and-tutoring:conduit_push book-editor:conduit_push bosgame-b1:conduit_push daily-briefing:conduit_push eberron-campaign:conduit_push extremophilia-actual-play:conduit_push music:conduit_push ttrpg:conduit_push · **re-check needed** — conduit_push, memory_tencentdb changed after that check, so that list is one run old
  - source: `~/.hermes/plugins`, catalog/git provenance where recorded · updater: `hermes plugins update` (native 24h auto-apply is off: one updater, and it verifies)
- **Memory gateway** — installed `1.0.3` · latest `1.0.3` · **current**
  - source: npm `@tencentdb-agent-memory/memory-tencentdb` in `~/.memory-tencentdb` · updater: `npm update` + gateway restart + rollback
- **MarkItDown** — installed `0.1.10` · latest `0.1.10` · **current**
  - source: uv tool (`~/.local/bin/markitdown`) · updater: `uv tool upgrade markitdown`
- **SearXNG** — installed `d32e8c0b9` · latest `83df62b08` · **update available** — git origin/master
  - source: git `~/.hermes/searxng-src`, tracks origin/master · updater: `scripts/searxng-update.sh` (pull + reinstall + health check)
- **camofox browser** — installed `v1.19.0 (31376c2)` · **current**
  - source: git `~/.hermes/camofox-browser` + npm, hand-tuned config · updater: fast-forward + npm install + restart; rollback on unhealthy
- **Hermex webui** — installed `c124bc14c` · latest `99d583259` · **needs a human** — 4 behind, 7 local commit(s) — needs a merge decision · **re-check needed** — the verdict was measured on `980712054`; the live probe reads `c124bc14c` — re-check before acting on the stored verdict
  - source: git `~/hermes-webui`, fork of nesquena/hermes-webui · updater: fast-forward only; a merge with local commits is a human decision
- **Homebrew formulae** — installed `20 outdated` · **update available** — 19 unpinned of 20 outdated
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
- `conduit_push` — https://github.com/kaishi00/hermes-conduit-notifier.git · `e21a206e067c` — unpinned install (no catalog pin recorded)
- `google` — https://github.com/NousResearch/hermes-official-plugins · `035163ebd1e1` — matches its install pin `035163ebd1e1`
- `hermes-mobile-app-connector` — https://github.com/NousResearch/hermes-official-plugins · `104633dfa7e0` — matches its install pin `104633dfa7e0`
- `hermes-session-reset-policy` — https://github.com/fastfinge/hermes-session-reset-policy · `45b94a09f553` — matches its install pin `45b94a09f553`
- `qqbot` — https://github.com/NousResearch/hermes-official-plugins · `29d4315d151f` — matches its install pin `29d4315d151f`
- `weixin` — https://github.com/NousResearch/hermes-official-plugins · `29d4315d151f` — matches its install pin `29d4315d151f`

- last recorded `hermes plugins check` (`pm_20261225T055938Z-plugin-check-88192-84236d550a964334b8ab4afa649272f4.json`) ran 2026-12-25T05:59:38.136599+00:00 (13 plugins, outcome `updates-available`); updates available at that moment: `conduit_push`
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
- Last run: 0 changed · 0 failed · 1 needing a human.

## Bespoke add-ons (hand-built — an update can break these silently)

Not part of Hermes core: nothing here is restored by an update, so each line is probed.

- **:8420 embedding-key failover** — LOADED
  - module: `/Users/chriscoon/.hermes/scripts/tencentdb-embed-failover.mjs` · NODE_OPTIONS declared in: `start-tencentdb-gateway.sh`
  - proof: marker `~/.hermes/run/embed-failover/<pid>.json` for a live gateway pid (gateway pids 2858, 2874, 55571, 73298, 73316, 78839; markers 2858, 2874, 2875, 73298, 73316, 73317)
- **Auxiliary rail** — 14 aux slots in the default profile on nous/upstage/solar-mini-4-5:free (3), openrouter/deepseek/deepseek-v4.1-flash (11); google provider plugin: `/Users/chriscoon/.hermes/plugins/google`. The declared rail and any profile that differs: `fleet-check --only rail`
- **Dashboard chat routing** — `dashboard.sessions: legacy`
- **Plugins on:** `camofox`, `conduit_push`, `disk-cleanup`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `qqbot`, `reply-comments`, `session-handoff`, `web-trafilatura`, `weixin`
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
- `0005-session-cost-includes-aux.patch` — 1 file(s) — **applied**
  - marker: `persistence/sqlite/conversation/_store/usage.py` ← `def _where(alias: str = "") -> str:`
- `0007-cron-run-chat-out-of-the-lists.patch` — 1 file(s) — **applied**
  - marker: `gateway/session_cron.py` ← `partial(store.maintenance.auto_archive_lineage, ref.session_id)`
- `0009-linked-plugin-is-not-tracked.patch` — 2 file(s) — **applied**
  - marker: `hermes_cli/plugins_provenance.py` ← `def _is_link(path: Path) -> bool:`

Scripts in `~/.hermes/scripts`:

- `apply-local-patches.sh` — put this checkout's local fixes back after `hermes update`.
- `arch-watch.sh` — keep ~/.hermes/ARCHITECTURE.md true without anyone remembering.
- `calendar-add-events.py` — Add Chris's appointments to Calendar.app, idempotently.
- `camofox-account-probe.mjs` — no description line
- `camofox-headed-login.mjs` — no description line
- `camofox-library-fetch.mjs` — no description line
- `check-model-retired.sh` — is a model id fragment really gone from this machine?
- `check-tracks.py` — check-tracks.py — the check behind the track-numbering rule.
- `composio_drive.py` — Direct Composio MCP Google Drive bridge.
- `daily-call-report.py` — Daily call report → iMessage to Chris.
- `discord_orphan_scan.py` — Discord orphan watchdog — weekly scan of the DM channel for user messages
- `disk-guard.sh` — keep the Data volume off the floor.
- `drift-check` — Drift alarm — how far this Hermes stack has drifted from upstream.
- `fleet-drift-test.py` — fleet-drift-test — prove fleet-check can fail, and fail on the right thing.
- `fleet-idle.sh` — is any bot mid-turn? Exit 0 idle, 1 busy, 2 cannot look.
- `fleet_check.py` — fleet-check — the fleet's intent, diffed against the live machine.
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
- `notify-push.py` — Send one notification to Chris's phone through the Conduit relay.
- `notify.sh` — one short line to his phone, or a macOS banner if that path is down.
- `oas-book-nordic.py` — Book all Wed/Sun OAS Community Nordic (Mt Bachelor, with Transportation) dates
- `oas-nordic-sundays-calendar.py` — Add the 2027 booked OAS Nordic Sundays to Calendar.app (calendar 'Calendar').
- `peer-health.sh` — is the peer host alive? Speak only when the answer changes.
- `port-up` — is this port answering, on every address its service may bind?
- `post-update-land.sh` — land a restarted gateway on the new code WITHOUT cutting a
- `reclaim-state-db.sh` — One-shot reclaim: return state.db's free pages to the OS.
- `reembed-backfill.sh` — One-shot body for the "Finish the memory embedding backfill" cron job.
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
- `update-watch.sh` — run the post-update check the moment the install's version changes.
- `webui-stale-watchdog.sh` — webui-stale-watchdog.sh
- `weekly-maintenance.sh` — the weekly chores that ride on the memory-dream cron.

Helpers in `~/.hermes/bin`:

- `agy-run` — hand a self-contained brief to Google Antigravity (agy) and report back.
- `apply-local-patches` — apply-local-patches.sh — put this checkout's local fixes back after `hermes update`.
- `ask` — ask - ask ChatGPT or Gemini a question and read the answer.
- `bws` — no description line
- `canary` — canary: does the fleet *work*, not just listen.
- `chatgpt-door` — chatgpt-door - read the user's ChatGPT conversations from the command line.
- `ci-decide` — ci-decide - turn a real GitHub Actions failure into one routing decision.
- `ci-gate-install` — point every checkout of YOUR repos that has CI at its versioned .githooks.
- `ci-pre-push` — run a repo's own CI command in a throwaway git worktree before a push lands.
- `code-guard` — code-guard — flag code that hides a failure instead of reporting it.
- `code-guard-hook` — code-guard — the check itself, one copy; each repo's pre-commit stub runs it.
- `code-guard-hook-install` — code-guard-hook-install — put the code-guard pre-commit gate into every repo of ours.
- `code-guard-selftest` — code-guard-selftest — prove what code-guard flags, and what it must not.
- `cost-check` — cost-check — what the fleet spent, on what, and whether the token-saving levers work.
- `daily-digest` — daily-digest — one routine message a day, and only when something changed.
- `doctrine-gate` — doctrine-gate — fail when the doctrine files carry an AI tell.
- `drift-check` — drift-check — how far has this Hermes stack drifted from upstream?
- `fleet-check` — pick an interpreter that can read YAML, then run the checker.
- `fleet-idle-gate-check` — Does the update gate ask the right question before it restarts the gateway?
- `gemini-door` — gemini-door - read the user's Gemini app conversations from the command line.
- `gemini-page` — gemini-page - read the current Gemini web conversation from Safari.
- `gh-ci-triage` — gh-ci-triage - survey GitHub Actions across your repos and extract real error signatures.
- `gh-ci-watch` — the one door to the event-driven CI watcher.
- `gui-ready` — can this machine be driven through the GUI right now?
- `hermes-cleanup` — run one phase of the Hermes customization cleanup in Google
- `hermes-restart` — hermes-restart — restart Hermes services from a phone session, unattended.
- `hermes-voice-stt` — Hermes STT command provider: transcribe a voice note with whisper.cpp on Metal.
- `inline-comments` — inline-comments — turn a markdown artifact into a page he can comment on in place.
- `key-form` — key-form — paste a secret into a local web page; it lands in .env.
- `leak-scan` — what grew, what is unbounded, what leaked.
- `low-resource` — low-resource - shed load on purpose, and bring it back.
- `mac-banner` — the one place this machine posts a macOS banner.
- `model-rail` — model-rail — prove the fleet runs exactly one DeepSeek model id.
- `no-chat-timeout-guard` — keep every Hermes chat window from ever timing out or
- `paid-surface-check` — paid-surface-check: name the workstream briefs that carry no routing decision.
- `post-update-check` — run this right after `hermes update`. Exits non-zero and prints
- `prose-lint` — prose-lint — flag advertising-copy tells in a drafted reply.
- `prose-tells.json` — no description line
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
  - script: `weekly-maintenance.sh` · delivers to `inbox`
  - last run 2026-12-25T00:33 → ok
- **Hermes Mobile: kick gateway for the Webapp** — `once in 9m` (DISABLED; script only, no LLM)
  - script: `mobile-webapp-kick.sh` · delivers to `origin`
  - last run 2026-12-19T19:39 → ok
- **Hermes Mobile: point Tailscale at the Webapp** — `once in 13m` (DISABLED; script only, no LLM)
  - script: `mobile-webapp-finish.sh` · delivers to `origin`
  - last run 2026-12-19T19:43 → ok
- **Finish the memory embedding backfill** — `once in 24h`
  - script: `reembed-backfill.sh` · delivers to `inbox`
  - last run never → ?

### `bosgame-b1`

- **Tailscale login reminder (hermina)** — `once at 2026-12-23 14:00` (DISABLED)
  - script: `—` · delivers to `all`
  - last run 2026-12-23T14:01 → delivery_failed

### `daily-briefing`

- **Morning voice briefing** — `0 7 * * *`
  - script: `morning-brief.sh` · delivers to `bot-chat`
  - last run 2026-12-25T07:00 → ok

### `music`

- **Memory store — embedding key + vector coverage** — `0 8 * * 1` (script only, no LLM)
  - script: `gemini_drift.py` · delivers to `bot-chat:music`
  - last run 2026-12-21T08:01 → error

## Skills and plugins

- Root skills: 114
- `ai-study-research-and-tutoring`: 107
- `book-editor`: 108
- `bosgame-b1`: 112
- `daily-briefing`: 98
- `eberron-campaign`: 120
- `extremophilia-actual-play`: 118
- `machinery`: 62
- `music`: 113
- `ssdi`: 34
- `ttrpg`: 67
- Plugin directories: `camofox`, `conduit_push`, `google`, `hermes-mobile-app-connector`, `hermes-session-reset-policy`, `memory-dream-guard`, `memory_tencentdb`, `model-providers`, `qqbot`, `reply-comments`, `session-handoff`, `web-trafilatura`, `weixin`
- Desktop clients: Conduit 1.2.0
- Last recorded `hermes plugins check` (2026-12-25T05:59:38.136599+00:00): 13 plugin(s) checked, updates available then: `conduit_push`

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
- The memory layer is read from the plugin's own records, not from launchd: the store
  directories under `~/.memory-tencentdb` and each store's `.gateway-port` file. A
  twelfth profile appears in that section with no edit here, and a port that moves
  follows its record.
- If a probe fails, that line reads `unavailable` and the run still succeeds — the
  gap stays visible instead of silently freezing old values in place.
