---
name: searxng-selfhosting
description: "SearXNG self-hosting: install, run, update, debug instance."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [searxng, web-search, self-hosted, launchd, uwsgi]
---

# SearXNG Self-Hosting (macOS, no Docker)

Chris runs a self-hosted SearXNG instance as the primary web-search backend for Hermes. The agent OWNS upkeep (install, launchd service, weekly update cron). This skill is the operating manual.

## Trigger conditions

- SearXNG is down, slow, or returning empty results
- A `hermes update` or upstream change broke the search stack
- The weekly update watchdog (cron job `f5070366d69c`, `searxng-update.sh`) reports a failure
- Re-installing or moving the instance

## Architecture map (all paths are real)

- Source checkout: `~/.hermes/searxng-src` (git clone of github.com/searxng/searxng)
- venv: `~/.hermes/searxng-venv` (Python 3.11, editable install `pip install -e .`)
- Settings: `~/.hermes/searxng/settings.yml` (secret_key, port 8080, formats html+json, bind 127.0.0.1)
- uWSGI config: `~/.hermes/searxng/uwsgi.ini`
- launchd: `com.hermes.searxng` → wrapper `~/.hermes/scripts/start-searxng.sh` (sources `~/.hermes/.env`, sets SEARXNG_SETTINGS_PATH, execs uwsgi)
- Logs: `~/.hermes/logs/searxng.{log,error.log}`
- Hermes wiring: `SEARXNG_URL=http://127.0.0.1:8080` in `~/.hermes/.env`; `web.search_backend: searxng`; `web.backend: ddgs` (shared fallback); `web.extract_backend: trafilatura`
- Update watchdog: `~/.hermes/scripts/searxng-update.sh`, cron `30 9 * * 1`, no_agent, silent when current

## CRITICAL PITFALLS (learned the hard way)

1. **NEVER `pip install searxng`.** The PyPI package `searxng` is an IMPOSTER — an unrelated MCP server by "D. Danchev" (github.com/danchev/searXNG) squatting the name. Official SearXNG is git-only. Verify identity before installing anything named searx: check `pip show` author/homepage; official install is `git clone https://github.com/searxng/searxng.git`. If the imposter ever lands, purge package + `pip cache remove searxng*` + its leftover deps (`mcp`, `mcp-types`).
2. **Install order matters:** `pip install -r requirements.txt` FIRST, then `pip install --no-build-isolation -e .`. setup.py imports the package at build time, and the package imports `msgspec` at module load — build isolation creates a clean env without deps → `ModuleNotFoundError: msgspec`. `--no-build-isolation` makes setup.py run in the venv where deps exist.
3. **uWSGI MUST have `lazy-apps = true`.** Without it the app loads in the master and workers inherit broken asyncio/httpx state after fork: engine requests time out, searches hang, curl gets empty responses (HTTP 000 / connection reset at harakiri). Dev server (`searxng-run`) works fine — that asymmetry is the diagnostic signature.
4. **No tags, no releases, no PyPI versions.** The repo has zero git tags and zero GitHub releases; PyPI shows `0.0.0.dev0`. Version tracking MUST be git-based: compare local HEAD vs `origin/master`. The watchdog does exactly this.
5. **Engine noise is normal.** Scraping engines (wikidata 403, startpage CAPTCHA, ddg CAPTCHA, engine timeouts) appear in the error log constantly. Not a service failure — searxng suspends engines individually. Only act when the JSON endpoint itself fails or results collapse.

## Quick diagnostics

```bash
launchctl list com.hermes.searxng          # PID + LastExitStatus (256 = stale record, check PID)
lsof -nP -i :8080                          # uwsgi master + workers listening
curl -s -m 45 "http://127.0.0.1:8080/search?q=test&format=json" | python3 -m json.tool | head
tail -20 ~/.hermes/logs/searxng.error.log
```

Expected: HTTP 200 in 1–4s, JSON with `results`. `HTTP 000` + empty body = app-level hang (check lazy-apps, or uwsgi alive). Restart: `launchctl kickstart -k gui/$(id -u)/com.hermes.searxng` (after editing plist: unload/load).

## Manual update (when watchdog fails or you want it now)

```bash
cd ~/.hermes/searxng-src
git fetch origin && git pull --ff-only origin master
~/.hermes/searxng-venv/bin/pip install -q --no-build-isolation -U -e .
launchctl kickstart -k gui/$(id -u)/com.hermes.searxng
sleep 8 && curl -s -m 45 "http://127.0.0.1:8080/search?q=healthcheck&format=json" | grep -q '"results"'
```

## Hermes-side facts

- Provider id `searxng`, needs only `SEARXNG_URL` (config-aware env; reads `~/.hermes/.env` via wrapper, or process env).
- Registration happens at session start: after config changes, tools appear in NEW sessions only.
- **No runtime failover:** `web.search_backend` is a strict per-capability override — if SearXNG is down, web_search errors (it does NOT auto-fall to ddgs). Downtime protection = launchd KeepAlive, not provider switching. `web.backend: ddgs` only covers tools that don't specify a capability backend.
- Plugin verification without restarting a session: `cd ~/.hermes/hermes-agent && ./venv/bin/python -c "from hermes_cli.plugins import _ensure_plugins_discovered; _ensure_plugins_discovered(); from agent.web_search_registry import get_provider; p=get_provider('searxng'); print(p.name, p.is_available())"`

## Files

- `references/session-2026-08-05.md` — full install session: imposter discovery, lazy-apps diagnosis (dev-server vs uwsgi asymmetry), settings patches, launchd load.
