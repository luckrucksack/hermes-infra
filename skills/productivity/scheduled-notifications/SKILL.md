---
name: scheduled-notifications
description: Use when a recurring report must be pushed to the user.
version: 1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [launchd, imessage, notifications, scheduling]
---

# Scheduled outbound notifications

## When to Use

Use when the user asks for a daily/periodic text, digest, or report pushed to
them automatically ("add a text to me each day with the same info"), or when any
automation must send a message from a background job.

Example delivery pattern: daily digests go to **iMessage** (easy to read as
texts); a secondary channel such as Discord (`~/.hermes/scripts/notify/notify.sh`) is
the failure alarm, not the primary channel.

## Procedure

1. **Build the content as a script, not a prompt.** A scheduled report must run
   with no LLM: a Python script that reads the data stores (see
   `macos-activity-forensics`), renders the text, and has a `--dry-run` flag so
   it can be tested against real data before anything is scheduled. Verify the
   dry-run output looks right BEFORE wiring delivery.
2. **Use the gateway's own interpreter in the plist.** TCC attributes an
   AppleEvent to the *responsible* process, which for a job Hermes spawns is
   `~/.hermes/hermes-agent/venv/bin/python3` (expand `~` to your home directory
   in the launchd plist, since launchd does not expand `~`). That is the binary
   the prompt names and the one the user's click grants, so the launchd job must
   name that same path; a different interpreter (e.g. `/usr/bin/python3`) is a
   different identity and asks again, which launchd cannot show. A Hermes
   update that rebuilds the venv can still drop the grant; the failure alarm is
   what makes that visible instead of silent.
3. **Send iMessage via AppleScript** through `osascript` run as a subprocess of
   the script, with the message text passed in a temp file or argv — never
   interpolated into the AppleScript source. Resolve the buddy by service
   account id first (`get id of every account`), then
   `send "text" to buddy ... of service ...`. The script needs
   Full Disk Access only for *reading* `chat.db` read-only (`mode=ro`).
4. **The TCC prompt is the user's click — but it is reachable by script.** The
   dialog ("python3 wants access to control Messages/Calendar") is owned by the
   process `UserNotificationCenter` and is invisible to GUI screenshot drivers
   that filter system dialogs. System Events does see it:
   `tell process "UserNotificationCenter" to click button "Allow" of window 1`.
   Ask the user first; click only when they have said they want consent handled
   for them and are not at the Mac. `timeout` kills the `osascript` child but
   leaves the dialog on screen — a killed requester leaves a live prompt they
   still have to answer, so test sends deliberately, not speculatively.
5. **A send is not a delivery.** After the first successful send, read
   `~/Library/Messages/chat.db` read-only and confirm the message row exists
   with the expected text before claiming the feature works.
6. **Fail loudly.** On any send failure the script sources
   `~/.hermes/scripts/notify/notify.sh` (or your configured alerting script) and pushes
   an alert naming the failure; it never exits 0 on a failed send.
7. **Schedule with launchd, only after a verified send.** Write
   `~/Library/LaunchAgents/<label>.plist` with `StartCalendarInterval`, lint it
   with `plutil -lint`, then `launchctl bootstrap gui/$UID` and verify with
   `launchctl print gui/$UID/<label>`. Load order matters: grant → live test →
   verified delivery → schedule. A scheduled job with an ungranted permission
   fails silently at runtime (launchd cannot show the prompt).

## Pitfalls

- Naive CoreData timestamps rendered with `.astimezone()` print in the local
  zone twice, showing UTC times as local: build the 2001-epoch datetime with
  `.replace(tzinfo=timezone.utc)` before converting (mechanism: `.astimezone()`
  on a naive datetime assumes local already).
- Tool output may redact phone numbers in what the agent sees; the script's
  runtime output is not redacted. Design the report to resolve names from
  Contacts so the text reads `"Main Street Pharmacy"`, not a raw number.
- A report that can only say "no calls" is still worth sending — silence is a
  claim, and the daily text says "no calls" rather than skipping the day.
- Calendar writes use the same gate. Build AppleScript dates by setting
  `day`/`month`/`year`/`hours`/`minutes` on `current date`; a
  `date "December 23, 2026 09:30:00"` literal can silently parse to midnight on
  a 12-hour locale. Set the **end** date before the **start** date — Calendar
  refuses a start that is not earlier than the end. All-day events live at
  00:00 UTC by design and display on the right local date; do not "fix" them
  to local midnight.
- An `.ics` attachment is not an import: on iPhone the card opens as source
  text. When the user is away from the Mac, the only path to Calendar is the
  AppleScript write above.
