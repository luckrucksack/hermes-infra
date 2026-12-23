# The query path, end to end

Part of the DNS-path provenance audit; index and summary at
[`../provenance-audit.md`](../provenance-audit.md).

### What happens today (the mesh's DNS is still "Automatic")

```
device ──plain DNS:53──▶ mesh 192.168.86.1 ──▶ Google Public DNS ──▶ root/TLD/authoritative
```

The mesh hands out **itself** as DNS over DHCP (this Mac's lease: option 6 = 192.168.86.1)
and forwards. Google's own help page says "Google Nest Wifi and Google Wifi both operate as
a DNS proxy" and that "Automatic" uses "Google Public DNS or your Internet Service
Provider's (ISP) DNS" (support.google.com/googlehome/answer/6274141 and
support.google.com/chromecast/answer/6246642, both read 2026-12-22).

Measured, not inferred:

```
$ dig @192.168.86.1 TXT o-o.myaddr.l.google.com +short
"172.217.46.157" "edns0-client-subnet 75.100.228.0/24"
```

The first string is the address of the resolver that queried Google's authoritative server;
172.217.46.157 is **Google LLC** (ARIN RDAP, `registry/ip/172.217.46.157`). The second is
EDNS Client Subnet: that resolver is telling every authoritative server the house's /24
block. So today the whole house resolves through Google, and Google discloses the /24 along
with each query.

### What happens after the switch W7 asked for

```
device ──DNS:53──▶ mesh 192.168.86.1 ──DNS:53──▶ hermina:53 (AdGuard Home)
                                                    │
                                                    └─127.0.0.1:5335──▶ Unbound
                                                                          │
                                                        root ──▶ TLD ──▶ authoritative
```

Measured through the box: `dig @192.168.86.181 TXT o-o.myaddr.l.google.com` returns only
`"75.100.228.146"` (the house's public address, TDS Telecom) with **no** ECS string, so
Unbound sends no client-subnet data. Google Public DNS leaves the path entirely.

### Who sees what

| hop | what it can see | notes |
|---|---|---|
| the device | its own query | it also runs its own resolvers if hardcoded (Roku, Chromecast, iCloud Private Relay) |
| **Nest Wifi mesh** (Google) | every qname and which device asked; it is DHCP server, DNS proxy and router | per Google's own page it does not record sites visited or traffic content, but it does send device names, inferred manufacturer, IPs, data usage, network settings and surrounding-AP scans to Google's cloud |
| Google Public DNS | every qname + the house's /24 | **today only**; gone after the switch |
| **TDS Telecom** (ISP) | all traffic; the plain-DNS qnames Unbound sends to root/TLD/authoritative; not the inside of TLS | 75.100.228.0/24 = `NETBLK-TDSNET-BLK` (ARIN RDAP) |
| AdGuard Home on the box | every qname + which client (one client: the mesh) | local only; its query log and stats never leave the box |
| Unbound | every qname | local only |
| root servers | the TLD being resolved, nothing more | qname minimisation is on; the 13 root letters are run by ICANN, Verisign, NASA, the US DoD, Netnod, WIDE and others |
| TLD servers (e.g. Verisign for .com/.net) | the next label | |
| the site's authoritative servers (often Cloudflare, AWS or Google Cloud DNS) | the full name | |

The residual worth naming: **every house lookup leaves from one public IP** (75.100.228.146),
so any authoritative server or CDN can correlate all of the house's lookups to one address.
Recursion removes the single resolver that used to hold the whole picture; it does not hide
the IP. Hiding that is the opt-in egress layer's job, not the resolver's.

### The stack's own connections

| connection | to | how often | status |
|---|---|---|---|
| filter-list fetch | `raw.githubusercontent.com` (GitHub/Microsoft, via Fastly) | every 24h (`filters_update_interval: 24`) | **on**, the only recurring outbound the stack makes |
| version check | `static.adtidy.org` (AdGuard) | every 8h in the code | **off**: the unit runs `--no-check-update` |
| WHOIS | `whois.arin.net:43` | per new client | **never fires**: the code skips special-purpose addresses, and every client here is RFC1918/CGNAT |
| fallback resolver | none | never | **off** since 2026-12-22: emptied, so a dead Unbound SERVFAILs instead of leaking to Quad9 |
| bootstrap resolver | `127.0.0.1:5335` (unbound) | only if an upstream is a hostname | inert, since both upstreams are IPs |
| safe browsing / parental | AdGuard's own DNS | when those features are on | **off** in the shipped config |
| Tailscale control | `controlplane.tailscale.com`, `login.tailscale.com` | continuous while the daemon runs | **on** (measured: an established session to `lb.fra.tailscale.com`, 192.200.0.103:443, while logged out) |
| Tailscale DERP relay | `*.tailscale.com` relays | when a direct path fails | on demand |
| OS: motd-news | `motd.ubuntu.com` | every boot + 12h | **off** since 2026-12-22 (`ENABLED=0`, timer disabled) |
| OS: firmware metadata | `cdn.fwupd.org` (LVFS) | ~daily | on |
| OS: package updates | `us.archive.ubuntu.com`, `security.ubuntu.com` (plain HTTP), `pkgs.tailscale.com` | daily | on (unattended-upgrades active) |
| OS: crash upload | n/a | n/a | **off**: apport is installed but `whoopsie` is not, so nothing uploads |
| OS: snap store | n/a | n/a | **off**: snapd is not running |
| OS: Ubuntu Pro | `contracts.canonical.com` | only if attached | **off**: not attached; `pro status` reads locally |

At the moment of the audit the box had exactly one non-LAN connection open: the Tailscale
control-plane session. Nothing else on the stack was talking to anything.

---
