# Running the Mac as a screenless host

The standing direction: Hermes must run as if the host had no screen, on both
machines, while the screen stays usable when he is actually sitting at it.

## The structural gap (measured 2026-12-28)

Nothing about a Mac is screenless by accident. Two facts decide it:

- **Every Hermes job is a LaunchAgent.** `~/Library/LaunchAgents/*.plist` with no
  `LimitLoadToSessionType` defaults to `Aqua`, so it only runs inside a logged-in
  GUI session. `ai.hermes.gateway` is the one that declares `Aqua, Background`.
  Check: `PlistBuddy -c "Print :LimitLoadToSessionType" <plist>` (absent = Aqua).
- **FileVault is On and auto-login is off** (`fdesetup status`,
  `defaults read /Library/Preferences/com.apple.loginwindow autoLoginUser`).
  FileVault requires the password at the pre-boot unlock, and macOS will not
  auto-login while FileVault is on, so a reboot parks the whole fleet at the
  unlock screen until a human types the password. While the machine stays up and
  logged in it runs headless indefinitely, including with the screen locked.

There is no code fix. The fork is his: turn FileVault off and enable auto-login
(disk unencrypted at rest) versus accept one manual unlock per reboot.

The Linux peer is genuinely screenless: user systemd units plus
`loginctl enable-linger yes` (verify with `loginctl show-user <user> | grep Linger`)
survive logout, so it boots and runs Hermes with no login at all.

## What still needs a screen, and its headless neighbour

| Screen path | Needs | Headless neighbour |
|---|---|---|
| `cua-driver` / `computer_use` | Accessibility + a window | app API, DB, or CLI first (route screen input last) |
| `bin/screencap.sh` | Screen Recording + a session | none; screenshots are visual by nature, keep off routine paths |
| `bin/mac-banner`, `osascript -e 'display notification'` | a GUI session | `scripts/notify/notify.sh` (Discord first), `notify-push.py` |
| `bin/gemini-door`, `bin/gemini-page` | Safari's accessibility tree via cua-driver | `web_extract` / the app's own door |
| Apple events to Mail/Safari | Automation grant (per client) | the FDA interpreter reading the store directly |

Rule: a routine path must never post a banner, need a frontmost app, or need the
screen unlocked. `osascript` in a script is the smell; route it through
`notify.sh`.

## Proving Full Disk Access without fooling yourself

The child-of-a-running-service test is inconclusive: a fresh interpreter spawned
as a child inherits the parent's cached TCC decision, so it reports the parent's
denial even when the binary is granted. The decisive test runs the binary under
its own launchd identity, with a control:

```bash
# granted candidate (the interpreter the gateway uses) and a no-grant control
launchctl submit -l fda_granted -- <interpreter> probe.py /tmp/out_granted.txt
launchctl submit -l fda_ctl     -- /usr/bin/python3 probe.py /tmp/out_control.txt
sleep 4; cat /tmp/out_granted.txt /tmp/out_control.txt
launchctl remove fda_granted; launchctl remove fda_ctl
```

`granted=OK, control=DENIED` means the grant is live and the binary is fine; a
long-running process started before the grant (or before an update replaced the
binary, which changes the cdhash the grant is keyed to) still caches the old
denial, and a restart of that process applies the grant. `sudo` does not bypass
TCC, root is subject to it too.
