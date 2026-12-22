# Enforcement: how every client ends up on the filtered resolver, and where it leaks

## The mechanism, in one line

The mesh is the DNS server for the house; the mesh is told to forward to this box. Every
device that asks the mesh — which is every device that honours DHCP, which is every device
on the Wi-Fi — is filtered without being touched, and cannot opt out from its own settings
screen.

The evidence that this is how it works, rather than a hope: this Mac's own DHCP
acknowledgement from the mesh carries `domain_name_server (ip_mult): {192.168.86.1}` —
option 6 is the mesh itself — and Google's help page says the same in words: the mesh
"will automatically offer to receive DNS queries from clients on your network, contact a
public DNS server, and respond to your clients with the response"
(support.google.com/googlehome/answer/6274141, read 2026-12-22).

## The two changes, in the Google Home app

1. **Reserve the box's address** so the filter is always at the same place.
   Home → Wi-Fi → Network settings → Advanced networking → **DHCP IP reservations** →
   Add IP reservation → pick the box by its MAC → give it its current address → Save.
   (The installer prints the MAC.) Google documents this screen at
   support.google.com/googlehome/answer/6274660.
2. **Point the network's DNS at the box.**
   … → Advanced networking → **DNS** → **Custom** → Primary: the box's address →
   **leave the secondary empty** → Save.

Why the secondary stays empty: a public secondary is used whenever the mesh's first choice
is slow or down, and those queries go straight past the filter. The failure mode of an
empty secondary is "no DNS while the box is down", and the recovery is thirty seconds in
the same app from a phone on cellular. That is the better trade for this house.

## The five ways a client can leave the filtered path

| # | the bypass | who does it here | can the box stop it? | what to do |
|---|---|---|---|---|
| 1 | **plain DNS to a hardcoded address** (usually 8.8.8.8) | Chromecast / Google TV, the Roku Ultra, some IoT | **No.** The client addresses the packet to the mesh's MAC because 8.8.8.8 is off-subnet; only the mesh ever sees it, and the mesh has no firewall rules | Accept it, and note that the Roku's home-screen ads are still blocked (those names do go through the mesh). The only real fix is making the box the gateway |
| 2 | **DNS-over-TLS on port 853** | Android's Private DNS, some apps | **No**, from a non-gateway host | Point Android's Private DNS at this box's DoT hostname (needs Tailscale on the device), or leave it off. On the tailnet the box's DoT endpoint is the filtered one |
| 3 | **DNS-over-HTTPS on port 443** | Chrome and Firefox DoH, some apps, Cloudflare's 1.1.1.1 app | **No**, and not even the gateway can do it reliably: DoH is indistinguishable from ordinary HTTPS except by the provider's address | On the Mac, Chrome's "Secure DNS" is off by default unless the ISP opts in; if he ever sees it switch on, the answer is to leave it off. Firefox's DoH is off by default in the US |
| 4 | **iCloud Private Relay** (Safari on iPhone, iPad, Mac) | his Apple devices, if iCloud+ is on | **No.** It resolves DNS in Apple's cloud | Apple's own escape hatch: Settings → Wi-Fi → the network → **Limit IP Address Tracking** off (support.apple.com/102022). Blocking `mask.icloud.com` / `mask-h2.icloud.com` also disables it, but that needs router-side DNS rules the mesh does not have |
| 5 | **a VPN app on the client** | nothing here today | **No** | by design; nothing to do |

Everything else — the iPhone's Safari and apps, the iPad, the Watch, Vanessa's phone, the
car, the Mac, the IoT — asks the mesh and is filtered.

## The tailnet path: filtering away from home

Two ways, and they are not the same thing:

- **Tailnet-wide nameserver.** In the Tailscale admin console, add the box's tailnet
  address (`100.x.y.z`) as a global nameserver and turn on "Override local DNS". Every
  device in the tailnet then resolves through this house's filter wherever it is, over
  WireGuard. **This includes the Mac**, which is why it is a decision rather than a default
  — and it is the one item here that would touch the Mac's configuration, so it is not
  done.
- **Per-device, without touching anything else.** iOS and iPadOS accept a DNS
  configuration profile (Apple's `DNSSettings` payload, developer.apple.com/documentation/devicemanagement/dnssettings)
  pointing at this box's DoH endpoint. It applies to the whole device, all apps. The same
  trap applies: the endpoint's certificate is for `hermina.tailfe4749.ts.net`, which only
  resolves over the tailnet, so the device needs Tailscale running for it to work at all.

The plain-DNS-over-the-tailnet path needs no certificate: when a device on the tailnet uses
the box as its nameserver, the query travels inside WireGuard, which is already encrypted.

## If he ever wants hard enforcement

It costs a second network interface and a topology change, and it is written up as option 5
in `README.md` with the ruleset in `gateway-dns-redirect.nft`. What it buys, concretely:

- every plain-DNS query from every client, including the Chromecast and the Roku, is
  redirected to this box (bypass 1 closed completely);
- DoT on port 853 is dropped for every client (bypass 2 closed completely);
- DoH is reduced to "the provider's addresses are blocked", which is a list that drifts
  (bypass 3 partly closed);
- Private Relay and VPN apps are still not closed.

What it costs: the box becomes the router for the whole house, so it is in every packet
path, and every reboot or update is a house-wide outage. For a machine that is going to
run Hermes and be updated often, that is the wrong trade today.
