---
name: self-hosted-web-services
description: "Self-hosted web services: venv, launchd, watchdog."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [self-hosted, searxng, foundry, launchd, services, venv]
    related_skills: [macos-launchd-services]
---

# Self-Hosted Web Services

Use when installing, running, or updating any self-hosted web service on the
user's Mac: SearXNG, Foundry VTT server, dashboards, LLM backends, etc. The
user rejects Docker and bloat; services go in their own venv + launchd +
watchdog cron. The agent owns upkeep ("You'll be in charge of keeping it
updated").

## Core pattern (order matters)

1. **Verify the package is the real thing BEFORE installing.** Check PyPI
   identity against the official project: `pip show <name>` (author, summary,
   home-page) and `curl -s pypi.org/pypi/<name>/json | jq .info`. The PyPI
   `searxng` package is an IMPOSTER (an unrelated MCP server by "danchev";
   the real SearXNG is git-only, never on PyPI). Squatted names are common —
   a 10-second metadata check beats an hour of debugging a wrong service.
2. **Isolated venv per service**, created from the Hermes venv python for
   version consistency: `~/.hermes/<svc>-venv`.
3. **Decide the version-tracking strategy BEFORE installing** — the update
   watchdog depends on it. Sources in order of preference: PyPI releases,
   git tags, GitHub releases API, origin/master HEAD. VERIFY the source
   actually returns versions (`gh api repos/X/Y/tags` and `/releases` can
   both return empty arrays for active projects that never tag — SearXNG is
   one). If nothing exists, track `git rev-parse origin/master` vs local.
4. **Production run:** the service's documented server (uwsgi for SearXNG),
   bind 127.0.0.1 unless remote access is required, generated secrets in a
   user-only config file (chmod 600), JSON/API format enabled if an agent
   consumes it.
5. **launchd persistence:** wrapper script sourcing `~/.hermes/.env`,
   KeepAlive + ThrottleInterval, logs to `~/.hermes/logs/`. Full pattern:
   see `macos-launchd-services` skill.
6. **Update watchdog:** weekly `no_agent` cron running a silent script —
   exit 0 with no output when current, print a report only on change, exit 1
   loudly when the post-update health check fails. Health check = curl the
   service's API after restart (retry a few times before declaring failure).

## Pitfalls

- **pip editable installs that import the package at build time fail with
  `ModuleNotFoundError` on first-party deps** (setup.py imports the package
  to read its version; the package imports its own deps at module load).
  Fix: `pip install -r requirements.txt` FIRST, then
  `pip install --no-build-isolation -e .` (build isolation re-runs setup.py
  in a clean env without those deps).
- **uwsgi + asyncio apps need `lazy-apps = true`.** Without it the app loads
  in the master and is forked to workers; the asyncio/httpx network layer
  breaks post-fork. Symptom: the dev server answers in <1s but the uwsgi
  workers' outbound calls all hang or time out. The official service
  template ships with this flag for a reason.
- **Config templates ship with insecure defaults** (e.g. `ultrasecretkey`,
  port 8888). Patch secret/port/bind BEFORE first run. The settings file
  often supports env overrides (`${SEARXNG_PORT}`) — prefer env in the
  wrapper script over editing files where supported.
- **NEVER serve files from iCloud-synced dirs (`~/Desktop`, `~/Documents`).**
  iCloud evicts idle files to "dataless" placeholders; reads then fail with
  EAGAIN ("Resource deadlock avoided") and the page dies mid-serve while
  local curl still returns 200. Detect with `ls -lO <file>` (flags show
  `compressed,dataless`). Serve from `~/Sites/<project>/` instead. Full
  diagnostic ladder in `references/lan-serving-and-icloud-dataless.md`.
- **Engine/upstream 403s and CAPTCHAs are normal noise** for scraping-based
  services (SearXNG engines, ddgs). Services handle them via suspensions;
  don't chase them as config bugs. Curate the engine list only if searches
  become unusably slow.
- **Plain `python -m http.server` wedges on one hung connection** (it's
  single-threaded). Tell: process still LISTENs (often days old, orphaned
  PPID 1) yet curl gets HTTP 000 / "Empty reply from server" (exit 52) on
  every address. Fix: `kill <pid>` in its OWN foreground call — NEVER bundle
  the kill with a `nohup ... &` restart (Hermes rejects the wrapper command,
  so the kill never runs and the fresh start then dies "Address already in
  use") — then start via `background=true` and curl-verify 200. Full recipe:
  `references/lan-serving-and-icloud-dataless.md`. NOTE: the user has twice
  declined launchd for this quiz server — manual restart is the accepted ops
  model for it.

## Foundry VTT

Foundry runs as a Node.js server on :30000, launched via the `.app` bundle
or directly with `node /Applications/FoundryVTT.app/Contents/Resources/app/main.js`. 

**Admin access recovery:** delete `<dataPath>/Config/admin.txt` and restart.
The file is a salted SHA-512 hash; no password lookup possible. Full
procedure in `references/foundry-vtt-password-recovery.md`.

**World password recovery:** delete the world's LevelDB users directory
(`Data/worlds/<id>/data/users/`) while Foundry is stopped. On next launch
Foundry recreates the Gamemaster account with no password.

**Restart discipline:** kill the old node process FIRST (`kill <pid>`), then
wait for the port to free (`lsof -i :30000 | grep LISTEN`) before starting
the new process. Starting too fast produces "already locked by another
process" errors. The lock is a file in the data directory; there's no
`--force` flag.

**License issues:** after a restart, check `Logs/error.*.log` for
"Software license verification failed." If the license key was already set
(verify in `Config/license.json`), the service may just need a second restart
after the admin password is configured.

## Support files

- `references/searxng-setup-2026-08.md` — full SearXNG build transcript:
  imposter story, venv+git install commands, settings.yml patches, uwsgi.ini,
  launchd plist, master-tracking update script, cron creation, health checks.
- `references/lan-serving-and-icloud-dataless.md` — LAN-served static pages:
  the iCloud "dataless" trap (symptom, `ls -lO` detection, fix), the
  phone-reachability ladder (netstat ESTABLISHED probe, server-log traceback,
  firewall/ARP checks), verification loops, and the browser_console
  click-through pattern for QA-ing interactive pages.
- `references/foundry-vtt-password-recovery.md` — Foundry VTT password
  recovery: admin.txt reset, world users LevelDB deletion, data-lock race
  on restart, and App Translocation pitfalls.
