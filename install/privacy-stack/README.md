# Hermina's network privacy stack

Written 2026-12-22 for the BOSGAME B100 that will run as `hermina` on the house LAN.
Every claim below was checked against a primary source that day (links inline), and the
parts that can be tested were tested: the resolver and the filter were run on this Mac
with the exact files shipped here, and the results are in section 6.

The house: a Google Nest Wifi mesh at `192.168.86.1` that is the router, the DHCP server
and the DNS server for the whole network, and a set of clients that mostly cannot run an
ad blocker (iPhone, iPad, Watch, a second phone, a Chevrolet with Wi-Fi, a Roku Ultra,
assorted IoT, the Mac). That is why the filtering has to live on the network.

---

## 1 · The stack

| layer | what | money | RAM | why this one |
|---|---|---|---|---|
| filter | **AdGuard Home v1.0.3** | free (GPL-3.0) | ~120 MB settled, ~320 MB peak with 1.1 M rules (measured) | the only free filter that serves DoH, DoT and DoQ to clients *and* forwards to an encrypted upstream, in one binary |
| resolver | **Unbound** (1.26.3 tested here; Ubuntu 24.04 packages an older 1.19.x) | free (BSD) | ~8–22 MB (measured) | recursion from the root servers: no third party holds a log of the house's lookups, plus DNSSEC validation |
| private access | **Tailscale** (Personal) | free | ~40 MB | WireGuard with NAT traversal, works on the phone, free forever, and it can carry the house's DNS to a device that is away from home |
| egress | **nothing by default**; Mullvad via Tailscale if wanted | $5/month per 5 devices | 0 | a whole-house VPN breaks the Roku and Netflix, and buys nothing the rest of this stack does not already buy |
| client side | uBlock Origin in Firefox on the Mac; AdGuard for Safari on the iPhone/iPad | free | n/a | the ads DNS cannot reach are the ones served from the same domain as the content |

### The filter: AdGuard Home, not Pi-hole

Pi-hole v6 is the better-known one and is not worse at filtering. It loses on exactly one
axis, and that axis is the whole reason for this design: **Pi-hole cannot serve encrypted
DNS to clients.** Its upstreams are plain DNS, so DoH/DoT/DoQ needs a sidecar; and it
cannot act as a DoH/DoT/DoQ server for a phone at all without extra software
(techloghub's feature table, 2026-10-20; both projects are free). AdGuard Home speaks DoH,
DoT, DoQ and DNSCrypt in both directions out of the box, and v1.0 (2026-11-23) is the
current stable line, with v1.0.3 published 2026-12-21. It also ships the two other things
this design needs: per-client settings, and a built-in DHCP server it will not have to use.

The alternatives and why they are not the pick: **Technitium DNS** is the closest
runner-up (it can issue its own Let's Encrypt certificate, which AdGuard Home still cannot
do, per its own v1.0 release notes), **Blocky** is smaller but thinner, **NextDNS** and
**Control D** are cloud services that see every query, which is the thing this design is
trying to stop, and **Pi-hole** is covered above. Cost is not the deciding factor in any
of these: all the self-hosted ones are free.

### The resolver: Unbound, recursive

AdGuard Home is a forwarder: without something behind it, every query it cannot answer
goes to a public resolver, and that resolver then holds a log of every domain this house
visits. Unbound does the walk itself (root, then TLD, then authoritative), so no single
party sees the whole picture, and it validates DNSSEC so a forged answer is discarded
rather than cached. That is Pi-hole's own argument for it
(docs.pi-hole.net/guides/dns/unbound/, read 2026-12-22), and it holds here.

The cost is the first lookup of a name nobody has asked for: measured on this Mac, cold
lookups of eighteen common names took a median of about 160 ms, worst case 572 ms, and
every repeat from cache took 0 ms. That is a one-time cost per name per cache lifetime.

If the ISP ever hijacks port 53 (some do, silently), recursion breaks in confusing ways,
so the installer tests direct root-server access before installing anything.

### The private access layer: Tailscale

The free plan is $0 with unlimited devices, up to 6 users and 50 tagged resources
(tailscale.com/pricing, read 2026-12-22). It gives three things this design uses:

1. **Reaching the box from anywhere** without opening a port: the phone and the Mac
   already have Tailscale, and this Mac's tailnet is `tailfe4749.ts.net`.
2. **Filtered DNS away from home.** The box's tailnet address can be set as a global
   nameserver in the admin console, so the phone resolves through this house's filter on
   cellular as well. Tailscale encrypts that hop with WireGuard, so no certificate is
   needed for this path (tailscale.com/docs/reference/dns-in-tailscale).
3. **An exit node and a subnet router**, so the tailnet can reach the house LAN and,
   if he ever wants it, his traffic can leave through this house's connection.

Alternatives: **Headscale** (self-hosted control server, free, no third party, but it
needs a VPS with a public IP and a lot more care), **NetBird** (self-hosted, WireGuard,
free), **ZeroTier** (free to 25 devices, not WireGuard). None of them is better for this
house today; Headscale is the one to reach for if the third party becomes the problem.

### The egress layer: nothing by default, and that is the recommendation

Chris asked for "the baddest ass VPN". The honest answer for *this* network is that a
blanket egress VPN would make the house worse:

- The Roku Ultra streams Netflix, and Netflix blocks commercial VPN exits. Same for the
  car's Wi-Fi and any streaming on the iPad.
- His threat model is his ISP, and the ISP already cannot see inside TLS. What it can see
  is *which domains* he resolves, and that is fixed by Unbound, not by a tunnel.
- A tunnel adds latency and a single point of failure for every device.

So: **egress is opt-in per device, never network-wide.** The two real options, with prices:

- **Mullvad exit nodes through Tailscale: $5/month for every 5 devices** (Tailscale's own
  pricing page). It is still beta, it needs the Mullvad add-on bought in the admin
  console, Tailscale generates and manages the Mullvad account on his behalf (so Tailscale
  knows which Mullvad account is his), and a device only uses it when he selects an exit
  node on that device. This is the least-friction paid option and the one to take if he
  wants it: one app, per-device, and the Roku stays direct.
- **Mullvad directly, WireGuard on the box: €5/month** (mullvad.net/en/pricing, read
  2026-12-22; about $5.35), 5 devices per account, and it can be policy-routed so only the
  box's own traffic uses it. Costs the same, adds a second VPN client to maintain, and
  gains nothing over the Tailscale route except independence from Tailscale.
- **A self-hosted VPS** is the same money for a worse product: one IP, no provider
  reputation, and he is the only user, which makes his traffic trivially identifiable.

One thing to know: **Mullvad shut down its public DNS service in November 2026**
(`dns.mullvad.net`, `194.242.2.2-9`), so nothing here should be pointed at Mullvad's
resolvers. Mullvad's own docs now recommend Quad9 to former users of it.

### Client side, for the ads DNS cannot reach

DNS blocks a name. It cannot block an ad served from the same name as the content, and
that is the whole of YouTube's in-stream advertising (AdGuard's own documentation says so;
techloghub's comparison repeats it). So the client-side answer, per device:

- **Mac**, Firefox with **uBlock Origin**, which is now the last major browser where the
  full extension still works (Chrome's Manifest V3 replaced it with the much weaker uBO
  Lite; Safari never had it). This is a recommendation, not a change: nothing here touches
  the Mac's configuration.
- **iPhone / iPad**, **AdGuard for Safari** (free, App Store) covers Safari; the YouTube
  *app* cannot be filtered, so the only answers there are watching YouTube in Safari, or
  paying for YouTube Premium.
- **Roku Ultra**, no client-side option exists. The DNS filter removes the home-screen
  ads; the YouTube channel's ads stay.
- **Watch, IoT, the car**, nothing to install, and nothing needs installing.

---

## 2 · What it costs

| | money | RAM on the box |
|---|---|---|
| AdGuard Home v1.0.3 | free | 120 MB settled, 320 MB peak with both blocklists (measured here) |
| Unbound | free | 8 MB settled, 22 MB during a cold pass (measured here) |
| Tailscale | free (Personal: unlimited devices, 6 users) | ~40 MB |
| uBlock Origin / AdGuard for Safari | free | n/a |
| **total** | **$0** | **under 400 MB**, against the 8 GB in the brief or the 16 GB the manufacturer lists (one `free -h` on the bare machine settles which) |
| optional: Mullvad via Tailscale | $5/month per 5 devices | 0 |

The blocklists are the only thing with real weight: HaGeZi Multi PRO is 239,479 rules and
Threat Intelligence Feeds is 879,950. Dropping TIF takes the peak from ~320 MB to roughly
a fifth of that and gives up malware and phishing coverage; if RAM ever gets tight on the
box, that is the first dial to turn, and `configure-agh.py` is where it is turned.

---

## 3 · Where the sketch was wrong

Chris's hypothesis was AdGuard Home + Unbound + Tailscale + Mullvad/uBO. Four corrections,
all from sources:

1. **"AdGuard Home as the network's own DoH/DoT server" works, but not for the reason the
   sketch assumed, and not for LAN clients.** A LAN device can only use the box's DoH
   endpoint if it can reach it *and* trust its certificate. The box's certificate is for
   `hermina.tailfe4749.ts.net`, which resolves to the box's *tailnet* address: a phone
   without Tailscale cannot reach it, and a self-signed certificate is refused by Android's
   Private DNS and by iOS. So encrypted DNS to this box is a **tailnet-only** feature, and
   on the tailnet Tailscale's WireGuard already encrypts the plain-DNS hop. The DoH/DoT
   server is therefore a real but narrow win: it is what lets a device that insists on its
   own encrypted resolver be pointed at *this* filter instead of at a public one.

2. **Mullvad as a tailnet-wide exit for the house is the wrong shape.** See section 1:
   per-device, opt-in, or not at all.

3. **The sketch's per-device rules do not work on the LAN, and that is the mesh's doing,
   not AdGuard Home's.** The mesh is a DNS proxy: it hands out its own address as DNS and
   forwards everything to the configured upstream (Google's own help page says so, and this
   Mac's DHCP lease proves it: option 6 is `192.168.86.1`). AdGuard Home therefore sees one
   client, the mesh, and the house gets one policy. Per-device rules only apply to devices
   that query the box directly, which means devices on the tailnet.

4. **Rate limiting had to be raised, for the same reason.** AdGuard Home's default of 20
   queries/second is per client subnet, and the whole house is now one client. A single
   busy page load across a few devices would have hit it and been answered REFUSED. The
   shipped config sets 200/s.

What the sketch got right: AdGuard Home over Pi-hole, Unbound behind it, Tailscale as the
private access layer, and uBlock Origin on the Mac.

---

## 4 · The open question: can the mesh be told to use a LAN address for DNS?

**Yes.** Google's own help page ("Change your DNS server", support.google.com/googlehome/answer/6274141)
documents Google Home app → Wi-Fi → Network settings → Advanced networking → DNS → Custom,
with a primary and a secondary address, for both IPv4 and IPv6. It takes an IP address; a
LAN address is an IP address, and pointing that field at a Pi-hole on the LAN is a
well-trodden path. Two things from the same page matter more than the yes:

- **The mesh is itself a DNS proxy.** "Google Nest Wifi and Google Wifi both operate as a
  DNS proxy. This means the device will automatically offer to receive DNS queries from
  clients on your network, contact a public DNS server, and respond to your clients with
  the response." So the house's devices keep asking `192.168.86.1`, and the mesh asks this
  box. Nothing on the house network needs to be reconfigured, which is why this is the
  cheapest option by a wide margin.
- **The field is plain DNS only, and network-wide.** No DoT/DoH, no per-device DNS, and
  the guest network uses the same upstream.

### The alternatives, ranked by what they break and what they cost

| # | option | what it costs | what breaks | verdict |
|---|---|---|---|---|
| 1 | **Mesh custom DNS → the box** | $0, two minutes in the Google Home app | Nothing. Devices with a hardcoded resolver (Chromecast, Google TV, Roku) still bypass it; per-device policy is lost; if the box dies the house has no DNS until the setting is reverted | **Recommended.** Reverting is the same screen, from the phone, over cellular |
| 2 | **Tailscale on the Apple devices, tailnet nameserver = the box** | $0 | Changes DNS for every device in the tailnet, the Mac included; a device with Tailscale off gets the local DNS | Do it for the phone/iPad if he wants filtering away from home. It is the only way to keep filtering *and* encryption on a device that leaves the house |
| 3 | **Per-device DNS** (iOS DNS profile with a DoH URL, Android Private DNS) | $0 | Needs the certificate and the tailnet, so it only works with Tailscale running; does not cover the Roku, the Watch or the IoT | The right answer for a device that insists on its own encrypted resolver: point it at this box rather than at a public resolver |
| 4 | **The box as the LAN's router and DHCP server** | a second NIC (~$20 USB 2.5 GbE) + a topology change | Google's own answer: bridge mode "will only work if you're using a single Wifi device. If you want to create a mesh network with multiple devices, your router or primary Wifi point cannot be in bridge mode" (support.google.com/googlehome/answer/6240987). It also loses Family Wi-Fi, guest Wi-Fi, the mesh's DNS setting and Google's own network protections. And the box becomes the single point of failure for the whole house | **Ruled out** unless the mesh goes, which is not on the table while the satellites run |
| 5 | **The box inline between the modem and the mesh's WAN port** | a second NIC (~$20) + the box moved next to the modem | Adds a third NAT (the ARRIS already NATs, the mesh already NATs), puts every packet in the house through the box, and takes the whole house offline whenever the box reboots or is updated. It does buy real enforcement: port-53 redirect and DoT blocking for every client, `gateway-dns-redirect.nft` | The only route to *hard* enforcement. Not recommended for a box that will be rebooted and updated often |
| 6 | **ARP-claiming a public resolver's address** | $0 | Does not work, and it is worth saying why: a client sending a query to 8.8.8.8 addresses the *gateway's* MAC, not 8.8.8.8's, because 8.8.8.8 is off-subnet. A host that is not the gateway never sees the packet. People do this by poisoning the client's ARP entry for the gateway, which is a lie on the wire that breaks the client's whole internet when the box goes down | **Ruled out** |

### What cannot be fixed at the network level, honestly

Devices that ship with their own resolver or their own encrypted DNS are the residual gap,
and the fix is per device, not on the box:

- **Chromecast / Google TV** query Google's resolvers directly regardless of router
  settings. Nothing on the LAN can intercept that without being the gateway.
- **Roku** is hardcoded to a public resolver too, so its telemetry bypasses the filter.
- **iCloud Private Relay** (Safari on iPhone/iPad/Mac) resolves DNS in Apple's cloud. Apple
  documents the escape hatch: turn off "Limit IP Address Tracking" for this Wi-Fi network
  (support.apple.com/102022). Blocking `mask.icloud.com` and `mask-h2.icloud.com` also
  stops it, but that needs to be done on the router, which this mesh will not do.
- **Android's Private DNS** (DoT on port 853) bypasses the router entirely. Point it at
  this box's DoT hostname, or at nothing.
- **Any device with a commercial VPN app** bypasses everything, by design.

That is the honest boundary of this design: it covers everything that asks the mesh, which
is everything that honours DHCP, and it does not cover the handful of devices that
deliberately do not.

---

## 5 · What is left for a human

Two apps, once:

1. **Google Home app**: reserve the box's address (Advanced networking → DHCP IP
   reservations), then set DNS to Custom with the box's address as primary and the
   secondary **empty** (a public secondary would leak a share of the house's lookups past
   the filter). The installer prints the MAC address and the address to type.
2. **Tailscale admin console**: approve the subnet route and the exit node, and enable
   HTTPS certificates. Then run `tailscale-node.sh cert` and re-run the installer, which
   turns encrypted DNS on.

Everything else is in `install-privacy-stack.sh`, and it is re-runnable.

---

## 6 · What was verified, and how

Run on this Mac on 2026-12-22 against the exact files in this directory (the darwin build
of AdGuard Home v1.0.3, sha256 `50f5f09d…` matching the release's own checksums.txt, and
Unbound 1.26.3 from Homebrew, on non-standard ports so nothing on the Mac was disturbed).
`verify-stack.sh` was then run against that instance: **12 checks passed, 0 failed, 4
could not be checked** (the four are the systemd, `ss`, `nft` and LAN-address checks, none
of which exist or apply on macOS).

- **A query answered**: `example.com` through the filter resolved to a real address, 18/18
  cold lookups of common names succeeded, warm cache answered in 0 ms.
- **A test domain blocked**: `googlesyndication.com`, `scorecardresearch.com`,
  `app-measurement.com` and `telemetry.microsoft.com` all answered `0.0.0.0`, and
  `ads.doubleclick.net` answered NXDOMAIN. The query log names the rule that matched
  (`||googlesyndication.com^`).
- **A client counted**: the filter's own statistics reported 21 queries, 10 blocked, and
  the client that made them.
- **DNSSEC still validates end to end**: `dnssec-failed.org` returns SERVFAIL through
  Unbound *and* through the filter, and a signed name carries the `ad` flag.
- **Recursion is real, not forwarded**: the root servers answer this box directly with the
  `aa` flag and no `ra`, which is what proves nothing is proxying port 53.
- **Encrypted DNS works**: DoT on TLS 1.3 answered a query and the certificate verified
  against its CA; DoH answered a wire-format query and returned the blocked answer.
- **Local names still resolve**: the `hermina.lan` rewrite answered with the box's address.
- **The password path works**: the bcrypt hash `htpasswd -B` produces is accepted by this
  AdGuard Home build (API login returned 200), which is what the installer relies on.
- **One config trap found and fixed by measurement**: Unbound's `harden-referral-path: yes`
  broke *every* cold lookup on 1.26.3, twelve out of twelve SERVFAIL, against twelve of
  twelve resolved with the single line removed, cold median 133 ms. The shipped
  `unbound.conf` leaves it off and says why in a comment. The box will run Ubuntu's
  packaged unbound, an older 1.19.x, where the same trap may or may not exist: leaving the
  option off is correct either way, and nothing here needs it.
- **Not verified, because it cannot be run here**: the systemd units, the nftables ruleset
  (no Linux host available), and the mesh's DNS field itself. The nftables ruleset is
  syntax-checked by the installer before it is loaded and refuses to apply if it does not
  parse; the mesh field is a two-minute change with a documented revert.

### On the box itself

`install-privacy-stack.sh` ends by running `verify-stack.sh` against the real thing:
**36 checks passed, 0 failed, 2 could not be checked** (encrypted DNS and the tailnet, both
waiting on a certificate and a one-time browser login). The interesting ones:

- **A test domain blocked, from a real client**: `dig doubleclick.net` from the Mac answered
  `173.194.43.138` and five more Google addresses before the user rules were added, and
  `0.0.0.0` after, through both of the box's addresses. The query log names the client
  (`192.168.86.82`) and the rule (`||doubleclick.net^`), and the filter's counters moved by
  exactly the two queries.
- **A query answered by Unbound**: `example.com` resolves recursively from the root servers,
  and `dnssec-failed.org` comes back SERVFAIL, which is what proves validation is on.
- **A client counted**: the statistics name the Mac, the box's own two addresses, and the
  mesh's client entry.
- **Every switch read back from the daemon**, not from the file: 18 values from AdGuard
  Home's API and `unbound-control`, because twice a switch that read like a feature was off
  while the file looked right.

## 7 · Files

| file | what it is |
|---|---|
| `install-privacy-stack.sh` | the whole install, unattended and re-runnable |
| `unbound.conf` | the resolver, with the reason for every line that matters |
| `AdGuardHome.yaml` | the filter's full configuration, generated by AdGuard Home v1.0.3 itself and then edited and run |
| `AdGuardHome.service` | its systemd unit |
| `configure-agh.py` | change any filter setting on a live box over its API |
| `verify-stack.sh` | the checks above, with a third outcome for "could not check" |
| `tailscale-node.sh` | join the tailnet, get the certificate, renew it monthly |
| `hermina-firewall.nft` | the always-on firewall |
| `gateway-dns-redirect.nft` | port-53 redirect and DoT blocking, for gateway mode only |
| `coverage.md` | device by device: what is filtered, what is not, and what to do instead |
| `build-extra-rules.py` | rebuilds `extra-rules.txt` from HaGeZi ULTIMATE, EasyList and ULTIMATE's known-issues file |
| `extra-rules.txt` | the 37 parent domains those lists leave alone, one per line, adblock syntax |
| `user-rules.yaml` | the same rules as the `user_rules:` block the installer splices into the config |
| `enforcement.md` | how every client ends up on this resolver, and the bypasses |
| `provenance-audit.md` | index: who makes each piece, what it phones home to, the off switches, the Home app address plan, and what changed on the box (modules in `audit/`) |
