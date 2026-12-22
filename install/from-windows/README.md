# Installing from the box's own Windows, with no USB stick and no network boot

The route that needs nothing from the firmware except a boot entry: the installer's
own files are put on a new partition of the machine's disk, and the firmware is told
to start them. No PXE, no stick, no second computer.

Two versions, same procedure. Use whichever the machine can run:

| Version | Needs | Get it with |
|---|---|---|
| `install-from-windows.bat` | cmd.exe only | one `curl.exe` line, below |
| `install-from-windows.ps1` | working PowerShell | paste the file |

The batch one exists because this machine's PowerShell cannot start at all:
`The type initializer for System.Net.ServicePointManager threw an exception`,
exit `0xffff0000`, with .NET reporting a corrupt `machine.config`.

## First, one line that may fix the machine outright

Corrupt `machine.config` is a known cause of exactly that PowerShell error, and the
repair is to copy the `.default` that ships beside it. From an **Administrator**
command prompt:

```
copy /y "%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\Config\machine.config.default" "%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\Config\machine.config"
```

The 32-bit twin, worth doing at the same time:

```
copy /y "%WINDIR%\Microsoft.NET\Framework\v4.0.30319\Config\machine.config.default" "%WINDIR%\Microsoft.NET\Framework\v4.0.30319\Config\machine.config"
```

Then try `powershell` again. If it starts, either version of this route works. If it
does not, the batch version does not care: it never touches .NET. Both repair lines
are also the first optional step inside the batch file.

## Running the batch version

Generated with `./make-windows-batch.sh`, which bakes in this Mac's current address.
It is served from the same place as the answer file, so on the box there is one line
to run in an Administrator command prompt:

```
curl.exe -o C:\inst.bat http://<this-mac>:8000/install-from-windows.bat && C:\inst.bat
```

`make-windows-batch.sh` prints that line with the address filled in.

It downloads `user-data`, `meta-data` and `autoinstall.yaml` from the same server
rather than carrying them: a .bat cannot hold YAML without becoming an echo-quoting
minefield, and the files are already being served. The PowerShell version embeds
them instead, because it can.

**What it needs that the other routes do not: working network in Windows.** It
fetches the answer file and downloads the 4 GB image over it. The first step checks
that and says so plainly if it fails, with the test to run (`ping 8.8.8.8`). If this
machine is on Wi-Fi and that works, the cable's driver is the problem, not the
network.

## What the batch version does, in order, with the check after each step

| Step | What it does | What you should see |
|---|---|---|
| 0 | Administrator check, optional `machine.config` repair, UEFI check | `OK running with administrator rights`, `OK Windows booted in UEFI mode` |
| 1 | Fetches the three answer files over HTTP | `OK user-data is the autoinstall answer file` |
| 2 | `powercfg /h off`, Fast Startup registry flag, BitLocker suspended if on | `OK Fast Startup is off` |
| 3 | Downloads the ISO with `curl.exe`, verifies with `certutil -hashfile … SHA256` | `OK downloaded, SHA256 matches` |
| 4 | `diskpart`: `shrink querymax` first, then `shrink desired=8192`, create, format FAT32, label, `assign letter=U` | `OK new partition is U: FAT32, labelled CIDATA` |
| 5 | Mounts the ISO with `explorer`, finds its letter by looking for `\casper\vmlinuz`, copies with `xcopy /E /I /H /Y` | `OK casper\, EFI\ and boot\ are all there` |
| 6 | Copies the answer files, rewrites `boot\grub\grub.cfg` with a 1-second timeout and `toram` | `OK boot menu written, with toram` |
| 7 | `bcdedit /copy {bootmgr}`, reads the new GUID out of the output, sets device and path, `{fwbootmgr} displayorder … /addfirst` | `OK entry {guid} points at U:\EFI\boot\bootx64.efi and is first` |
| 8 | Re-reads the firmware list and the volume | `OK the firmware list contains "Ubuntu Server installer"` |

The boot-entry commands are the same five as the PowerShell version, and Windows'
own entry is copied, never modified.

## If the machine's own PowerShell cannot start

`bootstrap-pwsh7.cmd` exists for that: it downloads a portable PowerShell 7,
unpacks it with `tar.exe` (which ships with Windows 10 and later and needs no
PowerShell), fetches the installer from the same server, and runs it. One line on the
box:

```
curl.exe -o C:\boot.cmd http://<this-mac>:8000/bootstrap-pwsh7.cmd && C:\boot.cmd
```

The batch route needs none of that: it never touches PowerShell or .NET.

## Steps that refuse, and how each one degrades

A refusal that stops the run costs a cycle, so the rule here is: stop only when there
is no way forward, and otherwise say what happened and continue.

| Step | On a refusal |
|---|---|
| Administrator, UEFI mode | **Stop.** Neither can be worked around from here. |
| Fast Startup | `powercfg /h off`, then write `HiberbootEnabled` directly, and only then stop. Measured on the B100: `powercfg /h off` returned success and left the value at 1, which ended the run. |
| BitLocker suspend | **Warn and continue.** BitLocker allows a shrink of the volume it protects, and writing a boot entry is unaffected, so a policy that blocks suspension is not fatal. |
| Shrink limit query | **Warn and continue** with the planned size, letting the shrink itself be the judge. |
| Shrink | Tries the planned size, then 6 GB, then 5 GB, and only then stops. A refusal is not always about total space: an unmovable file sits somewhere specific, so a smaller shrink can still succeed. 5 GB is the floor because the installer's contents are 4.08 GB. |
| Partition create, format | **Stop**, with the actual exception text. |
| ISO download, hash | **Stop.** A wrong image is not survivable. |
| ISO mount | **Stop**, naming the manual route (right-click, Mount). |
| Copy | **Stop** with the exception. |
| `bcdedit /copy` and the firmware order | **Warn and continue.** This is the door that needs the firmware to cooperate, and the Windows-menu door does not. Losing this one must not lose the run. |
| Windows-menu entries | **Warn and continue.** Neither type is expected to load the shim, so neither is allowed to end the run. |
| Retargeting the boot manager (door 3) | **Warn and continue**, and puts the old values back if the change does not take. It is the last door, but leaving Windows as it was is better than leaving it half-changed. |
| Verification | Warns. It is a report, not a gate. |

## Re-running, and the three traps that creates

Measured on the B100 2026-12-22: the run reached the copy, succeeded, then died at
`D:\boot\grub\grub.cfg` with `Access to the path is denied`. Files copied from the
ISO keep its read-only attribute, and a plain `Set-Content` is refused by it. The
PowerShell version now writes every file on the medium through `Write-Medium`, which
clears `IsReadOnly` first; the batch version clears the attribute with `attrib -r`
before each write. Anything else written into the copied tree has to do the same.

Two more things a re-run would otherwise get wrong:

- **A second volume labelled CIDATA.** cloud-init finds its answer file by that
  label, so with two of them it reads whichever it reaches first, which could be a
  stale answer file from the failed run. Every volume wearing the label other than
  the one being used is renamed to `NOT-CIDATA` before anything is built. If the
  rename fails the script says so and names the consequence, because that failure is
  silent otherwise: the install would simply use the wrong file.
- **Shrinking C: again.** A complete medium from an earlier run is reused as it is:
  no download, no shrink, no second partition. A CIDATA partition that is missing
  files is reused for the files it has and re-copied into, again without a second
  shrink. Only when there is no medium at all does it build one.

The reuse check looks for `casper/vmlinuz` and `EFI/boot/bootx64.efi` to recognise
our own medium, and then for `casper/initrd`, `EFI/boot/grubx64.efi` and
`boot/grub/grub.cfg` to call it complete.

## Three doors, in the order the evidence puts them

**Measured on the B100, 2026-12-22.** The Windows menu entry gave `Windows failed to
start`, `File: \EFI\boot\bootx64.efi`, `Status: 0xc000007b`, which is Windows Boot
Manager refusing to load a Linux loader as one of its own boot applications.

The source cited for switching to `bootsector` does not support it. On superuser
question 777634, the asker had already tried exactly that:

```
bcdedit /create /d "Ubuntu Test" /application bootsector
bcdedit /set {guid} device partition=\Device\HarddiskVolume3
bcdedit /set {guid} path \EFI\ubuntu\shimx64.efi
bcdedit /displayorder {guid} /addlast
```

and reported "But the same error occurs". The answer recommending `bootsector` says
outright that its author could not verify it, and it scored 0. So `bootsector` is
created first and made the default as asked, but it is a test of a hypothesis, not a
fix. What that thread does establish is in the asker's own words: "the entry works,
if I use the UEFI Bootloader directly". The shim loads perfectly when the *firmware*
starts it, and fails only when Windows Boot Manager is in between.

So, in order:

1. **Door 1, firmware level.** A copy of the Windows Boot Manager entry, retargeted at
   `\EFI\boot\bootx64.efi` on the new partition and put first with `{fwbootmgr}
   displayorder`. Works only if the firmware honours NVRAM ordering, and this one
   appears not to.
2. **Door 2, the Windows Boot Manager menu.** `displaybootmenu yes` and a 30-second
   timeout make the menu visible at all; without them Windows boots straight through
   and the entries are never seen. `bootsector` is first and the default, `bootapp`
   is the fallback. Both are expected to fail with `0xc000007b` for the reason above.
3. **Door 3, retarget the entry the firmware already boots.** This is the one with
   evidence behind it, and it is step 8 of the script:

```
bcdedit /set {bootmgr} device partition=<the CIDATA partition>
bcdedit /set {bootmgr} path \EFI\boot\bootx64.efi
```

Windows Boot Manager is taken out of the path: the firmware loads the shim itself,
exactly the case the thread reports working. The script writes the old values to
`BOOTMGR-BEFORE.txt` and the way back to `WINDOWS-BOOT-UNDO.txt` on the medium
*before* changing anything, and puts the old values back if the change does not take.
Set `$RetargetBootmgr = $false` (PowerShell) or `RETARGET=0` (batch) to skip it and
leave Windows bootable.

The way back, if Windows is needed again:

```
bcdedit /set {bootmgr} device <the old device from BOOTMGR-BEFORE.txt>
bcdedit /set {bootmgr} path <the old path from BOOTMGR-BEFORE.txt>
```

or, without Windows, the firmware's own boot menu at F12, F7 or F8: the EFI system
partition appears there as a device, and booting it runs Windows Boot Manager, whose
menu still lists Windows.

Undoing the menu change alone, if it gets in the way:

```
bcdedit /set {bootmgr} displaybootmenu no
bcdedit /deletevalue {bootmgr} timeout
```

## The two traps in this route

**The installer would be reading its own filesystem off the disk it is erasing.**
The one that would have bricked the box. The installer's kernel and its whole live
filesystem sit on the partition we just created, on the disk the autoinstall zeroes
with `wipe: zero`; zeroing it under a running system whose files come from it kills
the install partway with Windows already gone. The generated `grub.cfg` therefore
carries `toram`, which copies the live filesystem into RAM first. The box has 16 GB
and the payload is about 4 GB.

**FAT32 cannot hold the ISO.** The image is 4.08 GB and the limit is 4 GB per file,
which is why the contents are copied rather than the ISO. Its biggest internal file
is 814 MB. The alternative, if the extracted boot ever fails, is to leave the ISO on
NTFS and boot with `iso-scan/filename=` instead, which the ISO's own `loopback.cfg`
documents; that needs only the kernel, initrd and GRUB on FAT32.

## Risks, plainly

- **The disk is destroyed.** Every partition, Windows included, with no recovery
  partition left. That is the intent, and it is not reversible.
- **Shrinking C: can fail** on unmovable files: the page file, restore points, a
  fragmented MFT. The script reads the reclaimable maximum first and stops with the
  number if it is short, naming what frees more. It never forces anything.
- **BitLocker**: suspended for one reboot. Left on, a shrink fails or the next boot
  demands a recovery key.
- **A wrong boot entry can stop Windows booting.** Mitigated by copying the entry
  instead of editing one, and by never touching the EFI system partition's own
  `\EFI\Boot\bootx64.efi`.
- **Drive letter `U:` is assumed free** for the new partition. If it is taken,
  diskpart errors and says so; change `LETTER` near the top of the file.
- **If the firmware does not pick the entry up**, the fallback is its boot menu
  (usually F12 or F7) and picking `Ubuntu Server installer` by hand.
- **Untested end to end.** The paths are checked against the ISO itself
  (`\EFI\boot\bootx64.efi` is the signed shim, 966,664 bytes), the boot-entry lines
  are the documented ones, and the file's structure is checked (balanced blocks,
  every command present). But no Windows machine was available to run either
  version, so the Windows-facing cmdlets and commands are unexercised. The per-step
  `OK` lines exist so a failure names itself.
