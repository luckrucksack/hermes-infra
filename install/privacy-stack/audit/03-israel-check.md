# The Israel question, per vendor

Part of the DNS-path provenance audit; index and summary at
[`../provenance-audit.md`](../provenance-audit.md).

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
