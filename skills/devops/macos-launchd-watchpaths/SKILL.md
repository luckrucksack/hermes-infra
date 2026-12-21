---
name: macos-launchd-watchpaths
description: "Use when a launchd WatchPaths job stops firing."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [launchd, watchpaths, macos, event-driven, stale, fsevents, plist]
    related_skills: [hermes-maintenance, update-storage-reclaim, complete-removal]
---

# WatchPaths jobs that stop firing

## When to Use

- A launchd job with `WatchPaths` and no `StartInterval` stops reacting to files.
- A page, report or file a job renders is stale and the job looks loaded and healthy.
- You are about to add a new event-driven job and want the failure modes first.

Everything below was measured on this Mac 2026-12-20 while diagnosing a static
page that had gone 26 minutes stale.

## Check the job before you check the plist

`launchctl print gui/$(id -u)/<label>` gives `state`, `runs` and `last exit code`.
A job that never fired shows `runs` unchanged. Compare that against the program's
own log before blaming the program: if it logged nothing, it never ran.

## The four causes, in the order they pay

1. **A run in flight swallows the events.** launchd coalesces every event that
   arrives while an instance of the job is running. One wedged run therefore
   silences the job for as long as it lives, with `runs` frozen and no output.
   A hang inside the interpreter's own start-up is the nastiest form: the script
   never reaches line 1, so nothing in the script can guard against it. Measured:
   a run sat 4 minutes in Python's `init_import_site`, importing the venv's
   editable `.pth` chain. Fix: `ProgramArguments` = `[<venv>/bin/python3, "-S",
   <script>]` when the script is stdlib-only, so start-up skips the whole site
   phase.
2. **Never watch a path inside a directory the job writes.** The job's own write
   fires its own watch, and a self-trigger loop is what launchd's runaway
   protection answers by refusing to spawn. Keep state in one directory and
   watch files in another; if a watched artifact must sit near the state, put it
   outside that directory.
3. **Not every file is watchable.** Measured: `~/.hermes/logs/disk-guard.log`
   fired zero times on touch or append, while a brand-new file in the same
   directory fired every time and the same job shape fired on every other path
   tried. Cause not established. When a path looks dead, put a fresh file in the
   same directory and compare before rewriting anything.
4. **The plist shape is usually innocent.** Bisected one key at a time on the
   same label and the same path: `RunAtLoad`, `ThrottleInterval`, `Nice`,
   `LowPriorityIO` and `ProcessType` each made no difference to whether events
   arrived. Do not rebuild a working plist chasing them.

## An event-only job cannot report its own staleness

A static artifact (a rendered page, a report file) is frozen text. It cannot say
"I have not been rebuilt in an hour", because saying so requires running. So an
event-driven job with no clock can go silently stale, which is the exact failure
the artifact existed to prevent. Give it a floor: `StartInterval` on the same job
(no new job, no second timer) plus the WatchPaths for speed, and state that
contract in the artifact's own words.

## launchd's environment is not your shell's

The job's `PATH` is `/usr/bin:/bin:/usr/sbin:/sbin`, so a tool that works in a terminal can
answer "command not found" to every launchd caller and look broken when it is not. Two rules
follow, and both were measured 2026-12-20:

- **A tool that needs a binary resolves it itself** (`shutil.which("restic") or
  "/opt/homebrew/bin/restic"`), because requiring every caller to set `PATH` means the one
  caller that forgets reports a false cannot.
- **A tool that shells out to a helper puts its own directory on the child's `PATH`.** restic
  found rclone by `PATH` and failed with `exec: "rclone": executable file not found in $PATH`
  under launchd while succeeding in a shell. Prepend `os.path.dirname(<resolved binary>)` to
  the child environment and the helper is found by the same rule that found the tool.

Probe it under the real condition, not your own: `env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin
HOME=$HOME <command>`. A check run from your shell is a different verification.

A tool that also writes progress on stderr still answers in JSON, so find the object in the
output rather than assuming the whole output is JSON.

## Probe it the way the real writer writes

`touch` proves the matcher works. It does not prove the job fires when the real
producer writes. Test with the producer's own write, then count the job's own log
line as the fire. `references/probe-recipe.sh` is the probe used here.

## Rule the diagnosis out of the log, never into it

On this Mac `log show` answers `Could not open local log store: The log archive
is corrupt or incomplete`. An empty result from a broken log store is a cannot
check, not an absence of errors. Say so instead of reporting "no errors found".
