# Install session 2026-08-05 — full diagnosis trail

Goal: self-hosted SearXNG as Hermes' primary search backend, keyless, no Docker, launchd-managed, with an agent-owned update watchdog.

## 1. The PyPI imposter

`pip install searxng` in a fresh venv succeeded but produced:
- `Version: 0.0.0.dev0`, `Author: D. Danchev`, summary "MCP server providing SearXNG-based web search functionality", URLs pointing at github.com/danchev/searXNG
- No `searx` module importable, no settings.yml template, no searxng-run binary

The real SearXNG (searxng/searxng) is NOT on PyPI under that name. Purging the imposter requires three places:
1. `pip uninstall -y searxng`
2. `pip cache remove "searxng*"` (wheel may be cached)
3. leftover dependency residue: the imposter required `mcp`, `mcp-types` — uninstall both (`pip uninstall -y mcp mcp-types`)

Verify: `pip show searxng` shows the official editable install; `grep -rl danchev` in site-packages is empty; no `mcp` console-script strays in venv bin.

## 2. Official install (git-based, venv)

```bash
git clone https://github.com/searxng/searxng.git ~/.hermes/searxng-src
# chicken-and-egg: setup.py imports searx at build time; searx/__init__.py imports msgspec
# → install requirements FIRST, then editable install with --no-build-isolation
~/.hermes/searxng-venv/bin/pip install -q -U -r ~/.hermes/searxng-src/requirements.txt
cd ~/.hermes/searxng-src && ~/.hermes/searxng-venv/bin/pip install -q --no-build-isolation -U -e .
```

`pip install -e .` WITHOUT `--no-build-isolation` fails with `ModuleNotFoundError: No module named 'msgspec'` even though msgspec is installed — build isolation runs setup.py in a clean env. The `-e .` without requirements first fails identically.

Version check: `python -c "from searx.version import VERSION_STRING; print(VERSION_STRING)"` → e.g. `2026.8.4+c63835bd2` (git describe).

## 3. The lazy-apps diagnosis (the interesting one)

Symptom: `curl http://127.0.0.1:8080/search?q=test&format=json` returned HTTP 000 with empty body after ~30–60s. Root page connected. `searxng-run` (dev server, port 8090) returned HTTP 200 in 0.7s with real results. Engine-level errors in the log (wikidata 403, engine timeouts) were red herrings — they appear in both modes.

Root cause: uwsgi without `lazy-apps` loads the app in the master, then FORKS workers. SearXNG's network layer (httpx/asyncio) doesn't survive the fork — worker engine requests hang/time out, the search never completes, harakiri kills the worker, connection resets.

Fix (matches the official SearXNG uwsgi template):
```ini
[uwsgi]
master = true
lazy-apps = true
processes = 2
threads = 4
```

After fix: HTTP 200 in ~2s with results. Diagnostic signature to remember: **dev server works, uwsgi hangs → fork/asyncio → lazy-apps**.

## 4. settings.yml patches (template ships with defaults)

- `server.port: 8888` → `8080`
- `server.secret_key: "ultrasecretkey"` → generated `python3 -c "import secrets; print(secrets.token_hex(32))"`
- `search.formats:` add `- json` (default is html only — the agent needs JSON)
- `server.bind_address: "127.0.0.1"` already correct; `limiter: false`, `public_instance: false` correct for a localhost single-consumer instance

## 5. Version tracking reality

- GitHub API: `repos/searxng/searxng/tags` → `[]`; `releases` → `[]` (no tags, no releases, ever)
- PyPI `info.version` → `0.0.0.dev0` (dev builds only)
- Therefore the update watchdog compares git SHAs: `git fetch origin` → compare `git rev-parse --short HEAD` vs `origin/master` → if different: `git pull --ff-only`, re-run editable install, `launchctl kickstart -k`, health-check the JSON endpoint (retry loop, fail loudly with exit 1 if the update broke the service). Silent when in sync (no_agent cron, stdout = message).

## 6. launchd notes

- plist `com.hermes.searxng`: ProgramArguments = `/bin/bash ~/.hermes/scripts/start-searxng.sh`; KeepAlive true; ThrottleInterval 10; logs to `~/.hermes/logs/searxng.*`.
- Wrapper sources `~/.hermes/.env` (set -o allexport), sets `SEARXNG_SETTINGS_PATH`, `exec`s uwsgi with the ini.
- `LastExitStatus = 256` after killing a copy is a stale record — check PID and port, not just the status.
- uwsgi spawns master + N workers + an `http` router process — all listening on 127.0.0.1:8080; that's normal.

## 7. Hermes resolver facts discovered

`tools/web_tools.py` `_get_backend()`: a configured+registered backend is used unconditionally (no availability probe at resolve time). `web.search_backend` overrides `web.backend` per capability. Auto-detect candidate list checks `SEARXNG_URL` env before `brave-free`/`ddgs`. Net: no runtime failover — keepalive is the resilience story.
