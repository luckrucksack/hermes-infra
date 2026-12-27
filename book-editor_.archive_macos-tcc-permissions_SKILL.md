---
name: macos-tcc-permissions
description: "Use when a macOS permission dialog appears or TCC blocks access: identify the requester, unlock, finish the stalled flow."
version: 1.0.0
platforms: [macos]
---

# macOS TCC Permission Walls — diagnose, unlock, work around

macOS privacy (TCC) gates three things an agent routinely needs: controlling
Apple apps via AppleScript/Automation, reading app data containers on disk,
and Full Disk Access. When tooling "hangs" or returns "Operation not
permitted", the cause is almost always a pending/denied TCC prompt — not a
broken tool.

## Symptom signatures

- CLI hangs past 60-90s timeouts with no output (e.g. `memo notes`,
  `osascript -e 'tell application "Notes" ...'`).
- `ls` on a container returns `Operation not permitted`:
  `~/Library/Group Containers/group.com.apple.notes/` (or `group.com.apple.*`
  for other apps).
- A permission dialog may be sitting on screen waiting for a click — check
  with a background screen capture before assuming the tool is broken.

## Unlock (user action — one-time per app+resource)

System Settings → Privacy & Security → **Automation** (control the specific
app, e.g. Notes) and/or **Full Disk Access** (terminal) for the invoking
process. The agent should never click TCC dialogs itself — hand the user the
exact pane.

**Verify:** `osascript -e 'tell application "Notes" to count notes'` — a
number means granted; a hang means still blocked. Re-verify before retrying
the original command.

## A dialog the USER saw: identify it, then finish the stalled flow

The unified log answers *what asked* and *for which resource*, with the
requesting binary's full path:

```bash
log show --last 2h --predicate 'subsystem == "com.apple.TCC" OR process == "tccd"' --style compact \
  | grep -iE 'kTCCService|AUTHREQ|TCCDEvent' \
  | grep -viE 'CopyInformationForBundle|activating connection|invalidated because'
```

The canonical hit is `[com.apple.TCC:events] Publishing <TCCDEvent: type=Create,
service=kTCCService…, identifier=/full/path/to/binary>` — the identifier IS the
requesting binary. `AUTHREQ_ATTRIBUTION` / `AUTHREQ_SUBJECT` name the accessor's
bundle id and path. Unfiltered `tccd` output is mostly xpc-connection spam and
`CopyInformationForBundle` bursts (an app scanning TCC state) — the prompt's
raw text is never logged, so the service name is the answer:

- `kTCCServiceSystemPolicyAppData` — "access data from other apps"
- `kTCCServiceSystemPolicyAllFiles` — Full Disk Access
- `kTCCServiceSystemPolicyDocumentsFolder` / `…DesktopFolder` / `…DownloadsFolder` — that folder
- `kTCCServiceSystemPolicyAppBundles` — "modify other apps" (App Management)
- `kTCCServiceMicrophone` / `ScreenCapture` / `Accessibility` / `ListenEvent` — mic / screen recording / control / key monitoring

**The dialog FREEZES the requesting process.** Any pipeline with a startup
timeout — a spawned backend waiting for a READY handshake, a build step, a
probe — scores "blocked on the human" as failure and reaps the process. So
after the user clicks Allow, the flow they expect to start is usually already
dead. **Allow is a grant for the next attempt; it never completes the current
one.** "Finish what it needed permission for" therefore means: find the
mid-flight flow and re-trigger it (restart that service, re-run that command),
then verify it landed — never just explain the grant.

Correlate the log timestamp with what was actually running: cron run outputs,
files modified since (`find <dir> -maxdepth 4 -newermt '<ts>' -type f`),
process start times (`ps -p <pid> -o pid,etime,args`), app log tails.

Env of a process you plan to restart: capture it BEFORE killing it
(`ps eww -p <pid> | tr ' ' '\n' | grep '^PREFIX_'`). Tokens found there are
secrets — never echo them into the chat; a mode-600 scratch file, deleted
after use, if they must persist.

Grant hygiene: grants key to the binary's code-signing identity, so an update
that re-signs the app leaves "toggle is ON but access still blocked" — fix with
`tccutil reset <service> <bundle-id>`, re-grant, relaunch once.

## Read-only fallbacks while blocked (no permission needed)

- **Cached indexes:** CLIs often keep a cache — e.g. memo writes
  `~/.cache/memo/notes_cache.json` (dict: `notes_list` = titles,
  `note_map` = index → [core-data URI, title]). Gives the full inventory
  without touching the app.
- **Spotlight:** `mdfind` searches indexed content of Apple apps
  (`mdfind -count "query"`). Good for presence/counting; note that
  `-attr kMDItemTextContent` returns null for note items, so full bodies are
  not available this way.
- Prefer the cache/Spotlight reads over fighting the permission gate when
  the task only needs inventory or presence.

## Layered gates: TCC is only the third one

A "permission" request on macOS can come from three independent layers — fix
the right one:

1. **Hermes approval gate** (agent-side): governed by `approvals.mode`
   (`smart`/`manual`/`off`), the permanent allowlist (`command_allowlist`,
   shared by terminal commands AND `computer_use` actions keyed
   `cua:<action>:<background|foreground>`), and session `/yolo`.
2. **cua-driver's own gate**: `computer_use.permission_mode` (`standard` =
   driver prompts, `bounded` = no runtime prompts but needs a capability
   manifest; `unrestricted` is deliberately not config-settable).
3. **macOS TCC**: the only layer that produces a system dialog.

**The class `--yolo` cannot bypass.** `protected_instruction_file` — writes to
`AGENTS.md`, `CLAUDE.md` and similar agent-steering files — ships its approval
payload with `allow_permanent: false` and `allow_session: false` by design, so
no allowlist entry and no `/yolo` silences it. With `HERMES_YOLO_MODE=true` set
(so gate 1 is otherwise bypassed), this is the one prompt still expected: one
per write, every time.

**Where that prompt appears.** The gateway owns the pending approval and
*mirrors* it to the WebUI — the event carries `_gateway_mirror: true`,
`_webui_mirror_token`, and `approval_id: gwlocal:<token>` — and the WebUI can
submit the decision (SSE approval channel plus a prompt flyout). Because a
pending approval is broadcast to every client showing that session, the same
prompt renders on the desktop app and in the WebUI simultaneously; detach one
client and it appears only in the other. A prompt nobody answers is denied at
`approvals.timeout` (default 300s; this install 900s), so the write silently
fails and has to be reissued. Read the request from the run journal when it is
gone from screen: `payload.pattern_key` names the rule that fired.


Before concluding a prompt is Hermes', check the env: if `HERMES_YOLO_MODE`
is truthy in `~/.hermes/.env`, gate 1 is globally bypassed and any prompt the
user sees is gate 2 or 3. `hermes approvals test '<cmd>'` prints
detail `approval bypass active (--yolo or approvals.mode: off)` when bypassed.
Do NOT "verify" an allowlist fix while YOLO is active — the bypass, not your
change, produces the pass. Re-test with the bypass provably absent.

## Grants key to binary identity — versioned paths re-ask

TCC grants attach to a binary's path + code-signing identity, so "already
approved" only holds for that exact artifact. Two recurring re-ask sources:

- **Versioned runtimes**: Hermes' interpreter lives under a generation-scoped
  path (`…/.hermes-runtime/python/generation-<id>/cpython-…/bin/python3.11`).
  A new generation is a new identity → the AppleEvents/Automation dialog
  reappears (e.g. python → System Events for UI scripting). Rare, not
  per-session, but structural.
- **Re-signed updates**: replacing/updating an app (cua-driver, Hermes.app)
  invalidates the old grant; the toggle can read ON while access stays denied.
  Fix with `tccutil reset <service> <bundle-id>` then re-grant once.

For cua-driver (grants attach to its bundle `com.trycua.driver`, NOT Hermes or
the terminal) use `hermes computer-use permissions status` and
`hermes computer-use permissions grant` — the latter launches CuaDriver via
LaunchServices so the dialog is attributed to the process that does the work.
Prefer driving the desktop through cua-driver (stable bundle identity) over
AppleScript/System Events via a versioned python (fragile identity).

**Reading state without Full Disk Access**: `TCC.db` is not readable
(`authorization denied`) unless the reading process has FDA. Use instead
`cua-driver doctor --json` (probe matrix) and the `tccd` log. A
`permissions status` reply of `status: unknown` with "no CuaDriver daemon is
running under the driver's own identity" means the grant state genuinely
cannot be read from a plain shell — run the `grant` subcommand to check+fix.
A log line `TCCAccessRequestIndirect_block_invoke: access request result was 1`
next to `System Events[pid]` is a granted automation request (0 = denied).

## Permission walls — say it plainly, then wait

Standing rule (SOUL.md, injected every session), one line: when something you
want to do needs a permission, say so — "python will need a permission to do
that" — and wait. No workarounds, no extra code, no watchers.

- A TCC dialog lasts seconds and freezes the requesting process; a mobile-first
user never catches it (his words: "osascript keeps disappearing before I can ok
it"). A wall must never be a silent hang, and you never rely on him seeing a
dialog: if you are already blocked rather than about to be, say so in the same
turn, in the chat he reads (`hermes send -t discord:<chat_id>` when no session
is live). Never silently retry in a loop.
- **Never build a poller, watcher, cron or helper script for this** — tried
(2-minute cron, then a script), rejected, deleted. TCC emits no event to
subscribe to, and "a grant happened with nothing blocked" has no consumer; the
event that matters is our own block, which you see directly.
- macOS cannot route a prompt anywhere — the grant click is the only signal
(read it from the log, command above, if he asks what he just allowed).
- **After he grants, resume — don't narrate.** Name what the request was for and
the work that stalled, then ask whether to finish it. **Allow only arms the next
attempt; it never resumes the frozen process.**
- **Autonomy over nagging**: he approves ~90% of prompts blind and cares that the
job completes. Prefer pre-granting the stable identities (below), `approvals.mode:
smart` with `command_allowlist` globs for recurring benign patterns (`hermes
approvals suggest` mines them), and reserve prompts for genuinely destructive
classes — do not blanket-allow force-push/uninstall just to cut prompts.

### Two structural identities worth knowing on this install

- **The gateway is launched by `/usr/bin/osascript`** — the LaunchAgent's
`ProgramArguments[0]` is osascript (a stderr-timestamping wrapper around
`hermes gateway run --external-supervisor`). TCC attributes prompts to that
ancestor, which is why the dialogs said *osascript* and why Screen Recording
granted to `/usr/bin/osascript` was required for screen work. Check with
`plutil -p ~/Library/LaunchAgents/ai.hermes.gateway.plist` before blaming a tool.
- **The managed Python runtime path is versioned/dated**
(`~/.hermes/tools/python-<ver>+<date>-darwin-arm64/bin/python3.14`), so a runtime
rebuild re-asks for every folder/App-Data/Screen-Recording grant. Plan for one
re-grant per generation, and route steady-state screen/desktop work through
`CuaDriver.app` (stable bundle `com.trycua.driver`, both grants already held)
rather than a versioned interpreter.

**"Can't python just be allowed once?"** — Full Disk Access on the interpreter
collapses the folder-class prompts (Desktop / Documents / Downloads / App Data /
Photos / Media) into a single toggle; Screen Recording stays separate. There is
no wildcard service and no per-process "allow everything" switch in TCC.

## Pitfalls

- **Reading the unified log is the only way to learn what was granted** — the
prompt's own text is never logged. `TCCDEvent: type=Create|Modify` gives
`service` + the full-path identifier; that pair is the answer.
- Interactive CLIs (e.g. `memo notes -s`, a fuzzy-search flag with no query
  arg) need a PTY — that's a separate failure from TCC.
- After a cache refresh the CLI's note ordering can change; indices
  (`memo notes -v N`) are only stable while the cache list is unchanged.
- TCC denial persists per-process: the fix must be applied to the exact
  binary/terminal that hangs (Automation entries are per-app).
