# Installing from the box's own Windows, with no USB stick and no network boot

The route that needs nothing from the firmware except a boot entry: the installer's
own files are put on a new partition of the machine's disk, and the firmware is told
to start them. No PXE, no stick, no second computer.

    ./make-windows-script.sh      # writes install/seed/install-from-windows.ps1

Then paste that generated file, whole, into an Administrator PowerShell window on
the box. It is self-contained: the answer file is embedded in it.

## What it does, in order, with the check after each step

| Step | What it does | What you should see |
|---|---|---|
| 0 | Administrator check, UEFI check, Fast Startup off, BitLocker suspended, RAM and shrink-room check | `OK` lines; if the shrink room is short it reports the number and stops |
| 1 | Downloads the ISO with `curl.exe`, verifies SHA-256 against `97f3d7ff…0fd8` | `OK downloaded and SHA256 matches` |
| 2 | Shrinks C: by 8 GB | `OK C: is now N GB, leaving 8.0 GB unallocated` |
| 3 | Creates a FAT32 partition in that space, labelled `CIDATA` | `OK new partition is D: FAT32 label CIDATA` |
| 4 | Mounts the ISO and copies its **contents** (not the ISO) onto the partition | `OK casper/, EFI/ and boot/ are all on the new partition` |
| 5 | Writes `user-data`, `meta-data`, `autoinstall.yaml` and its own `boot\grub\grub.cfg` | `OK ... are written` |
| 6 | Adds a firmware boot entry pointing at `\EFI\boot\bootx64.efi` and puts it first | `OK entry {guid} points at D:\EFI\boot\bootx64.efi and is first` |
| 7 | Re-reads the firmware list and the order, and prints the volume | `OK the firmware list contains 'Ubuntu Server installer'` |

The exact boot-entry commands, since they are the part that bricks a machine if
written wrong:

```
bcdedit /copy {bootmgr} /d "Ubuntu Server installer"        # returns the new {guid}
bcdedit /set {guid} device partition=D:                     # without this the clone
bcdedit /set {guid} path \EFI\boot\bootx64.efi              #   still boots Windows
bcdedit /set {fwbootmgr} displayorder {guid} /addfirst
bcdedit /set {fwbootmgr} default {guid}
```

`{bootmgr}` is copied rather than modified, so the Windows entry is never touched.

## The two traps in this route

**The installer would be reading its own filesystem off the disk it is erasing.**
This is the one that would have bricked the box. The installer's kernel and its
whole live filesystem sit on the partition we just created, on the disk the
autoinstall zeroes with `wipe: zero`. Zeroing it under a running system whose files
come from it kills the install partway, with Windows already gone. The generated
`grub.cfg` therefore carries `toram`, which copies the live filesystem into RAM
before the install begins; the box has 16 GB and the payload is about 4 GB. The
script refuses to run on a machine with less than 8 GB for that reason.

**FAT32 cannot hold the ISO.** The image is 4.08 GB and the limit is 4 GB per file,
which is why the script copies the ISO's *contents* rather than the ISO. Its biggest
internal file is 814 MB. The alternative, if the extracted boot ever fails, is to
leave the ISO on NTFS and boot with `iso-scan/filename=` instead, which the ISO's own
`loopback.cfg` documents; that needs only the kernel, initrd and GRUB on FAT32.

## Risks, plainly

- **The disk is destroyed.** Every partition, Windows included, with no recovery
  partition left. That is the intent, and it is not reversible.
- **Shrinking C: can fail** on unmovable files: the page file, restore points, a
  fragmented MFT. The script turns off hibernation, disables restore points and runs
  `defrag /X`, then re-reads the limit and stops with the number if it still will not
  fit. It never forces anything.
- **BitLocker**: the script suspends it for one reboot. Left on, a shrink fails or the
  next boot demands a recovery key.
- **A wrong boot entry can stop Windows booting.** Mitigated by copying the entry
  instead of editing one, and by never touching the EFI system partition's own
  `\EFI\Boot\bootx64.efi`.
- **If the firmware does not pick the entry up**, the fallback is its boot menu
  (usually F12 or F7) and picking `Ubuntu Server installer` by hand. That needs a
  keyboard, which is the one thing this route otherwise avoids.
- **Untested end to end.** The pieces are checked against the ISO itself (the paths
  exist, `\EFI\boot\bootx64.efi` is the signed shim) and the bcdedit lines are the
  documented ones, but no Windows machine was available to run it. The step-by-step
  `OK` lines exist so a failure names itself.
