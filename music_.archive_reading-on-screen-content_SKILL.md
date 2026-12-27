---
name: reading-on-screen-content
description: "Read text from native macOS apps that don't expose accessibility (AX) trees — Apple Notes, canvas-based apps, custom UI frameworks. Uses cua-driver screenshot capture + vision_analyze to extract on-screen text when AX tools fail."
---

# Reading On-Screen Content from Native Apps

Some macOS native apps (Apple Notes, canvas-rendered UI, custom-drawn apps) don't expose their content through the accessibility (AX) tree. When `cua-driver get_window_state` returns `ax_tree_empty`, you can still read the content visually.

## Prerequisites

- cua-driver installed (`hermes computer-use install`)
- macOS Screen Recording permission granted to CuaDriver
- MCP server wired in Hermes config

## The Technique

### Step 1: Find the app and window

```bash
cua-driver list_windows | python3 -c "
import json,sys
data = json.load(sys.stdin)
for w in data.get('windows', []):
    if 'Notes' in w.get('app_name',''):
        print(f\"pid={w['pid']} wid={w['window_id']} title={w.get('title','')}\")
"
```

### Step 2: Capture screenshot from the window

```bash
echo '{"pid":<PID>,"window_id":<WID>}' | cua-driver get_window_state
```

The response includes a `screenshot_png_b64` field with a base64-encoded PNG.

### Step 3: Save and analyze the screenshot

```python
import json, base64

# Save base64 to file
png_bytes = base64.b64decode(screenshot_b64)
with open('/tmp/screenshot.png', 'wb') as f:
    f.write(png_bytes)

# Then call vision_analyze(image_url='/tmp/screenshot.png', question='Read all text visible')
```

### Step 4: Use extracted information

Pass the vision result directly back to the user or use it to drive further actions.

### Step 5: Share the capture with the user

When the user asked you to "look at the screen" (or you're describing their
screen state), ALWAYS attach the saved screenshot to your reply as
`MEDIA:<path>` — text-only window descriptions cause confusion loops
(user: "I don't know what you're talking about"). The image synchronizes
both of you instantly. Also compare your capture against any photo the user
sent — the frontmost window YOU see must match what THEY are looking at
(window-table z-order can disagree with the user's actual view, especially
with stray windows on top).

## iPhone Mirroring (Apple's Screen Mirroring)

- iPhone Mirroring appears in `list_apps` and can be captured with `computer_use(action="capture", app="iPhone Mirroring")`
- The window is typically positioned at the top-right of the display (e.g. bounds `[1094, 30, 346, 760]`)
- If capture returns 0x0 on first try after cua-driver restart, call `focus_app(app="iPhone Mirroring")` first, then capture
- The iPhone's screen content is rendered as a visually rich layer inside this window — SOM overlays may not render over it, but `mode="vision"` can read the content
- Vision analysis via auxiliary model works well for reading config screens, text fields, buttons, and API keys displayed on the phone
- The AX tree shows the menu bar items plus the window frame — the actual iPhone UI is rendered as inaccessible pixel content, so reading requires vision mode
- ⚠️ **CGEvent text input (`type` action) does NOT work through iPhone Mirroring** — clicks register as touch events on the iPhone, but Mac keyboard events (Cmd+A, typing, etc.) are NOT forwarded to iOS text fields. You cannot type into text fields on the mirrored iPhone screen programmatically. Describe what the user needs to type and ask them to do it on their phone.
- iPhone Mirroring disconnects if the user unlocks and uses their phone — it shows "iPhone Mirroring ended due to iPhone use. Lock your iPhone to connect." plus a Connect button. The user needs to lock their phone and reconnect.
- The iPhone status bar (time, battery, signal) is visible at the top of the mirroring window

## CuaDriver Restart When Captures Return 0x0

If `computer_use(action="capture")` returns width=0, height=0 even though `list_apps` and `focus_app` work and `hermes computer-use doctor` passes, cua-driver's daemon processes are stale:

1. Run `hermes computer-use doctor` first to confirm permissions (Accessibility + Screen Recording) are granted
2. Check for duplicate MCP processes — if more than one `cua-driver mcp` process exists, the socket may be contested:
   ```bash
   ps aux | grep 'cua-driver' | grep -v grep
   ```
3. Kill ALL cua-driver processes:
   ```bash
   pkill -f 'cua-driver'
   ```
4. Clean up stale socket and PID files — **important**: the old socket can block a fresh serve from starting:
   ```bash
   rm -f ~/Library/Caches/cua-driver/cua-driver.sock ~/Library/Caches/cua-driver/cua-driver.pid
   ```
5. Restart **serve** first, then **mcp** second — order matters because MCP connects to the serve socket at startup:
   ```bash
   # Start serve daemon (background)
   terminal(background=true, command="/Applications/CuaDriver.app/Contents/MacOS/cua-driver serve")
   # Then start MCP bridge (background)
   terminal(background=true, command="/Users/chriscoon/.local/bin/cua-driver mcp")
   ```
6. Verify with `computer_use(action="list_apps")` — if returns empty, something is still wrong; re-run doctor

## Duplicate MCP Process Detection

If `computer_use(action="list_apps")` returns empty even though doctor says things are fine, you likely have multiple `cua-driver mcp` processes competing for the socket:

```bash
ps aux | grep 'cua-driver' | grep -v grep
```

If you see more than one `cua-driver mcp` process, kill all of them and restart one.

## iPhone Mirroring (Apple's Screen Mirroring)

- iPhone Mirroring appears in `list_apps` and can be captured with `computer_use(action="capture", app="iPhone Mirroring")`
- The window is typically positioned at the top-right of the display (e.g. bounds `[1094, 30, 346, 760]`)
- If capture returns 0x0 on first try after cua-driver restart, call `focus_app(app="iPhone Mirroring")` first, then capture
- The iPhone's screen content is rendered as a visually rich layer inside this window — SOM overlays may not render over it, but `mode="vision"` can read the content
- Vision analysis via auxiliary model works well for reading config screens, text fields, buttons, and API keys displayed on the phone
- The AX tree shows the menu bar items (File, Edit, View, Window, Help) plus the window frame — the actual iPhone UI is rendered as inaccessible pixel content, so reading requires vision mode
- ⚠️ **CGEvent text input (`type` action) does NOT work through iPhone Mirroring** — clicks register as touch events on the iPhone, but Mac keyboard events (Cmd+A, typing, etc.) are NOT forwarded to iOS text fields. You cannot type into text fields on the mirrored iPhone screen programmatically. Use `set_value` on AXValue-settable elements when available, or ask the user to type directly on their phone
- iPhone Mirroring disconnects if the user unlocks and uses their phone — it shows "iPhone Mirroring ended due to iPhone use. Lock your iPhone to connect." and a Connect button appears. The user needs to lock their phone and reconnect
- The iPhone status bar (time, battery, signal) is visible at the top of the mirroring window
- The note list and content area are rendered as a non-AX canvas
- `get_window_state` returns `ax_tree_empty` with `escalation.recommended = "px"`
- The screenshot will contain all visible note content — use vision to extract specific notes
- Use the note list in the screenshot to identify which note to target, but you can't click on non-AX elements — ask the user to navigate to the right note, or use terminal commands like `memo notes --view N` if memo CLI is available

## Pitfalls

- **AX tree is empty** doesn't mean the app is broken — it just means pixel-level access is the only option
- **Large screenshots** can be slow to encode/decode — expect delays with 700KB+ base64 payloads
- **Screen Recording permission** is required — without it, the screenshot will be blank/missing
- **Accessibility permission** is needed for clicking/interacting, but NOT for just reading screen content
- **Vision models have context limits** — very dense screens or tiny text may not be perfectly read
