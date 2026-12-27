---
name: web-research-stack
description: "Use when operating Hermes web search backends (SearXNG)."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [web, search, searxng, trafilatura, ddgs, self-hosted, hermes-config]
    related_skills: [macos-launchd-services, hermes-maintenance]
---

# Web Research Stack (keyless search + extraction for Hermes)

## Triggers

- Setting up or fixing `web_search` / `web_extract` backends
- Installing, updating, or debugging SearXNG
- Verifying provider availability or why tools are missing
- Choosing between search/extraction providers

## The landscape (verified 2026-08)

- **Search backends**
  - `ddgs` — keyless DuckDuckGo scraper, bundled plugin; needs `pip install ddgs` in the Hermes venv. Rate-limited by DDG; the zero-setup default.
  - `searxng` — self-hosted metasearch engine (AGPL-3.0, 35k stars, aggregates up to 274 upstream services). The resilient keyless option: multi-engine failover, no accounts, JSON API. Bundled Hermes plugin needs only `SEARXNG_URL`.
  - `brave-free` — **the name is a lie**: Brave's Data-for-Search API is paid (USD $5 per 1,000 requests; the "$5 free monthly credit" trial requires a credit card at signup). The bundled plugin.yaml still claims a free tier ("2k queries/month") — NEVER trust bundled manifests; verify the vendor's live pricing page. (Docs fix: upstream PR #79764.)
  - `tavily` / `exa` / `parallel` / `firecrawl` — commercial APIs, keys required, credit trials only.
- **Extraction backends**
  - `trafilatura` (GPL-3.0) — keyless boilerplate-removal library (the technology behind Reader Mode); the open-source answer to paid extraction APIs. Custom Hermes plugin lives at `plugins/web/trafilatura/` (plugin.yaml + provider.py, `kind: backend`, `provides_web_providers: [trafilatura]`). Untracked in the git-installed repo — survives `hermes update`, but re-verify after every update.
  - `firecrawl` / `tavily` / `exa` — paid.

## Backend selection semantics (tools/web_tools.py)

- `web.search_backend` = strict per-capability override. A configured + registered backend is used as-is: **no runtime failover** — if SearXNG is down, `web_search` errors rather than falling back. Errors propagate to the agent; launchd KeepAlive is the resilience layer.
- `web.backend` = shared fallback. Auto-detect only runs when neither key is set (checks env: SEARXNG_URL → BRAVE_SEARCH_API_KEY → ddgs importable).
- Recommended keyless config: `search_backend=searxng`, `backend=ddgs`, `extract_backend=trafilatura`.
- Registration happens at session start — config changes apply to NEW sessions only. Verify mid-session via the registry: from the repo, `_ensure_plugins_discovered()` then `get_provider(name)` + `is_available()`.

## CRITICAL pitfall: verify package identity before installing

`pip install searxng` installs an **unrelated package**: "searXNG" by D. Danchev (github.com/danchev/searXNG) — an MCP server squatting the name, version `0.0.0.dev0`. The official SearXNG (searxng/searxng) is NOT on PyPI — git or Docker only.

Verification ritual before building infra on a pip package: `pip show <pkg>` (author/homepage/summary), cross-check the project's GitHub org, confirm version/tag scheme makes sense. PyPI summary "MCP server providing..." + dev0 version + unknown author = imposter.

If the imposter got installed: `pip uninstall -y <pkg>`; check its `Requires` (this one dragged in `mcp`, `mcp-types`) and uninstall those; `pip cache remove "<pkg>*"` — the cached wheel can resurrect it on a future install.

## SearXNG self-hosted install (macOS, no Docker)

1. Venv: `<hermes-venv-python> -m venv ~/.hermes/searxng-venv`
2. Clone official: `git clone https://github.com/searxng/searxng.git ~/.hermes/searxng-src`
3. **Deps FIRST** — chicken-and-egg: setup.py imports the package to read its version, and `searx/__init__.py` imports `msgspec` at module load; pip's isolated build env lacks it. Run `pip install -U -r requirements.txt`, THEN `pip install -U -e . --no-build-isolation`. (Plain `-e .` fails with ModuleNotFoundError: msgspec.)
4. settings.yml: copy `searx/settings.yml` from the repo → `~/.hermes/searxng/`; set `secret_key` (`secrets.token_hex(32)`), `server.port: 8080`, `bind_address: 127.0.0.1` (already default), and **add `json` to `search.formats`** (html only by default — without it, `/search?format=json` returns HTML/empty).
5. uwsgi.ini — **CRITICAL: `lazy-apps = true`**. Without it the app loads in the uwsgi master and workers inherit broken asyncio/network state after fork: every engine times out, searches hang, connections reset at harakiri. Signature: dev server (`searxng-run`) answers in <1s while uwsgi hangs. Template: `templates/searxng-uwsgi.ini`.
6. launchd: wrapper script sourcing `~/.hermes/.env` + `SEARXNG_SETTINGS_PATH`, `exec uwsgi --ini ...`; plist `com.hermes.searxng`, KeepAlive, ThrottleInterval 10, logs to `~/.hermes/logs/searxng.{log,error.log}` (see macos-launchd-services skill).
7. Verify: `curl 'http://127.0.0.1:8080/search?q=test&format=json'` → JSON with results in ~2s. Engine-level 403/CAPTCHA errors in the log (wikidata, startpage, ddg) are normal noise — engines get individually suspended, results still return, JSON reports `unresponsive_engines`.
8. Hermes wiring: `SEARXNG_URL=http://127.0.0.1:8080` in `~/.hermes/.env`; `hermes config set web.search_backend searxng` (keep `web.backend` as ddgs).

## Keeping SearXNG updated — no release tags!

`searxng/searxng` has **no git tags and no GitHub releases** (both APIs return empty arrays) — version tracking must be master-based. Watchdog pattern (`templates/searxng-update.sh`): `git fetch` → compare HEAD vs origin/master → if differ: `pull --ff-only`, `pip install -e . --no-build-isolation`, `launchctl kickstart -k`, health-check the JSON endpoint with a retry loop, report the update; silent when current; **exit 1 if health fails** (cron alerts loudly). Wire as a cron job with `no_agent=true` and the script filename RELATIVE to `~/.hermes/scripts/` (absolute paths are rejected by the cron tool).

## Pitfalls

- First `searxng-run --version` prints "server.secret_key is not changed" — expected until a real secret is set.
- uwsgi `uid`/`gid` must be real user/group names or omitted.
- launchd shows stale `LastExitStatus` after manual kills — `launchctl kickstart -k gui/$(id -u)/<label>` forces a fresh start.
- Slow searches: default settings enable ~270 engines. Confirm with the `&engines=google,bing,duckduckgo` query param before curating (engine list curation via `use_default_settings: true` + explicit `disabled` entries) — if `lazy-apps` is set, engine count is usually not the problem.
- After `hermes update`: re-verify the searxng venv still imports and the trafilatura plugin still registers (git-installed repo + untracked plugin dirs).

## Support files

- `templates/searxng-uwsgi.ini` — known-good uwsgi config (lazy-apps included)
- `templates/searxng-update.sh` — master-tracking updater with health-checked restart (silent when current)
