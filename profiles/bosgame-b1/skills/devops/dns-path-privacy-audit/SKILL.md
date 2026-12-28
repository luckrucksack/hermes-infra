---
name: dns-path-privacy-audit
description: "Use when auditing who sees a network's traffic."
author: Hermes Agent
license: MIT
version: 1.0.0
platforms: [linux, macos]
metadata:
  hermes:
    tags: [privacy, dns, provenance, telemetry, audit]
    category: devops
---

# Auditing a network path for provenance and telemetry

Who sees a query, who the software is made by, and what each piece does on its own
initiative. Report a vendor-exclusion requirement against the facts; never argue with it.

## When to Use

- A request to audit privacy, provenance, telemetry, or "what does this phone home to"
- Deciding whether a component's cloud dependency or vendor is acceptable
- Adding a second LAN address because a router's DNS screen wants a distinct secondary

## Prove the path by measurement, not by reading config

The EDNS Client Subnet probe names the resolver behind any gateway:

```
dig @<lan-gateway> TXT o-o.myaddr.l.google.com +short
```

First string = the egress IP of the resolver that queried Google's authoritative server;
second string (if present) = the client subnet it forwards. Resolve the first string with
ARIN RDAP (`curl -s https://rdap.arin.net/registry/ip/<ip>`) to name the operator. Repeat
through the local filter and compare: the same query answered from the house's own public IP
with no ECS string proves recursion with no third party and no subnet disclosure.

## Enumerate a host's own initiative

- `sudo ss -tunapH` for listening and established; a logged-out client (Tailscale) still
  holds a session to its control plane, so `logged out` is not `silent`.
- `systemctl list-timers --all` plus each unit's `ExecStart`. Ubuntu's own phone-homes:
  motd-news (motd.ubuntu.com, `ENABLED=1` in /etc/default/motd-news), fwupd-refresh
  (cdn.fwupd.org), apt-daily (archive/security.ubuntu.com), ubuntu-pro-client
  (contracts.canonical.com, only when attached). Check `systemctl is-active snapd whoopsie`:
  apport without whoopsie uploads nothing.
- Read the binary's source before calling a connection a leak. AdGuard Home's WHOIS client
  dials whois.arin.net:43 but returns early on `netutil.IsSpecialPurpose`, so on a private-IP
  client it never fires. The version check is `--no-check-update` in the unit.

## Vendor facts come from primary sources

- The company's own contacts/legal page names the registered entity and address.
- A terms page's Schedule names the contracting entity per account age (Tailscale: Canadian
  Inc. before 2024-09-02, Delaware US Inc. after).
- A directory (Crunchbase, Tracxn, Grok) is a lead, never the citation. Say "no primary
  source found" instead of guessing a nationality.

## Adding a second LAN address, reversibly

Need one when a router's DNS screen wants a primary *and* a distinct secondary. Check the
router maker's own docs for the DHCP pool before picking one (Google: .20-.250 is the
default, and the LAN screen sets it), and sweep the subnet first (`ping` every address, then
`ip neigh`).

- A netplan drop-in (`/etc/netplan/60-<name>.yaml`, mode 600) merges with the base file, so a
  cloud-init rewrite of `50-cloud-init.yaml` cannot clobber it. Validate without touching the
  live network: `netplan get` (merged view), then `netplan generate` and read
  `/run/systemd/network/*.network` for the merged `Address=` beside `DHCP=`.
- Apply behind a watchdog: arm a detached job that removes the drop-in and re-applies in
  180s unless a flag file is touched; verify from a second host; then touch the flag.
  `netplan try` needs a TTY and is not a substitute.
- A service binding `0.0.0.0` answers on the new address with no config change; check whether
  the firewall rule is address-based or source-based before assuming a firewall change.
- Kill the watchdog's orphaned `sleep` by PID. `pkill -f <pattern>` matches your own SSH
  command line and kills the session.

## Off switches

Prefer the switch that fails closed: emptying a fallback resolver makes a dead local resolver
SERVFAIL loudly instead of leaking silently to a public one.
