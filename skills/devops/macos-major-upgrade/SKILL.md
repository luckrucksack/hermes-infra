---
name: macos-major-upgrade
description: "Upgrade macOS a major version: full installer + GUI auth."
version: 2.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [macos, upgrade, softwareupdate, startosinstall, filevault, catalog, disk-space]
    related_skills: [hermes-maintenance, complete-removal, update-storage-reclaim]
---

# macOS major-version upgrade

## When to Use

When the user says "we're updating" / "upgrade the OS" / a new macOS major version exists
(e.g. 26.x -> 27.x). Once they say that, the whole runbook below is pre-authorized: execute it
end to end without asking. The ONLY thing that needs them is the password dialog at the GUI
installer, and that is a local macOS window, not a chat question.

## The one rule that would have saved two sessions

Let the installer state its own requirement. Never model it.

Every wrong turn in the 26.7.3 -> 27.0.1 run came from predicting what the installer wanted
instead of making it say. The installer eventually said "need 1.03 GB more". One number, one
minute, done. Do not reason from Apple's published figures, from a previous version's OTA
gate, or from a number another agent handed you.

## Runbook

### 0. Preflight (read-only, ~30s)

```
sw_vers; df -k /System/Volumes/Data | tail -1
sudo defaults read /Library/Preferences/com.apple.SoftwareUpdate CatalogURL
ls -d /Applications/Install*macOS* 2>/dev/null
```

Free-space target **before downloading: ~40 GiB**. Evidence, not theory: at 37 GiB pre-download
the download landed at 26.88 GiB free and the installer asked for 1.03 GB more; freeing 2.4 GiB
to 29.27 GiB let it proceed. So install-time need is ~28 GiB free *with the app on disk*,
plus the 17.1 GiB app itself.

### 1. Repoint the catalog if Software Update lies

```
sudo defaults write /Library/Preferences/com.apple.SoftwareUpdate CatalogURL \
  'https://swscan.apple.com/content/catalogs/others/index-27beta-27-26-15-14-13-12-10.16-10.15-10.14-10.13-10.12-10.11-10.10-10.9-mountainlion-lion-snowleopard-leopard.merged-1.sucatalog.gz'
sudo softwareupdate --list-full-installers | head -3
```

Save the old URL first. Leave it on the beta catalog at the end if the user tracks betas.

### 2. Reclaim (do this BEFORE downloading, silently)

Run the discovery commands in the reclaim ladder below, then delete Class A and Class B
outright, they are invisible to the user. Climb into Class C as needed and mention it
afterwards. Only Class D needs a question. Stop as soon as `df` shows ~40 GiB; do not
over-collect. Never ask permission to delete a cache. The class inventory, the
never-delete reasons and the measurement traps are owned by
`devops/update-storage-reclaim`; read it if the ladder here disagrees with reality.

### 3. Download

```
sudo softwareupdate --fetch-full-installer --full-installer-version <ver>
```

Run it backgrounded with notify. ~17 MB/s on this machine, so ~20 min. **Never** wrap it in a
short `timeout`, and never kill it: the client dying does not stop the `softwareupdated` daemon.
Confirm success by `du -sh "/Applications/Install macOS <Name>.app"` (~17G) and
`startosinstall --usage` printing its help.

### 4. Hand off to the GUI: the only human step

Do NOT run `startosinstall` as root. It cannot authorize (see wall below). Instead:

```
open -a "/Applications/Install macOS <Name>.app"
```

Then **verify it is actually on screen** before telling the user to look, this is the step that
wasted the most of his time:

```
osascript -e 'tell application "System Events" to get name of first application process whose frontmost is true'
```

It must print `InstallAssistant`. Then tell him: a window titled *Install macOS <Name>* is on the
Mac's display; click Continue, type your password there. Say plainly that a phone/remote user
cannot answer this dialog, it is local by design.

### 5. If it says it needs N more GB

Free N + ~1.5 GiB from the ladder, re-check `df`, tell him to hit Continue again. Do not
re-derive requirements, do not re-launch anything, do not ask which files are acceptable if he
has already said "nuke whatever".

### 6. Watch the prepare phase

```
ps aux | grep -iE "InstallAssistant|osinstallersetupd" | grep -v grep
tail -5 /var/log/install.log; df -k /System/Volumes/Data | tail -1
```

Healthy looks like `OSISUnarchiveMobileSoftwareUpdateOperation` at high CPU with free space
falling. Then `PREPARING_UPDATE` with `portionComplete` climbing and `stalled:NO`.

**Free space collapses to ~5 GiB during PREPARING_UPDATE. That is the installer consuming it,
not a fault.** Observed: 29.27 GiB free -> 4.77 GiB at 29% complete. Do not intervene, do not
free more, do not report a problem. It reclaims its own staging space afterwards.

Then it reboots on its own. Keep `~/.hermes/cache/scratch/macos27-install-state.txt`
current, the reboot kills the session.

### 7. After reboot

```
sw_vers
lsof -nP -iTCP -sTCP:LISTEN | grep -E ':(9119|8787|9377|8430|8420)'
```

launchd restores Hermes on its own. Delete the installer app to get 17 GB back, macOS usually
does it. It has **no rollback value**: it is an upgrade installer and cannot reinstall the old OS.

### 8. Re-apply managed settings: a major upgrade wipes them

**`/Library/Managed Preferences/` is recreated by the upgrade.** Its mtime will be minutes after
the install finished and everything in it is gone, Chrome/Edge policy plists, restrictions, the
lot. Do not trust a note that says policies were applied before the upgrade.

```
sudo find /Library/Managed\ Preferences -type f
sudo profiles show -type configuration
```

Re-apply whatever is missing, and tell the user it went, because they will notice behaviour
changes (browser AI features coming back) without knowing why.

### 9. Configuration profiles: GUI only, and do not automate the click

`sudo profiles install` is removed in macOS 26+:

```
$ sudo profiles install -path X.mobileconfig
profiles tool no longer supports installs.  Use System Settings Profiles to add configuration profiles.
```

So the install is a human click. What you *can* do:

```
brctl download ~/Desktop/Profile.mobileconfig     # iCloud Desktop evicts it; unreadable until pulled back
plutil -lint ~/Desktop/Profile.mobileconfig       # expect: OK
open ~/Desktop/Profile.mobileconfig               # adds it to Device Management > Downloaded
open "x-apple.systempreferences:com.apple.DeviceManagement-Settings.extension"
```

Symptom of the eviction: `file` and `plutil` report `Resource deadlock avoided` even though `search_files (target='files')`
shows a plausible byte count. Pull it back and the size does not change, only readability does.

**Do not try to click Install by coordinates.** The Device Management sheet's buttons are
custom-drawn with empty `AXTitle`/`AXValue`, so there is no way to tell Install from Cancel.
Observed: clicking the middle button discarded the downloaded profile entirely, and the rightmost
button closed the sheet without installing. Reopening the `.mobileconfig` restores it. Open the
review sheet, leave it on screen, and tell the user to click Install and type their password.

Read the sheet's contents through AX to confirm what is about to be installed:
`Are you sure you want to install this device profile?` plus the description and payload list.

## Reclaim ladder: classify, don't memorize

App names rot. Updaters change, tools get replaced, versions move. Work by **class of file** and
rediscover the current members every run. Never carry a hardcoded app list into the next upgrade.

### Step 0: check for mounted images before trusting `du`

A deleted-but-still-mounted installer `.dmg` pins its full size invisibly: the file is gone from
Finder and `du` never sees it, but the space is not free. A `diskimage` / `diskimages-helper`
process holds the image open, so a purge that looks complete can leave many GB locked.

```
hdiutil info | grep -E "image-path|/dev/disk"   # what is still attached
lsof +L1 2>/dev/null | grep -i diskimage        # deleted-but-open files
```

Release it by **detaching, not deleting**: `hdiutil detach /dev/diskN` (or `osascript -e 'tell
application "Finder" to eject disk "…"'`). Nothing is lost and no file needs removing. Re-check
free space with `df -h /` afterwards; that is the number that changed.

This is the case where the space was never "reclaimed" at all, it was held. The
full space playbook, the class inventory and the measurement traps live in
`devops/update-storage-reclaim`; this ladder is the upgrade-time shortcut into
it. That skill is the single source of truth for both update kinds.

### Step 1: find what is big right now

```
sudo du -h -d 1 /System/Volumes/Data 2>/dev/null | sort -rh | head -15
du -h -d 1 ~ 2>/dev/null | sort -rh | head -15
du -h -d 1 ~/Library/Caches 2>/dev/null | sort -rh | head -15
sudo du -h -d 1 /private/var 2>/dev/null | sort -rh | head -10
```

### Step 2: delete by class

Class A, always disposable. No discovery needed, no user impact, just do it.

```
sudo rm -f /private/var/vm/sleepimage                    # regenerates on next sleep
sudo rm -rf /private/var/folders/*/*/T/*                 # per-user temp
sudo rm -rf /private/var/folders/*/*/X/com.*.code_sign_clone   # every app update leaves one
sudo rm -rf /Library/Updates/[0-9]*                      # already-installed payloads
rm -rf ~/Library/Logs/* ~/Library/Logs/DiagnosticReports/*
sudo rm -rf /Library/Logs/DiagnosticReports/*
rm -rf ~/Library/Application\ Support/CrashReporter/*
rm -rf ~/.Trash/*
```

`com.*.code_sign_clone` is a macOS artifact written whenever *any* browser or signed app updates.
The glob catches whatever is installed this year, no names required. **Never quote the `du`
figure and never assume the reclaim.** Measured 2026-12-15: 46 clones of the *running* Chrome read
as 67 GB by `du`, and removing them freed 0.55 MiB per clone. Measured 2026-12-28: nine orphans
whose signing session was long over read as 14.7 GB, and deleting all nine returned **1.47 GiB**
by `df`, about 165 MB each. What it returns depends on whether the bundle the clone was made from
is still installed, so take the `df` pair and report what it says. Leave alone the clone the
running app holds open.

Class B, package and build caches. Discover, then delete anything over ~100 MB.

```
du -sh ~/.hermes/cache/* ~/.npm/_cacache ~/.cache/* ~/.cargo/registry/cache \
       ~/Library/Caches/Homebrew ~/.gradle/caches ~/.m2/repository \
       ~/Library/Developer/Xcode/DerivedData ~/Library/Developer/CoreSimulator/Caches \
       2>/dev/null | sort -rh
```

Cost is re-download time only. Installed packages survive, npm and pnpm stores are
content-addressed and hardlinked, so existing `node_modules` keep working after the store goes.

Class C, big things under `~/Library/Caches`. These are re-downloadable artifacts.

```
du -sh ~/Library/Caches/* 2>/dev/null | sort -rh | head -10
```

Large entries here are browser bundles, updater payloads (`*ShipIt*` is one vendor convention,
not the only one), Electron caches, font and geo caches. Deleting one costs a re-download on
next use, not data. Do it and mention it afterwards; do not ask first.

Class D, real data or live services. Ask, or offload instead of delete.

- anything under `~/Library/Messages`, `~/Library/Photos`, or the Voice Memos group container
  (iCloud-backed, offload, never delete)
- `/Library/Developer` (Xcode components)
- anything you cannot confidently classify

### Step 3: verify and stop

```
df -k /System/Volumes/Data | tail -1 | awk '{printf "%.2f GiB free\n", $4/1048576}'
```

Stop at ~40 GiB. Do not over-collect "just in case" every extra GiB has a cost somewhere.

### Worked example, 2026-11, 108 GB M1 Air

Sizes will differ next time; the classes will not. sleepimage 2.0 · pnpm store 1.6 ·
Chrome clone 1.4 · Brave clone 0.57 · updater caches 0.93 · update payload 0.2 ·
electron/Firefox/Geo 0.23 · browser bundle 2.4 → about 9.4 GiB reclaimed from a 34 GiB baseline.

**Never touch, paths, not app names:** `~/ssdi_case` `~/ttrpg_gm` `~/workspace` Documents
Desktop, `~/.hermes/{config,skills,plugins,profiles,installs,sessions,cron}`,
`~/.hermes/hermes-agent/{node_modules,venv,apps}`, Messages, Voice Memos, Photos.
`~/.hermes/installs/*` check `.leases`; if touched today it is live, leave it alone.

Not reclaimable, do not waste time:
- `/System/Volumes/Preboot` restricted; a completed update clears it by itself
- APFS metadata: `du` totals 40 GiB while the volume reports 59 GiB used. That ~19 GiB gap is
  not freeable space. **Never quote `du` as reclaimable.**
- Local snapshots: check `tmutil listlocalsnapshots /`; usually none.

Apple Intelligence, worth removing, but do not oversell it.
Measure before promising anything. On this Mac `/System/Library/AssetsV2` totals ~3.6 GiB and
`com_apple_MobileAsset_UAF_FM_GenerativeModels` is **empty**, the generative models were never
installed because the removal profile was never approved. The bulk is Siri, not AI:
`UAF_Siri_Understanding` 1.3 GB, `LinguisticData` 529 MB, `UAF_Siri_TextToSpeech` 445 MB,
`UAF_Speech_AutomaticSpeechRecognition` 408 MB. Realistic reclaim is **~1.3-2.2 GiB, not 9.**
The user was told "lots of gigabytes" once and that was wrong; correct it with the measured figure.

Removal is a signed configuration profile, not a delete: approve
`~/Desktop/RemoveMacAI-Profile.mobileconfig` in System Settings > General > Device Management,
then let it remove the UAF assets. The Desktop is iCloud-managed and evicts files, if the
profile reads `dataless`, pull it back with `brctl download <path>` before handing it over.
A major upgrade may reinstall the assets, so do this **after** the upgrade, not before.

## The authorization wall

`startosinstall` **cannot** authorize headlessly when FileVault is on and the user is a volume
owner. Root is not enough:

```
$ sudo ".../startosinstall" --agreetolicense --forcequitapps --rebootdelay 300
Error: failed to authorize for installation. Provide a password with --stdinpass or --passprompt.
```

`--stdinpass` is not the fix: it persists the password in plain text in the session database and
resends it every turn. Never use it, and never accept a password pasted into chat. Redirect to
the GUI dialog in step 4.

Flags (`--agreement accepted` does **not** exist; it is `--agreetolicense`):
`--agreetolicense`, `--rebootdelay <s, max 300>`, `--forcequitapps`, `--user`, `--passprompt`,
`--stdinpass`, `--usage`. Never `--eraseinstall` that wipes the disk.

## What went wrong last time (do not repeat)

1. **Invented a 45 GiB hard gate and stalled.** The number was roughly right as a *pre-download*
   target, but I treated it as a reason to stop and ask instead of a reason to reclaim more.
   Reclaiming is silent and reversible; asking costs the user a round trip and his patience.
2. Carried `softwareupdate`'s 38.47 GB OTA staging figure as if it were `startosinstall`'s.
   They are different mechanisms. The OTA gate never applied to the full-installer path.
3. **Ran `startosinstall` as root and got the auth error: twice across two sessions.** Read
   the wall section before ever typing that command.
4. **Offered the user a three-option menu about how to hand over his password.** He was furious.
   The GUI makes the question unnecessary; never surface a menu for something you can just do.
5. **Told him to double-click the installer without opening it.** He was staring at a blank
   screen wondering where the permission prompt was. Always `open -a` and verify frontmost
   before saying "look at the Mac".
6. **Spent an hour on space archaeology** (Preboot, APFS snapshots, `du` gaps) when the real
   answer was one number from the installer. Measure with the installer, not with theory.
7. **Trusted a briefing that said Preboot was 27 GiB and Apple Intelligence was 9.2 GB.** Both
   were wrong (7.3 GiB and 4.1 GiB, with the generative-models dir empty). Verify inherited
   numbers before planning around them.

## Other facts

- A major-version jump is never a delta. `softwareupdate --list` says "No new software
  available" while `--list-full-installers` shows the new OS. That is expected, not a fault.
- `--set-catalog` was removed in macOS 26 (`Catalog management is no longer supported.`). Write
  the `CatalogURL` preference directly.
- Killing the `softwareupdate` client does not stop the `softwareupdated` daemon.
- If no `SeedProgram` key exists in `com.apple.SoftwareUpdate`, OS-level beta enrollment is
  absent, the beta track was driven purely by the pinned CatalogURL.
