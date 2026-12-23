# Device by device: what gets filtered, and how

Observed on the house network 2026-12-22 by asking the mesh for its own lease table
(`dig -x <address> @192.168.86.1`). The mesh answers with the DHCP client name, so this is
the network's own view of itself rather than a guess.

| device | address (2026-12-22) | how it gets DNS | filtered by the box? | encrypted? | per-device rules? |
|---|---|---|---|---|---|
| iPhone | `.131` (`iphone.lan`); Tailscale shows it at `.167` | asks the mesh, which forwards here | **yes**, at home | plain on the LAN, WireGuard over the tailnet away from home | only if it uses the tailnet |
| iPad | `.211` (`ipad.lan`) | as above | **yes** | as above | only on the tailnet |
| Apple Watch | `.185` (`watch.lan`) | through the iPhone, or straight to the mesh when on Wi-Fi alone | **yes**, for whatever the iPhone is on | inherits the iPhone's | no (the Watch cannot run Tailscale) |
| Vanessa's phone | `.76` (`vanessas-phone.lan`) | asks the mesh | **yes** | plain on the LAN | no |
| myChevrolet (the car) | `.123` (`mychevrolet.lan`) | asks the mesh | **yes** for its Wi-Fi traffic; it also has its own cellular, which nothing here touches | plain on the LAN | no |
| Roku Ultra | on the mesh | **hardcoded to a public resolver**, ignores the router's DNS | **no, for its DNS**, but the home-screen ads are still blocked, because the Roku does ask DNS for those names before its own resolver answers | plain | no |
| Google Nest Wifi mesh | `.1`, the router, DHCP and DNS | *is* the DNS server for everything above; forwards to this box | it is the middleman | plain | n/a |
| the Mac | `.82` (Ethernet), `.221` (`macbookair.lan`, Wi-Fi) | asks the mesh; Tailscale's MagicDNS sits in front of it and defers to the mesh | **yes**, and measured: the tailnet has no nameservers configured, so MagicDNS hands non-tailnet names to the system default, which is the mesh | plain on the LAN, WireGuard for tailnet names | no |
| assorted IoT | various | asks the mesh | **yes**, unless the device hardcodes a resolver | plain | no |
| Hermina itself | the box | asks itself (AdGuard Home → Unbound) | **yes**, and it is the filter | plain on loopback, encrypted upstream | yes (it is the only client that is) |

Two things this table shows that are easy to miss:

- **iOS devices change address.** The iPhone's tailnet status reports `.167` while the
  mesh's lease table says `.131` for `iphone.lan`: iOS rotates its private Wi-Fi address,
  so the lease moves. Reserving an address for the *box* is fine (its Ethernet MAC is
  fixed); identifying a phone by address in the filter's log is not.
- **The Watch is not a client.** It has no DNS of its own worth speaking of; it rides the
  iPhone. Blocking on the iPhone is blocking on the Watch.
- **No device here has an IPv6 path to the internet.** The LAN carries a ULA prefix
  (`fd93:38df:e5b2:d202::/64`) and nothing global, the mesh hands out no IPv6 resolver, and
  the box answers IPv6 DNS not at all, so the IPv6 half of DNS filtering has nothing to do
  here. The evidence and the tripwire are in `enforcement.md`, row 6, and in section 6 of
  `verify-stack.sh`.

## What network-level blocking cannot fix

DNS can only refuse a name. These are the ads that do not have their own name, and the
client-side answer for each:

| what gets through | why | the answer |
|---|---|---|
| **YouTube in-stream ads** (every device) | served from the same domains as the video (`googlevideo.com` and YouTube's own), so blocking them blocks the video | Mac: uBlock Origin in Firefox. iPhone/iPad: AdGuard for Safari, and watch YouTube in Safari rather than the app. Roku: nothing works, YouTube Premium or live with it. This is AdGuard's own documented limit, not a configuration mistake |
| **Twitch, Spotify, Instagram and Facebook in-feed ads** | same reason: same domain as the content | browser extensions on the Mac; the apps themselves are unfixable at DNS level |
| **first-party ads** (a news site's own house ads) | served from the site's own domain | browser extension |
| **Roku's telemetry and channel-level ads** | the Roku ignores the router's DNS | nothing at the network level; the home-screen ads still go, because those names are resolved through the mesh before the Roku's hardcoded resolver answers |
| **ads inside apps that ship their own DoH client** | the app never asks the system resolver | nothing; this is rare on the devices here |
| **anything on a device with a commercial VPN app installed** | the app takes the traffic | nothing, by design |
| **sponsored search results** | they live on the search engine's own domain, so there is no ad name to refuse | browser extension. `safe_search` in AdGuard Home stays off, it breaks search rather than removing ads |
| **the click, not the link** | the sponsored link is visible on the page and its href points at `googleadservices.com/pagead/aclk`, which is blocked, so clicking it dead-ends instead of redirecting | browser extension: uBlock and EasyList *hide* the sponsored link with a cosmetic rule, so the click never happens. That is the one thing a DNS filter cannot copy, and it is why blocking the click tracker is still worth it: no click reaches Google's log, and the ones that do reach a dead end |

## What "block every possible ad" actually means here

Three layers, and they do not overlap:

1. **On the network**: 1,119,429 rules (HaGeZi Multi PRO + Threat Intelligence Feeds) plus
   37 user rules for the parent domains those two lists deliberately leave alone, in front of
   every device that asks the mesh, including the ones that cannot run an app. That covers ad
   *networks*, trackers, telemetry and malware domains, and the two Google ad hosts
   (`doubleclick.net`, `googleadservices.com`) that PRO blocks only below the parent.
2. **On the client**: the same-domain ads above, which only a browser extension can see.
3. **The click path**: `googleadservices.com` is blocked, so an ad click that does happen is
   logged nowhere and lands nowhere. uBlock additionally removes the link.

Neither layer alone gets "every possible ad". Together they get everything except
YouTube's in-stream inventory and a few first-party placements, and no configuration of
any DNS filter changes that.
