# Provenance and telemetry audit: the house's DNS path

Written 2026-12-22 by W9 (workstream 9), at Chris's request:

> "I am concerned about our privacy with it, as I know a lot of those companies have some
> questionable practices. I don't want anything associated with Israel either with all
> their weird spy stuff."

Scope: the stack W7 installed on hermina (AdGuard Home v1.0.3, Unbound 1.19.2, Tailscale,
nftables) plus every party the house's DNS path touches, including the Google Nest Wifi
mesh, the two filter lists and Tailscale's control plane. Every live reading below was taken
from hermina over SSH or from this Mac on 2026-12-22; every vendor claim cites the page it
came from.

**One change was made to the box**, at the coordinator's instruction and nowhere else: a
second address (`192.168.86.251/24`) on `enp2s0`, so the mesh's Custom DNS secondary can
point at this box instead of at a public resolver. It is a netplan drop-in, reversible by
deleting one file; section 5 has the details and the undo. Nothing else on the box or on
this Mac was touched.

The box: **Ubuntu 24.04.5 LTS (Noble Numbat), kernel 6.8.0-163-generic, x86_64**, at
192.168.86.181, MAC `84:47:09:28:ae:de`, one NIC (`enp2s0`), address taken by DHCP.

---

## 1 · The query path, end to end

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
| fallback resolver | `9.9.9.9`, `149.112.112.112` (Quad9) | only when Unbound fails | armed |
| bootstrap resolver | `9.9.9.9`, `149.112.112.112` | only if an upstream is a hostname | inert (upstream is `127.0.0.1:5335`) |
| safe browsing / parental | AdGuard's own DNS | when those features are on | **off** in the shipped config |
| Tailscale control | `controlplane.tailscale.com`, `login.tailscale.com` | continuous while the daemon runs | **on** (measured: an established session to `lb.fra.tailscale.com`, 192.200.0.103:443, while logged out) |
| Tailscale DERP relay | `*.tailscale.com` relays | when a direct path fails | on demand |
| OS: motd-news | `motd.ubuntu.com` | every boot + 12h | **on** (`ENABLED=1`) |
| OS: firmware metadata | `cdn.fwupd.org` (LVFS) | ~daily | on |
| OS: package updates | `us.archive.ubuntu.com`, `security.ubuntu.com` (plain HTTP), `pkgs.tailscale.com` | daily | on (unattended-upgrades active) |
| OS: crash upload | n/a | n/a | **off**: apport is installed but `whoopsie` is not, so nothing uploads |
| OS: snap store | n/a | n/a | **off**: snapd is not running |
| OS: Ubuntu Pro | `contracts.canonical.com` | only if attached | **off**: not attached; `pro status` reads locally |

At the moment of the audit the box had exactly one non-LAN connection open: the Tailscale
control-plane session. Nothing else on the stack was talking to anything.

---

## 2 · Component by component

### AdGuard Home v1.0.3: the filter

- **Who makes it**: Adguard Software Limited, Anexartisias and Athinon 79, Nora Court
  Flat/Office 203-205, 3040 Limassol, **Cyprus**; "Headquartered in Limassol, Cyprus, we
  operate under the EU privacy laws and are fully GDPR-compliant" (adguard.com/en/contacts.html,
  read 2026-12-22). Founded in Moscow in 2009 and moved to Cyprus; the founders are Russian-born
  (Andrey Meshkov, CTO, is the public face).
- **Local or cloud**: entirely local. GPL-3.0, one binary, no account, no cloud service, no
  telemetry. The dashboard, the query log (`/opt/AdGuardHome/data/querylog.json`, 7-day
  retention) and the statistics (`stats.db`) are files on the box.
- **Its own initiative**: the filter fetch (24h) and the version check (off). See the table
  above. The two `dns.adguard.com` hostnames in the config are the answers served to a
  blocked client, not lookups.

### Unbound 1.19.2: the resolver

- **Who makes it**: NLnet Labs, a non-profit foundation at Science Park 400, 1098 XH
  Amsterdam, **the Netherlands** (nlnetlabs.nl, read 2026-12-22). BSD licensed.
- **Local or cloud**: entirely local; no account, no service, nothing to phone home to.
- **Its own initiative**: DNS to root, TLD and authoritative servers on port 53. The root
  hints come from the local `dns-root-data` package and the DNSSEC trust anchor is updated
  in place by RFC 5011 queries to the root servers. No third party is in the path by design:
  that is the entire reason it is here instead of a forwarder.

### Tailscale: the private-access layer

- **Who makes it**: two entities, named by Tailscale's own terms (tailscale.com/terms,
  Schedule A, read 2026-12-22): accounts existing as of 2024-09-02 contract with
  **Tailscale Inc., a Canadian business corporation**, 100 King Street West, Suite 6200,
  Toronto, ON M5X 1B8; accounts created on or after 2024-09-03 contract with **Tailscale US
  Inc., a Delaware corporation**, 447 Sutter St Ste 405 #543, San Francisco, CA 94108.
  Investors named in its own Series C announcement: Accel (lead), CRV, Insight Partners,
  Heavybit, Uncork Capital and Anthony Casalena (tailscale.com/blog/series-c).
- **Local or cloud**: hybrid, and the cloud half is not optional. The data path is
  end-to-end WireGuard, but joining a tailnet requires Tailscale's coordination server, and
  that server's own documentation says it "collects and manages device information, such as
  IP addresses, Tailscale client versions, public keys, location, and operating systems"
  (tailscale.com/docs/concepts/control-data-planes). Payloads are not visible to it; the
  metadata is.
- **Its own initiative**: the control-plane session (continuous), DERP relays when a direct
  path fails, and the `pkgs.tailscale.com` apt source. Measured while logged out: the daemon
  still holds a TLS session to a Frankfurt load balancer and retries the control server
  (journal: "not-in-map-poll … Unable to connect to the Tailscale coordination server").
  It is installed but not logged in, so nothing else uses it yet.

### nftables: the firewall

- **Who makes it**: the Netfilter project, part of the Linux kernel; no company and no
  service behind it.
- **Local or cloud**: local. **Its own initiative**: none; a ruleset makes no connections.
  The live ruleset: input policy `drop`, SSH and DNS from the LAN, SSH/DNS/443/853/3000 and
  the Hermes ports (8420-8430, 8642, 8787, 9119) from the tailnet, forward `drop`, output
  `accept`.

### Google Nest Wifi mesh: router, DHCP server and DNS proxy

- **Who makes it**: Google LLC (Alphabet Inc.), USA. The mesh's OUI `28:BD:89` is registered
  to Google, Inc. It is not optional infrastructure: it is the gateway, so it sees every
  packet the house sends and every name it resolves.
- **Local or cloud**: the device is local, but it is designed around Google's cloud. Google's
  own privacy page for it (support.google.com/chromecast/answer/6246642, last modified
  2024-09-24) says the devices "don't track the websites you visit or collect the content of
  any traffic on your network", and then lists what they do send: device names broadcast by
  clients, inferred manufacturer (OUI, order of DHCP options, HTTP user agent, order of Wi-Fi
  options in probe and association requests), network status and assigned IPs, historical data
  usage, network settings (encrypted, in the cloud), surrounding-AP scans, and "Wifi point
  stats" (aggregated usage counts and crash reports).
- **Switches**: Home app → Wifi → Network settings → Privacy settings, for "Cloud services"
  and "Wifi point stats". Turning them off breaks listed features, and Google says the
  association of the Google Account with the network "is stored by Google even if all privacy
  controls are turned off".

### The two filter lists

- **Who makes them**: one individual publishing as **HaGeZi** (Gerd Z., a German IT
  consultant), with no company and no service behind the project. They are text files in a
  GitHub repository (github.com/hagezi/dns-blocklists), served by `raw.githubusercontent.com`
  (GitHub, owned by Microsoft, fronted by Fastly).
- **Local or cloud**: static data, cached on the box at
  `/opt/AdGuardHome/data/filters/{1797939869,1797939870}.txt` (5.5 MB and 18.4 MB). The only
  thing the house sends them is the box's IP at fetch time, plus the fact that it fetches
  these lists.
- **Caveat**: the second list, Threat Intelligence Feeds, is a compilation of third-party
  threat feeds. I did not verify the origin of each upstream feed, and no network
  relationship with any of them exists: it is a file, not a service.

### Ubuntu 24.04.5 LTS itself

- **Who makes it**: Canonical Ltd, registered in the United Kingdom.
- **Its own initiative**: motd-news (`https://motd.ubuntu.com`, `ENABLED=1` in
  `/etc/default/motd-news`, which puts a machine-readable system summary in the URL),
  fwupd-refresh (`cdn.fwupd.org`), and the apt timers (unattended-upgrades is active, and
  both Ubuntu sources are **plain HTTP** in `/etc/apt/sources.list.d/ubuntu.sources`).
  snapd is not running, `whoopsie` is absent so crash reports are not uploaded, and
  ubuntu-pro-client is installed but not attached.

### The ISP and the modem

- **TDS Telecom** owns the house's public block (`NETBLK-TDSNET-BLK`, ARIN RDAP). It carries
  every packet and can read the plain-DNS queries Unbound sends to authoritative servers; it
  cannot see inside TLS. The modem is an ARRIS (CommScope, USA).

---

## 3 · The Israel question, per vendor

Chris's requirement is a vendor-exclusion requirement; this reports against it rather than
arguing with it. Where a primary source does not settle nationality, it says so.

| component | registered | Israeli association found |
|---|---|---|
| AdGuard Home | Adguard Software Ltd, Limassol, Cyprus | **none found.** The only Israel touchpoint is that AdGuard VPN sells a Tel Aviv server location on its own site, which is a product feature, not ownership. |
| Unbound | NLnet Labs, a Dutch non-profit foundation | none found |
| Tailscale | Tailscale Inc. (Canada); Tailscale US Inc. (Delaware) for new accounts | none found; the named investors are US funds |
| nftables | Netfilter project, Linux kernel | none found |
| **Google Nest Wifi mesh** | Google LLC / Alphabet, USA | **yes, at the corporate level.** Google Israel Ltd is a registered Israeli company, and Google runs R&D offices in Tel Aviv and Haifa (google.com/about/careers/applications/locations/tel-aviv-haifa; "GOOGLE ISRAEL LTD" in the Israeli Dun's Guide). This is the one real hit, and it is the router. |
| filter-list host | GitHub / Microsoft, USA | Microsoft runs the Microsoft Israel R&D Center (microsoftrnd.co.il). Touched only every 24h for a file. |
| Quad9 (fallback only) | Quad9 Foundation, a Swiss non-profit in Zürich; founding partners IBM, PCH and GCA (quad9.net/about) | none found |
| Ubuntu | Canonical Ltd, United Kingdom | none found |
| ISP / modem | TDS Telecom, USA; ARRIS/CommScope, USA | none found |

**Not verified, and not guessed**: the ownership of each upstream feed compiled into the
HaGeZi TIF list, and the corporate entity behind the ARRIS modem's firmware. Both are
recorded here as unknown rather than asserted.

If the Google association is disqualifying for the mesh, that is a hardware decision, not a
configuration one: the mesh is the gateway, and Google's own answer is that bridge mode only
works with a single Wifi point, so the satellites cannot stay. Replacing it with a
non-Google router is the only route, and it would take the mesh's own DNS setting with it.

---

## 4 · The off switches

| connection | how to turn it off | what it costs |
|---|---|---|
| AdGuard Home version check | already off: `--no-check-update` in the unit's `ExecStart` | nothing; you stop seeing release notices |
| **AdGuard Home filter fetches** | set `filters_update_interval: 0` in `/opt/AdGuardHome/AdGuardHome.yaml`, or turn auto-update off in the UI; or self-host both `.txt` files under `/opt/AdGuardHome/data/userfilters/` (already in `safe_fs_patterns`) and point the lists at the local files | the lists stop gaining new ad and tracker domains; you refresh them by hand |
| Quad9 fallback | `fallback_dns: []` (and `bootstrap_dns: []`, which is inert here) | if Unbound dies, the house gets SERVFAIL instead of an answer. That is the privacy-correct failure, and it also makes a broken resolver loud instead of silent |
| Tailscale control plane | (a) `systemctl disable --now tailscaled`; (b) **Headscale**, a self-hosted control server (BSD-3, juanfont/headscale) on a small VPS; (c) plain WireGuard on the box | (a) no remote access to the box, no encrypted DNS away from home; (b) ~$5/month for a VPS plus DNS/TLS for it and more care, and you run your own DERP or fall back to Tailscale's relays; (c) no third party at all, but keys and endpoints are managed by hand, there is no NAT traversal, so a phone on cellular needs a port-forward or a relay, and the exit node and subnet-router convenience goes away |
| Tailscale package updates | remove the `pkgs.tailscale.com` apt source and update by hand | you lose automatic Tailscale updates |
| Ubuntu motd-news | `ENABLED=0` in `/etc/default/motd-news` (or `systemctl disable --now motd-news.timer`) | no login-banner news |
| fwupd firmware metadata | `systemctl disable --now fwupd-refresh.timer` | no firmware update metadata; check by hand |
| Ubuntu apt | cannot sensibly be turned off (these are security patches) | optional hardening: switch the two sources to `https://` |
| Google mesh cloud services + Wifi point stats | Home app → Wifi → Network settings → Privacy settings | loses network insights, richer device lists, some guest-Wi-Fi features and automatic channel selection; the account-to-network link stays regardless |

**My recommendation, ranked by what it buys per unit of pain**: leave the filter fetch on (it
is one request a day to GitHub and it is what keeps the lists alive); empty the Quad9
fallback (free, and it stops a silent leak); turn off motd-news (free, no function lost);
and if the Tailscale control plane becomes the objection, go to Headscale rather than plain
WireGuard, because Headscale keeps everything the design uses (phone access, subnet router,
exit node, MagicDNS) while removing the company.

---

## 5 · The address question, verified against Google's documentation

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

## 6 · What I could not verify

- I cannot open the Google Home app from here, so I cannot confirm that its DNS field accepts
  a private LAN address, nor whether the current build allows a blank secondary. Both are
  documented as plain IP fields, and pointing them at a Pi-hole is widely reported, but
  neither is Google-documented.
- The exact mesh model could not be read off the network; the OUI says Google, and Google's
  reservation page covers Google Wifi and Nest Wifi.
- The mesh's upstream being Google is a measurement (an ECS-carrying answer from a Google
  address), not a reading of its configuration, which lives in Google's cloud.
- The upstream feed origins of the HaGeZi TIF list, and the firmware vendor entity behind the
  ARRIS modem.
- That the new address survives a reboot. The netplan drop-in is on disk and `netplan
  generate` wrote the backend config that a boot applies (`Address=192.168.86.251/24` beside
  `DHCP=ipv4`), but I did not restart the box to prove it, because another workstream is
  working on it right now.

---

## 7 · Bottom line

Nothing in this stack is a data broker. AdGuard Home, Unbound and nftables are local programs
from a Cypriot company and a Dutch foundation; the two blocklists are files from one German
maintainer; the only recurring outbound connection the stack itself makes is one HTTPS fetch
a day to GitHub for the lists, and the version check that would have been the second is
already disabled. The privacy risk in this path was never the software on the box: it is the
two cloud parties the design cannot remove by itself, **Google** (the mesh, which is the
router and the DNS proxy, and Google Public DNS today) and **Tailscale** (the coordination
server). The custom-DNS switch removes the first from the query path; Headscale is the answer
for the second if it is ever needed.
