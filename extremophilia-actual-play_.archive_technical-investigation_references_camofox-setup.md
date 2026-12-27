# Camofox Setup (Self-Hosted Firefox Stealth Browser)

Camofox wraps Camoufox (C++-level Firefox fork with fingerprint spoofing) as a REST API server for AI agents. Anti-detection at the C++ level — patches `navigator.hardwareConcurrency`, WebGL renderers, AudioContext, screen geometry, WebRTC before JavaScript sees them. No shims, no wrappers, no tells.

## Dependencies

- **Node.js** — tested with v22.23.0
- **npm** — tested with 10.9.8
- **Firefox** — not strictly needed (Camofox bundles Camoufox), but having Firefox installed is fine

## Setup Steps

```bash
# 1. Clone
git clone https://github.com/jo-inc/camofox-browser.git ~/.hermes/camofox-browser

# 2. Install dependencies
cd ~/.hermes/camofox-browser && npm install

# 3. Start the server (default port 9377)
PORT=9377 node server.js
```

The server auto-downloads Camoufox on first launch. Output should show:
```
server started, port: 9377
launching camoufox ...
camoufox launched
browser pre-warmed
```

## Health Check

```bash
curl -s http://localhost:9377/health
```
Returns: `{"ok": true, "engine": "camoufox", "browserConnected": true, ...}`

## Wiring Into Hermes

Add to `~/.hermes/.env`:
```
CAMOFOX_URL=http://localhost:9377
```

Optionally enable managed persistence (saves cookies/sessions across restarts):
```bash
hermes config set browser.camofox.managed_persistence true
```

**Takes effect on next session restart** (`/new` in WebUI or restart gateway). The env var `CAMOFOX_URL` triggers `is_camofox_mode()` in `tools/browser_camofox.py`, which routes all browser tool calls through Camofox's REST API instead of the local Playwright.

## API Examples

```bash
# Create a new tab
curl -X POST http://localhost:9377/tabs \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com","userId":"chriscoon","sessionKey":"session1"}'
# Returns: {"tabId": "..."}

# Get screenshot of a tab
curl -X GET "http://localhost:9377/tabs/<tabId>/screenshot?userId=chriscoon&sessionKey=session1" -o screenshot.png

# Get page content as accessibility snapshot
curl -s "http://localhost:9377/tabs/<tabId>/snapshot?userId=chriscoon&sessionKey=session1" | head -100

# Close tab
curl -X DELETE "http://localhost:9377/tabs/<tabId>?userId=chriscoon&sessionKey=session1"
```

## Adding to Launchd (Auto-Start)

Create `~/Library/LaunchAgents/com.hermes.camofox.plist`:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.hermes.camofox</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/chriscoon/.local/bin/node</string>
        <string>/Users/chriscoon/.hermes/camofox-browser/server.js</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/chriscoon/.hermes/camofox-browser</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PORT</key>
        <string>9377</string>
    </dict>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/Users/chriscoon/.hermes/logs/camofox.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/chriscoon/.hermes/logs/camofox-error.log</string>
</dict>
</plist>
```

```bash
launchctl load ~/Library/LaunchAgents/com.hermes.camofox.plist
```

## Cache Management

Camoufox cache lives at `~/Library/Caches/camoufox/` — can grow to ~700MB. If not using persistent sessions, it's safe to clear. Persistent session data lives at `~/.camofox/profiles/`.

## Pitfalls

- Camofox only accepts `http/https` URLs — not `about:blank`
- The browser tool in Hermes switches to Camofox mode when `CAMOFOX_URL` is set AND no `browser.cdp_url` override is active
- A CDP override (`browser.cdp_url` in config or `BROWSER_CDP_URL` env var) takes priority over Camofox
- No VNC support unless the `vnc` plugin is enabled in `camofox.config.json`
- `yt-dlp` is needed for the YouTube transcript endpoint; without it, Camofox falls back to browser-based extraction
