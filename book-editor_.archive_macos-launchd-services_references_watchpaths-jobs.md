# launchd WatchPaths jobs (event-driven, on-file-change)

Use when: a service/action must react to file changes within seconds, with
no polling loop. Native macOS equivalent of `systemd PathChanged=` units,
`pm2 --watch`, nodemon, uvicorn `--reload`.

## Verified example (2026-08-07): stale-runtime watchdog, event-driven

Problem: the WebUI imports the agent git checkout in-process; when the
checkout moves to a new revision, the WebUI 409s every turn until restarted.
The existing cron watchdog polled every 10 min. Layer 1 upgrade: fire the
same watchdog the moment the git refs change.

Plist: `~/Library/LaunchAgents/com.hermes.webui-watchpaths.plist`

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.hermes.webui-watchpaths</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>/Users/chriscoon/.hermes/scripts/webui-stale-watchdog.sh</string>
    </array>
    <key>WatchPaths</key>
    <array>
        <string>/Users/chriscoon/.hermes/hermes-agent/.git/HEAD</string>
        <string>/Users/chriscoon/.hermes/hermes-agent/.git/refs/heads/main</string>
        <string>/Users/chriscoon/.hermes/hermes-agent/.git/packed-refs</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>ThrottleInterval</key>
    <integer>10</integer>
    <key>StandardOutPath</key>
    <string>/Users/chriscoon/.hermes/logs/webui-watchpaths.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/chriscoon/.hermes/logs/webui-watchpaths.error.log</string>
</dict>
</plist>
```

Load + verify:

```bash
plutil -lint ~/Library/LaunchAgents/com.hermes.webui-watchpaths.plist
launchctl load ~/Library/LaunchAgents/com.hermes.webui-watchpaths.plist
launchctl list com.hermes.webui-watchpaths   # OnDemand=true, LastExitStatus=0
```

## Rules & caveats

- **Watch FILES, not directories.** A directory's mtime does not change when
  a file inside it is rewritten — the job would never fire. Enumerate the
  exact file paths. (Same caveat systemd documents for PathChanged.)
- **`ThrottleInterval` minimum is 10 seconds** — events inside the window
  coalesce. Lower values are ignored.
- **No `KeepAlive`.** OnDemand is the entire point: the job runs once per
  change event, then exits. `launchctl list` shows `OnDemand = true`.
- **`RunAtLoad` = one run at load** — a free boot-time check; harmless when
  the script is silent-if-healthy.
- **Reuse the existing watchdog script, don't write new logic.** WatchPaths
  replaces the *trigger*; the stateful script (see
  `stale-runtime-watchdog.md`) already handles forward/backward hash moves
  and dead-label detection. Keep the slow cron as a backstop — layered
  redundancy is the design, not duplication.
- **StandardOutPath/StandardErrorPath even for silent scripts** — a
  non-existent log path makes launchd record errors; always give it both.
- After editing a plist: `launchctl unload` then `launchctl load` (launchd
  caches plists).

## Verification: the A/B touch test (do this before trusting it)

The job is silent-when-healthy, so "nothing happened" is ambiguous. Prove
the event path fired:

1. Note the watchdog's state-file mtime (e.g. `~/.hermes/state/webui-watchdog.state`).
2. `touch ~/.hermes/hermes-agent/.git/HEAD` (content unchanged — a real
   revision move is NOT needed for the trigger test).
3. Wait ~13s (throttle window), re-stat the state file.
   - mtime advanced by a few seconds → WatchPaths fired the script. ✓
   - Also confirm: no stdout in the log (silent when healthy), and the
     target service's pid is UNCHANGED (no spurious kick).
4. For the kick path, use the script's `DRY_RUN=1` mode rather than
   actually restarting the service.

Observed in production: touch at 11:53:48 → state file written 11:53:51
(~3s), WebUI pid unchanged, logs empty. The 10-min cron backstop alone
would have shown a state write on its own schedule — the ~3s delta is what
distinguishes the event-driven path.
