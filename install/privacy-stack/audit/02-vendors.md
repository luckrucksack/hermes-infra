# Component by component

Part of the DNS-path provenance audit; index and summary at
[`../provenance-audit.md`](../provenance-audit.md).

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
- **Its own initiative**: motd-news (`https://motd.ubuntu.com`, `ENABLED=0` since 2026-12-22, in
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
