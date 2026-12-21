# macOS: freeing space for a `softwareupdate` or a full installer

The macOS-specific half of `update-storage-reclaim`. Everything here was
measured on this machine; the classes transfer, the sizes do not.

## The 2.2x rule — compute the target BEFORE deleting anything

A macOS point update's free-space gate is roughly **2.2x the download size**,
not 1x: the payload plus staging plus working room.

```bash
softwareupdate --list    # note the payload size of the target update
# target free space = payload size x 2.2
```

Real case: macOS Tahoe 26.7.3 was a 17.9 GB download and `softwareupdate`
demanded **38.62 GB total** (2.16x). Do the arithmetic out loud before touching
a single file. "Free some space" is not a target; "free 38.62 GB" is.

## Measure in the right place and the right unit

```bash
df -k /System/Volumes/Data | awk 'NR==2{printf "%s KB = %.2f GiB = %.2f GB\n", $4, $4/1048576, $4*1024/1e9}'
```

- Read **`/System/Volumes/Data`**, never `/`. `/` is the sealed system snapshot
  and will not move when you delete user files.
- `df` speaks **GiB** (1024-based); `diskutil apfs list` and the
  `softwareupdate` error speak **decimal GB**. 69.0 GB == 64.2 GiB. A 1.4 GB
  shortfall is a 1.4 decimal GB shortfall — convert before concluding the
  measurement is wrong.
- Record the start number. The delta you report is end minus start, in GiB.

## Orphaned mounts beat every deletion

A **mounted disk image whose backing file is already deleted** stays mounted
because a `diskimages-helper` process holds it open, and the kernel cannot
reclaim the file's blocks. Real case: a deleted macOS installer `.dmg` stayed
mounted and pinned **17.1 GiB** of an already-unlinked file. Detaching freed
17 GB and **deleted nothing**.

```bash
hdiutil info                                                    # image-path + attached /dev/disk*
mount | grep -v '/System/Volumes/'                              # stray volumes
sudo lsof +L1 | awk 'NR==1 || ($7+0) > 52428800'                # unlinked-but-open, >50 MB
```

Read `lsof +L1` as capital-L then digit-one: `NLINK 0` means the name is gone
but the blocks are still held. A `.dmg` still listed by `hdiutil info` whose
path no longer exists on disk is the jackpot. Release it by detaching, not
deleting:

```bash
hdiutil detach /Volumes/<Name> -force
```

## The silent-failure trap: exit 0 does NOT mean it downloaded

`softwareupdate --download` prints `Not enough free disk space: a total of N GB
is required` and then **exits 0**. A green exit code is evidence of nothing.

```bash
out=$(softwareupdate --download 2>&1)
echo "$out" | grep -q 'Not enough free disk space' && echo 'REFUSED (space gate still shut)'
```

Confirm with **two independent signals**, never the exit code: `ls -lh
/Library/Updates` (a payload directory should appear and grow) and
`softwareupdate --history` (the version should eventually appear). A version
absent from `--history` is still pending, which also tells you `/Library/Updates`
holds the PENDING payload and must not be treated as junk.

## Never wrap `softwareupdate` in a timeout

The `softwareupdate` CLI is a **client of `softwareupdated`**, a launchd daemon.
Killing the client does not stop the download — the daemon keeps writing at
Background priority. So a short shim does not bound a check; it *starts* the
real work and then throws away the only process reporting on it:

```bash
timeout 20 softwareupdate --download "macOS Tahoe 26.7.3-25G416"   # WRONG
# -> exit 124, a bogus ~/.hermes/events/...-timeout-softwareupdate.json,
#    and an 18 GB download running invisibly in the background
```

Real case: that exact invocation left the payload downloading at 87% with no
foreground handle, and `df` fell 21 GB while `/Library/Updates` stayed at 245 MB
(the payload lands on `/System/Volumes/Update`, not in `/Library/Updates`).

`~/.hermes/bin/timeout` now refuses a sub-600s timeout on
`softwareupdate --download|--install|--fetch-full-installer` with exit 2. If you
genuinely need to start a download, run it detached and poll the daemon:

```bash
nohup softwareupdate --download "macOS Tahoe 26.7.3-25G416" >/tmp/su.log 2>&1 &
# progress (authoritative, no CLI needed):
log show --last 5m --predicate 'process == "softwareupdated"' --style compact \
  | grep -oE 'portionComplete:[0-9.]+ totalWrittenBytes:[0-9]+ totalExpectedBytes:[0-9]+' | tail -1
```

The same rule applies to the installer and to `hermes update`: run them
backgrounded with a completion notice, never inside a foreground timeout.

## Prove the gate opened, from the daemon

Do not invoke a download to test the gate. Read it:

```bash
log show --last 10m --predicate 'process == "softwareupdated"' --style compact \
  | grep -oE 'Current free space \([0-9]+\) <= required space \([0-9]+\)' | tail -1
```

`free < required` means the gate is shut, and the two byte figures give the
exact shortfall. Absent that line, compare `df -k /System/Volumes/Data` against
the `Size:` field of `softwareupdate --list`.

## Not freeable — do not burn time on these

- **`/System/Volumes/Preboot`** — per-OS boot images and cryptexes, restricted.
  Measured here at **10.8 GB** by `diskutil apfs list` (while `du` reads 35 GB,
  because the images are clones). macOS reclaims it **only when the next OS
  update installs**, which is why a nearly-full disk can jump tens of GB free
  within hours of a point update landing. Never hand-delete it: boot risk.
- **`/Library/Updates`** — holds the **pending** update's payload. Deleting it
  only forces a re-download, and on current macOS it is SIP-protected, so
  `sudo rm -rf` fails with `Operation not permitted` even as root.
- **APFS metadata and firmlinks** — `du` totals far more than the volume holds
  (135 GB counted against a 107.5 GiB volume here). That gap is not freeable
  space. **Never quote `du` as reclaimable.**
- **Local snapshots** — usually none; check `tmutil listlocalsnapshots /` and
  `diskutil apfs listSnapshots /System/Volumes/Data` before blaming them. The
  single sealed snapshot on the system volume is the boot image, not waste.
- **`/System/Volumes/VM`** — swap and sleepimage, ~5 GB here. `sleepimage`
  regenerates on the next sleep if you do remove it; the swap files do not
  shrink by deletion.
