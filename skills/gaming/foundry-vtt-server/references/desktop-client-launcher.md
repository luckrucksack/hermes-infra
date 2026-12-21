# Desktop client on the Mac — one icon, one window

How the user sees the table on his own screen. The server is headless; this is purely the
client side, and every rule below is here because the naive version failed on this host.

## The shape

- `com.hermes.foundryvtt` (launchd) serves the world at `http://localhost:30000`.
  RunAtLoad + KeepAlive are both true, so the world is up after login without anyone clicking.
- `~/Applications/Foundry.app` — a tiny shim bundle (`LSUIElement` true, so it never sits in
  the Dock while running). `CFBundleIdentifier` is `com.hermes.foundry-table`; the Dock tile
  is labelled `Foundry`.
- `Contents/MacOS/launch` opens the client as a chromeless Chrome app window in its own
  profile: `--user-data-dir="$HOME/Library/Application Support/FoundryClient" --app=<url>`.
- `/Applications/FoundryVTT.app` stays installed — the server binary lives inside it. It is
  never launched directly.

## Why each piece is load-bearing

**The raw app cannot be the client.** With launchd holding `:30000`, a double-click on
`FoundryVTT.app` hits the dataPath lock and dies into `Logs/error.<date>.log`
(`already locked by another process`). The icon must open a URL, not the app.

**A bundle with no `Info.plist` is a folder.** An earlier shim was written as
`Contents/MacOS/launch` with no `Info.plist`. It looked like an app in Finder and the Dock,
but `mdls -name kMDItemCFBundleIdentifier` answered `could not find`, and the Dock tile that
pointed at it did nothing. If LaunchServices cannot resolve it, the tile is dead.

**`--app=` alone does not make an app window.** With Chrome already running, this:

```bash
open -na "/Applications/Google Chrome.app" --args --app=http://localhost:30000 --window-size=1680,1050
```

hands the URL to the existing instance and opens a **tab** in the current window. Verified on
screen: no app window, no `--app=` process, and the map appeared as a tab. The dedicated
`--user-data-dir` is what forces a genuinely separate Chrome process with its own app window.

**Passing the URL to an open app window is destructive.** With the dedicated profile it opens
a second (duplicate) window; with the default profile it reloads the client back to `/join`
and drops the live session. Both were observed. So the launcher checks first and exits.

**`pgrep` is not proof of a window.** Chrome keeps the profile's browser process alive after
its last window closes. Measured on this host:

- window open → children include 3 × `--type=renderer`
- window closed, process still alive → `--type=gpu-process` and 3 × `--type=utility`, **0 renderers**

A launcher gated on `pgrep` alone therefore says "already open" against an empty screen and
does nothing. Gate on process **and** a renderer child.

## No AppleScript, for two different reasons

1. `osascript -e 'tell application "Google Chrome" ...'` returns
   `-1743 Not authorized to send Apple events to Google Chrome`, and the request hangs ~45s on
   a prompt nobody sees.
2. Routing through System Events instead (`set frontmost of (first process whose unix id is
   <pid>)`) **works** from an interactive shell, but from the Dock-launched shim it raises a
   TCC dialog: *"bash wants access to control System Events"*. That dialog steals focus on
   every click and blocks until answered. It was killed with `killall UserNotificationCenter`
   rather than granting the permission.

Consequence: a buried window is a cmd-tab, not the launcher's job.

## The join screen is unavoidable on a fresh open

Foundry does not restore the seat when the window closes. Reopening lands on `/join`, and
navigating to `/game` redirects there too (no surviving session cookie for that profile). The
cost is two clicks — pick the user from the dropdown, press **Join Game Session**. The dropdown
options are the world's users (`Gamemaster`, `mcp-api`, `Chris`); `Musky Jouse` is the ACTOR
name and is not in the list, so selecting by character name fails.

## Dock tile surgery

`dockutil` is not installed. Use PlistBuddy, and remember the file is not the truth:

```bash
# find the tile
for i in $(seq 0 20); do
  /usr/libexec/PlistBuddy -c "Print :persistent-apps:$i:tile-data:file-label" \
    ~/Library/Preferences/com.apple.dock.plist 2>/dev/null
done

# repoint it (back up first)
cp ~/Library/Preferences/com.apple.dock.plist ~/.hermes/backups/com.apple.dock.plist.bak-$(date +%Y%m%d-%H%M%S)
/usr/libexec/PlistBuddy -c "Set :persistent-apps:N:tile-data:file-data:_CFURLString file:///Users/<user>/Applications/Foundry.app/" \
  ~/Library/Preferences/com.apple.dock.plist
killall Dock

# verify the LIVE value, not the file
defaults read com.apple.dock persistent-apps | grep -A3 foundry-table | grep _CFURLString
```

- `defaults read` goes through cfprefsd and shows what the Dock actually uses. Reading
  `com.apple.dock.plist` with `plutil`/`plistlib` can return a stale path — it reported
  `Foundry.app` while the live tile still said `Foundry Table.app`, and after a bundle was
  deleted the difference was a dead icon.
- Do not round-trip the plist through JSON: tiles carry a binary `book` blob.
- **A tile is TWO references, and the `book` bookmark is the one that kills it.** `tile-data`
  holds `book` (a binary bookmark) alongside `file-data._CFURLString`. Fixing only the URL
  string leaves the bookmark pointing at the deleted bundle and the icon stays dead. Drop
  `book` entirely and let the Dock rebuild it.
- **Editing the plist file never sticks.** cfprefsd holds the authoritative copy and flushes
  its own cache back over any `PlistBuddy` write — it reverted on `killall Dock`, on
  `killall cfprefsd`, and even on `kill -9 Dock`. The only write that survives goes through
  the daemon:

  ```python
  import plistlib, subprocess
  d = plistlib.loads(subprocess.run(["/usr/bin/defaults","export","com.apple.dock","-"],capture_output=True).stdout)
  td = d["persistent-apps"][7]["tile-data"]
  td["file-data"]["_CFURLString"] = "file:///Users/chriscoon/Applications/Foundry.app/"
  td["file-data"]["_CFURLStringType"] = 15
  td.pop("book", None)
  td["file-mod-date"] = td["parent-mod-date"] = 0
  xml = plistlib.dumps(d["persistent-apps"], fmt=plistlib.FMT_XML).decode()
  frag = xml[xml.index("<array>"): xml.rindex("</array>")+8]
  subprocess.run(["/usr/bin/defaults","write","com.apple.dock","persistent-apps",frag])
  ```

  then `killall Dock`. Verified: the value survives a Dock restart and a 20 s re-read.
- **Test the tile without clicking it.** `open "$(defaults read com.apple.dock persistent-apps |
  grep -A3 foundry | grep -o 'file://[^"]*')"` is exactly what a Dock click does — rc 1 with
  "The file ... does not exist" means the icon is dead, rc 0 means it resolves.
- Repointing a tile does not fix a bookmark that disagrees with `_CFURLString`; if the icon
  stays dead after a Dock restart, delete the tile and re-add it.
- `open -b com.hermes.foundry-table` is the same LaunchServices path a Dock click takes and is
the cheapest end-to-end test: `mdfind "kMDItemCFBundleIdentifier == 'com.hermes.foundry-table'"`
should print the bundle, and the command should produce a window.

## Verifying

A process list is not evidence. The check is a screen capture:

```
computer_use(action='capture', app='screen', mode='vision')
```

What a correct result shows: a window titled `Foundry Virtual Tabletop` with no tab strip and
no URL bar, the scene name top-left (`Malmstrom AFB`), the seat bottom-left
(`Chris (He/him) [Musky Jouse]`), `mcp-api [GM]` online, and FPS ~60 at 1–4 ms latency.

To drive the join from the agent side: `capture(mode='som', pid=<chrome pid>, window_id=<id>)`,
then `set_value` on the user `<select>` (it refuses to open in the background and names the
valid options in the error), then `click` the Join button. Window ids come from
`list_windows` — a Chrome app window lives under the profile's own pid, which differs from the
main Chrome pid.
