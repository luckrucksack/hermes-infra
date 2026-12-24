# Network install: no stick, no media

Chris has no USB stick, so the box installs over the LAN instead. The Mac runs
proxy-DHCP, TFTP and a small HTTP server; the box fetches a bootloader, a kernel,
a RAM disk and its answer file, then pulls the Ubuntu image from Canonical and
erases its own disk.

    ./fetch-assets.sh      # once: pull the seven files the boot needs
    ./serve.sh             # the install session; Ctrl-C ends it

## Retired: 2026-12-23

The install finished and the server is out of service. Measured on 2026-12-23:
`hermina` has been up since 2026-12-22 03:55 booting from `sda3` (475.9 GB), with
no dnsmasq and nothing listening on port 8000; the last client request this
server answered was the box's own, at 03:28 on 22 December; dnsmasq exited on
SIGTERM at 14:26 PST on 23 December. The served payload (`assets/`, 95 MB) and
the run state (`run/`) are removed, and the removal returned 94.7 MB as measured
by `df` before and after.

What stays is the rebuild path: `./fetch-assets.sh` pulls the same seven files
from Ubuntu and Canonical again, and `./serve.sh` brings the session back. The
Windows-side helpers in `../seed/` still name `http://192.168.86.82:8000/`, an
address that no longer answers.

## What each piece is

| Piece | Served by | Why |
|---|---|---|
| `bootx64.efi` | TFTP | The signed shim, from Ubuntu's `shim-signed` package. Secure Boot refuses anything unsigned. |
| `grubx64.efi` | TFTP | The signed netboot GRUB, from `grub-efi-amd64-signed`. Reads `grub/grub.cfg` over TFTP and loads the kernel. |
| `unicode.pf2` | TFTP | GRUB's font, from `grub-common`. |
| `vmlinuz`, `initrd` | TFTP | The installer's kernel and RAM disk, pulled out of the ISO by HTTP range request. |
| `pxelinux.0`, `ldlinux.c32` | TFTP | Only used if the firmware is in CSM mode. 120 KB of insurance. |
| `user-data`, `meta-data` | HTTP | The same answer file the USB route would have carried, delivered by cloud-init's NoCloud. |
| the Ubuntu image | Canonical | `url=` on the kernel command line. The Mac never stores 4 GB. |

`debs` are opened by `deb-extract.py`, which walks the `ar` container and the
inner tar itself: macOS has no `dpkg`, and the bootloader has to be the signed one.

## Why the image is not served from here

The box holds the whole 4.08 GB image in RAM, because that is what casper does with
`url=`; it has 16 GB, so that is fine. Serving it from the Mac instead would put
4 GB on a volume with 10 GiB free and push it toward the disk guard's panic line,
and it would not be faster: the bytes come over the same WAN either way. If
Canonical's mirror is ever the problem, `ISO_URL=... ./serve.sh` with a local copy
is a one-line change, at the cost of the disk.

## What has to be true for this to work, and what cannot be fixed from here

The box has no keyboard and no monitor. Everything below is a firmware setting,
and none of it can be changed without one. This is the honest catch:

1. **Network boot has to be enabled.** Some mini PCs ship with the network stack
   off. With it off the box never sends a PXE request. What it does send is its
   Windows DHCP, which is how the two failure modes are told apart (condition 2).
2. **The network has to come before the internal disk in the boot order.** Windows
   is on that disk and its boot entry is intact, so a firmware that boots the disk
   first never reaches the network. **Measured 2026-12-21:** on every power cycle
   the box boots Windows and takes a DHCP lease as `hoobiegloo` (vendor class
   `MSFT 5.0`, MAC `84:47:09:28:ae:de`, currently 192.168.86.181), and no
   `PXEClient` packet is ever sent. The earlier note here that the box "takes no
   DHCP lease while powered and cabled" was wrong and is withdrawn: it has taken
   one all along. So the firmware boots the disk first, or network boot is off.
   Those two cannot be told apart from this side, and the same firmware menu fixes
   either.
3. **The mesh has to pass the broadcast.** **Ruled out, 2026-12-21.** The Mac sees
   the box's own Windows DHCP DISCOVERs and REQUESTs arrive on en0, so the mesh
   does pass the box's broadcasts to the Mac; client isolation would have hidden
   those as well. Silence in the log is therefore the firmware never trying, not a
   reply going missing on the way back.

## It follows the interface, not an address

The box could not stay at the router, so the install happens on the mesh. The Mac
moves between networks, which means its address moves, so nothing here is pinned to
one:

- the interface is whichever one carries the default route (`IFACE=` overrides it),
- the address and the subnet come from that interface at start, with the network
  address computed from the netmask rather than assumed to be a /24,
- the GRUB config, the PXELINUX config and the answer-file URL are all rendered
  from those values,
- the HTTP server is bound to every interface, so a move does not interrupt a
  transfer in progress,
- and a watcher re-renders everything and restarts dnsmasq if the address changes
  while it runs, logging `address changed` to `run/serve.log`.

Tested by shimming `ipconfig` to answer as `192.168.9.55` after two calls: the
configs re-rendered, the answer-file URL became `http://192.168.9.55:8000/`, and
dnsmasq came back up logging `DHCP, proxy on subnet 192.168.9.0`.

The log is the instrument for all of this. A `DHCPDISCOVER` from the box's MAC
followed by a TFTP read of `bootx64.efi` means every condition holds and the
install is running. Silence means one of them does not, and the next move is a
keyboard on the box.

To check the server half without the box, `sudo ./probe-pxe.py` sends a synthetic
UEFI PXE DISCOVER and reads the log back; `sudo ./probe-pxe.py 0` does the same for
legacy BIOS. Both print PASS when dnsmasq answers with a boot file. It reads the
log rather than the reply because macOS does not loop a locally-generated
broadcast back to a local socket, so a plain UDP socket sees nothing even when the
server answered.

## What the install does once it starts

The answer file is `../seed/user-data`, unchanged from the USB route: hostname
`hermina`, user `chriscoon`, key-only SSH, `openssh-server`, and a whole-disk
`wipe: zero` on the largest non-rotating disk. The box reboots itself when done
and comes back on the LAN, where `../provision.sh` takes over.

Because the kernel command line carries `autoinstall`, this route has no
confirmation prompt anywhere, which is the one thing the CIDATA-volume route could
not promise.
