# SearXNG install recipe (macOS, venv, no Docker) — verified 2026-08-05

Exact working sequence. Repo: `~/.hermes/searxng-src` (editable install),
venv: `~/.hermes/searxng-venv` (Python 3.11 from the hermes venv binary),
config: `~/.hermes/searxng/`, service: launchd `com.hermes.searxng` :8080.

## 1. Venv + official source (NOT PyPI — see imposter warning in SKILL.md)

```bash
V=~/.hermes/searxng-venv
/Users/chriscoon/.hermes/hermes-agent/venv/bin/python -m venv "$V"
$V/bin/pip install -q -U pip setuptools wheel pyyaml
git clone -q https://github.com/searxng/searxng.git ~/.hermes/searxng-src
cd ~/.hermes/searxng-src
$V/bin/pip install -q -U -r requirements.txt      # deps FIRST (build imports the package)
$V/bin/pip install -q --no-build-isolation -U -e .  # build isolation re-runs setup.py without deps
$V/bin/searxng-run --version   # verify; expect an ERROR about secret_key = it's alive
```

## 2. settings.yml (`~/.hermes/searxng/settings.yml`, copied from `searxng-src/searx/settings.yml`)

- `server.secret_key`: `python3 -c "import secrets; print(secrets.token_hex(32))"`
- `server.port: 8080` (template default 8888)
- `server.bind_address: "127.0.0.1"` (already the default — keep)
- `search.formats:` add `- json` (template ships html only; Hermes needs JSON)
- `limiter: false`, `public_instance: false` (localhost single consumer — document why)

## 3. uwsgi.ini (`~/.hermes/searxng/uwsgi.ini`) — lazy-apps is THE critical line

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
lazy-apps = true        # without this: workers fork with broken asyncio network → all engines timeout
processes = 2
threads = 4
harakiri = 60
max-requests = 1000
die-on-term = true
disable-logging = true
```

## 4. launchd (wrapper sources .env; no secrets in plist)

- `~/.hermes/scripts/start-searxng.sh`: source `~/.hermes/.env`, export `SEARXNG_SETTINGS_PATH=~/.hermes/searxng/settings.yml`, `exec $V/bin/uwsgi --ini ~/.hermes/searxng/uwsgi.ini`
- `~/Library/LaunchAgents/com.hermes.searxng.plist`: bash wrapper, RunAtLoad, KeepAlive, ThrottleInterval 10, logs to `~/.hermes/logs/searxng.{log,error.log}`
- `plutil -lint` → `launchctl load` → `launchctl list com.hermes.searxng` (PID present, OnDemand=false)

## 5. Verify

```bash
curl 'http://127.0.0.1:8080/search?q=foundry+vtt&format=json'   # expect "results" <5s
```
First requests after startup can be slow (engine init); give it a few seconds.

## 6. Hermes wiring (next session takes effect)

- `~/.hermes/.env`: `SEARXNG_URL=http://127.0.0.1:8080`
- `hermes config set web.search_backend searxng` (keep `web.backend=ddgs` as shared fallback)
- Mid-session verification idiom: see SKILL.md ("Verification idiom") — registry simulation.

## 7. Update watchdog (no tags/releases upstream → master-SHA tracking)

`~/.hermes/scripts/searxng-update.sh`: `git fetch origin` in `~/.hermes/searxng-src`;
if HEAD != origin/master → `git pull --ff-only`, `pip install --no-build-isolation -U -e .`,
`launchctl kickstart -k gui/$(id -u)/com.hermes.searxng`, health-check curl (retry 5×3s),
report updated SHA pair or exit 1. Silent when current (watchdog pattern).
Cron: weekly Mon 09:30, no_agent=true, script name relative to `~/.hermes/scripts/`.

## Pitfall: search hangs → diagnose app vs deployment

Symptom: app serves root but `/search` never returns (HTTP 000, empty body).
Isolate: run `SEARXNG_SETTINGS_PATH=... SEARXNG_PORT=8090 $V/bin/searxng-run` —
if dev server answers <1s, the problem is the uwsgi layer (lazy-apps), not SearXNG.
