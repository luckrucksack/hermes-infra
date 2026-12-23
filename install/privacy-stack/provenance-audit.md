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

The audit is in modules, one per question, with the changes made and the bottom line here.

## The modules

| module | what it holds |
|---|---|
| [`audit/01-the-path.md`](audit/01-the-path.md) | every party that sees a query, and what each can see |
| [`audit/02-vendors.md`](audit/02-vendors.md) | who makes each piece, where it is registered, local or cloud, and every connection it makes on its own |
| [`audit/03-israel-check.md`](audit/03-israel-check.md) | the vendor-exclusion requirement, checked per vendor |
| [`audit/04-off-switches.md`](audit/04-off-switches.md) | every outbound connection and how to turn it off, with what it costs |
| [`audit/05-addresses.md`](audit/05-addresses.md) | the Home app reservation and DNS screens, and the second LAN address |
| [`audit/06-limits.md`](audit/06-limits.md) | what could not be verified, and why |

## What was changed on the box, and what was not

Three changes, all reversible, each with the before and after read back from the box.

1. **A second LAN address**, so the mesh's Custom DNS screen has a distinct secondary to
   accept. Before: one address, `192.168.86.181`. After: also `192.168.86.251/24` on
   `enp2s0`, from the netplan drop-in `/etc/netplan/60-hermina-dns-alias.yaml`; answers and
   filters on both, verified from this Mac. Undo: delete the file and `netplan apply`.
2. **AdGuard Home's fallback resolver, emptied.** Before: `bootstrap_dns` and `fallback_dns`
   both `9.9.9.9, 149.112.112.112` (Quad9). After: `fallback_dns: []` and
   `bootstrap_dns: 127.0.0.1:5335`. An empty bootstrap is not "none": AdGuard Home
   substitutes its built-in default, Cloudflare's 1.1.1.1/1.0.0.1, which is how the first
   attempt landed on a public resolver nobody chose; pointing it at unbound is inert today
   and stays third-party-free if a DoH/DoT hostname is ever added.
3. **motd-news off.** Before: `ENABLED=1`, timer enabled and active, next run
   2026-12-23 19:11. After: `ENABLED=0`, timer disabled and inactive, absent from
   `systemctl list-timers`.

On the repo side, `AdGuardHome.yaml` and `configure-agh.py` now ship those resolver values,
so a re-run of the installer cannot quietly put Quad9 back. `configure-agh.py` also had
`dnssec_enabled: False`, which contradicted the YAML's `enable_dnssec: true` and
`verify-stack.sh`, which fails the run when that reads false; it is `True` now.

Untouched, because they are decisions rather than defects: the filter-list fetch interval,
and Tailscale.

**The before-path is still live.** Chris has not yet typed the two Home app values, so the
mesh still forwards to Google Public DNS with the house's /24 attached. That measurement is
in module 1 as the before picture, not as a new reading.

## Bottom line

Bottom line

Nothing in this stack is a data broker. AdGuard Home, Unbound and nftables are local programs
from a Cypriot company and a Dutch foundation; the two blocklists are files from one German
maintainer; the only recurring outbound connection the stack itself makes is one HTTPS fetch
a day to GitHub for the lists, and the version check that would have been the second is
already disabled. The privacy risk in this path was never the software on the box: it is the
two cloud parties the design cannot remove by itself, **Google** (the mesh, which is the
router and the DNS proxy, and Google Public DNS today) and **Tailscale** (the coordination
server). The custom-DNS switch removes the first from the query path; Headscale is the answer
for the second if it is ever needed.


The box: **Ubuntu 24.04.5 LTS (Noble Numbat), kernel 6.8.0-163-generic, x86_64**, at
192.168.86.181, MAC `84:47:09:28:ae:de`, one NIC (`enp2s0`), address taken by DHCP.

---
