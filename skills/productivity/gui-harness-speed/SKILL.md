---
name: gui-harness-speed
description: "Use when driving a GUI: fast-path facts and loops."
version: 3.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [gui, computer-use, performance, macos]
    related_skills: [cua-driver]
---

# GUI harness speed (this machine)

## When to Use

Before any task that drives a native app, and before any call to `computer_use` or the
`cua-driver` CLI. The `cua-driver` pack holds the loop. This file holds what the pack
cannot know: which of the two installed drivers is the right one, what a call actually
costs here, and the checks that stop a wasted one.

## Step zero: `gui-ready`

```bash
~/.hermes/bin/gui-ready            # JSON + exit 0 ready / 3 locked / 4 no daemon or perms / 5 split
~/.hermes/bin/gui-ready --restart   # kill a mismatched daemon, start the pinned one, re-report
```

It fixes three failure modes that each cost a real session:

- **Two installs, one socket.** Hermes' package manager pins `cua-driver` 0.52.0 at
  `~/.hermes/tools/cua-driver-0.52.0-darwin-arm64/`; an `/Applications` copy can be a
  different version with the same bundle id. Only one can own the daemon socket. When they
  disagree, every tool call fails with `incompatible daemon: contract version ... does not
  match SDK`, while `status` and `permissions` keep answering happily, so the failure looks
  like "the driver is broken" rather than "you ran the wrong binary". Measured 2026-12-12:
  20 calls out of 20 failed in that state, 20 out of 20 succeeded after repair. The pinned
  copy is the one that matters; do not "helpfully" update the `/Applications` copy.
- **Locked display.** Windows vanish from accessibility and input is refused; see fact 3.
- **Missing TCC.** A daemon started from a shell has no grant; the pinned bundle started
  through LaunchServices does.

## The fast path is upstream, so do not restate it

Follow the pack. One line each, with the reason:

- **Bounded reads.** `query` and `max_elements` cut what enters context. On a small tree the
  filter can cost more than it saves, so bound when the tree is big, read plain when it is
  not.
- **Diff reads.** `since:"latest"` returns changed rows instead of the window again.
- **One call, several actions.** `run_steps` with `observe:{}` runs a decided sequence and
  returns what changed, stopping at the first failure. Even one action belongs there.
- **Logic in one call.** `run_script` runs a sandboxed JS flow over the `cua` API for loops,
  branches and retries.
- **Crops.** `zoom` returns a padded crop of a region, which is how to ask a vision model for
  coordinates without paying for the whole frame.
- **Checkpoints, not per-action re-reads.** Verify after a meaningful change and before
  finishing.

`agent_display` (a virtual display for agent windows) exists in 0.73.x but not in the
pinned 0.52.0, and in the one test that reached WindowServer the requested window frame was
clamped back onto the main display anyway (`effect: unverifiable`, measured 2026-12-12).
Treat isolation as unsolved here; keep agent windows off screen by not launching them.

Why batching and crops, from measurement rather than taste: Agent Workflow Memory gained
24.6% and 51.1% relative success on Mind2Web and WebArena with fewer steps (ICML 2025);
compiled routines report $0.71 to $0.06 per task and 10.2 down to 1.8 model calls; PreView
gained +1.5 to +13.9 grounding-accuracy points from preprocessed crops with no retraining
(arXiv 2610.33645); OSWorld-Human found reflection costs 76% to 96% of task latency.

## What a call costs here (measured 2026-12-12, pinned 0.52.0, M1)

- One read of a Chrome window: **136 ms**, 2.1K characters of output.
- Tree plus screenshot: **244 ms**, 2.5K characters.
- `zoom` crop of 400x300: **71 ms**.
- A bounded `query` read on a small tree: **242 ms**, slower than the full read, because the
  filter walks the tree too.
- Input is the expensive verb. Three `press_key` calls back to back: **3.17 s**. The same
  three actions inside one `run_steps` with `observe`: **1.62 s**, verdict included. That
  halving is the whole argument for batching, and it grows with every action added.
- Historical, old binary, Finder window: tree-only 0.43 s and ~98 KB against 0.56 s and
  ~482 KB with the image. Re-measure before quoting those as current.

## Local facts (this machine, this wrapper)

1. **The wrapper is coarser than the CLI.** `computer_use` `capture(mode='ax')` returns a
   compact element list; pass the payload's `index` as-is (0-based, verified 2026-11-10:
   `element: 57` was `AXButton "Size"` in Finder, though the tool text says 1-based). For
   anything multi-step, the CLI is the stronger road.
2. **Two coordinate spaces, one error class (measured 2026-11-10).** Display 2560x1600
   Retina reported as 1440x900 points at `scale_factor=2.0`; the wrapper's screenshot comes
   back 1568 wide while AX frames are in window points, a 1.0889x mismatch worth up to ~90 px
   at the far edge. Click by element token, or force a CLI capture with `max_dimension:1440`
   and work 1:1.
3. **A locked screen blinds the harness.** With the display asleep or locked, every app's
   windows vanish from accessibility: `ax_window_count: 0`, `elements: []`, routes refused
   with `screen_locked` (verified 2026-12-12). An empty tree is not a window without
   controls. Stop and say so; headless work is unaffected.
4. **Launch can put a window on his screen.** A hidden `launch_app` on TextEdit restored its
   last state and raised an Open panel (`is_on_screen: true`) on 2026-12-12. Pass a document
   URL where possible, and read `list_windows` immediately after launching.
5. **`kill_app` is gated.** In standard mode it may terminate only a process proven launched
   by the current runtime; a refusal is final. Clean up an app you disturbed with its own
   quit, never by force.
6. **Canvas controls have no AX name.** Foundry's pause toggle is a 20x20 canvas glyph whose
   AX neighbour sat at a different x. Zoom the region, confirm by eye, click the centre.
7. **Chromium inputs ignore AX writes.** `type_text` injects via `AXSetAttribute` and
   silently no-ops in Chromium fields (verified 2026-11-10); click the field and use
   `press_key`, or use the browser tools when the page is bound.
8. **Screenshots need a real directory.** `/tmp` is refused; use `~/.hermes/cache/scratch/`.

## Driver state (2026-12-12)

- Selected driver: `~/.hermes/tools/cua-driver-0.52.0-darwin-arm64/`, the Hermes PM pin. It
  has `run_steps`, `run_script`, `zoom`, `verify_state` and `since` diffs already; 61 tools.
- Also present: `/Applications/CuaDriver.app` at 0.73.7, installed by an update before the
  split was understood, and a 0.28.2 bundle kept at `~/.cua-driver/backup-0.28.2/`. Neither
  should be started: `open -a CuaDriver` resolves by bundle id and can pick the wrong one.
  Use `gui-ready --restart` instead, which starts the pinned bundle by path.
- TCC is held by bundle id `com.trycua.driver` (team `YCK386LBJ7`), so permissions survived
  the version churn; `permissions status` read both on throughout.

## Constraints

- M1 / 8 GB: no local 7-8B VLMs. OmniParser declined by the user, 2026-11-09.
- Never edit the vendored pack at `~/.cua-driver/skills/cua-driver`; `cua-driver skills
  update` owns it. Local law lives here.
