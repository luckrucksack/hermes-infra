---
name: gemini-app-door
description: "Use when reading the Gemini Mac app's chats from the CLI."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [gemini, macos, accessibility, cua-driver, conversations, read-only]
metadata:
  hermes:
    tags: [gemini, macos, accessibility, cua-driver, conversations, read-only]
    related_skills: [cua-driver, video-transcribe]
---

# Reading the Gemini Mac app's conversations from the command line

## When to Use

The user wants his Gemini conversations read from the command line: list recent
threads, read one by id, hand a thread's text to another tool. Not for the Gemini
CLI or Antigravity (`~/.gemini`, a different product), and not for anything that
writes, sends or deletes inside the app.

The door is `ask gemini list|read` (`~/.hermes/bin/ask`; the old
`~/.hermes/bin/gemini-door` name is a shim that execs it, implementation in
`~/.hermes/bin/doors/gemini_app.py`). It reads `/Applications/Gemini.app`
(bundle `com.google.GeminiMacOS`) through the macOS accessibility tree with
`cua-driver`, because the app has no token door and no local conversation store.

```
ask gemini list                 # recent threads: index, id, title
ask gemini list --json
ask gemini read 0               # newest thread, full transcript
ask gemini read c_0a7b9e04883187a5
ask gemini read "Oven"          # title substring (must be unambiguous)
ask gemini read 1 --json        # {requested, window_title, opened, blocks}
```

Exit codes: `0` ok, `2` cannot check (app not running, driver down, no readable
window), `3` no/ambiguous match, `4` the app would not open the conversation.

What it does to the app: presses sidebar rows with AX actions and wheels the
sidebar with background events. It never raises a window, never moves the
cursor, never types, never touches the app's data directories, and never writes
anything. It leaves the app on whatever conversation it last opened, which is
the one visible state change; a capture costs the user nothing.

## The route, and why not the credential

Google's servers hold the conversations, the app is the only signed-in client,
and nothing exportable carries that session:

- `~/Library/Application Support/com.google.GeminiMacOS/Data/user1/auth` (2 KB)
is 12 lines of ~7.9-bit/byte binary, no base64 or hex runs: an encrypted or
serialized blob, not a cookie jar, not a JWT. Nothing parses it.
- The keychain holds exactly one relevant item: generic password, service
`gemini`, account `antigravity`. That is the Antigravity CLI's credential, not
the app's, and reading it needs an interactive grant.
- `~/.gemini/jetski-standalone-oauth-token` is the Gemini CLI's OAuth token and
it is expired (2026-11-05); `oauth2.googleapis.com/tokeninfo` answers HTTP 400
`invalid_token`. Its scope is Code Assist, which does not serve chat history.
- The app's own chat cache (`~/Library/Caches/.../Gemini/user1/ChatInfo2.store`)
has been deleted from disk while pid 934 still holds it open (`lsof +L1`), so it
cannot be opened by path.

The UI is therefore the door, and it works because the app is signed in and the
AX tree exposes the whole thread, not just the viewport.

## When the app has no window: the browser page

The app is not always running, and it has no window more often than not. The
second door is `ask gemini page` (old `~/.hermes/bin/gemini-page` is a shim;
implementation in `~/.hermes/bin/doors/gemini_page.py`): it opens
`https://gemini.google.com` in Safari, waits up to a minute for a Gemini
window, and reads the **current conversation** from the accessibility tree of
the web page (`AXWebArea`, then `AXStaticText`/`AXHeading`/`AXTextArea` in page
order). It writes a transcript under `~/.hermes/transcripts/<date>/` and prints
the path.

It needs a Safari session signed in to Google. Signed out, the page shows a
Sign in button and the tool exits 2 saying exactly that, which is the honest
answer and not a failure. It reads the thread on screen and nothing else: the
sidebar's other conversation titles are not in the tree, so there is no way to
list or pick a thread from here. Blocks carry no speaker labels either, because
the web AX tree does not mark who wrote what.

Reading a cookie store is not an alternative: TCC blocks Chrome's, Firefox's
and Safari's for every caller, and Apple events to both browsers return `-1743`.
The AX tree is the route in both cases. Verified 2026-12-22 with a signed-in
Safari: exit 0, 52 blocks, full thread text.

## Pitfalls that cost time

- **Phantom windows.** `list_windows` shows extra `Gemini` windows (minichat
panel, a closed chat) that no AXWindow resolves; a read of one returns an EMPTY
tree with `degraded_reason: ax_window_unresolved`. Never take the first window;
take the first one that actually reads.
- **`-25200` on a press is not always failure.** AXPress on a sidebar row often
returns `kAXErrorCannotComplete` after the pane already switched. Read the
window title back before believing the error.
- **Pressing the row of the conversation already open fails.** Read the window
instead of clicking when the title already matches.
- **Only the rendered band is pressable.** The sidebar keeps ~10 rows in the
rendered band; rows outside it are in the AX tree with negative or missing
frames and the press lands nowhere (`element_outside_target_window`, or
`not_found` for name targeting). Walk the sidebar from the top in small steps
and press until the title matches. Element indices shift between reads, so
re-find the row by its id every step.
- **A wheel event needs a capture.** `scroll` refuses with
`screenshot_context_missing` unless a `get_window_state` with
`include_screenshot: true` ran first in the same session.
- **Two coordinate spaces.** Element `frame` values are SCREEN pixels (the
AXWindow frame equals the `list_windows` bounds); `click`/`scroll` x,y are
screenshot pixels, which are scaled from window points. Convert before aiming
any pixel action.
- **Stale tokens.** A `get_window_state` read invalidates the previous snapshot's
tokens. Pass the same `session` on every call and re-read before acting; prefer
`run_steps` so the press and the read-back happen in one call.
- **Never drive cua-driver from `execute_code`.** `subprocess.run(['cua-driver',
'list_windows'])` inside the kernel hung until the cell timed out at 300 s and
killed the session. Run it from the shell, under `timeout`.
- **Run `~/.hermes/bin/gui-ready` first.** Exit 3 = locked display, 4 = no daemon
or missing TCC grants, 5 = two driver installs sharing a socket
(`gui-ready --restart` repairs it).
- The window can sit on another Space (`on_current_space: false`) and everything
above still works; pixel clicks would not, so stay on AX actions and grounded
wheels.

## Report shape

When asked to read a Gemini thread, answer with the thread's title and id, the
blocks read (who said what, in order), and the exit code of the run. If the
read fails, say which exit code and why, and never present a partial transcript
as the whole thread.
