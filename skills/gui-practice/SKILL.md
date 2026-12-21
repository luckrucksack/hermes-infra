---
name: gui-practice
description: "Use when practicing GUI control: drills + scorecard."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [gui, computer-use, practice, metrics]
    related_skills: [gui-harness-speed, cua-driver]
---

# GUI practice loop

## When to Use

When the user asks to practice or improve GUI control, after a harness change, or when a GUI task needed more than two attempts. Pair with `gui-harness-speed` (the measured fast path).

## The Loop

1. Pick one drill from the catalog.
2. One timed attempt. Record the method: `ax-token`, `pixel`, or `keyboard`.
3. Verify with a **fresh capture** — a state change, not a feeling.
4. Append one line to `~/.hermes/practice/gui_scorecard.jsonl`:
   `{"ts":"<ISO>","drill":"D1","method":"ax-token","pass":true,"ms":1234,"notes":"..."}`
5. On failure, write the lesson as a rule in `gui-harness-speed` — rule, not story.

## Drill catalog (pass criteria)

- **D1 sidebar-tab-ax** — click a Foundry sidebar tab by element token. Pass = that tab's panel header (e.g. "Search Scenes") appears in the next tree.
- **D2 sidebar-tab-pixel** — same tab by 1:1 pixel coords (`max_dimension=1440`). Pass = same header appears.
- **D3 menu-keyboard** — open a Chromium overlay menu, select an item with `down`/`return`. Pass = the control's value changes.
- **D4 text-entry** — type into a search/chat field. Pass = the AX value equals the typed string.
- **D5 drag-pan** — drag the canvas. Pass = canvas pixels change while the UI stays stable.
- **D6 pause-toggle** — toggle Foundry pause via the UI. Pass = the pause overlay appears/disappears (bridge confirms `game.paused`).

## Scoring

Track attempts-per-pass and wall time. A method that needs >2 attempts gets a harness fix, not more practice. Re-run the catalog after any change to `computer_use` or `cua-driver`.

## Rules

- Never practice destructive actions (delete, move tokens) outside a sandbox world.
- One variable per drill: same window, same target, same method.
- A drill that passes by luck still gets logged — luck is data.
