# Hermes Web UI + Tailscale Remote Access Setup

Complete pattern for making the Hermes Web UI accessible from an iPhone
over Tailscale with password auth and launchd auto-start.

## Prerequisites

- Hermes Agent installed
- Tailscale account
- iPhone with Tailscale app

## Step 1 — Clone and Install Web UI

```bash
git clone --depth 1 --single-branch https://github.com/nesquena/hermes-webui.git ~/hermes-webui
cd ~/hermes-webui
```

The Web UI is a Python app — `package.json` is dev-only (ESLint). The
entry point is `bootstrap.py`.

## Step 2 — Generate Password and Save

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(24))"
echo "HERMES_WEBUI_PASSWORD=<generated-password>" >> ~/.hermes/.env
```

## Step 3 — Install Tailscale

```bash
brew install --cask tailscale
open -a Tailscale  # start the GUI app (starts tailscaled)
```

## Step 4 — Authenticate Tailscale

```bash
tailscale up  # prints auth URL → open it, sign in
```

Verify: `tailscale status` shows device IP and account.

## Step 5 — Start Web UI Bound to 0.0.0.0

```bash
cd ~/hermes-webui
HERMES_WEBUI_PASSWORD="<password>" python3 bootstrap.py 8787 --no-browser --foreground --host 0.0.0.0
```

**Why `--host 0.0.0.0`:** The default `127.0.0.1` only accepts local
connections. Tailscale traffic arrives on the tailscale interface, not
loopback. `0.0.0.0` binds all interfaces so tailscale peers can reach it.

**Password auth is ALWAYS required when binding to 0.0.0.0.** Never expose
the Web UI on all interfaces without a password.

## Step 6 — Verify

```bash
# Local health check
curl http://127.0.0.1:8787/health

# Via Tailscale IP
curl http://$(tailscale ip -4):8787/health

# Via MagicDNS (if enabled)
curl http://<hostname>.<tailnet>.ts.net:8787/health
```

All should return `{"status": "ok"}`.

## Step 7 — Get MagicDNS Hostname

```bash
tailscale status --json | python3 -c "
import json, sys
d = json.load(sys.stdin)
self = d.get('Self', {})
print(f\"Hostname: {self.get('HostName')}\")
print(f\"DNSName: {self.get('DNSName')}\")
"
```

The MagicDNS suffix is in the output — e.g. `tailfe4749.ts.net`.

## Step 8 — launchd Auto-Start

Create `~/Library/LaunchAgents/com.hermes.webui.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.hermes.webui</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/<user>/.hermes/hermes-agent/venv/bin/python3</string>
        <string>/Users/<user>/hermes-webui/bootstrap.py</string>
        <string>8787</string>
        <string>--no-browser</string>
        <string>--foreground</string>
        <string>--host</string>
        <string>0.0.0.0</string>
    </array>
    <key>EnvironmentVariables</key>
    <dict>
        <key>HERMES_WEBUI_PASSWORD</key>
        <string>&lt;password&gt;</string>
    </dict>
    <key>WorkingDirectory</key>
    <string>/Users/&lt;user&gt;/hermes-webui</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/Users/&lt;user&gt;/.hermes/webui-launchd.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/&lt;user&gt;/.hermes/webui-launchd.log</string>
</dict>
</plist>
```

Load it:
```bash
launchctl load ~/Library/LaunchAgents/com.hermes.webui.plist
```

Note: Use the Hermes venv Python (`~/.hermes/hermes-agent/venv/bin/python3`),
not the system Python, to ensure `google-auth-oauthlib` and other deps are
available.

## Tailscale Serve (Optional)

`tailscale serve --bg 8787` gives HTTPS and a nice `https://<hostname>.<tailnet>.ts.net`
URL without the port. But it requires the tailnet admin to enable Serve in the
admin console. If disabled, falling back to plain HTTP on 0.0.0.0:8787 works
fine for iPhone access — just append the port.

## iPhone Setup

1. Install Tailscale from App Store
2. Sign into the same account
3. Open the URL: `http://<hostname>.<tailnet>.ts.net:8787`
4. Enter the password from Step 2
5. Bookmark or save in Hermex

## Pitfalls

- **`bootstrap.py` times out on first run:** The `run_local_server` OAuth flow
  waits for the browser callback. If it times out, the server still starts —
  it just didn't open the browser. Use `--no-browser` to skip OAuth entirely
  and start the server directly.
- **Port already in use — launchd KeepAlive loop:** After `launchctl load`
  with `KeepAlive=true`, every `kill` of the webui process causes launchd to
  immediately restart it. This creates a confusing loop where manual
  `bootstrap.py` invocations crash with "Another server is already responding
  on 0.0.0.0:8787." **Fix:** unload the launchd job first with
  `launchctl unload ~/Library/LaunchAgents/com.hermes.webui.plist`, kill any
  remaining process on port 8787, then restart manually. When done, reload.
  For a clean restart without unloading, use `launchctl kickstart -k
  gui/$(id -u)/com.hermes.webui` which tells launchd to kill-and-restart
  without spawning a duplicate.
- **Password rejection (401) after restart:** A 401 on `/api/auth/login`
  despite the correct password usually means the client is hitting a
  DIFFERENT server instance — e.g., a launchd-managed copy started before
  the password env var was added to the plist. Verify with
  `lsof -i :8787` to identify the actual PID, then check its env vars:
  `ps eww <pid> | tr ' ' '\\n' | grep HERMES_WEBUI_PASSWORD`. Clear
  rate limits at `~/.hermes/webui/.login_attempts.json` if the client IP
  was locked out from failed attempts on a stale instance.

  **THE #1 PITFALL — `.env` overrides command-line env vars silently:**
  The `bootstrap.py` process reads `~/.hermes/.env`. If `.env` contains
  `HERMES_WEBUI_PASSWORD=<old_password>`, the old value silently
  overrides whatever is set on the command line. This is the most common
  cause of persistent 401s after a password change. Always check:
  ```bash
  grep HERMES_WEBUI_PASSWORD ~/.hermes/.env
  ```
  And update it when changing passwords. A CLI `HERMES_WEBUI_PASSWORD=...`
  passed to bootstrap.py is NOT sufficient if `.env` has a different value.

  **PBKDF2 key cache:** The password hash uses a key stored in
  `~/.hermes/webui/.pbkdf2_key`. If this file is deleted while the
  server is running, the server still uses its memory-cached key — but
  any new process that starts will generate a different key, causing a
  hash mismatch. When debugging auth failures, wipe all state:
  ```bash
  rm -f ~/.hermes/webui/.pbkdf2_key ~/.hermes/webui/.signing_key \
        ~/.hermes/webui/.sessions.json ~/.hermes/webui/.login_attempts.json
  ```
  Then restart from a clean state.
- **launchd silently fails if Python path is wrong:** Check
  `~/.hermes/webui-launchd.log` for errors. The Hermes venv Python must be
  at `~/.hermes/hermes-agent/venv/bin/python3` with `google-auth-oauthlib`
  installed.
- **Tailscale Serve disabled:** The `tailscale serve` command needs a tailnet
  admin to enable it at the admin console. If unavailable, the plain HTTP
  approach with port number works identically.
