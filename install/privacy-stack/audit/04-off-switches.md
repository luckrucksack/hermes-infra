# The off switches

Part of the DNS-path provenance audit; index and summary at
[`../provenance-audit.md`](../provenance-audit.md).

| connection | how to turn it off | what it costs |
|---|---|---|
| AdGuard Home version check | already off: `--no-check-update` in the unit's `ExecStart` | nothing; you stop seeing release notices |
| **AdGuard Home filter fetches** | set `filters_update_interval: 0` in `/opt/AdGuardHome/AdGuardHome.yaml`, or turn auto-update off in the UI; or self-host both `.txt` files under `/opt/AdGuardHome/data/userfilters/` (already in `safe_fs_patterns`) and point the lists at the local files | the lists stop gaining new ad and tracker domains; you refresh them by hand |
| Quad9 fallback | **done 2026-12-22**: `fallback_dns: []`, `bootstrap_dns: 127.0.0.1:5335` | if Unbound dies the house gets SERVFAIL instead of an answer: the privacy-correct failure, and a broken resolver is loud instead of silent. `bootstrap_dns` cannot be left empty, since AdGuard Home then substitutes Cloudflare |
| Tailscale control plane | (a) `systemctl disable --now tailscaled`; (b) **Headscale**, a self-hosted control server (BSD-3, juanfont/headscale) on a small VPS; (c) plain WireGuard on the box | (a) no remote access to the box, no encrypted DNS away from home; (b) ~$5/month for a VPS plus DNS/TLS for it and more care, and you run your own DERP or fall back to Tailscale's relays; (c) no third party at all, but keys and endpoints are managed by hand, there is no NAT traversal, so a phone on cellular needs a port-forward or a relay, and the exit node and subnet-router convenience goes away |
| Tailscale package updates | remove the `pkgs.tailscale.com` apt source and update by hand | you lose automatic Tailscale updates |
| Ubuntu motd-news | **done 2026-12-22**: `ENABLED=0` in `/etc/default/motd-news` and `systemctl disable --now motd-news.timer` | no login-banner news |
| fwupd firmware metadata | `systemctl disable --now fwupd-refresh.timer` | no firmware update metadata; check by hand |
| Ubuntu apt | cannot sensibly be turned off (these are security patches) | optional hardening: switch the two sources to `https://` |
| Google mesh cloud services + Wifi point stats | Home app → Wifi → Network settings → Privacy settings | loses network insights, richer device lists, some guest-Wi-Fi features and automatic channel selection; the account-to-network link stays regardless |

**My recommendation, ranked by what it buys per unit of pain**: leave the filter fetch on (it
is one request a day to GitHub and it is what keeps the lists alive); the Quad9 fallback is now empty and motd-news is now off (both free, neither loses a function);
and if the Tailscale control plane becomes the objection, go to Headscale rather than plain
WireGuard, because Headscale keeps everything the design uses (phone access, subnet router,
exit node, MagicDNS) while removing the company.

---
