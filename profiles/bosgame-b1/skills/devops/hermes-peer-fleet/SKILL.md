---
name: hermes-peer-fleet
description: "Use when two Hermes homes must work as peers."
author: Hermes Agent
license: MIT
version: 1.0.0
platforms: [macos, linux]
metadata:
  hermes:
    tags: [multi-machine, peer, a2a, drift, cost, liveness]
    category: devops
---

# Two Hermes homes as one fleet

The settled shape for Chris's machines: **two independent Hermes homes, never one
shared home, linked as peers**. The two have fixed names: **Hermes** is the Mac,
Chris's fast local client, which keeps the tabletop work, Foundry and the game
bridge; **Hermina** is the Linux box (BOSGAME B100, hostname `hermina`), the
always-on primary. Judge any change against four tests: modular (one stack, one
place to update), robust (each machine works while the other is off), efficient,
affordable.

## Which machine a bot belongs to

Placement is declared, never inferred from a name: `machine:` in
`~/.hermes/fleet.yaml`, one value per profile (`mac`, `box` or `both`), with a
one-line purpose beside it. `gen-architecture.py` prints both in the roster of
`ARCHITECTURE.md` on each machine, and `fleet-check` fails a profile carrying
neither, and does not report a profile as missing on a machine it was not declared
for. A bot whose profile exists on a machine that is not its declared home is a
clone of the bot: its display name carries `(Clone)`, and `~/.hermes/bin/clone-check`
enforces that (exit 0 pass, 1 finding, 2 cannot check; `--fix` marks in place). The
display name itself lives in `<profile>/profile.yaml` under
`ui_meta.hermes-bots.title`, not in `config.yaml`.

## When to Use

- Anything that touches the relationship between the two machines: linking them,
  moving a bot or a channel between them, syncing the corpus, or deciding what runs
  where.
- A question about whether the pair is healthy, whether one machine can cover for
  the other, or where a two-machine setup drifts, dies or spends money.
- Before adding a second always-on node, or before trusting one that already exists.

## Why never a shared home

Two gateways serving one bot fight over its messages, so a channel token lives on
exactly one machine and moves in the same step that the other stops serving that
profile. Sessions, memories, `state.db`, `cron/`, `.env` and `pairing/` are per
machine and are never synced. Shared: the instruction corpus, skills, plugins,
scripts, and the *shape* of `config.yaml` (never its machine-specific keys).

## The link: `hermes peer`

```bash
hermes peer add spark --url http://spark.lan:8377 --key <API_SERVER_KEY>
hermes peer dm  spark < body.txt                                  # one turn, reply on stdout
hermes peer run spark --idempotency-key ticket-123 < long.txt     # returns run_id
hermes peer status spark run_abc123                               # a RUN, not the peer's health
hermes peer stop   spark run_abc123
```

- The peer needs the `api_server` gateway platform and a strong `API_SERVER_KEY`.
  The key goes in `~/.hermes/.env` as `HERMES_PEER_<NAME>_KEY`; name and URL go in
  `config.yaml` under `bot_peers`.
- Once registered, the peer's roster is injected into every Bot Chat, so
  `message_agent(target="spark/researcher")` reaches it with no further setup.
- `--idempotency-key` makes a retry return the original run instead of doing the
  work twice.
- Loop guard: `gateway.bot_loop_guard.max_hops` (default 4) ends an exchange; a
  message an agent sends back to the agent that messaged it becomes notify-only on
  every route, and the count lives in the delivery, so it survives compression.
- **Reachability is the network's business** (LAN, Tailscale, VPN). A home box can
  dial out to a public peer, but the reverse has no inbound route unless the
  network provides one.
- The Desktop relay is the other route: it needs a Desktop running that knows both
  machines and the sender times out around 52 minutes. Peers are for unattended
  machine-to-machine work.

## The two things you must build yourself

Hermes documents no equivalent for either.

1. **Peer liveness.** `peer status` reports a run, not whether the peer is up. Add a
   periodic `peer dm` or `a2a_discover` from each node to the other, watched by a
   dead man's switch: the node reports that it is alive, and its **silence** is the
   alarm (Healthchecks is the reference implementation).
2. **A drift reconciler.** Compare and fail loudly on any difference: the hashes of
   the shared files (`doctrine.md`, `SOUL.md`, `config.yaml`), the
   `skills-canonical` directory count, `.env` key **names** (never values), the cron
   job list per home, and how far the far clone sits behind the source HEAD.

## A2A, the newest adoptable layer

Hermes speaks A2A in both directions. It is documented rather than exercised on
Chris's pair: run it and report what happened before trusting it.

- `gateway.platforms.a2a.enabled: true` with a port, plus
  `hermes tools enable a2a --platform cli`.
- Outbound: `a2a_discover(url)`, `a2a_call(agent, message, context_id?)`,
  `a2a_list()`, `a2a_history(context_id)`, `a2a_orchestrate(capability, message, mode)`
  with `all` / `first` / `best`, which fans a task out to every peer advertising a
  capability.
- Inbound: the Agent Card at `/.well-known/agent-card.json`, the v1.0 JSON-RPC
  methods (`SendMessage`, `GetTask`, `ListTasks`, `CancelTask`, push CRUD), SSE
  streaming, and HMAC-SHA256 signed push notifications. Conversations key on the
  A2A `contextId`.
- Secure by default: no token means localhost only; remote exposure needs a bearer
  token and an explicit `A2A_HOST`; peer card signatures are refused unless they
  verify against `A2A_TRUSTED_SIGNERS`, a JWKS of trusted keys.
- A2A v1.0.0 is stable (tagged 2026-03-12) under the Linux Foundation's Agentic AI
  Foundation, with official SDKs in six languages. Identity, trust and delegation
  are still open upstream, which is why per-peer keys matter.
- Two protocols share the name ACP: Zed's Agent Client Protocol (editor to agent,
  remote agents still partial) and IBM/BeeAI's Agent Communication Protocol
  (archived 2025-08-27; its scope folded into A2A).

## Keeping two homes in step

- The intended mechanism is a **distribution**: a git repo with `distribution.yaml`,
  installed with `hermes profile install` and updated with `hermes profile update`.
  It owns `SOUL.md`, `config.yaml`, `mcp.json`, `skills/` and `cron/jobs.json`, and
  never touches `local/`, which is where per-node values go; credentials and runtime
  data are gitignored. One documented pattern is exactly this: "sync one agent
  across machines".
- `hermes profile export` / `import` moves one agent once and excludes credentials,
  so it suits a cutover and repeats nothing.
- `hermes backup` / `import` clones whole-home state, which is what two independent
  homes must not share.
- `hermes config check` reports stale config; `hermes doctor` exits 1 while any
  problem stands, so a health gate or CI step can trust it.
- Provider keys can come from a secret manager at startup (Bitwarden `bws`,
  1Password `op://`, or a command printing `KEY=VALUE` lines), so each node holds
  its own credential instead of a byte-identical copy of the other's.

## Cost, where always-on bites

- `auxiliary.*.provider: "auto"` routes **every** auxiliary task (title generation,
  compression, image and screenshot analysis) to the main chat model. Set
  `auxiliary.<task>.provider` and `.model` per node; this is the largest single lever.
- Cron jobs run whether or not anyone talks to the node, and each run is a model
  call. Two homes double the schedules unless jobs are deliberately placed on one.
  An unpinned job inherits the fallback chain; a pinned one fails loudly.
- Give each node its own credential at the provider: OpenRouter provisioning keys
  (`/api/v1/keys`, with auto-disable past a limit) or a LiteLLM proxy on one machine
  (virtual keys, `max_budget`, spend tracking). If a proxy enforces budget, test the
  bypass: LiteLLM's budget enforcement has been bypassable (issue #26672, open since
  2026-04-28), and a cap that silently does not enforce is worse than none.

## Silent death, and exposure

- `hermes cron doctor` is read-only, exits 1 on any finding, and catches a job that
  is silently not firing (`next_run_at` missing or parked past the ticker's grace
  window), a vanished script, a missing `workdir`, a failed delivery. It warns that
  a `cron doctor || alert` watchdog keeps alerting for a full schedule interval
  after a host wakes.
- The session stall watchdog is notify-only and needs a pending inbound follow-up,
  so a wedged gateway with nothing queued notifies nobody.
- An unattended node must not be reachable by accident. Shodan studies found over
  1,100 exposed Ollama servers, and MCP tool surfaces carry critical CVEs
  (CVE-2025-6514 `mcp-remote`, 9.6; CVE-2026-75130 Context7, 9.0; OWASP names the
  class as MCP tool poisoning). A LAN-bound `api_server` with
  `terminal.backend: local` is full host access behind one bearer key: prefer the
  tailnet address and enable the firewall.
- Signed agent cards, bearer auth and idempotency keys all assume sane clocks on
  both nodes; a skewed clock refuses a valid signature. Check clock agreement.
- A node that answers DNS needs a second resolver beside it: DNS clients treat a
  server list as candidates and pick the fastest responder, so a primary/secondary
  plan fails silently (Pi-hole's maintainer is the source).

## Pitfalls

- **Do not read a peer link as healthy because a command succeeded.** `peer status`
  answers about a run. Probe the peer itself.
- **A probe has three outcomes**: passed, failed, could not look. Report the third as
  itself, and run the probe in the context that holds the permission it needs.
- **Do not copy a token to the second node "just in case".** Both gateways will
  answer the same message.
- **Do not sync `state.db`, sessions, memories or `.env`** to make the two machines
  look alike; that is the shared-home failure in another costume.
- Documentation describing the machinery is not evidence that it works on these two
  machines. Exercise it and report what happened.

## Chris's own pair, as last measured (2026-12-29)

- The Mac (`Chriss-MacBook-Air`) runs the root profile plus the three tabletop bots
  (`ttrpg`, `eberron-campaign`, `extremophilia-actual-play`), and holds the only
  Discord and Telegram tokens, the dashboard, webui, searxng, camofox, the LLM
  router and Foundry. It still carries one clone, `bosgame-b1`, whose declared home
  is the box; that clone is being retired.
- The box (`hermina`, 192.168.86.181) runs the root profile plus the seven non-TTRPG
  bots (`ai-study-research-and-tutoring`, `book-editor`, `bosgame-b1`,
  `daily-briefing`, `machinery`, `music`, `ssdi`) over `api_server`, plus AdGuard
  Home, Unbound, Tailscale and the speech-to-text, each a systemd user service.
- Placement is declared, never inferred: `machine:` (`mac`, `box` or `both`) plus a
  purpose sentence per profile in `fleet.yaml`, printed in the `ARCHITECTURE.md`
  roster and enforced by `fleet-check`. `clone-check` passes on both machines (Mac
  5 profiles, box 7). No name exists on both machines except the one clone above;
  the four non-TTRPG profiles that used to sit on the Mac (`music`, `book-editor`,
  `daily-briefing`, `ssdi`) were retired and archived on the box on 2026-12-28.
- No peer is registered in either direction and nothing schedules the corpus mirror.
- Reports: `~/.hermes/profiles/bosgame-b1/cache/w17-audit.md` (our measured state,
  eight fragilities ranked) and `cache/w16-research.md` (what the outside world
  does, with sources).
