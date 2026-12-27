---
name: hermes-webui-tailscale
description: Set up Hermes WebUI behind Tailscale for secure remote access from iPhone. Covers bootstrap, password auth, launchd auto-start, and common pitfalls.
---

# Hermes WebUI + Tailscale Setup

Deploy the Hermes WebUI on macOS, expose it over Tailscale, and set up password-protected access from an iPhone.

## Triggers

- Setting up Hermes WebUI for remote access
- "Tailscale + Hermes" or "Hermes from iPhone"
- Setting up Hermex (iPhone client)

## Prerequisites

- Tailscale installed on both Mac and iPhone
- Both devices on the same tailnet

## Workflow

### 1. Clone and bootstrap

```bash
git clone --depth 1 https://github.com/nesquena/hermes-webui.git ~/hermes-webui
cd ~/hermes-webui
```

This is a Python app. No Node.js/npm needed. The `package.json` exists only for ESLint dev tooling.

### 2. Generate password and set it

Generate a simple hex password (no special chars — avoids Discord copy-paste issues):

```bash
python3 -c "import secrets; print(secrets.token_hex(8))"
```

**CRITICAL: Set the password in `~/hermes-webui/.env` (the project's own `.env` file), NOT in `~/.hermes/.env`.** The bootstrap process reads `.env` from REPO_ROOT. A stale or missing password here will break auth.

> Verified on the current Mac deployment (2026-09-11): the LIVE password is actually the one in `~/.hermes/.env`; `~/hermes-webui/.env` on this machine contains only HOST/PORT (no password line). Check both files and verify via the login endpoint — see 'Recovering a lost password' below.

```bash
cat > ~/hermes-webui/.env << EOF
HERMES_WEBUI_HOST=0.0.0.0
HERMES_WEBUI_PORT=8787
HERMES_WEBUI_PASSWORD=<password>
EOF
```

### 3. Start WebUI

First check if anything is already on port 8787 (common conflict: Hermes built-in dashboard or a stale instance):

```bash
lsof -i :8787  # kill any existing process if needed
```

Start via `./start.sh` (handles venv creation, bootstrap, and proper .env loading):

```bash
cd ~/hermes-webui && ./start.sh
```

Verify password auth works:

```bash
curl -s -X POST http://127.0.0.1:8787/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"password":"<password>"}'
# Should return {"ok": true}
```

### 4. Install Tailscale

```bash
brew install --cask tailscale
open -a Tailscale
tailscale up  # prints auth URL — open it, authenticate
```

Verify: `tailscale status` shows device and `tailscale ip -4` returns an IP.

### 5. Expose over Tailscale

First try Tailscale Serve:

```bash
tailscale serve --bg 8787
```

If Serve is disabled on the tailnet (prints "Serve is not enabled"), fall back to binding the server to `0.0.0.0` so it listens on the tailnet interface. **Always confirm password auth is active before binding to 0.0.0.0.**

### 6. Auto-start via launchd

Create `~/Library/LaunchAgents/com.hermes.webui.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.hermes.webui</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/chriscoon/.hermes/hermes-agent/venv/bin/python3</string>
        <string>/Users/chriscoon/hermes-webui/bootstrap.py</string>
        <string>8787</string>
        <string>--no-browser</string>
        <string>--foreground</string>
        <string>--host</string>
        <string>0.0.0.0</string>
    </array>
    <key>EnvironmentVariables</key>
    <dict>
        <key>HERMES_WEBUI_PASSWORD</key>
        <string>YOUR_PASSWORD</string>
    </dict>
    <key>WorkingDirectory</key>
    <string>/Users/chriscoon/hermes-webui</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/Users/chriscoon/.hermes/webui-launchd.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/chriscoon/.hermes/webui-launchd.log</string>
</dict>
</plist>
```

Load it:

```bash
launchctl load ~/Library/LaunchAgents/com.hermes.webui.plist
```

### 7. iPhone setup

Install Tailscale app on iPhone. Sign into same account. The URL format:

```
http://<tailscale-ip>:8787
```

Prefer the raw IP over MagicDNS — Hermex may not resolve MagicDNS names.

### 8. Verify

```bash
curl -s http://$(tailscale ip -4):8787/health
# Should return {"status":"ok"}
```

## Pitfalls

### hermes-webui vs Hermes built-in dashboard — they are DIFFERENT

The Hermex mobile app connects to **hermes-webui** (the standalone project at `~/hermes-webui/`, started via `./start.sh`), NOT the Hermes built-in dashboard (`hermes dashboard --port N`) or the Hermes API server (`hermes serve`). The built-in dashboard uses OAuth/session-cookie auth that Hermex can't use. If port 8787 is occupied by a built-in Hermes dashboard process, Hermex will show "could not load models" or "password incorrect" even when the server is healthy — kill it and start hermes-webui instead.

### `.env` overrides command-line env vars

The #1 issue: `~/hermes-webui/.env` contains `HERMES_WEBUI_PASSWORD=<old_password>`. The bootstrap process reads this file and it silently overrides whatever you pass on the command line. Always check `.env` first when password is rejected.

### Recovering a lost password

If the original `.env` was lost/deleted, check Hermes state snapshots:

```bash
grep -r "HERMES_WEBUI_PASSWORD" ~/.hermes/state-snapshots/
```

Hermes takes snapshots before updates and during checkpoint events. The most recent snapshot typically contains the last working `.env` contents.

**Deployment notes for this Mac (verified live 2026-09-11):**

- The working password lives in `~/.hermes/.env` (`HERMES_WEBUI_PASSWORD`). `~/hermes-webui/.env` holds only `HERMES_WEBUI_HOST`/`HERMES_WEBUI_PORT`; the `ai.hermes.webui` plist (ProgramArguments: `/Users/chriscoon/hermes-webui/start.sh`) passes only HOST/PORT. Check BOTH `.env` files when recovering — do not assume the repo `.env` is the one in play on this machine.
- ALWAYS verify a candidate before handing it to the user:
  `curl -s -X POST http://127.0.0.1:8787/api/auth/login -H 'Content-Type: application/json' -d '{"password":"<candidate>"}'` → `{"ok": true}` on success; `401 {"error": "Invalid password"}` when wrong. Also test via the tailnet IP (phone-facing path) when the phone client is the one in question.
- Failed-login tracking: `~/.hermes/webui/.login_attempts.json` (per client IP, Unix timestamps).
- Access log: `~/.hermes/logs/hermes-webui.log` — the `remote` field is the CLIENT's tailnet IP. `100.116.128.73` is the **Mac itself** (e.g. curl against its own tailnet address for testing), the iPhone is `100.80.156.74`. Run `tailscale status` before attributing traffic to the phone: a Mac-originated `302 → /login` was once misread as "the phone never authenticates" (2026-09-03, corrected 09-14).
- Session expiry is normal (~30-day TTL in `.sessions.json`). When the phone's session lapses, its calls to `/api/sessions` + `/api/projects` return **401** while `/health` + `/api/auth/status` stay 200 (no auth required). Symptom: app bounces to the login screen. Fix = log in again with `HERMES_WEBUI_PASSWORD` (send it as its own Discord message per the mobile copy rule) — not an auth-stack bug.

### launchd caches plists

After editing a plist, you MUST `launchctl unload` then `launchctl load` for changes to take effect. Restarting the process via `KeepAlive` uses the originally-loaded plist, not the updated file.

### Port conflicts with launchd KeepAlive

When launchd has `KeepAlive=true`, killing the process causes it to restart immediately. This causes port conflicts if you try to start a manual instance. Always `launchctl unload` before manual debugging.

### PBKDF2 key cache

The password hash uses a PBKDF2 key stored in `~/.hermes/webui/.pbkdf2_key`. If this key is regenerated (by deleting it), the server's cached hash won't match the new key. When changing passwords or debugging auth, delete ALL state files:
- `.pbkdf2_key`
- `.signing_key`
- `.sessions.json`
- `.login_attempts.json`
- `settings.json` (if it has a stored password)

### Changing the WebUI password (full procedure)

When the password needs to change, a stale PBKDF2 hash in `settings.json` and cached in-process will fight the new password even after `.env` is updated. The safe procedure:

```bash
# 1. Kill the server (unload launchd first if it has KeepAlive)
launchctl unload ~/Library/LaunchAgents/ai.hermes.webui.plist 2>/dev/null
pkill -f "bootstrap.py" 2>/dev/null
sleep 1

# 2. Delete ALL auth state — settings.json is load-bearing here;
#    skipping it leaves the old password_hash cached
rm -f ~/.hermes/webui/.pbkdf2_key ~/.hermes/webui/.signing_key \
      ~/.hermes/webui/.sessions.json ~/.hermes/webui/.login_attempts.json \
      ~/.hermes/webui/settings.json

# 3. Update the LIVE .env — on this deployment that's ~/.hermes/.env (the repo .env has no password line; the plist passes no password)

# 4. Restart — fresh PBKDF2 key + hash are generated from the new password
launchctl load ~/Library/LaunchAgents/ai.hermes.webui.plist

# 5. Verify
curl -s -X POST http://127.0.0.1:8787/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"password":"<new_password>"}'
# Should return {"ok": true}
```

Extra verifications worth running (all verified 2026-09-14):
- Old password must now 401: swap it into the same curl and expect `{"error": "Invalid password"}`.
- Phone-facing path: repeat the login curl against the tailnet IP (`http://100.x.x.x:8787`).
- Model list view: log in with `-c /tmp/wj`, then `curl -s -b /tmp/wj http://127.0.0.1:8787/api/models` and check `"default_model"`. NOTE: `~/.hermes/webui/models_cache.json` is **stale-while-revalidate** — the first request after a config change can serve the OLD list while a background rebuild lands (a kickstart does not rebuild it synchronously). Re-check a few seconds later before diagnosing.

Skipping the kill-before-delete step results in a race: the running server regenerates state files from the old in-memory hash before you can restart.

### Asymmetric Tailscale connectivity (Mac online, iPhone shows offline)

The Mac side shows the iPhone as "active; direct" in `tailscale status` and can ping it, but the iPhone Tailscale app shows the Mac as "Not Connected" (gray dot). This is a client-side display issue — `sudo tailscale up --reset` on the Mac does NOT fix it.

**Fix:** kill the Tailscale app on the iPhone (swipe it away from the app switcher) and reopen it. Pull-to-refresh and toggling the VPN switch are not enough — only a full app restart forces a fresh peer list pull from the coordination server.

To verify the Mac side is healthy before asking the user to restart the iPhone app:
```bash
tailscale status                          # iPhone listed as active?
tailscale ping <iphone-tailscale-ip>       # pong?
curl -s http://$(tailscale ip -4):8787/health  # server reachable from tailnet?
```

If all three pass, the problem is purely the iPhone's Tailscale peer view and an app restart is the fix.

### Discord copy-paste on mobile

Discord mobile doesn't let you select individual text in a message. When sending credentials to the user, put each field (URL, password) in its OWN message so they can copy it easily.

### Tailscale MagicDNS may not work with Hermex

The Hermex app may not resolve MagicDNS hostnames like `hostname.tailxxxxx.ts.net`. Use the raw Tailscale IP instead: `http://100.x.x.x:8787`.

### CUA screen capture returns 0x0 after sleep

When the Mac display sleeps, `computer_use` captures return 0x0 dimensions. The driver health check still reports OK. Restart CuaDriver.app after wake if this persists.

### iPhone Low Power Mode kills Tailscale VPN

iOS Low Power Mode aggressively suspends background services, including Tailscale's VPN tunnel. When Tailscale disconnects, Hermex loses connection to the WebUI. The connection drop looks like "Could not connect to the server" in Hermex — but the WebUI and Mac are fine; the phone's VPN dropped.

**Two fixes:**

1. **Apple Shortcuts automation (recommended):** Create a Personal Automation in Shortcuts:
   - Trigger: App → Hermex → "Is Opened"
   - Action: Set Low Power Mode → OFF
   - Create the reverse: Hermex → "Is Closed" → Set Low Power Mode → ON
   This keeps Low Power Mode on by default but auto-disables it when Hermex opens.

2. **Connect on Demand:** Settings → VPN & Device Management → Tailscale → toggle "Connect on Demand" ON. Helps but Low Power Mode may still fight it.

When troubleshooting Hermex disconnects, always check `tailscale status` first — if the iPhone is listed as "offline" or "last seen N minutes ago," the problem is power management on the phone, not the WebUI.

### DriveThruRPG site blocks browser automation

Cloudflare on drivethrurpg.com blocks the browser tool. Use CUA (computer_use) on Safari for logged-in sessions instead. For batch downloads, prefer the desktop sync app over browser-based downloading.

### iCloud-evicted files

Files in `~/Documents` may be iCloud stubs (0 blocks on disk). `du -sh` shows apparent size, not actual. Use `ls -ls` to see real blocks. Trigger downloads by reading files (`cat file > /dev/null`, or `open -a Preview file.pdf`). Copy files to a non-iCloud location (`~/Downloads/`) to force full download before uploading elsewhere.

## iPhone app: Hermex

Hermex is a native SwiftUI iPhone app for controlling your Hermes server remotely.  
**App Store:** https://apps.apple.com/us/app/hermex/id6767006319  
**GitHub:** https://github.com/uzairansaruzi/hermex  
**Website:** https://hermexapp.com/

It connects to a Hermes WebUI server by URL + password. The URL format is `http://<host>:<port>` (no trailing slash). Password is sent as JSON `{"password":"..."}` to `/api/auth/login`. The app reports "Connection OK, password required" when the server is reachable but unauthenticated.

### Troubleshooting Hermex-specific errors

See `references/hermex-troubleshooting.md` for detailed error patterns including:

- **HTTP 400: empty tool_calls array** — model provider (usually DeepSeek) rejecting a session-resumed message; fix is `hermes update`
- **Connection drops** — often iPhone Low Power Mode killing Tailscale
- Step-by-step diagnosis flow from user's error report to root cause
