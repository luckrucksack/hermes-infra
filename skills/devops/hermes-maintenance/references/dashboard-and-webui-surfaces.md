# Dashboard vs WebUI: endpoints, Tailscale, credentials, 8787 collision

Two servers, easy to confuse. Establish which one the user means before answering any
"what's the URL" / "it's offline" question.

## Dashboard vs WebUI: endpoints, Tailscale address, credentials

Two servers, easy to confuse — establish which one the user means before answering a
"what's the URL" question:

- **Hermex (the iPhone app)** talks to **hermes-webui** on **8787**.
- **"The Hermes dashboard"** is `hermes dashboard` (launchd `ai.hermes.dashboard`,
  `--host 0.0.0.0 --port 9119` on this install). It serves the admin/dashboard UI and
  has nothing to do with Hermex.

Resolve both from the live system, never from memory or a plist's intent:

```bash
lsof -nP -iTCP -sTCP:LISTEN | awk 'NR>1{print $1,$2,$9}' | sort -u -k3
ps -o pid,command= -p <pid>        # the real --host/--port this process launched with
```

Over Tailscale the 100.x address works from any tailnet device; the MagicDNS name is an
alternative spelling of the SAME host, not a second service.

```bash
tailscale ip -4                     # 100.x.y.z
tailscale status                    # peer list — confirms the iPhone is actually up
tailscale status --json | python3 -c "import json,sys;d=json.load(sys.stdin);s=d['Self'];print(s['DNSName'],d['MagicDNSSuffix'])"
```

Answer shape on mobile: the bare `http://100.x.y.z:<port>` on its own line, nothing wrapped
around it — the phone copies whole messages, so a URL buried mid-paragraph means retyping it
by hand. Keep the two surfaces in separate sentences so the user never plugs 9119 into Hermex
or 8787 into the dashboard.

### Dashboard credentials: the running process env beats config.yaml

`dashboard.basic_auth.password_hash: ''` in config.yaml does NOT mean login is off.
`plugins/dashboard_auth/basic/_settings()` resolves `HERMES_DASHBOARD_BASIC_AUTH_USERNAME`
/ `_PASSWORD` / `_PASSWORD_HASH` / `_SECRET` first and hashes an env password in memory, so
the config can read as "unconfigured" while a real password is in force — and the launchd
plist may not list those vars either. Read the running process:

```bash
ps eww -p <dashboard-pid> | tr ' ' '\n' | grep '^HERMES_DASHBOARD_BASIC_AUTH_USERNAME='
```

Extract the one variable you need — `ps eww` prints the token-signing secret on the same
line, and that is never to be echoed.

**Verify the credential pair, don't infer it.** The login route requires the `provider`
field and 422s without it (easy to mistake for "auth broken"):

```bash
curl -s -X POST http://127.0.0.1:9119/auth/password-login \
  -H 'Content-Type: application/json' \
  -d '{"provider":"basic","username":"<u>","password":"<p>"}'
```

`{"ok":true,"next":"/"}` = valid · `401 Invalid credentials` = wrong pair · `422` =
malformed body, almost always the omitted `provider`.

**`--host 0.0.0.0` is LAN exposure, not just tailnet.** Say so in the same breath as the
credentials, and bind the dashboard to the Tailscale IP when the user only reaches it
remotely. A short password on a wildcard-bound admin UI is worth one plain sentence, not a
unilateral rebind mid-conversation — the user may be about to log in.

## Dashboard Recovery (and the 8787 port collision)

`hermes update` restarts the `ai.hermes.dashboard` launchd job, and that job's
`hermes dashboard --port 8787` competes with the webui (`ai.hermes.webui`, also
8787) for the same port. The dashboard usually wins — the webui (Hermex's server)
fails to bind and Hermex goes "offline." Hermex is hardwired to the Tailscale URL on
8787, so the WEBUI must own 8787; the dashboard belongs on another port (**9119** on this
install, set in its plist).

Diagnose in one command: `lsof -iTCP:8787 -sTCP:LISTEN` — the listener's command
line names `webui` or `dashboard`.

- **If the dashboard holds 8787**: `launchctl disable gui/$(id -u)/ai.hermes.dashboard`
  + `launchctl kill SIGTERM gui/$(id -u)/ai.hermes.dashboard`, then
  `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`. Verify the webui PID owns
  8787 again and `/api/health` reports the new agent version.
- **`launchctl bootout`/`bootstrap` are HARD-BLOCKED inside a supervised gateway
  session** — the terminal guard rejects them to prevent indirect gateway restart
  loops, and attempts to bypass by switching launchctl verbs are also refused. Do
  not try to work around the guard from inside; `disable` + `kill` + `kickstart`
  are permitted and sufficient for immediate recovery. To permanently move the
  dashboard off 8787, edit its plist port argument and have the change picked up
  outside the gateway (bootout/bootstrap from a real shell, or next login).
- Do NOT "fix" this by hand-launching `hermes dashboard --port 8787` — that
  recreates the collision. Also remember KeepAlive revives a killed launchd job; a
  plain `kill` without `disable` is undone within seconds.
- **`disable`+`kill` alone does NOT clear the job** (verified 2026-10-26): after
  `launchctl disable` + `launchctl kill SIGTERM`, KeepAlive respawned the
  dashboard (new PID each time) while the webui held `*:8787` — the respawn
  parked on **`127.0.0.1:8787`** (loopback only). Harmless to Hermex (Tailscale
  traffic still lands on the webui's wildcard) but the job stays loaded on the
  OLD in-memory config until next load. Durable fix: edit the plist port,
  `launchctl enable` (so next boot loads it on the new port; `disable` alone
  would keep it from ever loading), and tell the user the remnant clears at next
  reboot/login.
- **The loopback-only tell:** an `lsof -iTCP:8787 -sTCP:LISTEN` listener bound
  to `127.0.0.1:8787` (not `*:8787`) means the WEBUI is not serving Hermex —
  the dashboard is. For the iPhone app over Tailscale, what matters is a
  listener on the wildcard or the Tailscale IP, not merely "a listener".
