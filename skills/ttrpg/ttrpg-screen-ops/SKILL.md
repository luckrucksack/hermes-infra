---
name: ttrpg-screen-ops
description: "Use to observe or drive the Mac screen without taking it."
author: Hermes Agent
license: MIT
version: 1.0.0
metadata:
  hermes:
    category: ttrpg
    tags: [foundry, screen, desktop, computer-use, chromedp, gm]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# The screen is his, the table is shared

## When to Use

Use to observe or drive the Mac screen without taking it.

The owner is sitting at that Mac while the game runs. The bot's hands are allowed on
the table. They are not allowed on his desk.

Every rule below comes from one failure: a session that needed to move a scene,
found no client listening for commands, and got there by clicking through the
visible Chrome windows. To a person in the chair, that reads as the screen
switching around at random, with his own Foundry window being used as somebody
else's mouse pad.

## 1. The rule

Nothing the bot does may raise a window, move the cursor, switch his tab, drag
him to another Space, or type into a field he can see. If an action would show up
on his screen without him asking for it, it is a visible act and it needs to be
named before it happens, or it does not happen.

Observation is free. Contact is not. A capture costs him nothing, a click costs
him his concentration.

## 2. Route by where the state lives

Same principle the desktop-agent literature settled on: pick the channel by
which process actually owns the thing you want to change, and only fall back to
pixels when no channel reaches it. In order:

1. **World documents and world state.** The Foundry API: MCP tools for actors,
   items, journals, scenes. No screen, no browser, no clicking.
2. **The canvas: active scene, tokens, drawings, pings, chat.** `bridge/foundry/vtt.py`
   through the exec queue. This needs exactly one GM client alive in the world,
   and that client can be invisible (section 3).
3. **A web page that is not Foundry.** The agent's own hidden browser session
   (`browser_exec`), never the window he is looking at.
4. **Settings, files, configs, and anything else not held open by a running app.**
   Shell, CLI, or the config file. Editing a running app's cached settings from
   underneath it loses the edit.
5. **A canvas the API cannot address, or a native dialog with no other path.**
   Desktop input, background delivery, and only after the four roads above were
   actually tried and named as failed.

Skipping straight to step 5 is how the thrash happened.

## 3. Step 0 of any session that touches the canvas: your own client, hidden

`vtt.py` does not talk to Foundry. It parks a command and waits for a client
running the bridge module in a GM seat to collect it. No such client means every
canvas command returns 503, and 503 is the exact condition that tempts a bot to
start clicking.

One command, and it is idempotent:

```bash
node ~/ttrpg_gm/bridge/foundry/gm-client.mjs ensure    # ok, Gamemaster, isGM true, ready true
python3 ~/ttrpg_gm/bridge/foundry/vtt.py status        # then: "foundry_client": true
```

`gm-client.mjs` starts a headless Chromium with its own profile
(`~/.ttrpg_gm/gm-client-profile`) and its own debugging port (9222), loads the
world, joins the GM seat through Foundry's own join form, and leaves it running.
Nothing appears on the desktop and nothing takes focus. The other verbs:
`status` (what is up, which world, who am I), `stop`, and `eval "<expression>"`
(run JS in the game page, which is how you read world state without a canvas op).

Three facts about this seat, all verified on this machine:

- The GM user is named `Gamemaster`, has no password, and joins with one form
  submit. Select it by its label, never by its id; the id changes if the world is
  rebuilt.
- `mcp-api` appears in the same dropdown, disabled, because the MCP server
  already holds that connection. Do not try to log in as it.
- Two waits are real. The join form is drawn after the client app boots, so a
  submit fired on the first tick lands in an empty document and looks like a
  hung login. The bridge module also needs a few seconds for its first poll
  before `vtt.py status` reads true. Budget about fifteen seconds for a cold
  start and do not conclude failure before that.

A hidden client is not a second GM at the table. It is the bot's own hands
holding the same world. It costs the owner nothing and it makes every later canvas
call an API call.

Fallback, if the script cannot run on some machine: a named `browser_exec`
session pointed at `http://localhost:30000` with the same form submit works for
a few minutes, but Hermes reaps idle browser sessions, so the seat disappears
between turns and `vtt.py` goes back to 503. Prefer the script.

## 4. Observing him without touching him

- `computer_use` `action="list_windows"` is read-only and answers the question
  the bot actually has most often: which window is he in, and does he already
  have the world open.
- Capture by window or by app (`window_id`, or `app="Google Chrome"`). Verified
  on this Mac: capturing a background app's window did not change the frontmost
  application, and the capture came back with its contents. The composited
  `app="screen"` grab is also free, and is the right choice when the question is
  "what does his whole desk look like right now".
- Read state from the world API when the question is about the world. A
  screenshot answers "is it visible and legible"; `vtt.py scene list`,
  `scene.tokens.size`, `game.paused` answer "is it true". They are different
  questions and the cheap one is usually the API.

## 5. The one act that is always visible: changing the scene

The active scene is world state. Activating one moves the map under every
connected player, including the window he is reading. That is the table working
as designed, and it is also the single most disruptive thing the bot can do
without a word.

- Say it before doing it, in the same message as the beat that motivates it. One
  clause: "Moving to Helena, the LEC." not a paragraph about scene management.
- Prefer the scene he is already on. Draw the circle, arrow the road, ping the
  door. Most beats need a mark, not a change of venue.
- Never flip two scenes in one message, and never activate a scene to check
  whether it exists. `scene list` answers that without moving anything.
- If he is mid-scene and the map has to change, that is a moment in the fiction.
  Write the transition, then change the scene.

## 6. When the screen is the only road left

Sometimes it genuinely is: a Foundry dialog the API cannot reach, a native
confirmation, a control with no semantic handle. The GUI doctrine for that road
is the fleet's `cua-driver` skill plus the local overlay in
`gui-harness-speed`; do not restate it here. Three facts from the 0.73.7 driver
(2026-12-12) that change this table:

- `run_steps` with `observe:{}` fires a decided sequence in one call and returns
  only what changed. `run_script` runs a small JavaScript flow for loops and
  branches. Both are cheaper than one call per click, and both keep every action
  in the same permission envelope as a single call. Measured here: three key
  presses cost 3.17 s as separate calls and 1.62 s as one batch.
- A virtual display (`agent_display`) is not available in the driver build this
  fleet actually runs, and the one experiment that created one had its window
  frame clamped back onto the main screen. Do not plan around it. For a second
  Foundry client, the headless browser in section 3 is still the answer, and it
  does not depend on a display at all, which matters below.
- Before any GUI call, run `~/.hermes/bin/gui-ready`. Two installs of the driver
  share one socket, and a version mismatch there fails every call while the
  status commands still look healthy. The preflight names the split and
  `--restart` repairs it.
- A locked or sleeping display hides every app's windows from accessibility and
  refuses all input with `screen_locked`. An empty element list in that state is
  not a window without controls. The headless GM client is unaffected, so canvas
  work through `vtt.py` keeps working while the Mac is locked and GUI work does
  not. The GM should not be driving pixels during a session anyway.

Then:

- **Background delivery only.** `computer_use` defaults to routing input to the
  target window without raising it or moving the cursor. Keep that default.
- **Fresh capture, element index, one action, verify.** Element indices are
  valid only for the capture that produced them. After any state change, capture
  again before the next click.
- **Chromium eats background input.** Inside a Chrome page, mouse-move and
  scroll sent as background desktop events can be dropped before the renderer
  sees them. The fix for web content is not a bigger hammer, it is the page's
  own debugging channel: drive the hidden session over CDP.
- **Foreground delivery is a visible act.** It fronts the window and takes his
  focus. It needs his yes, said in the conversation, for that action.
- **Never blind-retry.** A click that produced no visible change is a click whose
  outcome is unknown. Re-capture, re-read, then decide. Duplicate submission is
  the classic way an agent does damage twice.

## 7. Receipts are not outcomes

The driver reports that an event was posted. That is not the world changing.
After every write, read the thing back:

- Canvas: `canvas.scene.name`, `scene.levels.contents[0].background.src`,
  `scene.tokens.size`, `scene.drawings.size`, `game.paused`.
- Actors: the sheet's own fields through the MCP read path, not a cached mirror.
- Then, when the question is whether he can see it, one vision pass on a window
  capture. That is the only check that catches a correct object that is
  off-canvas, too small, or behind the pause overlay.

## 8. Leave the desk as you found it

End of turn: no raised window, no moved cursor, no half-typed text in a field, no
extra tab. Then reopen with the same care. He notices state that has drifted, and
he is right to; a desk that moves on its own is a desk you stop trusting.

## 9. What the failure looked like, so it is recognised next time

Three visible symptoms, one root cause.

- Two Chrome windows held the same world, so "the client" was never one thing.
- `vtt.py status` read `foundry_client: false`, so the command road was closed
  while the world was plainly on screen.
- With the road closed, the only remaining path was the visible UI, and the
  visible UI is exactly the thing that cannot be used on somebody else's desk.

The fix is structural, not behavioural: a GM client that is never on screen
(section 3), so the canvas road is always open and the screen road is never
needed. A browser session the harness reaps is not that client; it works for two
minutes and then quietly puts you back where you started.
