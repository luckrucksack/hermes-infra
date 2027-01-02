---
name: macos-dock-and-launchers
description: "Use when a macOS Dock icon or app launcher is dead."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [macos, dock, launchservices, launcher]
    related_skills: [macos-major-upgrade]
---

# macOS Dock tiles and app launchers

## When to Use

- A Dock icon does nothing, opens the wrong app, or points at a path that was renamed or deleted.
- A launcher `.app` shim needs to open a web app or local server as a desktop window.
- A Dock or preferences edit "did not take" after a `killall Dock`.

## A Dock tile holds two references, and they fail separately

Each `persistent-apps` tile carries `_CFURLString` **and** a binary `book` bookmark. Editing the
URL string leaves the bookmark pointing at the old path, so the icon looks right in
the plist and still launches nothing. When repointing a tile, drop the `book` key rather than
leaving a stale one behind:

```sh
defaults export com.apple.dock /tmp/dock.plist
/usr/libexec/PlistBuddy -c "Delete :persistent-apps:7:tile-data:book" /tmp/dock.plist 2>/dev/null
/usr/libexec/PlistBuddy -c "Set :persistent-apps:7:tile-data:file-data:_CFURLString file:///Applications/Foo.app/" /tmp/dock.plist
defaults import com.apple.dock /tmp/dock.plist && killall Dock
```

## Plist file edits never survive: cfprefsd owns the preferences

`PlistBuddy` on the user's Dock plist file is reverted the moment the Dock
restarts, because the Dock flushes its cached copy from `cfprefsd` over your edit. Two ways
through it, both correct:

- `defaults export` → edit → `defaults import` (goes through cfprefsd), or
- `defaults write` directly.

Verify with `defaults read`, which reads the daemon's live view, **not** with `PlistBuddy` on
the file, which reads a stale copy and will happily confirm a value that is not in force.

## Verify a launcher by launching the way the Dock does

`open -a /path/To.app` exercises the same LaunchServices path a Dock click uses. Then prove the
child process exists (`pgrep -f -- '--app=http://host:port'`); a bundle that "opens" with no
process is a dead tile. Never run a GUI launcher under a timeout or a wrapper that kills the
process group, the wrapper's kill takes the spawned app down with it.

## Chromeless web apps as desktop windows

Google Chrome `--app=URL --window-size=W,H` gives a standalone window with no tab or address
bar. Add `--user-data-dir="$HOME/Library/Application Support/<Name>Client"` so it runs as a
separate instance: without it Chrome hands the flags to the already-running instance and no
`--app=` process appears, which reads as a failed launch when nothing failed.

## Never use AppleScript to detect windows in a background launcher

`osascript` asking Chrome for its windows hits TCC (`-1743 Not authorized to send Apple events`)
and hangs the launcher behind a permission prompt. Match the process instead.
