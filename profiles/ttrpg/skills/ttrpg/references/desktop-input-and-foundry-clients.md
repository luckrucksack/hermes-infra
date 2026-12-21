# Desktop input, hidden clients, and what the research says

Companion to `bot/skills/ttrpg-screen-ops.md`. That file is the rules; this one
is where the rules came from, what was measured on this Mac, and what is still
just literature.

## What was verified on this machine (2026-12-11, macOS 27.0.1, Foundry v14)

1. **The world on screen.** Foundry runs locally from `/Applications/FoundryVTT.app`
   on port 30000 with world `deltagreen`. At the time of writing the owner's visible
   client sat on scene `Malmstrom AFB` (`qd6pvIihYO3H9BUG`), open in two Chrome
   windows: an app-mode window launched as
   `--user-data-dir=~/Library/Application Support/FoundryClient --app=http://localhost:30000`,
   and a normal Chrome window with the same world plus two Delta Green tabs.
   Users online: `mcp-api` (Assistant GM, via the MCP socket) and `the owner` (Player).
2. **The canvas road was closed.** `bridge/foundry/vtt.py status` read
   `"foundry_client": false` with the world plainly visible on screen, because
   the bridge module only polls its queue when `game.user.isGM` is true and no
   GM-role browser client was connected. Every canvas command in that state
   returns 503.
3. **A hidden GM client fixes it.** Two routes were tried. A `browser_exec`
   session (headless Chromium) loaded `http://localhost:30000`, submitted
   `#join-game-form` with the `Gamemaster` option, and reached `game.user.isGM =
   true`; `vtt.py status` read `"foundry_client": true` within seconds. That route
   dies with the session: Hermes reaps an idle browser after about two minutes,
   and `foundry_client` read false again shortly after. The durable route is
   `bridge/foundry/gm-client.mjs ensure`, which launches its own detached headless
   Chromium (profile `~/.ttrpg_gm/gm-client-profile`, debugging port 9222), joins
   the same seat, and stays up across turns. Verified: `ensure` returned
   `{ok, ready, user: Gamemaster, isGM: true, scene: Malmstrom AFB}`, `vtt.py
   status` read true, `vtt.py scene list` returned 28 scenes through the queue,
   the window list was unchanged, and the frontmost app was still Chrome.
4. **Headless needs software GL.** With `--disable-gpu` the page sits on
   Foundry's splash forever: `document.body` is just "Delta Green / Version 14
   Build 365" and `#join-game-form` never appears. `--use-gl=angle
   --use-angle=swiftshader --enable-unsafe-swiftshader` gives WebGL 2.0 and the
   client boots normally.
5. **Two races, both real.** The join form is drawn by the client app after boot,
   so a submit fired on the first tick finds an empty document. The bridge
   module's first queue poll also lands a few seconds after `game.ready`. A cold
   start therefore needs roughly fifteen seconds before `vtt.py status` can be
   trusted; a single early check will read false and be wrong.
6. **The join page is a form, not a user list.** Foundry v14 renders
   `#join-game-form` with `select[name=userid]`; `mcp-api` is present but
   `disabled` because the socket already holds it; `Gamemaster` has no password.
   Submit the form, do not click a row. The page also throws a
   "requires 1024x768" warning under a small viewport, which
   `Emulation.setDeviceMetricsOverride` resolves and which does not block play.
7. **Background capture does not steal focus.** `computer_use` `capture` of the
   System Settings window while Chrome was frontmost returned that window's
   contents, and `frontmost` still read Google Chrome afterwards. Window-targeted
   capture is safe to use while he is working.
8. **Two driver installs, one socket.** Hermes' package manager pins
   `cua-driver` 0.52.0 under `~/.hermes/tools/`; an `/Applications` copy was
   updated to 0.73.7 the same day with `cua-driver update --apply`. Both answer
   to bundle id `com.trycua.driver`, and only one daemon can own
   `~/Library/Caches/cua-driver/cua-driver.sock`. With the mismatched pair, 20
   out of 20 tool calls failed (`incompatible daemon: contract version does not
   match SDK`) while `status` and `permissions` still answered. The pinned copy
   is the working one; `~/.hermes/bin/gui-ready` detects the split (exit 5) and
   `--restart` repairs it, after which 20 of 20 succeeded. Permissions survived
   throughout because TCC keys on bundle id and team, not on version.
9. **A locked screen blinds GUI input.** Verified the same day: with the display
   asleep, `get_window_state` returned `ax_window_count: 0`, no elements, and every
   route refused with `screen_locked`. The headless Foundry client was unaffected
   (`vtt.py status` read `foundry_client: true` throughout), which is the argument
   for keeping canvas work on the queue rather than on pixels.

## Where the state lives (routing)

Microsoft's Hybrid Computer Use paper and its MCP implementation both argue the
single largest reliability lever is choosing the channel by which process owns
the state, not by what the agent can see: file data through the shell, an open
document through the owning app, web pages through the open browser session,
canvas pixels through the editor. Starting at pixels is the expensive path.
arXiv 2610.41432, https://microsoft.github.io/Hybrid-Computer-Use/

The same document carries the two guards worth copying into any harness: a
target guard that re-resolves an element immediately before acting and refuses
(rather than redirecting) if it moved, was replaced, or became ambiguous, and a
layout guard that blocks coordinate input when the window stack or geometry no
longer matches the screenshot the coordinates were planned from.

## Observation: tree plus pixels, never one alone

- Accessibility trees give role, name, value and state; screenshots give colour,
  position, occlusion and canvas content. Treat disagreement between them as its
  own state and refresh before acting, rather than averaging the two.
  https://stanleycyang.com/writing/ground-computer-use-screenshots-accessibility-trees
- Coverage is the tree's weakness. Screen2AX (arXiv 2507.16704) puts it near 33%
  of macOS apps exposing a complete tree, which is why a pixel path has to exist
  at all.
- Cheap pixels beat expensive pixels: diff crops around the action plus
  Set-of-Mark overlays outperform full-frame reasoning and cut context cost
  (arXiv 2608.24015). Full desktop screenshots are the expensive default.

For Foundry specifically this matters less than usual: the canvas is exactly the
"canvas-like app with no useful tree" case, and the world API is a far better
observer than either channel.

## Action: background first, and Chromium's exception

- macOS routes a normal synthesized click through the HID stream, which moves the
  cursor and activates the window as a side effect. `CGEventPostToPid` delivers to
  a process instead; `SkyLight`'s `SLEventPostToPid` and the
  focus-without-raise pattern (borrowed from yabai) extend that to AppKit-active
  routing without touching the z-stack.
  https://cua.ai/blog/inside-macos-window-internals
- Chromium filters synthesized events at the renderer IPC boundary: a click that
  arrives without the telemetry a real HID gesture carries is dropped silently.
  Mouse-move and scroll are worse, because Chromium only delivers tracking-area
  events to the active app. The documented workaround is the DevTools Protocol
  (`Input.dispatchMouseEvent`), which injects into Blink and skips AppKit.
  http://www.yushaw.com/writing/codex-background-computer-use
- Window capture without activation is a solved problem: ScreenCaptureKit by
  window id works even when the window is fully occluded.
  https://github.com/hyprcat/mac-cua

Practical reading: for anything inside a web page, desktop background input is
the wrong tool and CDP is the right one. For native dialogs, background delivery
plus a fresh capture is sound.

## Verification: self-report is the failure mode

- Agents that grade their own success report failure as success roughly 90% of
  the time; deterministic post-condition checks beat LLM judges
  (arXiv 2608.27808, 2608.30207). This is why the skill insists on reading the
  world back rather than trusting a tool's `ok`.
- Never auto-replay an ambiguous action. Duplicate submission is the standard way
  an agent causes the same damage twice.

## How good the models actually are

The 2026 numbers are worth keeping in view, because they set the expectation for
how much of this should be delegated to a vision model:

- EvoCUA-32B: 56.7% on OSWorld-Verified, the open-weights state of the art
  (arXiv 2601.15876).
- UI-TARS-2: 53.1% OSWorld, 50.6% WindowsAgentArena (arXiv 2509.02544).
- OpenCUA-72B: 45.0%.

Roughly half of open-ended desktop tasks get done. That is not a reason to avoid
the screen, it is a reason to make the screen the last road rather than the first
and to verify every step that does use it.

## The Foundry-side facts this rests on

- The bridge is a command queue, not a socket into Foundry: `POST /exec/request`
  parks an operation and blocks, `GET /exec/queue` hands it to a client
  identifying as `x-foundry-client: 1`, `POST /exec/result` resolves it.
  `bridge/ttrpg-gm-bridge/scripts/module.js` polls that queue on a GM client and
  runs each operation with Foundry's own API.
- No connected GM client therefore means 503, by design. A fabricated scene is
  worse than a missing one.
- Coordinates in `vtt.py` are fractions of the image, converted client-side
  against the scene's own width and height. See
  `bot/skills/references/vtt-canvas-operations.md`.

## Sources

- Microsoft, Hybrid Computer Use: https://microsoft.github.io/Hybrid-Computer-Use/ ,
  arXiv 2610.41432
- Grounding computer-use agents with multimodal context:
  https://stanleycyang.com/writing/ground-computer-use-screenshots-accessibility-trees
- Cua, inside macOS window internals (SkyLight, background multi-cursor):
  https://cua.ai/blog/inside-macos-window-internals
- Codex-style background computer use without focus steal:
  http://www.yushaw.com/writing/codex-background-computer-use
- mac-cua (CGEventPostToPid, ScreenCaptureKit by window id):
  https://github.com/hyprcat/mac-cua
- EvoCUA: https://arxiv.org/html/2601.15876v1
- UI-TARS-2 technical report: https://arxiv.org/html/2509.02544v2
- Hypothesis-free survey of the harness literature, with per-claim citations
  (tree vs pixels, Screen2AX coverage, self-report failure, SoM, guards):
  https://github.com/Zfinix/aster/blob/main/docs/COMPUTER-USE.md
