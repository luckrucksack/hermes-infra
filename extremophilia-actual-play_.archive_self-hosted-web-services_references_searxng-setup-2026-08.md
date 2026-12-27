# SearXNG build — 2026-08-05 (working reference)

Self-hosted metasearch on macOS, no Docker. Verified end-to-end: JSON search
returns real results in ~2s on `http://127.0.0.1:8080`.

## The imposter trap (why verify first)

`pip install searxng` from PyPI installs an UNRELATED package: "MCP server
providing SearXNG-based web search" by D. Danchev (github.com/danchev/searXNG),
version `0.0.0.dev0`. The real SearXNG (github.com/searxng/searxng) is NEVER
published to PyPI. Detection in seconds: `pip show searxng` (summary/author)
or PyPI JSON (`info.summary`, `info.project_urls`).

Full purge of the imposter: `pip uninstall -y searxng` + its residue deps
(`mcp`, `mcp-types`) + `pip cache remove "searxng*"` + verify
`grep -rl danchev site-packages` is empty.

## Official install (git + venv)

```bash
# venv from the hermes python for consistency
/Users/chriscoon/.hermes/hermes-agent/venv/bin/python -m venv ~/.hermes/searxng-venv
git clone https://github.com/searxng/searxng.git ~/.hermes/searxng-src
# deps FIRST — setup.py imports the package, which imports msgspec at load:
~/.hermes/searxng-venv/bin/pip install -U -r ~/.hermes/searxng-src/requirements.txt
# then editable, NO build isolation (isolation re-runs setup.py in a clean env):
~/.hermes/searxng-venv/bin/pip install --no-build-isolation -U -e ~/.hermes/searxng-src
```

Verify: `searxng-run --version`; `python -c "from searx.version import VERSION_STRING"`.
Fresh master is versioned like `2026.8.4+c63835bd2` (git describe).

## Config — ~/.hermes/searxng/settings.yml

Copy the template (`cp ~/.hermes/searxng-src/searx/settings.yml`), then patch:

- `server.port: 8080` (template default 8888)
- `server.bind_address: "127.0.0.1"` (already localhost in template)
- `server.secret_key: "<python3 -c 'import secrets; print(secrets.token_hex(32))'>"`
- `search.formats:` add `- json` (template ships html only — required for the
  Hermes provider's `/search?format=json`)

Notes: limiter off for a single localhost consumer; `public_instance: false`
default is correct; engine 403/CAPTCHA noise (wikidata, startpage, ddg) is
normal — searxng suspends engines and lists them under `unresponsive_engines`
in the JSON. Do not chase.

## uwsgi — the lazy-apps trap

`~/.hermes/searxng/uwsgi.ini` (minimal, localhost):

```ini
[uwsgi]
uid = chriscoon
gid = staff
chdir = /Users/chriscoon/.hermes/searxng-src
venv = /Users/chriscoon/.hermes/searxng-venv
module = searx.webapp
callable = application
http = 127.0.0.1:8080
master = true
lazy-apps = true        ; REQUIRED — fork+asyncio breaks the network layer
processes = 2
threads = 4
harakiri = 60
max-requests = 1000
die-on-term = true
disable-logging = true
```

Symptom without lazy-apps: dev server (`searxng-run`) answers in <1s, but
under uwsgi every engine call times out/hangs (workers inherit a broken
asyncio/httpx state from the master). The official template includes
`lazy-apps` for exactly this.

## launchd

- Wrapper `~/.hermes/scripts/start-searxng.sh`: source `~/.hermes/.env`,
  export `SEARXNG_SETTINGS_PATH=$HOME/.hermes/searxng/settings.yml`, exec
  `~/.hermes/searxng-venv/bin/uwsgi --ini ~/.hermes/searxng/uwsgi.ini`.
- Plist `~/Library/LaunchAgents/com.hermes.searxng.plist`: ProgramArguments =
  `/bin/bash wrapper`, RunAtLoad, KeepAlive, ThrottleInterval 10, logs to
  `~/.hermes/logs/searxng.{log,error.log}`.
- Load: `launchctl load`, verify `launchctl list com.hermes.searxng` has a PID
  and `lsof -nP -i :8080` shows the listener.

## Health check

```bash
curl -s -m 45 "http://127.0.0.1:8080/search?q=test&format=json" | python3 -c 'import sys,json; print(len(json.load(sys.stdin)["results"]))'
```

Expect HTTP 200 in ~2s with results. First query after restart is slowest
(engine init).

## Update watchdog (no release tags!)

`gh api repos/searxng/searxng/tags` AND `/releases` both return EMPTY arrays —
the project never tags. Track origin/master:

`~/.hermes/scripts/searxng-update.sh`:
1. `git -C ~/.hermes/searxng-src fetch -q origin`
2. compare `git rev-parse --short HEAD` vs `origin/master`; exit 0 silently if equal
3. else: `git pull --ff-only`, `pip install --no-build-isolation -U -e .`,
   `launchctl kickstart -k gui/$(id -u)/com.hermes.searxng`
4. health-check loop (5 × sleep 3, curl JSON) — report success line, or exit 1
   loudly on failure

Cron: `cronjob create` → no_agent=true, script=`searxng-update.sh` (relative
to ~/.hermes/scripts/), schedule `30 9 * * 1` (weekly Monday), deliver origin.

## Hermes wiring

- `~/.hermes/.env`: `SEARXNG_URL=http://127.0.0.1:8080`
- config.yaml: `web.search_backend: searxng` (per-capability), `web.backend:
  ddgs` (shared fallback), `web.extract_backend: trafilatura`.
- NO runtime failover: `search_backend` is a strict override; if searxng is
  down the tool errors (launchd KeepAlive covers the gap). Config takes
  effect in new sessions only.
- Verify registration: `_ensure_plugins_discovered()` then
  `get_provider('searxng')` → `SearXNGWebSearchProvider`, `is_available()`
  True when SEARXNG_URL set.
