# Network install: no stick, no media

Chris has no USB stick, so the box installs over the LAN instead. The Mac runs
proxy-DHCP, TFTP and a small HTTP server; the box fetches a bootloader, a kernel,
a RAM disk and its answer file, then pulls the Ubuntu image from Canonical and
erases its own disk.

    ./fetch-assets.sh      # once: pull the seven files the boot needs
    ./serve.sh             # the install session; Ctrl-C ends it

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
   off. If it is off, the box never sends a DHCP request and nothing at all
   appears in the log.
2. **The network has to come before the internal disk in the boot order.** Windows
   is on that disk and its boot entry is intact, so a firmware that boots the disk
   first never reaches the network. The one useful piece of evidence is that the
   box currently takes no DHCP lease while powered and cabled, which is what a
   machine looks like when nothing on it boots. That is consistent with the
   firmware falling through to network boot, but it is not proof.
3. **The mesh has to pass the broadcast.** The Mac is on the mesh's Wi-Fi and the
   box is plugged into a puck. A Google mesh bridges its wireless and wired clients
   onto one subnet, so this normally holds; with client isolation on, the box gets
   its address and never sees these replies, which looks exactly like condition 1.
   There is no fix for that from here.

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

## What the install does once it starts

The answer file is `../seed/user-data`, unchanged from the USB route: hostname
`hermina`, user `chriscoon`, key-only SSH, `openssh-server`, and a whole-disk
`wipe: zero` on the largest non-rotating disk. The box reboots itself when done
and comes back on the LAN, where `../provision.sh` takes over.

Because the kernel command line carries `autoinstall`, this route has no
confirmation prompt anywhere, which is the one thing the CIDATA-volume route could
not promise.
