# The BOSGAME B100 — what it is, what lives on it, and how it gets provisioned

Written 2026-12-21. Supersedes `~/ttrpg_gm/docs/archive/migration-mini-pc-2026-11-18.md`,
which was built on a machine that does not exist.

**DECIDED by Chris, 2026-12-21 — do not re-litigate.** *"We will leave all TTRPG stuff on this
Mac. We will put everything else on the b100. The reason for that is that will be the music box
and will have lots of MP3s."* So: the TTRPG stack (Foundry, the GM bot, the TTRPG profiles and
their memory store) stays on this Mac. The B100 takes everything else, and it is also the music
box — it holds and serves the MP3 library. Section 2 below records the evidence I gathered on
Foundry's host, because it is worth knowing; the decision is already made and the evidence does
not change it.

Authority for the hardware, in order: Chris's own words ("It's a Bosgame b100",
2026-12-21), then the BOSGAME product page, then a retailer spec sheet. Everything the
November plan said about a "Bmax B1 Pro / Celeron N4000 / 8 GB / 128 GB eMMC" was a guess
written down as fact on 2026-11-19 and repeated for a month.

---

## 1 · The machine

Confirmed from the manufacturer's own product page
(`bosgame.com/products/bosgame-mini-pc-b100-intel-12th-gen-alder-lake-n100-full-feathured-usb-c-port`,
read 2026-12-21), cross-checked against Starry Hope's model page and a Newegg spec sheet:

- **CPU** — Intel Processor N100, 4 cores / 4 threads, up to 3.4 GHz, 6 MB L3, 6 W TDP.
- **RAM** — 16 GB DDR4, single channel, one SO-DIMM slot. Manufacturer says up to 3200 MHz;
  the retail sheet says the fitted part is DDR4-2666. Replaceable, not soldered.
- **Storage** — one M.2 2280 slot and one 2.5" SATA bay. BOSGAME ships a 512 GB M.2 drive and
  quotes the M.2 slot as taking up to 2 TB; Starry Hope's FAQ states the slot is **PCIe 3.0
  NVMe** and the bay takes a second 2.5" SATA drive up to 2 TB. Newegg's sheet lists the slot
  as "M.2 PCIe 2280" while calling the fitted 512 GB drive "M.2 SATA", so the slot is
  NVMe-capable and the drive that ships may be a SATA-mode M.2. Either way nothing needs buying.
- **Network** — one 2.5 GbE port (not gigabit). Wi-Fi 5 and Bluetooth 4.2 as a fallback.
- **Ports** — 2 × HDMI 2.0, 1 × USB-C (data + video + PD 3.0), 4 × USB 3.2 Type-A, 3.5 mm
  combo audio, DC power in.
- **Cooling** — **actively cooled, it has a fan.** Not fanless.
- **Size / weight** — 126 × 112 × 41 mm, 0.39 kg, VESA mount in the box.
- **OS** — ships Windows 11 Pro. BOSGAME states it "supports Linux, Ubuntu" on the product page.
- **Price** — $299.49 list.
- **CPU Mark** — 5,305 (PassMark, via Starry Hope).

**Not confirmed, and worth checking on the unit itself:** that his box is the 16 GB / 512 GB
SKU; whether the fitted M.2 drive is SATA or NVMe (the slot takes either, so this only matters
if he replaces it); the DC input voltage (the November plan said 12 V / 24 W and nothing in the
product page confirms it). `free -h`, `lsblk -d -o NAME,SIZE,ROTA`, `lshw -C cpu` and
`sudo dmidecode -t memory` settle all four in a minute once Ubuntu is on.

### What the old record got wrong, and which parts matter

- **CPU** — said Celeron N4000, 2 cores / 2 threads. Actually N100, 4 cores / 4 threads. The
  N100 is roughly four times the N4000 and about 54% of this Mac's M1 in single-core, 36% in
  multi-core. Matters: the November plan called the box "the floor, not the sweet spot" and
  planned around "one player" of headroom. That caution was calibrated for a much slower chip.
- **RAM** — said 8 GB soldered, not upgradable, and told the reader not to run a browser,
  SearXNG or camofox there. Actually 16 GB in a replaceable SO-DIMM slot: **twice the Mac's
  8 GB.** Every "don't put that on the mini PC" restriction in the November plan came from this
  one wrong number and none of them hold.
- **Storage** — said the M.2 slot is SATA3 and "an NVMe drive cannot be used and does not need
  to be bought". Actually the slot is PCIe/NVMe. Matters: a future drive upgrade is possible.
- **Network** — said gigabit Ethernet. Actually 2.5 GbE.
- **Cooling** — said "fanless in most units". It has a fan. Matters: it is a small always-on
  noise source, and dust is now a maintenance item.
- **Storage size** — the plan reasoned about "this unit has 500 GB". The B100 SKU is 512 GB.

---

## 2 · The split Chris asked for

His words, 2026-12-21: *"I think I want to keep the TTRPG stuff on the Mac and move everything
else to the b100. The main reason is using the Mac, iPad, and iPhone together with the VTT."*

That inverts the November plan, which moved the TTRPG stack *onto* the mini PC. Both halves
deserve separate answers, because his reason supports one of them and not the other.

### His reason, tested

The reason is a **client-side** requirement. Foundry VTT is a web server: any device with a
browser that can reach the port is a client, and where the server sits changes nothing about
which devices can connect. "Mac, iPad and iPhone together with the VTT" is satisfied by a
Foundry server on either host, reachable over the LAN or the tailnet.

What his reason *does* settle is that the server must not sleep. This Mac is a laptop: closed
lid, idle sleep, and the iPad and iPhone lose the table. A mini PC on a shelf does not sleep.
By the requirement he actually stated, Foundry belongs on the B100, not on the Mac.

The counterweight is CPU, and it is real but small in this specific case. The N100 is 54% of
the M1 per core. What that costs is measurable rather than arguable.

### The measurement

Foundry's server does not render anything. The canvas, tokens, lighting and effects are drawn
by each *client's* browser, which is why Foundry's own requirements page splits the two:
clients need an integrated GPU, 8 GB RAM and hardware acceleration; a **dedicated server** needs
1 vCPU (2 recommended), 2 GB RAM (4 recommended) and 1 GB of disk, and Foundry explicitly
supports Raspberry Pi 4 and 5 as servers. An N100 is far above that floor.

The heaviest thing the server actually does is hand the world's document data to a client. This
Mac's own Foundry log has 838 of those events:

- median **543 ms**, p90 **954 ms**, max 5,163 ms, fastest 160 ms.

At 54% of M1 single-core throughput the same operation on the B100 is roughly **1.0 s median,
1.8 s at p90** — under two seconds, once per client join. World launch on the Mac completes
inside one log second; on the N100 that is two to four seconds.

His world is small, which is the other half of why this is cheap: **144 MB total** (systems
125 MB, modules 14 MB, the `deltagreen` world 5.8 MB), **5 modules, 4 systems, 1 world.** The
server-side RAM that Foundry warns scales with "content-intensive modules" has almost nothing to
scale against here. Live, the Foundry server process is using **15 MB** of resident memory; the
whole Foundry-side group (server, event receiver, two MCP processes) is **55 MB**.

### The one number

**543 ms** — the median time Foundry's server takes to vend the entire world to a client on
this Mac, across 838 real samples. Doubled for the N100, it is still about a second, and it is
the worst thing the server ever has to do. There is no server-side load in his campaign that an
N100 cannot carry.

### What the split costs on the TTRPG side

Foundry is not the whole TTRPG tenant. The GM bot reaches Foundry three ways, and two of them
are *clients*, not servers:

- `foundryvtt-mcp` (two Node processes) reads and writes Foundry's document API.
- `bridge/foundry/events.py` on :8765 receives player actions posted by the in-world module.
- **`bridge/foundry/gm-client.mjs` keeps a headless Chromium joined to the world's GM seat**,
  because `vtt.py` parks canvas operations in a queue and needs a live client to collect them.
  That is a rendering client, and today it runs Chrome from `/Applications`.

So if Foundry moves to the B100 and the GM bot stays on the Mac, the Mac still runs a headless
browser rendering the world — the Mac does not actually shed the rendering tenant, only the
server. If both move, the B100 needs Chromium and runs the render itself, which is exactly the
work an N100 is worst at (its iGPU is 11% of the M1's). This is the strongest argument for
keeping Foundry *and* the GM bot together on the same host, whichever host that is.

Two hard constraints apply either way:

- **One hosted instance.** Foundry's licence says you may install on one or more computers but
  "only one hosted instance of the software may be accessible to users other than the license
  owner at any given time". Two live Foundry servers is a licence violation, not a fallback.
- **The hostname lock.** This Mac's Foundry licence is signed for `chriss-air.lan` while the
  machine is named `MacBookAir`; `foundry-host-shim.mjs` exists only to paper over that. A new
  host means a fresh licence signature against the new hostname.

### Verdict on the TTRPG half — decided

Chris's conclusion (keep the TTRPG stack on the Mac) does **not** follow from his original
reason, and the server-side evidence pointed the other way. He made the call anyway on
2026-12-21, with a better reason: the B100 is the music box and will hold a large MP3 library.
That is a storage decision rather than a latency one, and it settles the placement regardless of
what Foundry's server could have carried. The TTRPG stack stays on the Mac.

The one thing worth keeping from the analysis: Foundry and the GM bot must stay on the *same*
host, because the GM bot is a rendering client. Leaving Foundry here while moving the GM bot
would be the worst of the options, and it is also the one that would quietly break the AI GM.

Since Foundry stays, the Mac keeps: the Foundry server, the headless GM Chromium, the two
foundryvtt-mcp processes, the `ttrpg` and `extremophilia-actual-play` profiles, the ttrpg memory
store on :8421, and the 144 MB of world data. It sheds camofox (520 MB), SearXNG, the LLM router
and the other profiles, which is where the real relief on an 8 GB machine comes from.

---

## 3 · Placement map — every always-on tenant

### Moves to the B100 (no macOS dependency found)

- **Hermes gateway (:8642)** — Python, portable. One gateway per host holding a given set of bot
  tokens; never two hosts on the same tokens.
- **Dashboard (:9119)** — a web surface over a PTY; follows whichever gateway serves his bots.
- **WebUI / Hermex (:8787)** — same; the iPhone reaches it over Tailscale either way.
- **TencentDB memory stores (:8420 default, :8421 ttrpg, :8422 ssdi)** — Node + tsx, portable.
  A store belongs to its profile, so it moves with its profile and not separately. Note that the
  store on :8421 is the TTRPG one and therefore follows whatever the TTRPG decision is.
- **LLM router (:8430)** — Python fallback router for memory extraction; portable.
- **SearXNG (:8080)** — Python/uwsgi, and Linux-native in the first place. This is the one
  service the Mac is arguably the wrong host for.
- **camofox (:9377)** — Firefox fork plus a Node server. Portable. It is also the biggest single
  tenant on this Mac: the browser process alone is **430 MB resident**, with its server and
  plugin container another ~92 MB. Moving it is the single largest RAM saving available.
- **Cron roster** — follows each profile: the weekly memory-dream maintenance pass, the music
  meters, the disabled mobile-webapp one-shots.
- **Bot Chat surface** — nothing to move. The rooms are cloud (`rooms.milim.dev`) and the
  notification relay is cloud (`push.milim.dev`); the surface follows the bots.
- **`ttrpg_gm` repo, the world engine, campaign data** — plain files and stdlib Python.
- **The music library and the `music` profile.** The B100 is the music box: MP3s live there and
  are served from there. The 512 GB M.2 drive holds the library; the empty 2.5" SATA bay takes a
  second 2 TB drive if the collection outgrows it. Nothing here is macOS-bound.

### Stays on the Mac, with the capability that pins it

- **iMessage sending.** `scripts/daily-call-report.py` sends through `osascript` to Messages.app
  and then verifies the send against `chat.db`. The morning briefing's call path depends on it.
  macOS-only: there is no Linux iMessage endpoint.
- **Calendar.app writes.** `scripts/calendar-add-events.py` and
  `scripts/oas-nordic-sundays-calendar.py` drive Calendar.app through `osascript`. The calendar
  *source* is Google, but the writes land in Calendar.app on this machine.
- **Safari automation.** `scripts/safari-cookies-to-state.py` reads
  `~/Library/Containers/com.apple.Safari/.../Cookies.binarycookies`, and
  `scripts/oas-book-nordic.py` drives Safari through the cua-driver. Both need Safari and its
  TCC grants.
- **Screen capture and GUI control.** `cua-driver`, `computer_use` and `screencap.sh` need a
  display and the Screen Recording grant. The B100 is headless and has no screen to drive.
- **Whisper speech-to-text.** `stt.providers.metal.command` loads a 547 MB model through
  whisper.cpp on Metal. Metal is Apple's GPU API; the B100 would fall back to CPU-only
  transcription, which is many times slower. TTS is unaffected (edge-tts is a cloud service).
- **The macOS-shaped maintenance tooling.** `disk-guard`, `leak-scan`, `low-resource`,
  `reliability-page` and the whole launchd job set are written against launchd, `launchctl
  bootout`, purgeable space and `brew`. They are not portable as-is; the B100 needs systemd
  equivalents, not copies.

### The rule that keeps a split from becoming two of everything

Two hosts mean two gateways, two configs, two memory stores and two update paths. What must not
be duplicated is anything holding a unique credential or a unique queue:

- **Bot tokens.** Each bot's tokens live on exactly one host. A bot is either on the Mac or on
  the B100, never both, or the two gateways fight over its messages.
- **The Foundry licence.** One hosted instance, per the licence above.
- **The Conduit pairing.** The pairing file is per profile directory and carries the relay URL,
  a `gateway_id` and an `installation_id`. It travels with the profile on export, which is the
  clean path — but whether the relay accepts a pairing whose `installation_id` no longer matches
  the host is **not verified here**. Test with one bot before moving ten, or his app will show
  the same bot twice.

---

## 4 · What the split costs

- **Two chat surfaces.** The Bot Chat app talks to the relay, not to a host, so it keeps working
  — but the bot roster he sees is the union of both hosts, and a bot he expects on the Mac may
  answer from the B100. Worth pinning down which bots he thinks of as "the TTRPG ones".
- **The TTRPG bots alone on the Mac keep the heaviest tenant.** If the TTRPG decision goes the
  way his words say, the Mac keeps Foundry, the headless GM Chromium, the GM bot, its memory
  store and the 759 MB `ttrpg` profile — and sheds camofox (520 MB), SearXNG and the other
  profiles. That is a real saving on an 8 GB machine sitting at 8.4 GB free of 108 GB.
- **Two update paths.** `stack-update` is brew-aware; the B100 needs its own updater or it
  drifts silently, and a drifted second host is worse than no second host.
- **Two places to look when something is wrong.** This is the cost that actually bites. Every
  runbook in `~/.hermes/runbooks` assumes one host.
- **No capacity problem on the B100.** 16 GB RAM and 512 GB against a fleet that moves at most
  a few GB of profiles plus 144 MB of Foundry data. RAM and disk are not the constraint; the
  N100's single-thread performance is the only real limit, and section 2 measures it.

---

## 5 · Provisioning the B100

Not yet run — the box is not on the LAN or the tailnet. Order matters: OS, then network, then
the VPN, then Hermes, then the tenants.

**Measured 2026-12-21, and corrected 2026-12-22:** the LAN this box will live on is the
Google Nest Wifi mesh, `192.168.86.0/24`, with the mesh at `.1` as router, DHCP server and
DNS server. The earlier note about an ARRIS LAN at `192.168.0.x` is stale: the Mac and the
box both moved onto the mesh on 2026-12-21 (Mac `.82` on Ethernet, box `.181` as
`hoobiegloo` while it still ran Windows). What the mesh hands out, read from this Mac's own
DHCP acknowledgement: subnet `255.255.255.0`, router `.1`, domain `lan`, and **option 6 =
`192.168.86.1`** — the mesh itself, because a Google mesh is a DNS proxy that forwards to
whatever upstream it is configured with. That single fact is what the whole privacy design
in `install/privacy-stack/` hangs on.

The box has one 2.5 GbE port and Wi-Fi 5, no second NIC. It is headless: no screen, no
keyboard attached by default, so anything that could lock SSH out needs a person standing
in front of it with an HDMI cable. Its address will be reserved in the Google Home app
rather than set statically, so the mesh can never hand it to something else.

1. **Install Ubuntu Server 24.04 LTS, headless.** Hostname `hermina` (Chris named the box on
   2026-12-21; this line read `b100` until then), user `chriscoon`, OpenSSH only. BOSGAME states
   Linux support on the product page; nothing in the B100's parts list (N100, Intel UHD, Realtek
   2.5 GbE, NVMe) is unusual on 24.04's kernel.
   The media and the answer file are built and documented in `install/`: `render-seed.sh` writes
   the seed (hostname, user, key-only ssh, openssh-server, reboot when done) and
   `make-install-stick.sh` streams the verified ISO onto a stick and attaches that seed. Both
   default to `hermina`; if the box is meant to be `b100`, re-render with `--hostname b100` and
   the media follows.
   With no USB stick, `install/netboot/` does the same install over the LAN: the Mac runs
   proxy-DHCP, TFTP and a small HTTP server, and the box fetches its bootloader, kernel, RAM disk
   and the same answer file. It needs nothing plugged into the box, but it does need network
   boot enabled in its firmware and ahead of the internal disk in the boot order, which is a
   firmware setting and therefore needs a keyboard.
2. **Wire it into a mesh puck, not the router.** The box cannot move to the router, and the
   mesh cannot be bridged while the satellites run (Google's own support page: bridge mode
   "will only work if you're using a single Wifi device"), so the box is a LAN host on the
   mesh, exactly like the Mac. Plug the 2.5 GbE port into a puck, then reserve its address
   in the Google Home app (Advanced networking → DHCP IP reservations) so it never moves.
   `ethtool` should show the link at 2500 Mb/s if the puck allows it.
3. **Verify the hardware against section 1** while the machine is bare: `lscpu`, `free -h`,
   `lsblk -d -o NAME,SIZE,ROTA,TRAN`, `sudo dmidecode -t memory`, and note the fitted M.2 drive's
   mode. Correct this document if the SKU differs.
4. **The privacy stack, then Tailscale.** Run `install/privacy-stack/install-privacy-stack.sh`
   from `hermes-infra` on the box: it installs Unbound (recursive, DNSSEC) behind AdGuard Home
   (filter, DoT/DoH/DoQ server, 1.1 M blocklist rules), puts the box on the tailnet as exit
   node and subnet router, loads the firewall, and verifies each piece. Its `README.md` has
   the design, the measured costs, and the two steps that need a human: the Google Home app's
   DNS setting, and approving the tailnet routes. Read `enforcement.md` before promising
   anyone that a device is filtered — the mesh's own behaviour decides that, not the box.
   Do not enable exit-node use until the Mac has been tested against it, because an exit node
   that goes down takes the Mac's internet with it.
5. **Firewall.** Allow 22, 8642, 8787, 9119, 30000 and the memory-store ports on the tailnet
   interface only. Nothing on the public interface.
6. **Install Hermes, then this repo, then the bots.** Chris asked for a clone of the whole
   Hermes — custom layer included — rather than a bare install, so the order is: the official
   installer for the runtime, `provision.sh --apply` from `hermes-infra` for everything we
   wrote, and only then the profiles. `provision.sh` prints its plan and touches nothing until
   given `--apply`; it refuses a non-Linux host and a non-Debian distro.
   Profiles move one at a time: `hermes profile export <name>` on the Mac, import on the B100,
   then rewrite every absolute `/Users/chriscoon` path to `/home/chriscoon` — the MCP server
   command, the bridge working directory and the external skills directory all carry absolute
   paths and fail silently if missed. Stop that profile's gateway on the Mac in the same step,
   never after.
7. **Install the memory store for each moved profile**, and prove it answers on its port before
   moving the next profile.
8. **Move the tenants that are not a profile:** SearXNG, camofox, the LLM router. Each has a
   skill; none is macOS-bound.
9. **Foundry does not move.** TTRPG stays on this Mac (see the DECIDED note at the top). The
   B100 never needs a Foundry licence, and the `FOUNDRY_URL` of `http://localhost:30000` stays
   valid for the GM bot. Add the music library instead: bring the MP3s over, point the `music`
   profile at them, and decide whether they are served by a plain directory share or by whatever
   the music profile already runs.
10. **Give the B100 its own update path** before trusting it, and write its address into
    `recovery-baseline.md` so the next recovery run knows a second host exists.

### What the repository carries, and what it does not

`~/workspace/hermes-infra` → `github.com/luckrucksack/hermes-infra` is the clone source. It is
mirrored from this Mac by `mirror-to-infra.py`, which copies only what we authored and skips
anything the updater owns (`skills/.bundled_manifest`, hub installs). As of 2026-12-21 it is
567 files: 460 skill files, `bin/` 46, `scripts/` 57, both runbooks, `config/config.yaml`
(redacted), `.env.template`, `SOUL.md`, `fleet-rules.md`, `fleet.yaml`, `aux-rail-policy.json`,
`ARCHITECTURE.md`.

Carried: every skill we wrote, every bespoke executable, the machine's rules and persona, the
config surface, and the secret *names*.

Not carried, and each is a deliberate exclusion rather than an oversight:

| Left out | Size here | Why, and how it gets there |
|---|---|---|
| `profiles/*` (11 bots) | 2.5 GB | Per-bot config, sessions, memories. Public repo. Move with `hermes profile export/import` |
| `state.db` | 1.7 GB | Every session ever. Backup, not infrastructure |
| `cron/` | 14 jobs | References this Mac's paths and ports; re-add on the box deliberately |
| `plugins/` | 11 | Hub installs + the `conduit_push` fork, which lives in its own repo |
| `memories/` | — | `MEMORY.md`/`USER.md` are personal; the profile export carries them |
| `.env` values | — | `.env.template` carries the names, `<value>` where a secret goes |
| `installs/`, `tools/`, `models/`, `environments/` | 3.1 GB | Per-arch binaries; reinstall, never copy |

Before a clone, run `python3 mirror-to-infra.py --dry-run`; if it reports files that would
change, run it for real and push. A clone taken from a stale mirror is missing whatever was
written since the last push, which is exactly the custom layer Chris asked to keep.

### Rollback

Nothing is deleted during any of this. The Mac keeps its profiles, its data and its repo until
the B100 has run a real session. A moved profile is stopped on the Mac and started on the B100;
reversing that sentence is the rollback.

---

## 6 · Open questions

1. **Is his unit the 16 GB / 512 GB SKU?** Everything in section 3 about RAM headroom rests on
   it. One command on the bare machine settles it.
2. **Does the Conduit relay accept a pairing moved to a new `installation_id`?** Test with one
   bot. If it does not, each moved bot needs re-pairing from the phone.
3. ~~**Does he want Foundry on the B100?**~~ **Answered 2026-12-21: no.** TTRPG stays on the
   Mac; the B100 is the music box and everything else.
4. **Which bots are "the TTRPG ones"** — `ttrpg` and `extremophilia-actual-play`, or also
   `eberron-campaign`? The `eberron-campaign` profile has no Foundry dependency in its
   description but is a campaign bot, and it is the one placement that is genuinely ambiguous.
