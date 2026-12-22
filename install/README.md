# Install media for the B100

Three routes to the same unattended install. Pick by what the machine will give you:

| Route | Use when | Start at |
|---|---|---|
| Network boot | the firmware will do PXE | `netboot/README.md` |
| From its own Windows | the firmware will not, but Windows boots | `from-windows/README.md` |
| USB stick | a stick exists and Windows does not | this file |

All three carry the same answer file, so all three wipe the disk the same way.

Turns a USB stick into an unattended Ubuntu Server installer for the box Chris
cabled to the router on 2026-12-21. It is headless: no keyboard, no monitor, so
nothing here may stop and ask a question.

    ./render-seed.sh                                  # build the answer file
    ./make-install-stick.sh --disk /dev/disk4         # plan, touches nothing
    sudo ./make-install-stick.sh --disk /dev/disk4 --apply

## What is on the stick, and why in that shape

| Piece | Where it comes from | Why |
|---|---|---|
| The image | `releases.ubuntu.com/24.04/ubuntu-24.04.5-live-server-amd64.iso` | Ubuntu Server, amd64, current point release |
| `user-data` | `user-data.tmpl` via `render-seed.sh` | hostname, user, SSH key, openssh-server, reboot when done |
| `meta-data` | `meta-data.tmpl` | NoCloud requires it; it carries the instance id |

The image is streamed straight to the stick and never stored on the Mac. It is
4.08 GB and the volume has about 9.7 GiB free, so keeping a copy would eat the
headroom the disk guard watches.

The seed rides on a second FAT partition labelled `CIDATA`. cloud-init's NoCloud
data source finds a volume by that label and Subiquity takes the `autoinstall:`
directives out of it. That is Canonical's suggested delivery route, and the only
one that can be written from macOS: the ISO's own partition is read-only ISO9660,
so the alternative (`autoinstall.yaml` at the root of the installation medium)
would need the image rebuilt, which needs `xorriso`, which this Mac does not have.

## The wipe, and what a fallback would leave behind

Chris's instruction was to destroy everything on the box, so the seed does not use
an installer layout. It uses a curtin action list with `wipe: zero` on the matched
disk, which writes zeros over every sector, and then builds a fresh GPT with an
ESP and one ext4 root. `render-seed.sh` refuses to render a seed whose storage
section has a `layout:` key, whose disk action is missing `wipe: zero`, or whose
match does not pin the largest non-rotating disk.

That check exists because each of those three edits fails in a way nobody sees
until someone looks at the old disk. What each would have left:

| If it regressed to | What would survive on the disk |
|---|---|
| `layout: name: lvm` (the earlier version, and the installer default) | The partition table is rebuilt and the Windows volume, its recovery partition and its ESP vanish from it. Nothing is overwritten: C:, the recovery image and every user file stay in the space the new table no longer points at, recoverable with `photorec` or `testdisk`. Only the sectors the new partitions actually write are gone. |
| `wipe: superblock` or `superblock-recursive` | Same as above, plus the filesystem signatures at the head and tail of each old partition are destroyed, so nothing auto-mounts. The file contents remain, and carving tools still find them. This is the option most people mean by "wipe" and it is not what was asked for. |
| A match without `ssd: true` | If the box ever presents two unassigned disks, the action is assigned one arbitrarily. The largest-disk default still usually wins, but "usually" is the whole problem: the disk that gets zeroed could be the one holding something wanted. |

Two residuals survive any disk wipe, and neither is data on this disk:

- **A UEFI boot entry.** `Windows Boot Manager` lives in the firmware's NVRAM, not
  on the disk, so it outlives the wipe and points at a loader that no longer
  exists. The firmware falls through to the next entry and boots Ubuntu. It is
  removable over SSH afterwards (`efibootmgr` lists the entries, `-b XXXX -B`
  deletes one); it is not automated here because a mistake in NVRAM on a box with
  no keyboard is an unbootable machine, and a dangling entry costs nothing.
- **A second internal disk, if there is one.** One disk action wipes one disk.
  The `late-commands` write `/root/hardware-report.txt` in the installed system
  with `lsblk` output, so the first thing to read over SSH is whether a second
  disk exists. If one does, it gets the same treatment by hand before the box is
  trusted with anything.

One honest limit: on flash storage, zeroing every sector makes the old data
unreadable through any normal or forensic path, but it does not guarantee the
previously written cells are physically erased, because the controller remaps
blocks and keeps spares. Reading those cells needs vendor-level tooling. For this
box that is the difference between "gone" and "gone to anyone who is not the
manufacturer".

## Verified, on 2026-12-21

- `ubuntu-24.04.5-live-server-amd64.iso`, size 4,080,486,400 bytes.
- SHA-256 `97f3d7ffb032c3eb3b23d2c8be9cc76e60c2c1f2c0146ba5ba9fe01cafae0fd8`.
- The same hash from two independent hosts: `releases.ubuntu.com/24.04/SHA256SUMS`
  and `ftp.osuosl.org/pub/ubuntu-releases/24.04/SHA256SUMS`. No GPG on this Mac, so
  agreement between two hosts is what stands in for a signature check.
- `password-hash.py --selftest` reproduces both published crypt(3) SHA-512 vectors,
  including the one Canonical prints in its own autoinstall documentation. macOS has
  no `openssl passwd -6` and Python 3.14 dropped the `crypt` module, so the hash is
  computed here; a wrong implementation would produce a plausible-looking hash and a
  login nobody could ever make.
- The rendered seed parses as YAML and is checked for version, identity, key-only
  ssh and openssh-server before it is allowed near a stick.
- The safety gates refuse: no `--disk` at all, a partition node instead of a whole
  disk, and this Mac's own internal SSD (refused by name, `APPLE SSD AP0128Q`).
- The wipe guard was tested by regression, running the shipped validator against
  four fixtures: the real seed passes, and a seed that fell back to `layout: lvm`,
  to `wipe: superblock`, or to a match without `ssd: true` is rejected. 4/4.
- The plan path was exercised with `diskutil` stubbed to report a 16 GB removable
  disk, since no stick was attached.

## Not verified, and it is the part that writes

Nothing in the write path has run against real hardware, because no USB stick was
attached. Specifically unexercised:

1. the `curl | dd` write itself, and the read-back hash of the first 4,080,486,400
   bytes off the stick;
2. `diskutil addPartition … MS-DOS CIDATA`, which needs the stick's partition map to
   be GPT. Ubuntu's hybrid ISOs carry one, so this should work, and if it does not the
   script prints both fallbacks rather than failing silently: a second small FAT stick
   labelled `CIDATA`, or a keyboard at the GRUB prompt to add `autoinstall`.

## The account this creates

Hostname `hermina`, user `chriscoon`, matching the `/Users/chriscoon` to
`/home/chriscoon` rewrite the provisioning runbook already calls for. SSH is
key-only (`allow-pw: false`), authorised by the key at
`~/.ssh/hermes_b100_ed25519.pub`, generated on first render. The password printed
by `render-seed.sh` is for the console and for `sudo`; it is not stored in this
repository and cannot be recovered from the hash, so put it in the password
manager when it appears.

## After it boots

The box appears on the LAN as soon as the installer starts, because the installer
takes a DHCP lease. That is the signal to watch for: it is currently powered,
cabled and invisible precisely because nothing on it is booting. Then:

    ssh -i ~/.ssh/hermes_b100_ed25519 chriscoon@<lease>
    ./provision.sh --apply

`provision.sh` is the clone step: the runtime, then everything we wrote, then the
profiles one at a time.
