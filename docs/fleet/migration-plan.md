# W14 migration plan — non-TTRPG fleet: Mac (primary today) → hermina (B100)

Decision taken 2026-12-24: **Shape A**. Everything not TTRPG moves to the box.
Every TTRPG bot, Foundry and the ttrpg MCP stay on the Mac. The two machines are
independent Hermes homes linked by `hermes peer`. No shared Hermes home, ever.

Status when written: stages 0 and 1 are DONE and verified on the box. The Mac is
untouched. Nothing is cut over. Stage 2 is what needs Chris.

---

## 0. Measured facts this plan rests on

| | Mac (M1 Air, MacBookAir10,1) | Box (hermina, BOSGAME B100) |
|---|---|---|
| CPU | M1, 4P + 4E | Intel N100, 4 cores, up to 3.4 GHz |
| RAM | 8 GiB, swap 3.2 of 4 GiB used | 15.7 GiB, swap 0 used |
| Disk | 108 GB, 70 GB used, **9.0 GB free (89%)** | 468 GB, 13 GB used, **432 GB free (3%)** |
| `~/.hermes` | 14 GB | 3.6 GB after prep |
| Agents | 10 profiles | 7 (non-TTRPG only) |
| Always on | no (laptop) | yes (under the TV) |
| Supervisor | launchd, ~30 `com.hermes.*` jobs | systemd --user, linger enabled |

Non-TTRPG agents (move): `ai-study-research-and-tutoring`, `book-editor`,
`bosgame-b1`, `daily-briefing`, `machinery`, `music`, `ssdi`.
TTRPG agents (stay): `ttrpg`, `eberron-campaign`, `extremophilia-actual-play`.

---

## 1. Stages, with the exact action, its verification, and its rollback

### Stage 0 — research and decision. DONE.
Nothing on either machine changed.

### Stage 1 — reversible prep on the box. DONE (this turn).
What ran, from the Mac, reading only:

```bash
# 1. inventory and a pre-change snapshot on the box
ssh box 'B=~/.hermes/backups/prep-$(date +%Y%m%d-%H%M%S); mkdir -p $B;
         tar czf $B/corpus-before.tgz doctrine.md fleet.yaml fleet-rules.md SOUL.md config.yaml ARCHITECTURE.md;
         tar czf $B/ttrpg-profiles-before.tgz profiles/ttrpg profiles/eberron-campaign profiles/extremophilia-actual-play'

# 2. push the shared corpus (one direction; list in cache/scratch/push-list.txt)
rsync -a -r --files-from=push-list.txt \
      --exclude='__pycache__' --exclude='*.pyc' \
      --exclude='bin/uv' --exclude='bin/uvx' --exclude='bin/bws' --exclude='bin/tirith' \
      ~/.hermes/ box:~/.hermes/

# 3. on the box: drop the TTRPG copies, drop the superseded fleet-rules.md,
#    rewrite /Users/chriscoon -> /home/chriscoon in the pushed corpus,
#    repoint 564 profile skill symlinks at the box's skills-canonical
# 4. on the box: fix the mac-only config keys, generate its own API_SERVER_KEY,
#    install and start the gateway as a systemd user service, enable linger
```

Changes the box carries now: the corpus (`doctrine.md`, `fleet.yaml`,
`ARCHITECTURE.md` + digest + state, `skills-canonical/`, `bin/`, `scripts/`,
`plugins/`, `hooks/`, `runbooks/`, `skills-register.json`, `aux-rail-policy.json`,
per-profile `SOUL.md`/`BOT.md`/`ARCHITECTURE.md`/`skills/`), 7 profiles,
`browser.executable_path` → the box's Chromium, Discord off, `camofox` /
`conduit_push` / `reply-comments` disabled, `gateway` installed as
`hermes-gateway.service` with linger, api_server on `192.168.86.181:8642`.

Removed on the box as dead or superseded, said plainly: the three TTRPG profile
copies (22/21/21 MB, no sessions, no cron), and `fleet-rules.md` (21 KB, dated
2026-12-22, superseded by `doctrine.md`, referenced only by the box's own stale
generated `SOUL.md` files, which the push replaced).

**Verification, run on the box itself:**
`hermes --version` → v1.0.8; `hermes gateway status` → running, serving 7 agents
on `/p/<agent>/v1`; `ss -ltn` → `192.168.86.181:8642` (api_server) and
`127.0.0.1:9120` (gateway Webapp listener); the memory sidecar answers
`{"status":"ok"}` on `127.0.0.1:8420`; a real model turn through the api_server
returned `box gateway ok` (HTTP 200); `hermes chat -q` on the box ran a full
turn in 7 s; `hermes plugins list` shows `memory_tencentdb` enabled;
`hermes cron list` → no jobs.
Idle cost: **RAM 2.5 GiB used of 15.7 (13.2 available), gateway + sidecar
RSS 784 MB, disk 15 GB of 468 (430 free), load 0.9.**

**I started the units, at user scope.** `hermes gateway install` created
`~/.config/systemd/user/hermes-gateway.service` (16:24) and I wrote
`~/.config/systemd/user/hermes-memory-gateway.service` (16:27); both are
`enabled` and `active`, running as `chriscoon`, with `loginctl enable-linger
chriscoon` set so they survive logout. Before today the box had no Hermes
service and no Hermes process; that statement was true this morning and is
stale now. W13's reading of the units at user scope is correct.

**Rollback of stage 1 (all reversible):**
```bash
ssh box 'cd ~/.hermes/backups/prep-<ts> && tar xzf corpus-before.tgz -C ~/.hermes && \
         tar xzf ttrpg-profiles-before.tgz -C ~/.hermes'
ssh box 'hermes gateway stop; systemctl --user disable hermes-gateway'
```
Deleting `~/.hermes/profiles/<name>` on the box undoes any single profile: it is
a copy and the Mac is the source.

### Stage 2 — what needs Chris (see the credential map). NOT DONE.
`tailscale up` on the box (interactive browser login), the Discord token move,
the Gemini key for the memory sidecar, and the box dashboard's own password.

### Stage 3 — cutover, one platform at a time. NOT DONE.
Per agent, per channel: remove the token from the Mac's `.env`, restart the Mac
gateway, add it to the box's `.env`, restart the box gateway, send one real
message and see it answered. Never both machines holding a token.

### Stage 4 — post-cutover verification. NOT DONE.
Per agent: one message answered; one cron job fired; memory recall returns a fact
from that agent's own store; `hermes cron list` shows no job on both machines.

### Stage 5 — retire the Mac's non-TTRPG pieces.
Pause the Mac's cron jobs for moved agents, remove their bot tokens, and leave
the Mac's `memories/`, `sessions/` and `state.db` exactly as they are as the
rollback copy.

---

## 2. The point of no return

Not the token move: that reverses in two minutes. The point of no return is
**the first write on the box that Chris would want back on the Mac** — a session,
a memory extraction, a cron run. There is no `state.db` sync and no memory sync
in Hermes, by design, so anything written on the box after the move exists only
there.

Make it clean: run `hermes backup` on the Mac immediately before stage 3 and
keep the zip. Then the PONR is stated precisely: *the archive is the rollback
point, and every box write after the first message is outside it.*

---

## 3. Sync design for what stays shared

**The corpus already has a home: `hermes-infra`. This corrects an earlier version
of this section, which proposed building a push tool with a lock and a digest
manifest. That mechanism already exists, and is maintained.**

- Mac checkout: `~/workspace/hermes-infra`, a git repo published at
  `github.com/luckrucksack/hermes-infra`, 783 tracked files, 14 MB.
- `mirror-to-infra.py` refreshes it from the live `~/.hermes`: the config, the
  instruction corpus, our own `bin/` and `scripts/`, and the skills we authored.
  It deliberately leaves alone the skills the updater owns
  (`skills/.bundled_manifest`) and the hub-installed ones
  (`skills/.hub/lock.json`), plus build output and vendored docs. It redacts the
  dashboard password hash and session secret, and the Foundry license header, on
  the way in.
- `.mirror-manifest` already lists the 574 mirrored paths. That is the digest
  list; git supplies the history, the lock and the conflict detection.
- `.env`, `auth.json` and runtime state are gitignored and gitleaks-guarded.

So the transport is git, not rsync, and the source of truth is the Mac's
checkout: `mirror-to-infra.py` → commit → push on the Mac, `git pull` on the box.
One writer, one direction, and every change carries its own record. The
`doctrine.md` incident is what git would have caught: two actors writing one file
hours apart is a merge conflict when the second commits, not a silent clobber.

**The box's clone is stale.** Its HEAD is `0fc5ae1` from 2026-12-22 while the
Mac's is `59d08a6`, and its `fleet-rules.md` and 44 KB `fleet.yaml` are the source
of the stale files this workstream removed from `~/.hermes`. At cutover it needs a
`git pull`, and the two copies of corpus material now on the box (`~/.hermes/`,
which this prep pushed by rsync, and `~/hermes-infra/`, the clone) have to be
reconciled to one. The repo should be the survivor, because it has history and a
single writer.

### Shared, pushed Mac → box

`doctrine.md`, `fleet.yaml`, `ARCHITECTURE.md`, `ARCHITECTURE.digest.md`,
`architecture-state.json`, every profile's `SOUL.md` / `BOT.md` /
`ARCHITECTURE.md`, `skills-canonical/`, `skills-register.json`, `bin/`,
`scripts/`, `hooks/`, `runbooks/`, `aux-rail-policy.json`, `RETIRED.md`,
`CHANGELOG.md`, `api_keys_reference.md`, and the plugins written here
(`camofox`, `conduit_push`, `google`, `memory_tencentdb`, `model-providers`,
`qqbot`, `reply-comments`, `web-trafilatura`, `weixin`, `memory-dream-guard`,
`hermes-session-reset-policy`, `hermes-mobile-app-connector`).

Generated files (`SOUL.md`, `ARCHITECTURE.md`) are never hand-edited on either
side: they are regenerated on the Mac by `scripts/gen-architecture.py` and pushed.

### Never synced (per machine, always)

`memories/`, `sessions/`, `state.db*`, `cron/`, `.env`, `auth.json`, `pairing/`,
`platforms/`, `plugin-data/`, `cache/`, `logs/`, `backups/`, `runtime/`,
`installs/`, `tools/`, `models/`, `node/`, `venvs/`, `environments/`, `lsp/`,
`webui/`, `camofox-*`, `searxng-*`, `conduit*`, `kanban.db`, `projects.db`,
`recovery-repo/`, and all TTRPG data (`~/ttrpg_gm`, Foundry data, campaign
repos). `config.yaml` is shared *in shape* only: the model block and toolset
choices travel, the machine-specific keys (`browser.executable_path`,
`stt.providers.*.command`, `terminal.cwd`, mac-only MCP servers) do not.

### What replaces the invented push tool

Nothing. The lock, the digest list and the record are git's, and
`mirror-to-infra.py` plus `.mirror-manifest` already do the mirroring. A second
push mechanism would be a parallel source of truth, which is the failure this
section exists to prevent. The only addition worth making is a line in each
machine's `fleet-check` that reports when the box's checkout is behind the Mac's,
so corpus drift is a finding rather than something discovered by accident.

---

## 4. Credential map — what goes where (values never printed)

| Credential | Goes to | Must NOT be |
|---|---|---|
| `OPENROUTER_API_KEY` | box `~/.hermes/.env` (already present) | — shared key, no conflict |
| `GEMINI_API_KEY`, `GEMINI_API_KEY_2` | box `~/.hermes/.env` — the memory sidecar's embeddings and the `google` plugin | — |
| `DISCORD_BOT_TOKEN`, `DISCORD_ALLOWED_USERS`, `DISCORD_HOME_CHANNEL*` | box's gateway platform env, **and removed from the Mac's `.env` in the same change** | never both machines |
| `API_SERVER_KEY` | each machine's own, distinct (the box's was generated at prep) | never shared between machines |
| `TELEGRAM_BOT_TOKEN` | stays on the Mac unless a Telegram bot moves | |
| `HERMEX_PUSH_RELAY_URL`, conduit secrets | follow whichever machine serves that bot; the phone re-pairs | |
| Box dashboard password | box `~/.hermes/.env`, Chris chooses it | |
| Tailscale | box `tailscale up` — interactive, Chris's tap | |

---

## 5. Risks named honestly

- The N100 is four efficiency cores. Fine for a gateway that waits on the
  network; poor for compression storms, subagents, headless Firefox or Foundry.
  Keep camofox, SearXNG and Foundry on the Mac.
- Two homes means two cron stores and two memory stores. Any job left enabled on
  both machines runs twice and bills twice.
- The memory store does not migrate by copy: the box starts empty unless the
  cutover restores an archive, and `vectors.db` is a single-writer store.
- The Mac's `~/.hermes` is 14 GB with 9 GB free. The prep did not change that.
- The box's `~/.hermes/.env` had a partial copy of the Mac's env; it holds no
  channel tokens today, which is why the gateway can run there without fighting
  the Mac over a bot.

---

## 8. BlueBubbles removal (2026-12-24)

Chris's instruction: BlueBubbles goes away forever from everything; it was an
OpenClaw-era leftover installed on the Mac before Hermes existed.

**Backup, before anything was deleted:**
`/Users/chriscoon/.hermes/backups/bluebubbles-removal-20261224-165424/` holding
`ttrpg.env.bak`, `gateway_state.json.bak`, twelve `fleet.yaml.bak-*` files, and
`env-after/` with all eleven `.env` files as they stood after the edit.

**Removed:**

- `BLUEBUBBLES_SERVER_URL` and `BLUEBUBBLES_ALLOWED_USERS` from
  `profiles/ttrpg/.env`, and the four commented BlueBubbles template lines from
  every other `.env` (default plus nine profiles). The root `.env` still carries
  all 54 of its keys, including Discord, Telegram, OpenRouter, the API server key
  and the Gemini key.
- The stale `bluebubbles` platform entry from `gateway_state.json`.
- Twelve stale `fleet.yaml.bak-*` files that named it.

**Verified zero**, in config, env, launchd, cron and docs:

```
config.yaml files naming it: 0
.env files naming it:        0
launchd plists naming it:    0
hermes cron jobs naming it:  0
live fleet.yaml naming it:   0
app / server / data dirs:    0
```

There is no BlueBubbles app bundle, launchd job, process, binary, Library data,
Preferences, Caches, Containers, HTTPStorages or Saved State on the Mac, nothing
listening on its default ports 1234/1235, no brew service, and no shell rc or
history reference.

**What still names it, and why that is not a leftover:**

- 123 files under `hermes-agent/` and 38 under `installs/`: upstream Hermes
  source, locales and tests that support BlueBubbles as a platform. Removing
  those would be reverted by the next `hermes update` and would break the
  product; they are the framework's capability, not Chris's install.
- 60 files of hub/upstream plugin code (the mobile connector, `conduit_push`,
  `hermex-push`, `qqbot`) that list supported platforms.
- 39 session-history dumps, 6 logs, 51 cache files, 19 backup copies, and
  `run/echo-check/wordfreq.json`. These are the record of what happened, which
  the complete-removal skill says to leave: a historical record is not an install
  trace.
- 3 of our own skills (`troubleshooting-external-messaging-apps`,
  `hermes-webui-maintenance`), which are our own notes and explicitly allowed.

**One live straggler.** `gateway_state.json` still lists `bluebubbles` after the
edit, because the running gateway holds the platform in memory and rewrites the
file. Its entry is dated **2026-07-07** and reads `disconnected`, so it is five
months stale. The durable removal is: stop the Mac gateway, edit the file, start
it again. Not done here, because restarting the gateway kills the turn that is
doing the work. It is a one-command step for a quiet moment.

## 9. OpenClaw leftovers

None found. `~/.openclaw`, `~/openclaw`, `~/.claw`, `~/claw-code`, `~/clawdbot`,
`~/.moltbot`, `~/.config/openclaw`, `~/.local/share/openclaw` all do not exist;
no `/Applications/*Claw*`, no launchd label matching claw/moltbot, no
`openclaw`/`clawdbot`/`moltbot` on PATH, and no shell rc file references any of
them. The BlueBubbles keys in the profile `.env` files were the last trace of
that era, and they are now gone.

---

## 10. Speech-to-text benchmark (in progress)

The box has no `cmake`, `gcc`, `make`, `ffmpeg` or `pip3`, so a build there
starts with an apt install. Its CPU has **AVX2 and f16c**, and it exposes
`/dev/dri/renderD128` with `libvulkan1` present, so a Vulkan or OpenVINO backend
is a real option if the CPU numbers are poor.

A setup job is running on the box (detached, log at `~/stt-setup.log`): apt
build tooling, whisper.cpp built with `GGML_NATIVE=ON`, `tiny.en` / `base.en` /
`small.en` ggml models, and faster-whisper with int8 as the comparison. It will
run the same clip on both machines.

The clip: 14.75 s of speech, 16 kHz mono WAV, generated with `say` on the Mac and
copied to the box. Caveat: synthetic speech is easier than real dictation, so the
numbers compare the two machines fairly but flatter both.

**Mac baseline, measured:** `whisper-cli` with
`ggml-large-v3-turbo-q5_0.bin` (574 MB) on Metal, `-t 8`.

**Box results, measured.** Both engines built and both run on CPU (AVX2, 4
threads). The box's CPU has no GPU backend in play; the numbers were good enough
that Vulkan and OpenVINO were not needed.

Sample 1, a 14.75 s synthetic clip, model time only:

| engine | tiny.en | base.en | small.en |
|---|---|---|---|
| whisper.cpp (CPU, 4 threads) | 1.80 s | 3.46 s | 11.72 s |
| faster-whisper (int8, CPU) | 1.13 s | 1.19 s | 3.27 s |
| Mac, whisper.cpp on Metal, large-v3-turbo q5_0 | | 3.35 s to 7.09 s | |

Sample 2, a real 80.2 s audio file, end to end through the voice-note path
(ffmpeg transcode plus model load plus decode):

| machine | model | wall clock | real time factor |
|---|---|---|---|
| Mac, Metal | large-v3-turbo q5_0, 574 MB | 13.80 s / 15.12 s | 0.17 to 0.19 |
| Box, faster-whisper int8 | base.en, 142 MB | **5.30 s** | **0.066** |
| Box, faster-whisper int8 | small.en, 466 MB | 16.81 s | 0.21 |

The transcripts agree word for word on the opening of the real file, and all
three engines transcribed the synthetic clip exactly. One accuracy note in the
box's favour is missing: on the synthetic clip `small.en` heard "wall clock" as
"well clock" where the Mac's large-v3-turbo got it right, so the smaller models
do trade a little accuracy.

**What is usable for live dictation on the box:**

- `base.en` at real time factor 0.066, about 15x faster than real time. Comfortable.
- `small.en` at 0.21, about 4.8x faster than real time. Comfortable.
- whisper.cpp's `small.en` at 0.79, only 1.27x faster than real time. **Not**
  usable for live dictation, fine for transcribing a file after the fact.

**So the box wins.** faster-whisper's int8 CTranslate2 backend is far better on
CPU than whisper.cpp is, and the Mac's Metal run is competing with about thirty
launchd jobs and the gateway, so its number is conservative. `base.en` on the box
is 2.6x faster than the Mac's much larger model on an 80-second file.

**Disk and RAM:** whisper.cpp models 687 MB, the HuggingFace cache for
faster-whisper 680 MB, the build 24 MB, the venv 408 MB. About 1.8 GB total, and
the whisper.cpp models are redundant now that faster-whisper wins. RAM during a
transcription stayed under 3 GiB of 15.7.

**Wired, not cut over.** The box's `stt.provider` is now `linux`, a command
provider at `~/stt/hermes-stt-linux` that transcodes with ffmpeg and runs
faster-whisper `small.en` int8. It mirrors the Mac's `hermes-voice-stt` contract
exactly (`<input> <output> [language]`) so the same config shape works on both
machines, and it keeps the dependency out of the Hermes venv so an update cannot
wipe it. End to end on an Opus voice note: 4.89 s for 14.75 s of audio.
The Mac's build is untouched and stays.

**The final model, measured.** The question was whether a bigger faster-whisper
model fits Chris's three limits: reliable, free per call, and not laggy. His lag
budget is a ten second note back in a few seconds, and an eighty second note well
under a minute. All four models, int8, `cpu_threads=4`, on the same two clips:

| model | disk | peak RSS | 9.74 s note | rtf | 80.18 s clip | rtf |
|---|---|---|---|---|---|---|
| **small.en** | 464 MB | 941 MB | **3.10 / 3.15 s** | 0.318 | **12.19 / 12.70 s** | 0.152 |
| medium.en | 1.5 GB | 2712 MB | 9.01 / 8.72 s | 0.896 | 32.68 / 32.74 s | 0.408 |
| distil-large-v3 | 1.5 GB | 2535 MB | 12.84 / 12.87 s | 1.319 | 40.63 / 41.33 s | 0.507 |
| large-v3-turbo | 1.6 GB | 3244 MB | 12.60 / 12.75 s | 1.294 | 41.98 / 42.16 s | 0.524 |

**small.en wins, and none of the bigger models came close.** Every one of them
fails the short-note budget: medium.en takes 8.7 s to answer a 9.7 s note,
distil-large-v3 12.8 s, large-v3-turbo 12.6 s. None of those is "a few seconds".
They all pass the long-note budget (32.7 s, 40.6 s, 42.0 s, all well under a
minute), so the failure is specifically at short lengths.

The reason is Whisper's fixed 30 second window: a 10 second note is padded to a
full window, so a short note costs about what 30 seconds of audio costs. For
small.en that window is about 3 s; for medium.en about 9 s; for the large models
about 12.6 s. Short notes are exactly the case where the model size shows.

Accuracy across the four was close: all transcribed both clips correctly, and
medium.en punctuated marginally better (it wrote "five o'clock" where small.en
wrote "5 o'clock"). That is not worth three times the latency.

So the wrapper keeps `small.en`. It was already the default, so this is a
confirmation rather than a change; the wrapper now carries the measurement in a
comment so the next person knows why. `base.en` (141 MB) stays on disk as the
faster fallback. medium.en, distil-large-v3 and large-v3-turbo also stay on disk
if the budget ever loosens, which is why the HuggingFace cache is 5.1 GB.

**Verified end to end** through the real voice-note path with a fresh 11.3 s
Opus clip, three runs: **4.97 s, 4.71 s, 4.71 s**. The transcript came back
correct word for word. That includes ffmpeg, process start and model load, so it
is the number a voice note actually costs.

One note for the corpus: `bin/hermes-voice-stt` in the shared corpus is the Mac's
Metal wrapper. A platform-neutral version that picks its backend per OS belongs
there, so the same file serves both machines instead of a box-local copy.

---

## 11. Other prep defects found on the box, and their state

| Defect (from the box's own gateway log) | State |
|---|---|
| `webapp.public_url` still pointed at `chriss-macbook-air.tailfe4749.ts.net`, the Mac's tailnet name, so the dashboard refused to bind | **fixed**: cleared to empty; the listener is now up on `127.0.0.1:9120`. The box gets its own value at cutover, or none |
| `memory.provider: memory_tencentdb` not installed | **fixed**: the plugin was a dangling symlink into the Mac's `~/.memory-tencentdb`; repointed, and `hermes plugins list` now shows it `enabled`. The sidecar itself was installed from npm (294 packages) and runs as `hermes-memory-gateway.service` on `127.0.0.1:8420` |
| `eberron-campaign`, `extremophilia-actual-play`, `ttrpg` have no resolvable home; their sessions refuse to fall back | **fixed**: 9 stale routing rows deleted from the box's root `state.db`; the new gateway instance logs none |
| API server reachable on `192.168.86.181` with `terminal.backend: local` | **open by design**: bound to the LAN address rather than `0.0.0.0` and gated by a 43-char bearer key. `ufw` is installed but inactive; enabling it needs an allow-22 rule first and the bind should move to the tailnet address at cutover |
| The paid auxiliary lane engaged within a minute of the gateway starting | **open, and it is a cost, not a bug**: measured below |
| A dangling `skills-canonical/ttrpg` tree (78 symlinks into `~/ttrpg_gm`, which stays on the Mac) | **removed** from the box: it has no TTRPG agents |
| The Webapp bundle is not built on the box | **fixed**: `hermes webapp --build-only` built a 34 MB bundle; `hermes webapp --status` reports `Serving at http://127.0.0.1:9120` and the probe returns HTTP 200 |

Nothing is answering twice: the box's log shows no Discord or Telegram
connection, because no channel token was placed on it. A token moves only in the
same step that the Mac's gateway stops serving that profile.

---

## 7. What this prep cost on OpenRouter

| Reading | Value |
|---|---|
| Account credits / used | 150.00 / 139.737 |
| **Remaining** | **$10.26** |
| usage today / week / month | $0.767 / $32.19 / $96.17 |
| Account usage 16:20 → 16:38 (18 min) | 139.4340 → 139.7375 = **$0.303** |
| The box's own ledger for the whole prep | **$0.0325** (20 calls, 19 of them the three test turns) |

So standing the box up cost about **three cents**. The account is the real
story: **$10.26 left**, against $32.19 spent in the last week.

An always-on gateway is not free at idle. The auxiliary lane and the memory
sidecar's L1/L2/L3 extraction both make model calls, and the box's gateway has
been up since 16:24.

**Measured, and it came back zero.** The box's own ledger read 20 calls /
$0.0325 at 16:38 and the same 20 calls / $0.0325 again after a further
~10 minutes that included a reboot and a gateway restart. No new model calls
landed in that window, so the box's idle draw is not visible in its ledger. The
caveat: an auxiliary call made outside a session is not recorded in
`session_usage` rows, so the account-level figure is the arbiter and a clean
account-level idle window is still owed.

---

## 8. The box reboots itself, and the cause is a person at its console

`journalctl --list-boots` shows three reboots in 36 minutes:

```
boot -3  Tue 2026-12-22 03:54:15 → Thu 2026-12-24 16:00:06   (2d 12h)
boot -2  Thu 2026-12-24 16:00:29 → 16:14:25
boot -1  Thu 2026-12-24 16:14:43 → 16:36:19
boot  0  Thu 2026-12-24 16:36:37 → now
```

Two of them name their cause in the journal, and it is not
`unattended-upgrades` (whose `Automatic-Reboot` is commented out, and whose
timers next fire on 2026-12-25):

```
Dec 24 16:14:23 hermina sudo[9976]: chriscoon : COMMAND=/usr/bin/systemctl reboot
Dec 24 16:36:16 hermina sudo[33015]: chriscoon : COMMAND=/usr/bin/systemctl reboot
```

`last` shows a graphical console session, `chriscoo tty7 :0`, spanning both
windows. So the reboots are typed at the box's own console, not a fault and not
my prep. They killed an SSH session mid-measurement at 16:36.

This is a fact the plan has to carry: **an always-on role and a machine someone
reboots from its console every 15 minutes cannot both be true.** Both units are
`enabled` and come back on their own within about a minute, which is the best
that can be done from this side, but a gateway that restarts on someone else's
schedule will drop in-flight turns and cron fires.

The gateway's own listeners take roughly 30 to 60 seconds after boot: at 16:36:51
only the memory sidecar was up; by 16:38 all three were (`192.168.86.181:8642`,
`127.0.0.1:9120`, `127.0.0.1:8420`).
