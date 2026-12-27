---
name: macos-desktop-automation
description: |
  macOS-specific cua-driver management, troubleshooting, and
  automation patterns — duplicate MCP processes, React/web admin
  UI interaction (Google Cloud Console, etc.), text input strategies,
  iPhone Mirroring quirks, and other desktop-automation issues
  unique to macOS.
version: 1.3.0
platforms: [macos]
metadata:
  hermes:
    tags: [computer-use, macos, cua-driver, desktop-automation]
    category: computer-use
    related_skills: [computer-use]
---

# macOS Desktop Automation

macOS-specific troubleshooting and patterns for the `computer_use`
tool (cua-driver). When something goes wrong with a capture, a click,
or text input on macOS and the cross-platform `computer-use` skill
does not cover the fix, this skill has the macOS-specific answers.

### Cua-Driver — Update & Permissions

Keep cua-driver up to date. Stale versions may have Apple Silicon compat bugs or TCC issues:
```bash
hermes computer-use install --upgrade
```

**Current version on this machine (verified 2026-08-06): 0.18.0**
(released 2026-08-05). Its headline features matter for precision work:
- **exact-target macOS background input v1** — per-window/pixel-accurate
  background clicks without the focus-steal risk (this is the fix for
  "slow and imprecise" mouse complaints);
- **macOS Spaces awareness in `list_windows`** — each window now carries
  `is_on_screen` / `on_current_space` / `current_space_id`, which is what
  the Cause C diagnostic below relies on.
The 0.12.6-era upgrade-bug notes below are historical — do not refuse an
upgrade on their account; 0.18.0 installs cleanly. If an upgrade fails,
the fix is the same socket/permissions reset as always.

After granting Screen Recording to CuaDriver.app in System Settings, run `hermes computer-use doctor` to confirm both `tcc_accessibility: granted` and `tcc_screen_recording: granted`.

**Pitfall: cua-driver-rs 0.12.6 upgrade fails with missing cursor-theme.** The v0.12.6 tarball is missing `cua-cursor-theme` — the install script errors `expected cua-cursor-theme in tarball but didn't find it` and exits non-zero. The binary IS extracted, but the install is marked as failed. If the 0.10.0 binary already works, stick with it — 0.10.0 is fully functional on macOS 26 (Sequoia). When sessions expire (`session has ended`), restart the daemon rather than trying to upgrade:

```bash
pkill -f cua-driver
sleep 1
/usr/local/bin/cua-driver &
```

Do NOT retry `hermes computer-use install --upgrade` or the raw install script — the 0.12.6 tarball is broken upstream and every retry burns time. This is an upstream packaging bug, not a local config issue.

**Pitfall: screencapture from non-GUI processes.** The macOS `screencapture` binary always fails with "could not create image from display" when invoked from a process without a WindowServer session (Hermes WebUI background Python, SSH, launchctl asuser). This is NOT a TCC permission issue — it's a session architecture limitation. Even with TCC fully granted to bash/python, screencapture still fails from non-GUI contexts. The ONLY reliable path for desktop screenshots from the agent loop is `computer_use(action="capture")` via cua-driver.

### Cua-Driver Process Management

### 0×0 Captures — Two Root Causes

Both produce the same symptom: `capture()` returns 0×0 consistently,
`hermes computer-use doctor` shows everything green, and `list_apps` works.

**Cause A — Display Sleep (check first):** If the Mac display went to sleep
(system sleep, lid close, idle timeout), cua-driver still reports 1 display
shareable but ScreenCaptureKit returns blank frames. AppleScript to Safari
also times out.

**Fix:** Wake the display (mouse jiggle, key press), then **restart
cua-driver** — the session does NOT recover from sleep on its own:

```bash
pkill -f cua-driver
sleep 2
open -a CuaDriver
sleep 3
```

Do NOT waste turns retrying captures without restarting — sleep-broken
sessions never self-heal. This is the #1 cause when captures suddenly go
black mid-session after a period of inactivity.

**Cause B — Duplicate MCP Process:** Two `cua-driver mcp` processes
claiming the same Unix-domain socket. The stale one blocks the fresh one.

**Detection:**
```bash
ps aux | grep cua | grep -v grep
```
Two `cua-driver mcp` lines = duplicate.

**Fix — full clean restart:**
```bash
# Kill everything
kill  # all cua PIDs from ps output
rm -f ~/Library/Caches/cua-driver/cua-driver.sock
rm -f ~/Library/Caches/cua-driver/cua-driver.pid

# Restart serve
terminal(background=true, command="/Applications/CuaDriver.app/Contents/MacOS/cua-driver serve")
# Then MCP
terminal(background=true, command="/Users/chriscoon/.local/bin/cua-driver mcp")
```

Verify with `computer_use(action="capture")`.

### 0×0 Captures — Diagnostics Ladder (when Causes A/B are ruled out)

When doctor is all green, display is awake, and no duplicate processes exist,
isolate the layer with direct CLI probes against the LIVE daemon's socket:

```bash
# 1. Find the live socket the Hermes wrapper's embedded daemon uses
SOCK=$(ps aux | grep "cua-driver serve" | grep -v grep | grep -o -- '--socket [^ ]*' | awk '{print $2}' | head -1)

# 2. AX layer (tree walk) — works even when screenshots are dead
cua-driver call get_window_state '{"pid": <pid>, "window_id": <id>}' --socket "$SOCK"

# 3. Screenshot layer — this is what capture() needs
cua-driver call get_desktop_state '{}' --socket "$SOCK"
```

Interpretation:
- `get_window_state` returns the AX tree (hundreds of elements) but
  `get_desktop_state` fails with **"screencapture failed ... could not create
  image from display"** → the failure is in the screenshot layer, not AX, not
  TCC (doctor would show TCC issues), and not the wrapper.
- A plain `screencapture -x /tmp/t.png` run from the agent's terminal failing
  with the same message means the whole gateway process tree lacks a working
  WindowServer capture session — this is NOT the display-sleep case (check
  `pmset -g assertions | grep -i "Prevent sleep while display is on"` — held
  by powerd = display actually on) and NOT a TCC case (doctor would flag it).
  It is a process-session-level limitation; verify, then involve the user
  rather than looping on restarts.
- **Check history before deep-diving:** if captures "used to work then
  stopped" after an update incident, session_search / scene blocks may show
  the breakage was never confirmed fixed — know whether you are debugging a
  regression or a chronic unresolved state.

### 0×0 Captures — Cause C: target mismatch ("no on-screen window matched")

The wrapper filters captures to windows actually on the CURRENT Space.
`capture(app="X")` errors `no on-screen window matched app='X'` when X is
running but has no window on the current Space (window on another Space,
minimized, or no windows open). This is NOT pipeline breakage — the daemon
can be fully healthy.

**Do not read the wrapper's `list_apps` `windows: []` as a broken daemon** —
that is the wrapper's filtered view, not the driver's state. Disambiguate by
probing the LIVE daemon directly:

```bash
SOCK=$(ps aux | grep "cua-driver serve" | grep -v grep | grep -o -- '--socket [^ ]*' | awk '{print $2}' | head -1)
cua-driver call list_windows '{}' --socket "$SOCK"
```

Each window carries `is_on_screen`, `on_current_space`, `current_space_id`.
If ANY app has `is_on_screen: true`, the pipeline works — capture THAT app
(`capture(app="Notes")`), or omit `app=` to capture the frontmost. Only
investigate Causes A/B (sleep, duplicate daemon) when the daemon itself
reports zero on-screen windows. Aim capture at what is actually on screen,
not at the app you assumed the user is looking at.

### The vanished TCC dialog — how to bring it back

macOS TCC permission prompts appear once per request; if they disappear before
the user checks the box, there is no on-screen way back. The deterministic
re-trigger is the driver's own grant flow (do NOT click permission dialogs
yourself — the user clicks; you trigger):

```bash
cua-driver permissions grant
```

This launches CuaDriver via LaunchServices so dialogs attribute to the app,
requests Accessibility + Screen Recording + direct-capture consent, then
verifies live capture. Tell the user: "watch the screen — one or two dialogs,
check the boxes, click Allow; they may stack." A `universalAccessAuthWarn`
window in `list_windows` (launchd-spawned) is the TCC prompt lifecycle — not
something to click programmatically.

### Embedded daemon lifecycle (Hermes wrapper)

The Hermes `computer_use` wrapper spawns its own pair per gateway lifetime:
`cua-driver serve --embedded --socket $TMPDIR/hc-<token>.sock --no-permissions-gate --permission-mode unrestricted --dangerously-bypass-approvals`
plus a matching `cua-driver mcp --embedded` (see
`tools/computer_use/cua_backend.py`, 15s startup timeout). Consequences:
- `pkill -f cua-driver` severs the wrapper's daemon; the wrapper respawns on
  the NEXT tool call, but the first call right after a kill may error
  "embedded cua-driver daemon is not running" (spawn timeout) — retry once.
- If the respawn repeatedly fails, remove stale `$TMPDIR/hc-*.sock` files
  (pkill = no graceful cleanup) and retry.
- The daemon is per-gateway, not per-call — killing it does NOT permanently
  fix anything; it only forces a fresh session.

### Socket State

The socket lives at `~/Library/Caches/cua-driver/cua-driver.sock`.
If `serve` is running but the socket is stale, delete both `.sock`
and `.pid` files before restarting — never try to reuse a stale
socket.

### Window Targeting & Key Delivery — Verified Discipline

Rules that proved load-bearing while driving multi-window sessions:

- **`bring_to_front` is a gate, not a courtesy.** Before any batch of
  foreground keystrokes, raise the exact target window and require the
  result `bring_to_front_exact_window_verified`. `_unverified` (or
  `delivery_failed: exact target window did not become focused`) means the
  keys will land in whatever window really holds focus — fix the targeting
  instead of typing blind.
- **Re-snapshot immediately before every click.** Element tokens go stale
  the moment the page/window state changes; clicks with an old token are
  refused (`stale_element_token`, `element_outside_target_window`). Never
  reuse a token from an earlier `get_window_state`.
- **Verify form state via AX values before submitting.** An empty
  text/password field reads `value: None`; a dot mask (`•`, `••••`) means
  content you did not intend — usually a password manager injecting a saved
  value. Read the value before pressing join/submit, and re-read after each
  mutation. "Delivered" keystrokes are not evidence of what the field holds.
- **Native HTML `<select>` = type-ahead.** Focus the select's AX element and
  send a single letter key (`press_key` with that element_token) to jump to
  the matching option; verify the resulting `value` afterwards.
- **Pixel clicks live in the window-screenshot's coordinate space.** Window
  captures are capped (e.g. 1568 px wide) and click coordinates use THAT
  image: `px = pt × (png_width / window_pt_width)` (≈ ×1.0889 for a 1440 pt
  window). Calibrate once with the driver's crosshair debug click, then
  reuse the factor for the session.
- **A modal menu can cloak the AX tree.** When a page's normal controls
  "disappear" from `get_window_state` (an entire sidebar gone), suspect an
  open modal/dialog first — close it (Escape or its X) and re-snapshot
  before concluding a control is missing.
- **`list_windows` is system-wide — filter by pid before diagnosing.** Empty-
  titled sliver windows (30 px strips, 64×64, 0×0) usually belong to other
  apps' chrome, not your target app; filter by pid/title/size rather than
  reading them as ghost windows of the app you are driving.

### Embedded daemon (Hermes-spawned) — socket + permissions pitfalls

Hermes spawns the driver embedded via the gateway:
`cua-driver serve --embedded --socket /var/folders/.../T/hc-<token>.sock ...`

- **Stale embedded socket blocks respawn.** After `pkill -f cua-driver`,
  the wrapper's fixed per-session token path keeps the old `.sock` file;
  the fresh daemon can't bind it, dies at startup, and the wrapper times
  out with "embedded cua-driver daemon is not running". Fix: `rm -f
  /var/folders/*/*/*/T/hc-*.sock` (the temp dir), then retry.
- **Permission dialogs attribute to python3.11, not CuaDriver.** The
  gateway is a Python process; TCC keys the request to the responsible
  process (the launcher). Users see a recurring "python3.11 wants to
  control this computer / record the screen" prompt. Grant BOTH services
  (Accessibility + Screen Recording) to the venv python AND CuaDriver.app.
- **Prompts recur after every `hermes update`** — the venv python binary
  is replaced, TCC sees a new executable, and asks again. This is
  expected; re-grant after updates.
- **"could not create image from display" with the display ON** = missing
  the direct-capture (Tahoe) consent, not TCC Screen Recording. Fix:
  `cua-driver permissions grant` — it re-triggers ALL dialogs
  deterministically (the one-shot TCC prompts otherwise never come back)
  and verifies live capture. This is the answer to "I can't get back to
  that permission screen".
- After `permissions grant`, always `pkill -f cua-driver` + remove stale
  `hc-*.sock` before the next capture, or the respawn fails on the
  stale socket.

### Full-display capture when app=screen fails; delivering screenshots to the user

- `capture(app="screen")` can return 0×0 while pid/window_id window captures
  work fine. Full-display fallback via the CLI against the live daemon:
  `cua-driver call get_desktop_state '{}' --socket <live-socket>` → JSON with
  `screenshot_png_b64` (+ display/scale fields). Decode base64 → PNG → deliver
  or inspect. Live socket: `ps aux | grep "cua-driver serve" | grep -o -- '--socket [^ ]*'`.
- **"Look at the screen" loop-breaker:** when the user keeps asking you to look
  because your window-stack descriptions don't match what they see, STOP
  describing and SEND them the actual screenshot (`MEDIA:<path>`) with one
  question: "is this what you see?" One image synchronizes both sides; words
  about "stray Finder windows" or "a dialog" are meaningless until the user
  sees the same pixels.
- **Keyboard focus traps ("the spacebar doesn't work"):** an invisible window
  can sit on top and swallow keystrokes — e.g. a Finder search window left
  over from an earlier cmd+F: space does nothing because it goes to Finder
  (Quick Look on nothing). Diagnose via `list_windows` z-order (the top window
  may be an app you didn't expect — empty-titled Finder windows are the
  classic). Fix with `focus_app` (routes input without raising) or have the
  user close the stray windows. Check the window stack BEFORE blaming the
  driver — the driver restart ritual does not fix window-stack focus theft.
  Also: a topmost System Settings TCC/direct-capture consent dialog eats
  keystrokes too — have the user click Allow, then keyboard returns.
- **Finder/Spotlight search dropdown eats the spacebar** — when the
  suggestion dropdown is open with a row highlighted (e.g. "Name Contains
  'screen'" in blue), the spacebar ACTIVATES the highlighted row instead of
  typing a space. Letters still work; only space "doesn't". Fix: press
  Escape once to close the dropdown, then space types again. This is the
  answer to "spacebar doesn't work *just here*" inside a search field.

## iPhone Mirroring

### Coordinate System & Click Accuracy

When clicking on content inside the iPhone Mirroring window, understand the
mapping:

- `capture(app="iPhone Mirroring")` returns `width` and `height` (e.g. 692×1520)
  — these are the **screenshot pixel dimensions**, NOT window coordinates.
- The AXWindow element has `bounds` in **screen coordinates** (e.g.
  [1143, 136, 346, 760]) — this is where the window lives on the monitor.
- The iPhone screen is rendered at a heavily downscaled resolution (e.g.
  native 1284×2778 → displayed 346×760). A 20-30px error on pixel clicks
  is expected because of the scaling.
- **Do not waste turns trying to click precise targets** (< 50px apart)
  through iPhone Mirroring. The error rate is too high. Instead, describe
  the exact target to the user and ask them to tap it.

### LAN Connectivity Troubleshooting

When an iPhone app (PAL, etc.) can reach the Mac at `http://<lan-ip>:8642`
locally but the iPhone gets "A server with the specified hostname could not
be found":

1. Verify the Mac's LAN IP hasn't changed: `ipconfig getifaddr en0`
2. Verify the API server is up: `curl http://127.0.0.1:8642/health`
3. Check macOS firewall: `/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate`
4. **Most likely root cause: Wi-Fi client isolation (AP isolation)** on the
   router. Many guest networks, ISP routers, and public WiFi block
   device-to-device traffic. The fix is not on the Mac — it's the network.
5. **Workarounds for AP isolation:**
   - Use a tunnel service: Cloudflare Tunnel (`cloudflared tunnel`),
     ngrok, or Tailscale Funnel
   - Switch to a different Hermes gateway platform (Telegram, Discord,
     etc.) that doesn't require LAN access
   - Connect the iPhone to a different WiFi network without client isolation

### Connection Lifecycle

1. User initiates Screen Mirroring from iPhone Control Center
2. iPhone Mirroring window appears on macOS with the iPhone screen
3. Mirroring ends if the user unlocks / uses the phone directly:
   "iPhone Mirroring ended due to iPhone use. Lock your iPhone to connect."
4. A "Connect" button appears (AXButton element, ~bounds [1223, 509, 87, 36])
5. Clicking it shows "Connecting to... iPhone 12 Pro Max" briefly

### What Works vs What Does Not

| Action | Works through iPhone Mirroring? |
|--------|--------------------------------|
| `capture(app="iPhone Mirroring")` | ✅ Yes — returns the remote iPhone screen |
| `click(coordinate=[x,y])` | ✅ Yes — sent as touch event |
| `focus_app(app="iPhone Mirroring")` | ✅ Yes |
| `type(text=...)` via CGEvent | ❌ No — keystrokes do not reach iOS text fields |
| `set_value` | ❌ No — iOS text fields not exposed as AX elements |
| `cmd+a`, `cmd+v` | ❌ No — clipboard shortcuts don't cross the mirroring layer |
| Pixel-precise clicks | ⚠️ Imprecise — resolution is scaled (e.g. 1284×2778 → 346×760), ~20-30px error is expected |

### Workaround for Text Input

Since you cannot type into iPhone text fields through the mirroring
layer, use one of these:

1. **Ask the user to type it** — best for short values (URLs, names)
2. **Tell them exactly what to enter** — be explicit: "tap the field
   labeled X and type Y"
3. **Accept the loop** — you can capture to verify, but the user must
   type. Do not waste turns trying to type or click precisely.

## Electron / Chromium Apps — The Hard Wall

Discord, VS Code, Slack, Obsidian, and any other Electron/Chromium-based
desktop app are **extremely difficult to drive with cua-driver**. They
share a specific failure profile:

### Why Clicks Don't Land

1. **AX tree is empty** — Electron does not expose web content (the DOM)
   to the macOS accessibility framework. `get_window_state` returns
   either 0 elements or only the menu bar. `capture(mode='ax')` is
   useless.
2. **Synthetic CGEvent clicks are ignored** — Chromium's renderer
   process requires real hardware events or trusted CDP input. Even
   `delivery_mode='foreground'` clicks often bounce off. You'll see
   `effect: unverifiable` repeatedly.
3. **CDP (Chrome DevTools Protocol) unavailable** — Electron apps ship
   with remote debugging disabled by default. `--remote-debugging-port`
   must be passed at launch, which means quitting and relaunching.
4. **AppleScript / System Events hang** — `keystroke` and `click` via
   `tell process` blocks or silently fails on Electron windows.

### The Escalation Ladder

```
Step 1: pixel click via mcp_cua_driver_click(x, y) → probably ignored
Step 2: retry with delivery_mode='foreground' → still probably ignored
Step 3: QUIT + RELAUNCH WITH CDP, then drive via page tool (see below) → WORKS
Step 4: fall back — ask the user to click one button.
```

**Hard rule: do not burn more than 2 turns on Electron pixel clicks.**
One `effect: unverifiable` is enough to confirm CGEvent blindness.
Immediately escalate to CDP launch (step 3) — it is reliable and costs
one quit + relaunch cycle.

### CDP Launch & JavaScript Drive — The Reliable Path

When cua-driver pixel clicks bounce off an Electron/Chromium renderer,
**quit the app and relaunch it with a CDP debug port, then drive it via
the `page` tool's `execute_javascript`.** This bypasses CGEvent entirely —
JS runs inside the renderer process where it actually works.

**Step-by-step:**

1. **Quit the app:**
   ```
   osascript -e 'tell application "Discord" to quit'
   sleep 2
   ```

2. **Relaunch with CDP via cua-driver's launch_app:**
   ```
   mcp_cua_driver_launch_app(bundle_id="com.hnc.Discord", cdp_debugging_port=9222)
   ```
   Confirms: `CDP renderer available on port 9222`.

3. **Wait for load, find the window:**
   ```
   mcp_cua_driver_list_windows(pid=<new_pid>)
   ```

4. **Drive the UI via `execute_javascript`:**
   ```
   mcp_cua_driver_page(action="execute_javascript", pid=<pid>, window_id=<id>,
     javascript="document.querySelector('[aria-label=\"Add a Server\"]').click()")
   ```

**Key JS patterns for Electron/React UIs:**

- **Click by aria-label:** `document.querySelector('[aria-label="..."]').click()`
- **Click by text content:** Loop `querySelectorAll('button')`, match `btn.textContent?.trim()`
- **Fill React inputs (use native setter — .value alone is ignored):**
  ```javascript
  const nativeSetter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
  nativeSetter.call(input, 'new value');
  input.dispatchEvent(new Event('input', { bubbles: true }));
  ```
- **Wait for UI transitions:** `await new Promise(r => setTimeout(r, 500))`
- **Read page state:** `document.querySelector('[role="dialog"]')?.textContent`
- **Navigate:** `window.location.href = 'https://...'`
- **The `page` tool's `click_element` is not yet implemented on macOS** — always use `execute_javascript` with `.click()`.

**Common Electron app bundle IDs:**
| App       | bundle_id              |
|-----------|------------------------|
| Discord   | `com.hnc.Discord`      |
| Slack     | `com.tinyspeck.slackmacgap` |
| VS Code   | `com.microsoft.VSCode` |
| Obsidian  | `md.obsidian`          |

**CAVEAT:** OAuth/authorization flows (e.g., bot invite via
discord.com/oauth2/authorize) may not work inside the Electron app —
Discord's desktop app intercepts these. Fall back to providing the user
with the direct invite URL.

### Discord Channel Management via CDP

Creating text/voice channels, changing server name, etc:

1. **Create channel:** Click `[aria-label="Create Channel"]` near the
   "Text Channels" or "Voice Channels" header, fill
   `input[placeholder="new-channel"]` (native setter + input event),
   click the "Create Channel" button.
2. **Voice channel:** Select the voice radio button before naming. **Pitfall:** Discord's create-channel dialog defaults to Text type. If you fill the name and click "Create Channel" without explicitly selecting the voice radio button (`input[type="radio"][value="1"]`), the channel is created as text — even if you clicked the Create Channel button in the Voice Channels section. Always verify the radio selection before clicking create.
3. **Change server name:** Open server dropdown (click header area with
   `[class*="header"]`), click `[role="menuitem"]` containing "Server
   Settings", find the input holding the current name, use native
   setter + input event to update it.

### The Handoff Pattern (last resort)

When CDP launch isn't feasible (no permission to quit + relaunch, app
is stateful and can't be restarted):

1. Tell the user exactly what to click
2. After they confirm, capture a screenshot
3. The post-click dialog is often more cooperative than the main
   Electron shell

## React/Web Admin UIs — Text Input & Button Patterns

Google Cloud Console, AWS Console, and similar React-based admin UIs have
specific interaction patterns that differ from native macOS apps.

### Text Input in React Forms

React-controlled form fields need proper event propagation — `.value`
assignment alone is silently swallowed.

**Precedence for AXTextField:**
1. **`set_value`** (AXValue setter) — works reliably for AXTextField elements
   in Safari. Preferred first attempt.
2. **`type`** (CGEvent keystrokes) — works when the field has keyboard focus
   but may produce "unverified" results. Click the field first with
   `action='click'` to focus, then `type`.
3. **AppleScript `do JavaScript`** — requires "Allow JavaScript from Apple
   Events" enabled in Safari Develop menu. If enabled, you can use
   `document.querySelector('input').value = '...'` plus triggering a React
   change event, but this is fragile.

**Pitfall:** `type` via CGEvent may report "unverified" meaning the driver
couldn't confirm the text landed. Always verify with a follow-up capture.
If the field is still empty, fall back to `set_value`.

### Modal/Slide-out Panel Interaction

Google Cloud Console uses slide-out panels for adding users, editing settings,
etc. Key patterns:

- **Email chip/badge entry:** After typing an email in the "Add users" panel,
  you MUST press `return` to commit it as a badge before clicking Save.
  The counter ("0/100" → "1/100") confirms the email was registered.
  Without the Return step, Save silently discards the input.

- **Modal buttons with -25202 errors:** `AXPress` on Save/Confirm buttons
  in Google Cloud Console modals sometimes returns -25202. This is an
  accessibility framework rejection. Fall back to pixel coordinates:
  1. Find the button's index in the SOM
  2. Extract bounds from the SOM file: `grep` + regex on the persisted output
  3. Compute center: `[bounds[0] + bounds[2]/2, window_y_offset + bounds[1] + bounds[3]/2]`
  4. Use `action='click', coordinate=[cx, cy]`

### SOM Element Index Lookup (Fast, No JSON Parse)

When the SOM file is too large to parse as JSON (truncation, line prefix):
```bash
python3 -c "
import re
with open('/path/to/som.txt') as f:
    content = f.read()
matches = re.findall(r'\"index\": (\d+)[^}]*?\"label\": \"([^\"]*BUTTON_TEXT[^\"]*)\"', content)
for idx, label in matches:
    print(f'index={idx}, label={label}')
"
```
This regex approach works on truncated/tagged files that `json.loads` rejects.

### AppleScript Safari Interaction (No Permissions Needed)

When cua-driver is broken (duplicate MCP processes), use AppleScript as a
fallback to read Safari's state:

```bash
# Get current URL
osascript -e 'tell application "Safari" to get URL of front document'

# Get page title
osascript -e 'tell application "Safari" to get name of front document'

# Navigate to URL (opens new tab)
open -a Safari "https://..."
```

AppleScript requires no extra permissions for these read-only operations.
`do JavaScript` requires "Allow JavaScript from Apple Events" in Safari's
Develop menu — a manual toggle the user must enable.

### Safari Download Permissions

When automating file downloads from a new domain, Safari silently blocks
downloads until the user clicks "Allow" in a permission dialog. The dialog
shows up as AX elements at low indices. See
`references/safari-download-permissions.md` for detection, the
DriveThruRPG-specific workflow, and iCloud eviction patterns.

### Google OAuth Automation in Safari

Full consent-screen troubleshooting (org_internal, unverified app warning,
local server redirect capture): `references/google-oauth-consent-debugging.md`.

The full pattern for automated Google OAuth consent:
1. **Never** use `browser_navigate` — Google blocks headless browsers
2. Use `open -a Safari "<auth_url>"` instead
3. Poll the URL with AppleScript to detect state transitions:
   - `accounts.google.com/signin/oauth/error?authError=...` → blocked (org_internal, etc.)
   - `accounts.google.com/signin/oauth/warning` → unverified app interstitial
   - `localhost:1?code=...` → success, extract code from URL
4. For manual steps (sign-in, consent), tell the user exactly what to click
5. After the redirect, extract the auth code from the URL with AppleScript
6. **NEVER manually `open` to `localhost:8899` during an in-flight OAuth
   session.** Opening the local callback URL without the OAuth state/code
   parameters from Google causes `MismatchingStateError` and kills the
   session. Always let the script's `open_browser=True` or the explicit
   Google OAuth URL handle the redirect. If the user needs to re-open,
   use the full `accounts.google.com/o/oauth2/auth?...` URL, not
   `localhost`.

### "Look at the screen" — Trigger Rule

**Every time the user says "look at the screen" (or close variants like
"look at this", "watch this", "see this"), execute this protocol without
exception:**

1. Announce **"3... 2... 1..."** countdown before starting captures
2. Take **10 screenshots**, one per second
3. Analyze all 10 frames — look for animations, loading states, popups
   that may appear/disappear between frames

Do not skip or shortcut this. If mirroring is paused, still take all 5
(they'll show "Connection Paused") and report it.

**If the browser tool fails** because Chrome was deleted, do NOT burn turns trying to work around it. The fix is in `.env` (`AGENT_BROWSER_EXECUTABLE_PATH`) and takes effect on next session restart. For this session, use `computer_use(action="capture")` instead — it screenshots the desktop, not a web page, and works independently of Chrome.

### Hand Tremor — How to Handle

The user has a hand tremor. This does NOT mean avoid asking them to do
UI work. It means:

- **Expect misspellings, repeated letters, and imprecise typing** in
  their messages. Make educated guesses when text doesn't make sense
  given the context.
- **It's fine to ask them to tap buttons, navigate settings, or type
  values** on their phone or Mac. They can do it.
- **When stuck debugging, stop and pivot.** If the same approach has
  failed 2-3 times, step back and propose a meaningfully different
  path rather than iterating on the broken one.
- **Ask what they meant** if something is genuinely puzzling — don't
  guess past the point of uncertainty.
- **Do not attribute problems to the tremor.** If a URL ends up in
  the wrong field or a correction cycle takes longer, the problem is
  the debugging workflow, not the user's hands.

### Discord / Messaging — Single-Line Copyable Items

When delivering URLs, passwords, IP addresses, or any other values the
user needs to copy-paste into another app (Hermex, Safari, Tailscale),
**put each copyable value in its own message with nothing else.** Discord
mobile only supports copying full messages — the user cannot select and
copy partial text from a message. A URL or password buried in surrounding
text is unusable.

Always deliver copyable items as a standalone message:
```
100.116.128.73:8787
```

This applies to: URLs, passwords, API keys, IP addresses, file paths,
commands, and any other single value the user needs to copy.

### Thinking / Verbosity Level — Match the Task

**For simple, mechanical tasks, keep thinking minimal.** The user
prefers crisp, efficient interaction. Do not write multi-paragraph
analysis for a one-click task. When the task is straightforward
(checking a value, clicking a known button, reading a known file),
one-sentence thoughts are fine.

**Match the complexity of the response to the complexity of the task.**
If the user asks "where are we at" or "did X happen," a bullet list
of facts is better than a 3-paragraph exposition. Save deep analysis
for genuinely ambiguous or high-stakes decisions.

## Permission Management

### First-Time Setup

If `capture()` is completely empty (0×0 with no elements), check:

1. `hermes computer-use doctor` — runs a structured health check
2. If doctor shows `tcc_accessibility` or `tcc_screen_recording` as
   not granted, the user needs to:
   - Click "Open System Settings" on the CuaDriver prompt
   - Toggle CuaDriver ON in Privacy & Security → Accessibility
   - Toggle CuaDriver ON in Privacy & Security → Screen Recording

### After Granting Permissions

Permissions take effect immediately. If captures are still empty after
granting permissions, restart the cua-driver processes (see "Duplicate
MCP Process" fix above) — the daemon may have started before the TCC
grant was recognized.

## Gateway API Server

When configuring an external app to connect to the Hermes API server
on macOS:

- The API server listens on `0.0.0.0:8642` by default
- Verify with: `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8642/health` (should return 200)
- The API key for external connections is in `~/.hermes/.env` as `API_SERVER_KEY=...`
- Firewall check: `/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate`
- Get the Mac's LAN IP: `ipconfig getifaddr en0`

The correct URL format for the PAL app (and similar OpenAI-compatible
clients) is `http://<lan-ip>:8642` in Host mode, or the full path
`http://<lan-ip>:8642/v1` in Endpoint mode.

For detailed PAL-specific setup instructions, see `references/pal-iphone-app.md`.

## Hermes Desktop App Troubleshooting

When the Hermes Electron desktop app won't launch, won't connect, or
the user reports clicking "the app thingy" and nothing happens, see
`references/hermes-desktop-troubleshooting.md` — covers the stale
Dashboard.html trap, real app path, build hangs, and verification.

## Hermes Web UI + Tailscale Remote Access

When the user wants to access the Hermes Web UI from an iPhone (or any
remote device) over Tailscale with password auth and auto-start:

- Full setup guide: `references/hermes-webui-tailscale.md`
- Covers: clone → install → password gen → Tailscale auth → bind to
  0.0.0.0 → MagicDNS → launchd auto-start → iPhone URL

Key pitfall: must bind to `--host 0.0.0.0` not `127.0.0.1` to be
reachable over Tailscale. Always password-protect when binding to all
interfaces.

## macOS Disk Cleanup

When the Mac is low on free space and the user asks to "get rid of
bullshit," see `references/macos-disk-cleanup.md` for a ranked list
of safe-to-delete cache directories and their typical yields (usually
4-6 GB on a first pass).

## Python GUI Apps — App Name Discovery

When you launch a Python GUI app (PySide6, Qt, Tkinter, etc.) via `uv run`
or `python`, it shows up in `computer_use list_apps` as **`python3`**, NOT
as the project/repo name. The window title is correct (e.g. "Ghost Downloader"),
but the app name for `capture(app=...)` is always `python3`.

**Workflow:**

1. Launch the app in background: `terminal(background=true, command="cd ... && uv run python app.py", notify_on_complete=true)`
2. Call `computer_use(action="list_apps")` — look for `python3` with a recent-ish PID
3. Capture: `computer_use(action="capture", app="python3")`
4. If the PID doesn't match (multiple python3 processes), try each one

**Pitfall:** Do NOT try `capture(app="Ghost-Downloader-3")` or any project-name
variant — it will return a `<no on-screen window matched>` error. Always use
`python3` for Python GUI apps.

## Screenshot Token Cost Optimization

Computer-use captures burn significant context budget — a single 1,430-element
AX tree can consume ~150K tokens. The full cost breakdown and optimization
strategies are documented in `references/screenshot-cost-optimization.md`.

### Quick Wins (no code changes)

- **Use `max_elements=30`** on captures, raise to 100 only when `truncated_elements > 0`.
- **Use `mode='ax'`** when the screenshot isn't needed — skips image capture + aux vision call.
- **Switch aux vision to Google native free tier** to eliminate vision API costs:
  ```bash
  hermes config set auxiliary.vision.provider google
  hermes config set auxiliary.vision.model gemini-2.5-flash-lite
  ```

### Known Bug: max_elements Leaks in Aux Vision Path

When the main model is text-only (e.g. DeepSeek) and screenshots route through
`auxiliary.vision`, `_route_capture_through_aux_vision()` in `tool.py` line 829
returns the **full** elements array — it ignores `max_elements`. Only the
`summary` text respects the cap. This leaks ~21K tokens per capture. The
reference doc has the exact fix.
