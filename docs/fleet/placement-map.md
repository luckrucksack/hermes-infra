# Where every part of the fleet runs

Written 2026-12-24. Report only: nothing on either machine changed to produce this.

**The rule the whole map follows.** If a thing needs an Apple framework, a Mac
app's sign-in, or a Mac GUI, it stays on the Mac. If it is network-bound,
always-on, or hungry for disk and RAM, it goes to the box. Nothing runs on both,
and nothing is duplicated across the two.

Measured today: Mac 8 GiB RAM with 3.2 GiB of swap in use and 9.0 GB free disk,
`~/.hermes` 14 GB. Box 15.7 GiB RAM with 13.2 available and 430 GB free disk,
`~/.hermes` 3.6 GB plus the memory sidecar's 522 MB of node modules.

---

## 1. Profiles and their bots

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| `default`, `ai-study-research-and-tutoring`, `book-editor`, `bosgame-b1`, `daily-briefing`, `machinery`, `music`, `ssdi` | Mac | **box** | their own `config.yaml` (already pushed and fixed for Linux), `SOUL.md`, `memories/`, and a channel token if they had one | nothing structural; they start with empty sessions and an empty memory store |
| `ttrpg`, `eberron-campaign`, `extremophilia-actual-play` | Mac | **Mac, permanently** | nothing new | the campaign repo, Foundry data and the ttrpg MCP are on the Mac |

Only the **default** agent holds channel tokens today (`DISCORD_*`, `TELEGRAM_*`,
`WHATSAPP_*`); `ttrpg` holds BlueBubbles. The named profiles hold none, so most
of the fleet has no token to move at all.

## 2. The gateway and its messaging platforms

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| Gateway process | Mac (launchd `ai.hermes.gateway`) | **box** for the non-TTRPG agents, **Mac** keeps one for the TTRPG agents | `hermes gateway install` (done on the box), linger (done) | a gateway is bound to one machine; two gateways holding one token fight over the long-poll and Hermes refuses the second |
| Discord | Mac, default agent | **box** | `DISCORD_BOT_TOKEN`, `DISCORD_ALLOWED_USERS`, `DISCORD_HOME_CHANNEL*` in the box's env, and removed from the Mac's in the same step | the token lock and the multiplex duplicate-credential blocker both refuse a second holder |
| Telegram | Mac, default agent | **box** (if you still want it) | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USERS` | same |
| WhatsApp | Mac, default agent | **box**, or drop it | `WHATSAPP_ENABLED`, `WHATSAPP_MODE`, `WHATSAPP_ALLOWED_USERS`; Baileys re-pairs by QR, so it needs a fresh scan | QR pairing cannot be copied; it must be re-paired on the box |
| BlueBubbles (iMessage) | **removed 2026-12-24** from every config, `.env` and state file | gone, permanently | nothing | it was an OpenClaw-era leftover; nothing depends on it |
| Speech-to-text | Mac, whisper.cpp on Metal, `ggml-large-v3-turbo-q5_0.bin` (574 MB) | **the capability moves to the box; the Metal build stays on the Mac** until the box's numbers are in and until nothing on the Mac needs it | a Linux whisper.cpp build (CPU/AVX2) or faster-whisper with int8, plus models | the Metal build itself cannot run on the N100; the capability can. Benchmark in progress |
| API server (`:8642`) | Mac on the tailnet IP | **both, each with its own key** | `API_SERVER_ENABLED/HOST/PORT/KEY` | a per-agent route (`/p/<agent>/v1`) needs that agent's own key; the bare route uses the host's |

## 3. Cron

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| Hermes cron jobs | Mac: **3** jobs (memory-dream weekly fallback, and two one-shot Hermes Mobile setup jobs) | stay where the agent they serve lives | a running gateway on that machine, since cron fires from the gateway's ticker | a clone never inherits cron on purpose: two machines running one job run it twice and bill twice. `bot-chat` delivery is machine-local, validated against `hermes profile list` |
| launchd jobs | Mac: **~30** `com.hermes.*` labels | most stay on the Mac | systemd user units or timers on the box, written by hand | several have no Linux equivalent: the camofox launcher, the Foundry launcher, `screencap`, `webui-watchpaths`, `inline-comments`, `bedit-view` |

The Mac's real scheduling is launchd, not Hermes cron. Only three things are
Hermes cron jobs, and none of them is fleet work.

## 4. Plugins

| Plugin | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| `memory_tencentdb` | Mac | **both** (each machine's agents need their own memory provider) | node, the sidecar, `GEMINI_API_KEY`, a per-machine store | it is a provider, not a shared service: one store, one writer |
| `google` (Gemini provider) | Mac | **both** | `GEMINI_API_KEY` (placed on the box) | nothing |
| `model-providers`, `web-trafilatura`, `reply-comments`, `memory-dream-guard`, `hermes-session-reset-policy` | Mac | **both** | nothing | nothing |
| `qqbot`, `weixin` | Mac | **both** if used | their own tokens per machine | a bot token can only be held by one running gateway |
| `hermes-mobile-app-connector` | Mac | **both** | the phone re-pairs per host | device pairing is per host |
| `camofox` | Mac | **Mac only** | the bundled Firefox and `~/.hermes/camofox-browser` | disabled on the box: it wants the stealth Firefox build and a GUI-less browser profile that is set up on the Mac |
| `conduit_push` | Mac | **follows the phone** | the relay URL and a re-pair | the phone reaches whichever host serves that bot; two hosts registering one bot collide. Disabled on the box until then |
| `hermex-push` (per-profile) | Mac, off | **Mac** | nothing | tied to the Hermex webui stack |

## 5. The memory sidecar and its stores

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| TencentDB sidecar (`127.0.0.1:8420`) | Mac (launchd), store `vectors.db` **146 MB** + conversations, records, scene blocks, `persona.md` | **one per machine**, because memory is per agent by design | node, the npm package (installed on the box: 294 packages, 522 MB), `GEMINI_API_KEY` for embeddings, and an LLM endpoint for L1/L2/L3 | the store is single-writer. Copying `vectors.db` to the box creates two writers on one history. The box's store starts empty unless a cutover restore seeds it |
| Embeddings | Gemini `gemini-embedding-001`, 2048 dims, free tier, already hitting 429 and failing over to `GEMINI_API_KEY_2` | same on both | both Gemini keys | per-machine embedding work multiplies the quota pressure |
| L1/L2/L3 extraction LLM | Mac's `llm-router` on `127.0.0.1:8430` | the box points straight at OpenRouter with the same model | the OpenRouter key (already on the box) | the Mac's router is a loopback service; the box cannot reach it |

## 6. Skills and the shared corpus

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| `doctrine.md`, `fleet.yaml`, `ARCHITECTURE.md` + digest + state, `skills-canonical/`, `bin/`, `scripts/`, `hooks/`, `runbooks/`, `skills-register.json`, `aux-rail-policy.json`, the plugins written here, every profile's generated `SOUL.md` / `BOT.md` / `ARCHITECTURE.md` | Mac | **one copy on each, pushed Mac to box, one direction** | the push tool with its lock and its digest manifest | two-way is what produced the silent `doctrine.md` overwrite. The digest check refuses a file that changed on the box instead of clobbering it |
| Per-machine and never synced | | | | `memories/`, `sessions/`, `state.db*`, `cron/`, `.env`, `auth.json`, pairing and platform state, caches, logs, `config.yaml`'s machine-specific keys, all TTRPG data |

## 7. Dashboard and webapp

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| Dashboard / gateway Webapp | Mac `:9119`, `:9120`, plus the Hermex webui on `:8787` | **both**: each machine's own dashboard on its own address | auth on the box (its own password, or OAuth), and its own `webapp.public_url` or none | it refused to bind on the box while `webapp.public_url` still named the Mac's tailnet host. Fixed by clearing it |
| Hermex webui | Mac `:8787` | **Mac** | the Hermex stack | it is a separate app, not part of Hermes |

## 8. DNS and the privacy stack

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| AdGuard Home | **box** `*:53`, admin `:3000`, 1,392 queries today | **box, and it stays** | nothing; it is already there | it is the house's DNS filter. Moving it means re-pointing every client |
| Unbound | **box** `127.0.0.1:5335` as AdGuard's upstream | **box, and it stays** | nothing | same |
| Cost | 229 MB RAM, 58 MB disk, no per-call cost | | | the Mac does **not** use the box for DNS: the Mac resolves through Tailscale MagicDNS (`100.100.100.100`) and the router. So the box already carries a house-wide dependency with no failover for the Mac |

## 9. Tailscale

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| Mac node | `100.116.128.73`, running | stays | nothing | |
| Box node | installed, `Logged out` | **box**, joined to the same tailnet | an interactive browser login, which is Chris's tap | without it the Mac cannot reach the box off-LAN, and `hermes peer` has no path. The box's api_server is LAN-only until then |

## 10. camofox and SearXNG

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| camofox (stealth Firefox, `:9377`) | Mac, launchd, 680 MB browser + 100 MB profiles | **Mac** | nothing | the N100 is four efficiency cores; a headless Firefox per agent is the worst fit on the box, and the browser profile is set up on the Mac |
| SearXNG (`:8080`) | Mac, 160 MB venv + 54 MB source | **Mac**, or a move later if the box proves idle | python venv, the `.pth` into `~/.hermes/searxng-src` | the `.pth` is a fragile link: deleting it kills search silently. uwsgi on four slow cores is a poor trade |
| Cost | no per-call cost; together they are the biggest local CPU load on the Mac | | | |

## 11. The voice stack

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| TTS (`edge`) | Mac, network service | **either** | nothing but network | nothing; it is a cloud call |
| STT (`whisper.cpp`, Metal) | Mac, 547 MB of models, `bin/hermes-voice-stt`, `ggml-large-v3-turbo-q5_0.bin` | **box, measured and wired**: `stt.provider: linux` → `~/stt/hermes-stt-linux` → faster-whisper **small.en** int8, 4 threads. The Mac's Metal build **stays** untouched | ffmpeg, a Python venv with faster-whisper (`av<14` pinned), and the models. Installed on the box | the Metal *build* cannot run on the N100; the *capability* can and it is faster. 11.3 s voice note end to end: **4.71 s**. small.en 12.19 s on an 80 s clip against the Mac's large-v3-turbo 13.80 s. medium.en, distil-large-v3 and large-v3-turbo all fail the short-note budget (8.7 s, 12.8 s, 12.6 s for a 9.7 s note) |
| Voice input on the box | n/a | not planned | | the box is headless under a TV with no microphone |

## 12. Screencap and TCC-granted automation

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| `bin/screencap.sh`, `cua-driver`, the accessibility-tree doors | Mac | **Mac** | the existing TCC grants | **cannot move**: TCC does not exist on Linux, and the gateway's python holds the Mac's Full Disk Access grant. Any move breaks every GUI door at once |

## 13. Foundry and the ttrpg MCP

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| Foundry VTT (`:30000`) | Mac, launchd, node@24, 408 MB `~/ttrpg_gm`, `bridge/foundry/foundry-host-shim.mjs` | **Mac** | nothing | **should not move.** It is your standing call, the world data and module set live on the Mac, the iPad and iPhone clients point at the Mac's address, and a live session on a box that reboots from its console every 15 minutes drops mid-scene |
| ttrpg MCP | Mac, only loaded in the `ttrpg` profile | **Mac** | nothing | it talks to Foundry on loopback |
| Node runtime | Mac `~/.hermes/node` 189 MB | both (the box has node 26 under `tools/`) | | |

## 14. The Mac's doors into the AI apps

| | Now | After cutover | Needs there | Breaks if it moves |
|---|---|---|---|---|
| `bin/ask chatgpt` | Mac | **Mac** | `~/.codex/auth.json`, the ChatGPT/Codex app's own sign-in | **cannot move**: it is the Mac app's signed-in account, and it is what makes the question cost nothing extra |
| `bin/ask gemini` | Mac | **Mac** | the Antigravity sign-in on the Mac | **cannot move**: it mints a token from a sign-in bound to this machine |
| `bin/chatgpt-door` | Mac | **Mac** | the same `~/.codex/auth.json` | **cannot move**: read-only door onto the Mac app's account |
| `bin/gemini-door` | Mac | **Mac** | `/Applications/Gemini.app` and `cua-driver` | **cannot move**: it drives a Mac GUI app through the accessibility tree |
| `agy` / Antigravity | Mac | **Mac** | the Gemini plan sign-in | same sign-in |
| What the box gets instead | | a bot on the box can ask a bot on the Mac to run a door, once `hermes peer` is wired; and the box has the `google` plugin plus OpenRouter for direct model access | | the door *scripts* are in the shared corpus and will exist on the box, but they will fail there: the capability, not the file, is Mac-bound |

---

## Cost: what each machine holds, and what each call costs

**Mac, by the byte** (`~/.hermes`, 14 GB total): `hermes-agent` 3.7 GB,
`profiles` 2.5 GB, `state.db` 1.8 GB plus 64 MB of WAL, `installs` 1.2 GB,
`recovery-repo` 1.1 GB, `tools` 1.0 GB, `camofox-browser` 680 MB, whisper models
547 MB, `backups` 331 MB, `node` 189 MB, `webui` 182 MB, `searxng-venv` 160 MB,
`cache` 150 MB, `lsp` 130 MB, `logs` 107 MB, `camofox-profiles` 100 MB,
`plugins` 68 MB, `bin` 82 MB. **RAM: 8 GiB with swap already 3.2 GiB spent.**

**Box**: `~/.hermes` 3.6 GB, the memory sidecar 522 MB, AdGuard 58 MB, Unbound
8 KB. **RAM at idle 2.5 GiB of 15.7 used**, gateway plus sidecar 784 MB RSS, DNS
stack 229 MB. Disk 15 GB of 468 used.

**What costs money per call:**

| Call | Where it bills | Rough weight |
|---|---|---|
| Main agent turns | OpenRouter (metered) | the bulk; ~188k context per call on the Mac's side today |
| Compression, title generation, vision | OpenRouter, auxiliary lane | small per call, but it fires on session starts and compressions |
| Memory L1/L2/L3 extraction | OpenRouter, via the sidecar | per conversation turn; this is the one that keeps drawing while idle-ish |
| Memory embeddings | Google Gemini free tier | no dollars, but a daily quota that is already hitting 429 |
| `ask chatgpt`, `ask gemini`, `chatgpt-door`, `gemini-door` | plans already paid for | no metered spend, which is why they are worth keeping |
| camofox, SearXNG, AdGuard, Unbound, Foundry, Tailscale | nothing per call | CPU, RAM and disk only |

**The account today: $10.26 left of $150**, against $32.19 spent in the last week
and $96.17 this month. Standing the box up cost about three cents, and the box's
own ledger showed no new model calls at all across a ten-minute idle window.
Splitting the fleet does not raise the per-call price; it raises the number of
places a call can be started from, which is the thing to watch.
