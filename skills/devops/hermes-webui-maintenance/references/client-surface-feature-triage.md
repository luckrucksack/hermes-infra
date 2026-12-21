# Client-surface feature triage (Hermex ↔ Hermes desktop ↔ hermes-webui)

Answers "is this feature supposed to be here, and would an update deliver it?" for any surface of the user's Hermes stack. Load when a tab, pane, or button is missing in one client but present in another, or when he asks whether an app needs updating.

## The surfaces

- **hermes-webui (server)** — `~/hermes-webui`, upstream `nesquena/hermes-webui`, launchd `ai.hermes.webui` on :8787 over Tailscale. Serves the browser UI and the API every other client talks to: sessions, projects, workspaces, kanban boards, cron views, terminal.
- **Hermex (iPhone)** — third-party native SwiftUI client, `github.com/uzairansaruzi/hermex` (App Store id 6767006319). Talks to the self-hosted webui server; its Bots feature, when present, uses a direct Hermes-agent connection instead (see its `HERMES_AGENT_TESTED_SHA`).
- **Hermes desktop** — `~/.hermes/hermes-agent/apps/desktop` → `release/mac-arm64/Hermes.app`. Home of Bot Mode (`src/plugins/hermes-bots/`) and other desktop-only panes. Separate build artifact from the CLI/agent.

Name the surface explicitly when answering — the user distinguishes them, and "Hermex" means the phone app only.

## Which layer owns a feature

- **Projects** — server-side session filing. Endpoints `/api/projects`, `/api/projects/create|rename|delete` in `api/routes.py`; clients render it as a sidebar section (Hermex and the desktop sidebar both label it "Projects"). Client-side visibility toggles hide the section; they never change the server data.
  - Creating one from the shell is a cookie-auth API call (never bearer): `POST /api/auth/login {"password": <HERMES_WEBUI_PASSWORD from ~/.hermes/.env>}`, then `POST /api/projects/create {"name": ..., "color": "#RRGGBB", "profile": "<profile id>"}` with a cookie jar.
  - Projects are PROFILE-SCOPED (the `profile` field; omitted = the active profile). Rename/delete only succeed for the owning profile, and other profiles see it merely as `other_profile_count` — an empty Projects section usually means "no project exists for THIS profile yet", not a broken UI. A project is a filing label: sessions join it by assignment, so creating one does not move any session.
- **Bot Mode / Bots** — a DESKTOP plugin over Hermes profiles: one row per profile, avatar/title from `ui_meta['hermes-bots']`, roster resolved through the `profiles.list` host request. The webui has no bots API and no pane; never promise a browser-side Bots tab.
- **Kanban** — server-owned task board (`~/.hermes/kanban.db`; API in `api/kanban_bridge.py`). Rendered by the webui panel AND natively by Hermex (`HermesMobile/Features/Kanban/`, `Networking/APIClient+Kanban.swift`, `Networking/KanbanEventStreamClient.swift`; shipped in v1.5). Its contract lives in the app repo at `docs/agents/kanban.md` — read it before touching kanban on either side.
  - Hermex opens with a fixed non-mutating handshake, in order: `GET /api/kanban/config` → `/api/kanban/boards` → `/api/kanban/board?board=<server-current-slug>`. All three must 200 or the app shows Kanban unavailable (navigation entry stays visible). `config` carries columns, assignees, defaults, `read_only`; every upstream wire-model field is optional and unknown fields are ignored — absence degrades a capability, it does not crash.
  - Verify from the shell (cookie auth, never bearer): login via `HERMES_WEBUI_PASSWORD` (`~/.hermes/.env`), then replay the three GETs plus `/api/kanban/stats`, `/assignees`, `/events/stream`. Normalize response field names — they differ by endpoint (`.../boards` returns `{boards: [{slug, name, ...}]}`; `/api/kanban/board` returns columns; `/api/kanban/stats` returns `{by_status: {...}}`).
  - Applied tested-pin check: `pin=$(cat UPSTREAM_TESTED_SHA)` (Hermex repo root); `git -C ~/hermes-webui merge-base --is-ancestor $pin HEAD` — true means the local server contains the pinned baseline, so kanban compat is not the problem and a webui update changes nothing for this feature.
- **Sessions, compression, cron views** — server-owned; see the parent skill's sections.

## Prove presence or absence before claiming either

Grep both server trees, not just the UI:

```bash
git -C ~/hermes-webui fetch origin --quiet
git grep -n -i -E "\bbots?\b" origin/master -- static/ api/     # UI + API surface
git -C ~/hermes-webui rev-list --left-right --count HEAD...origin/master
```

For a client repo you rarely need a full clone — the tree API lists feature directories:

```bash
curl -s "https://api.github.com/repos/<owner>/<repo>/git/trees/HEAD?recursive=1" \
  | python3 -c "import sys,json;[print(t['path']) for t in json.load(sys.stdin)['tree'] if 'bots' in t['path'].lower()]"
```

## Date a feature against releases (is it in the store build?)

```bash
git clone --depth 60 https://github.com/<owner>/<repo> /tmp/<repo> && cd /tmp/<repo>
git describe --tags                    # v1.6.0-35-g<sha> = 35 commits PAST the last release → not shipped
git log --diff-filter=A --format='%h %ci %s' -- path/To/Feature     # when the feature first landed
curl -s "https://api.github.com/repos/<owner>/<repo>/releases/latest" \
  | python3 -c "import sys,json;d=json.load(sys.stdin);print(d['tag_name'],d['published_at'])"
```

Check the store listing too — browser UA, the page carries a version string:

```bash
curl -s -A "Mozilla/5.0" "https://apps.apple.com/us/app/<slug>/id<appid>" | grep -o -E "Version [0-9]+\.[0-9]+(\.[0-9]+)?"
```

Verdict shape: feature on `main` but past every release tag → "no shipped build has it; updating from the store will not add it".

A client's build version cannot be read off the server: `hermes-webui.log` records `{ts, remote, method, path, status, ms}` and no user-agent, so "which build is he running?" is answered from the client side (App Store page, repo tags, the app's own settings) — not by log archaeology.

## Tested-pin files (empty "am I behind?" of meaning)

- Hermex carries `UPSTREAM_TESTED_SHA` (the hermes-webui commit) and `HERMES_AGENT_TESTED_SHA` (the agent commit plus the release string its `/api/status` must report). Its README warns that newer OR older server versions may break individual features, and that it decodes tolerantly.
- Evaluate drift directionally:

```bash
git -C ~/hermes-webui merge-base --is-ancestor "$(cat /tmp/<client>/UPSTREAM_TESTED_SHA)" origin/master && echo "pin is upstream history"
git -C ~/hermes-webui rev-list --count HEAD.."$(cat /tmp/<client>/UPSTREAM_TESTED_SHA)"   # 0 = HEAD already contains the pinned baseline
```

- `0` commits between HEAD and the pin, with the pin an ancestor of HEAD, means the running server is at or AHEAD of the tested baseline. A large count behind origin/master is then a hygiene question, not a compatibility one — say that instead of recommending an update for the app's sake.

## Desktop-side staleness (missing pane)

```bash
ps -p <desktop-pid> -o lstart=,etime=        # when the running app launched
ls -la ~/.hermes/hermes-agent/apps/desktop/release/mac-arm64/Hermes.app/Contents/Resources/   # build mtime
grep -rl "hermes-bots" <app>/Contents/Resources/app.asar.unpacked/dist/assets/ 2>/dev/null     # does THIS build carry the plugin
```

Process older than the build → the window predates the feature; quit/reopen loads it. Nothing on disk is broken and no config change conjures the pane. Ask before quitting his app — he may be mid-turn in it.

## Orientation before investigation

When a question names a piece of his stack, load identity facts FIRST: `~/.hermes/memories/MEMORY.md`, the governing skill, then `tail` of `agent.log` / `gateway.log` / `hermes-webui.log`. A standing component re-derived from scratch (web search, filesystem hunt) reads to him as the agent not knowing its own setup — he will stop the session to say so.

## Answer shape (what the user is actually asking)

- **"Can I see X on my phone?" is a presence question across layers, not a build request.** A client shows only what its build ships AND what the server exposes. Name the layer before calling anything a bug.
- **"Does X need updating?" gets a per-layer answer** — phone-app build, client repo, server repo, agent install — and say plainly when an update would change nothing he asked about.
- **Kanban entry point in Hermex**: Sessions list → "Kanban" sidebar button (columns icon). Never infer "the app lacks feature X" from Hermex's README feature list or its issues — the README lags the shipped app; check the app repo's `Features/` tree + release notes (feature dirs via the `git trees` API; release notes name what each version added).
- **Verify server compatibility with the app's documented handshake (cookie-auth) before blaming anything.**

## Reading the webui DOM when the accessibility tree omits a panel

When `browser_snapshot` fails to show visible sidebar elements (session list collapsed or omitted from the accessibility tree), query the DOM directly via `browser_console`. The accessibility tree compresses/summarizes the page and may skip scrollable sidebars. Use `document.querySelectorAll('[class*="session-item"]')` to enumerate items, or `getBoundingClientRect()` on candidate buttons to distinguish visible-from-offscreen (positive rect coordinates vs `0,0-0,0`). This is faster than looping through navigation clicks trying to re-open a collapsed panel.
