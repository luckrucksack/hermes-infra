# The address question, verified against Google's documentation

Part of the DNS-path provenance audit; index and summary at
[`../provenance-audit.md`](../provenance-audit.md).

**Yes: the Home app supports DHCP IP reservations.** Google's own page "Set DHCP IP
reservation or a Static IP address for a device"
(support.google.com/googlehome/answer/6274660, read 2026-12-22):

> Open the Google Home app. Tap Home → Wifi → Network settings → Advanced Networking.
> Tap DHCP IP reservations → Add IP reservations. Tap the device for which you'd like to
> assign a static IP. Enter a static IP address, then tap Save.

The same page adds: "You may need to disconnect this device from your Wi-Fi network and
reconnect it before it is assigned the reserved IP."

So the box's DHCP lease is **not** the only anchor. Reserve `84:47:09:28:ae:de` at
192.168.86.181 from the phone and the address is pinned in the mesh's own table. Until that
is done, the lease is the only anchor: the box takes its address by DHCP (`netplan`,
`dhcp4: true`, `dhcp-identifier: mac`), and a pool change or a long power-off could move it,
which would break the DNS setting that points at it.

**One caveat on the DNS screen, which is a correction to the plan.** Google's DNS page
(support.google.com/googlehome/answer/6274141) says a custom DNS takes "a primary and
secondary server address": both fields. There is no Google documentation of a blank
secondary. The one direct account of the app's validation is a Pi-hole user hitting "Please
enter unique values for the primary and secondary DNS Servers" with the secondary arriving
pre-filled with 8.8.8.8. I cannot open the app from here, so this is not a test I can run;
the answer is that the plan must not depend on a blank field. So a second address now exists
on the box, and the switch works whether or not the app insists on two distinct values.

### The second address, and why this one

Google documents the pool: "Change the 'DHCP Address Pool' to the range you want, and tap
Save. Example: 192.168.86.20 to 192.168.86.250 is the default range"
(support.google.com/googlehome/answer/7014518, read 2026-12-22), and the Home app's
Advanced networking → LAN screen shows the pool actually in force.

So **192.168.86.251** was added to `enp2s0`: inside the subnet, outside the documented pool.
An ARP sweep of the /24 from the box found nothing answering at .251, nor anywhere between
.240 and .254.

Deployed as `/etc/netplan/60-hermina-dns-alias.yaml` (root-owned, mode 600), merged with the
existing `50-cloud-init.yaml` and applied with `netplan apply`. It is a drop-in rather than
an edit to the cloud-init file, so cloud-init cannot clobber it. AdGuard Home binds
`0.0.0.0:53`, so it answers on this address as well as on .181, and the nftables DNS rule is
source-based (`192.168.86.0/24`), so no firewall change was needed.

Verified from this Mac: ICMP answers; UDP/53 and TCP/53 answer; `googlesyndication.com` comes
back `0.0.0.0` on both addresses; `o-o.myaddr.l.google.com` still returns the house's own
`75.100.228.146`, so the alias sits inside the same recursion path rather than being a bypass.
The box kept its DHCP address and its default route throughout.

Undo, which nothing else on the box depends on:
`sudo rm /etc/netplan/60-hermina-dns-alias.yaml && sudo netplan apply`.

### The two values to type in the Google Home app

1. **Wi-Fi → Network settings → Advanced networking → DNS → Custom**: primary
   `192.168.86.181`, secondary `192.168.86.251`.
2. **Wi-Fi → Network settings → Advanced networking → DHCP IP reservations → Add IP
   reservations**: the box's MAC `84:47:09:28:ae:de` at `192.168.86.181`.

Do not put a public resolver in the secondary: the mesh uses the secondary whenever the
primary is slow or down, and those lookups leave the filter entirely.

One glance worth taking while in there: the **LAN** screen's DHCP address pool. If it still
ends at .250, .251 is outside it and cannot collide with anything the mesh hands out. If it
was ever widened past .250, either move the alias or narrow the pool first.

---
