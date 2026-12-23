# What could not be verified

Part of the DNS-path provenance audit; index and summary at
[`../provenance-audit.md`](../provenance-audit.md).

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
