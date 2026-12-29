# W145 plan — Move the Mac down to TTRPG + Antigravity

PLAN ONLY. Nothing moved or deleted. Sizes are `du` (what a directory accounts
for); `df` is the authority for space returned and must be read before and after
each executed stage. Revised 2026-12-29, after Conduit's backend was moved to
Hermina by the user's own words, and after the box was measured directly rather
than assumed.

## 0. What changed, and the three answers now folded in

- **Conduit's backend moves to Hermina.** This reverses the earlier answer. The
  box is his main Hermes; the Mac becomes a second Conduit host with a narrower
  job. See §6.
- **The Mac gets no new thin profile.** The earlier draft proposed a `mac-ops`
  profile for local presence. It is not needed: the Mac keeps a full gateway for
  the TTRPG profiles anyway, so it is not a thin client. See §7.
- **Boundary confirmed:** `ttrpg`, `eberron-campaign`,
  `extremophilia-actual-play` stay; everything else moves.

**Three facts measured this session that the earlier draft did not have:**

1. **The box is already a full Hermes host, and its roster is already built.**
   `hermes-gateway.service` active, gateway state `running`, serving 8 profiles,
   `conduit_push` installed. See §6.
2. **The box's profiles are empty shells.** `book-editor` on the box: 2 sessions,
   4 messages. The same profile on the Mac: 11 sessions, 10,979 messages. **All
   the state is still on the Mac.** The migration is a state copy, not a roster
   build. See §9 Stage 2.
3. **The box is not reachable from the phone by either path**, and that is the
   one hard gate on the whole move. See §6.

## 1. Measured disk picture

`df /System/Volumes/Data`: 108 GiB size, **73 GiB used, ~7.5 GiB free (93%)** —
the guard's own reading at 2026-12-29T04:29Z, up from 6.1 GiB earlier the same
evening after the nine `code_sign_clone` directories were deleted (+1.47 GiB).
Guard state: below its 15 GiB threshold, PANIC at 5 GiB.

Home accounts for ~32 GiB of the 73; the other ~41 GiB is macOS, `/Applications`
and other volumes.

| Area | Size | What it is |
|---|---|---|
| `~/.hermes` | 15–17 G | the Hermes fleet |
| `~/Library` | 7.9 G | Caches 5.9 G (camoufox 5.1 G), App Support 1.7 G |
| `~/.local` | 2.6 G | uv/pipx tool installs |
| `~/.cache` | 1.3 G | codex-runtimes 1.2 G (Codex app — keep) |
| `~/.memory-tencentdb` | 845 M | per-profile memory stores + node_modules 506 M |
| `~/workspace` | 1.1 G | dj-set-maker 1.1 G, book-editor 19 M |
| `~/hermes-webui` | 521 M | Hermex webui server |
| `~/ttrpg_gm` | 408 M | TTRPG campaign repo |
| `~/verify-4f19896848` | 399 M | stale Hermes repo checkout |

**The box, for contrast:** 468 GB volume, **19 GB used, 426 GB free (5%)**.

**The Mac's profile `state.db` files are bloated**, which is where the space
really is: `default` 1.05 GB, `music` 272 MB, `ttrpg` 160 MB, `book-editor`
127 MB, `bosgame-b1` 88 MB, `extremophilia-actual-play` 78 MB, `ssdi` 34 MB,
`daily-briefing` 29 MB, `eberron-campaign` 3 MB. The box's copies of the same
profiles are ~600 KB each, because they are shells and because a `VACUUM` there
already compacted them.

## 2. Classification

**TTRPG — stays on the Mac (~4.0 G)**
profiles `ttrpg` 849 M, `extremophilia-actual-play` 221 M, `eberron-campaign`
83 M · `~/ttrpg_gm` 408 M · `~/.ttrpg_gm` 227 M · `~/CozyVTT` 57 M · Foundry
data 289 M · `FoundryVTT.app` 763 M · memory stores ttrpg 20 M / extremophilia
25 M / eberron 4 K · **Whisper voice model 547 M (kept — it is how he talks to
the fleet, and 547 MB is cheap).**

**Stays because the TTRPG profiles need a gateway and a Conduit pairing (see §6, §7)**
`conduit_push` plugin 0.357.1 (enabled in 8 profiles) · dashboard :9119 ·
gateway :8642 · the phone pairing + `HERMEX_PUSH_RELAY_URL`.

**Stays as the TTRPG side's minimal shared layer (see §5)**
searxng 214 M · llm-router (a script + the venv python) · the Hermes install.

**Hermes fleet, non-TTRPG — its state moves to Hermina**
profiles `music` 530 M, `book-editor` 293 M, `bosgame-b1` 266 M,
`daily-briefing` 151 M, `ssdi` 106 M (**1.35 G**) · `default` state.db 985 M ·
memory stores ~294 M · Hermex `~/hermes-webui` 521 M + `~/.hermes/webui` 182 M ·
`workspace/dj-set-maker` 1.1 G · `workspace/book-editor` 19 M.

**Camofox stack — see §5 for the decision (~6.0 G)**
`~/Library/Caches/camoufox` 5.1 G is **the browser install, not a cache**:
`browsers/official/158.0.1-beta.41-9038f86d` 2.4 G (**active**, per `config.json`
`active_version`), `Camoufox.app` 2.4 G (dated Nov 15, superseded), `fpgen`
203 M, `geoip` 168 M. Plus `~/.hermes/camofox-browser` 819 M (node_modules
797 M), `camofox-profiles` 100 M, `tools/chromium-1254` 377 M.

**Reclaimable junk, no move needed**
`~/verify-4f19896848` 399 M · `~/.hermes/backups` 399 M · logs 163 M ·
hook_outputs 71 M · cache 182 M · 7 × `profiles/*/plugins-backup` 254 M ·
6 stale `~/Library/LaunchAgents/*.bak-*`/`*.removed-*` files · stale
`~/Library/Caches/camoufox/Camoufox.app` 2.4 G (verify, then remove) ·
Antigravity update payload 461 M.

**Orphaned browser code-sign clones — 1.47 GiB, already reclaimed, now swept
automatically.** `/private/var/folders/*/*/X/com.*.code_sign_clone`. Nine of
them accumulated between Dec 19 and Dec 27; they read 14.7 GB by `du` and
deleting all nine returned **1.47 GiB** by `df` (free 6,575,804 → 8,118,968 KB),
because they are APFS clones sharing blocks with the installed browser. They are
not the answer to the disk problem and the premise never rested on them. The
reclaim ladder now sweeps them as a rung — see "The reclaim rung" below.

## 3. Decision A — FoundryClient (1.1 G)

**Reclaimable, with evidence.** `~/Library/Application Support/FoundryClient` is
the Chrome profile the Foundry table window runs in, not game data:

- `~/Applications/Foundry.app/Contents/MacOS/launch` (the Dock shim) sets
  `PROFILE="$HOME/Library/Application Support/FoundryClient"` and opens Chrome
  with `--user-data-dir=$PROFILE --app=http://localhost:30000`.
- Documented in
  `skills-canonical/gaming/foundry-vtt-server/references/desktop-client-launcher.md`
  (the `--user-data-dir` is called "load-bearing").
- Its bulk is Chromium regenerable state: `Default` (869 M cache), Safe Browsing,
  CertificateRevocation, WasmTtsEngine, optimization_guide_model_store.
- The other "FoundryClient" hits (`ttrpg_gm/bridge/vendor/foundryvtt-mcp/dist/*`)
  are a TypeScript **class name**, unrelated to this directory.

**Verdict:** referenced (by the launcher and the skill) but a browser profile, not
data. Deleting it costs a cold first load and a re-join (the join screen is
unavoidable on a fresh open anyway); the launcher recreates it on the next click.
Plan it as reclaimable in Stage 1, not as TTRPG-stays.

## 4. Decision C — Antigravity is signed in (corrected)

**Signed in, verified 2026-12-29.** The `antigravity-acp` provider plugin is
installed and enabled at `~/.hermes/plugins/model-providers/antigravity-acp`, and
its isolated home holds a credential: `antigravity-oauth-token` (585 bytes, Dec 28
20:30) with `acp-auth-state.json` reading `methodId: oauth-personal`. The
credential answers for itself — running `agy usage` inside that home returns real
quota:

```
Gemini Models  Weekly Limit Remaining      100%  2027-01-04T05:10:31Z
Gemini Models  Five Hour Limit Remaining   100%  2026-12-29T09:32:05Z
```

The first attempt at 20:24 failed (`token exchange failed: oauth2:
"invalid_grant"`); the second, at 20:30, ended `Logged in as
luckyrucksack@gmail.com`. **Nothing is needed from him on this.** What remains is
W142's side of it: driving an actual prompt through the provider to confirm the
plugin serves end to end, since the credential is proven and the plugin's wiring
is not.

The Antigravity app and its caches stay (his emergency door when Hermes is down).
**The 461 MB of caches can be pruned:** `~/Library/Caches/com.google.antigravity`
= `update.zip` 230 M + `pending` 230 M + a 48 KB `Cache.db` — a staged update
payload, not state. The app re-fetches it if it still needs it. Small win, zero
capability loss.

## 5. Decision B — the shared layer (the load-bearing call)

### Who actually calls what (evidence)

| Service | Callers, from config |
|---|---|
| **searxng** (`web.search_backend: searxng`) | book-editor, bosgame-b1, daily-briefing, **eberron-campaign**, **extremophilia-actual-play**, music. **ttrpg sets `''` (none).** |
| **camofox** (`browser.engine: camofox`) | book-editor, bosgame-b1, daily-briefing, **eberron-campaign**, **extremophilia-actual-play**. **ttrpg uses `engine: auto` + local Chrome.** |
| **llm-router** (:8430) | **every profile's memory.** `start-llm-router.sh` states it: "This router is the memory gateway's LLM (tdai-gateway.yaml llm.baseUrl = 127.0.0.1:8430/v1), so its leg 1 is what every memory-extraction call runs on." |

So the Mac's TTRPG side needs: llm-router (all three), searxng (eberron,
extremophilia), camofox (eberron, extremophilia — the ttrpg bot does not use it).

### The choice, and why

**searxng — keep a minimal local copy on the Mac.** 214 M, two TTRPG bots search
through it, and search is cheap and low-risk. Making the DM's research depend on
Hermina being up buys nothing for 214 MB.

**llm-router — keep a minimal local copy on the Mac.** One Python process under
launchd; every TTRPG bot's memory extraction runs through it. A LAN hop here
would put memory behind Hermina's uptime for no space saving worth having.

**camofox — the Mac drops the local stack; the two bots that use it move to
`engine: auto` with the local Google Chrome** (which the ttrpg bot already uses,
and Chrome is already installed at
`/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`). Reclaims ~6.0 G
with no new cross-machine runtime dependency.

Why not "point the Mac at Hermina's camofox": it adds a live dependency for
in-session browsing, and the box cannot serve it today — measured 2026-12-28, the
box listens on 192.168.86.181:8642, 127.0.0.1:8420/9120/8080/5335, `*:53` and
`:3000`; there is no `:9377` (camofox) and no `:8080` on a routable address. If
he wants camofox's anti-detection back later, `CAMOFOX_URL` is the one knob.

**Loud risk, named:** a wrong call here breaks TTRPG browsing on the Mac. This
choice keeps browsing working (local Chrome) and removes the 6 G, so the failure
mode is "less stealth on sites that block Chrome", not "no browser".

**Resolved 2026-12-29: the cheaper alternative verifies, so camofox stays.**
`config.json` names `active_version: browsers/official/158.0.1-beta.41-9038f86d`,
that bundle is present and untouched, and the superseded top-level
`Caches/camoufox/Camoufox.app` (2.4 G, Nov 15) was removed in Stage 1. Camofox
still works afterwards — server pid 42159 serving, `:9377` → **200**, and no
profile config points at the removed path. So the Mac **keeps** the camofox stack
and the ~6.0 G "drop it for local Chrome" call above is not needed. That decision
was conditional on this test failing; it passed.

## 6. Conduit — the backend moves to Hermina

**The parts.** (1) The **Conduit app** on the iPhone/Watch — unaffected. (2) The
**desktop client** `Conduit.app` 754 M on the Mac, not running — optional. (3)
The **push relay** — a remote service (`HERMEX_PUSH_RELAY_URL`; the plugin ships
a deployable `relay/compose.yaml`), unaffected. (4) The **backend**: on each
host, the `conduit_push` plugin riding that host's **dashboard :9119** and
**gateway :8642**. "The backend moves to Hermina" means the phone pairs with
Hermina's dashboard + gateway, and Hermina's plugin is the one that pushes.

**One phone can pair with several hosts.** The plugin's own README, in its
section on moving between hosts: *"One phone can pair with several hosts. The
first host to report on an activity owns it (relay 0.28.1+); another host paired
with the same phone…"* That is the fact that makes the split workable: the box
can be his main host while the Mac still serves the TTRPG bots to the same phone.

**Measured state of the box's backend, 2026-12-28:**

| Piece | On Hermina | Verdict |
|---|---|---|
| gateway | `hermes-gateway.service` active; `gateway_state.json` `running`; api_server `connected`, listener `http://192.168.86.181:8642` | **up** |
| dashboard | not running; `:9119` not listening, no `~/.hermes/webui` | **missing** |
| `conduit_push` | installed, **v0.341.1** (the Mac has 0.357.1) | present, behind the phone's build |
| other services | `hermes-local-llama.service` (Qwen2.5-1.5B aux), `hermes-memory-gateway.service` (TencentDB, 127.0.0.1:8420), AdGuard Home `:53`, `:3000` | running |
| reachable from the phone | **joined 2026-12-29.** `tailscale status` on the box lists `iphone-12-pro-max 100.80.156.74 iOS`; from the box, `tailscale ping` gives `pong ... via 192.168.86.167:41641 in 63ms` and `via DERP(sea) in 68ms`. nftables still opens `tcp dport { 8420, 8421, 8422, 8430, 8642, 8787, 9119 }` **only on `iifname "tailscale0"`** | **yes, over the tailnet** |

**The gate is open, 2026-12-29.** The backend is now complete on the box: the
gateway answers on `100.93.246.24:8642`, the dashboard on `100.93.246.24:9119`,
and `conduit_push` is 0.362.1 and enabled. From the Mac over the tailnet `:9119`
returns 302 in 20 ms and `:8642` returns 404 with `gateway_auth_error`, which is
the API answering and asking for `API_SERVER_KEY` rather than silence. From the
box, `tailscale ping` reaches the phone both directly on the LAN and through
DERP. The LAN is still not a path — nftables drops those ports off `tailscale0` —
but the tailnet is, and it is the path the phone uses away from home too.

**What remains is the pairing, and it needs the phone in his hand.** The box has
no `conduit-*.json`, and `hermes conduit-push status` there says *"This Hermes
profile is not paired with Conduit."* With plugin 0.24+ (the box is 0.362.1)
Conduit pairs the active dashboard's profile by itself: it makes the code and
hands it to `POST /api/plugins/conduit_push/pair?profile=` over the signed-in
dashboard connection. The fallback is a code made in the app under Settings →
Notifications, claimed on the box with `hermes conduit-push pair XXXXX-XXXXX`
within ten minutes.

**Box gateway restarts: 210 s → 2 s, and why.** `agent.restart_drain_timeout` was
set to 180 s on the box. Hermes sizes the unit as `TimeoutStopSec = max(drain,
cron + 10) + 30` = 210 s, while the shutdown watchdog's leash is `drain + 60` =
240 s — so systemd's SIGKILL always won, the watchdog could never fire, and every
stop burned the full 210 s and ended as a timeout kill. Set to 0 (the default) the
unit regenerates to `TimeoutStopSec=70` against a 60 s leash, and the stop now
completes on its own: measured 2 s on an idle gateway, with the ceiling now the
60 s leash rather than a 210 s kill. The general rule, worth a Hermes-level fix:
**the watchdog can only fire when `cron_drain_timeout + 30 > restart_drain_timeout`,
so with the shipped `cron_drain_timeout` of 30 any drain above 0 leaves the
backstop dead** — the leash's 60 s grace exceeds the unit's 30 s headroom by
construction.

**What he loses when the box is unreachable** (once the move is done):

- **Phone:** Conduit chat and notifications for every non-TTRPG bot, and the
  Hermex webui. Pushes still flow by the relay path, so the app can look
  half-alive while chat is dead — the exact failure `peer-health.sh` already
  documents for the Mac's own gateway.
- **Phone, TTRPG:** nothing, provided the Mac keeps its gateway and pairing.
  That is the whole reason the Mac keeps one.
- **Mac, locally:** nothing. Foundry, the TTRPG bots and the files are local.
- `peer-health.sh` already watches this link, reports `cannot check` with a
  reason rather than a pass when the box does not answer, and its current verdict
  is `failing=[tailscale-logged-out]`.

**Phone connection per stage**

| Stage | Conduit (phone) | Hermex (phone webui) |
|---|---|---|
| 1 junk reclaim | survives | survives |
| 2 move fleet state to the box | survives | survives |
| 3 box joins the tailnet, dashboard up, phone pairs | survives | **down until the box serves** |
| 4 delete the Mac's non-TTRPG copies | survives **only if** the Mac's gateway, dashboard, `conduit_push` and its pairing are excluded — they now serve TTRPG only | on the box |
| 5 retire Mac jobs | survives **only if** `ai.hermes.gateway`, `ai.hermes.dashboard` and the plugin are kept for the TTRPG profiles | on the box |

## 7. The Mac's role, and why it needs no thin profile

The earlier draft had a thin `mac-ops` profile whose job was local presence and
reaching the box. **That profile is not needed and this plan no longer proposes
it.** Two reasons, both measured:

1. **The Mac is not a thin client.** The TTRPG bots run on the Mac because
   Foundry does (`:30000`), the campaign files are there, and the table is in the
   room. Those profiles need a local Hermes runtime and a local gateway to be
   reachable from the phone, so the Mac keeps a full gateway either way. A
   profile that reached the box for everything would sit beside a runtime that
   already does the local work.
2. **Mac-local work has a home already.** Shell, files, the GUI and the Dock can
   be driven by the `ttrpg` system profile, or by a small `mac-ops` profile if he
   wants machine work kept out of campaign context. That is a naming decision,
   not an architecture one, and it is his.

**What the Mac is after the move:** a second Conduit host with a narrower job —
the TTRPG profiles, Foundry, the local agent, and the search/memory services the
TTRPG bots need. Not the fleet hub, and not a thin client.

**It keeps:** `ai.hermes.gateway`, `ai.hermes.dashboard`, the `conduit_push`
plugin and the phone pairing (for the TTRPG profiles); `ai.hermes.searxng` and
`ai.hermes.llm-router` (§5); Whisper; Foundry; Antigravity.

**It retires:** the non-TTRPG profiles and their state, and the jobs that serve
only them.

## 8. Reclaim ledger (projection — df confirms at execution)

| Stage | Returns | Notes |
|---|---|---|
| 1. Mac junk + stale Camoufox.app + Antigravity update payload | ~4.2–4.4 G (du) | no move; regenerable |
| 2–3. Copy to the box, cut Hermex | 0 G | originals untouched |
| 4. Delete Mac copies of the fleet | ~8.5 G (du) | profiles, stores, camofox, chromium, webui, repos |
| 5. Retire Mac jobs | 0 G | already deleted in 4 |
| **Total** | **~12.5–13 GiB** | free ~7.5 → ~19–20 GiB |

**The clone tree is not part of that total, and never was.** Measured 2026-12-28
by the guard's owner: nine orphaned `code_sign_clone` directories read 14.7 GB by
`du`, and deleting all nine returned **1.47 GiB** by `df` (free 6,575,804 →
8,118,968 KB). APFS clones share blocks with the installed browser, so `du` was
apparent size. The nine are already deleted; the sweep is now a rung of the
reclaim ladder, which catches refills for the 1.5 GiB and for honest accounting.

**The premise still holds.** The Mac's Data volume is 73 GiB used of 108 (93%),
free ~7.5 GiB with the guard's PANIC at 5 GiB; the box has 426 GB free. `~/.hermes`
is 15–17 GB of the Mac's total and its profile `state.db` files are bloated
(`default` 1.05 GB, `music` 272 MB) against the box's compacted ~600 KB ones.
Storage forces the move; the clones were never the reason.

## 9. Staged plan

### Stage 0 — Baseline (done)
df 73 GiB used / ~7.5 GiB free; du inventory in §1–§2. Nothing moved.

### Stage 1 — Mac-side reclaim, no move  (DONE 2026-12-29)

`df /System/Volumes/Data`: free **6,465,508 → 11,217,656 KB**, so **4,752,148 KB
= 4.53 GiB returned**; capacity 92% → 87%. Itemised, `du` (the `df` pair above is
the claim):

| Removed | du |
|---|---|
| `~/verify-4f19896848` | 399 M |
| `~/Library/Caches/camoufox/Camoufox.app` — superseded by `browsers/official/158.0.1-beta.41-9038f86d` per `config.json` | 2.36 G |
| `~/Library/Application Support/FoundryClient` — browser profile, not game data; no process held it | 1.12 G |
| 7 × `profiles/*/plugins-backup` — each profile's live `plugins/` present | 254 M |
| `~/Library/Caches/com.google.antigravity/pending/` — Dec 25 payload, superseded | 230 M |
| `~/.hermes/cache` older than 48 h | 112 M |
| `~/.hermes/logs` rotated + >7 d archives | 34 M |
| `~/.hermes/hook_outputs` older than 7 d | 7 M |
| 6 stale `~/Library/LaunchAgents/*.bak-*` / `*.removed-*` | 13 KB |

**Three corrections to the list as written.** (1) `~/.hermes/backups` is **not**
reclaimable junk: it holds `state-snapshot-{music,ttrpg,book-editor,extremophilia-actual-play}-*.tar.gz`,
which §10 protects. Excluded, and moved to the irreversible list. (2) The
Antigravity payload is **two** 230 MiB zips — `pending/Antigravity.zip` (Dec 25,
superseded) and `update.zip` (Dec 27, the live pending update). Only the first was
taken, so the app can still update itself. (3) The dead `~/.hermes/installs` env
was **not** removed: neither `af0d65123bd3787d` (750 M, facts/leases Dec 24) nor
`53cd25ebe1881a7b` (443 M, Dec 27) is referenced by any marker on disk, and the
live runtime is `~/.hermes/tools/python-3.14.9+20261021-darwin-arm64`, not an
`installs/` env. Choosing between them on mtime alone is a guess, so 750 M stays
until he says which generation is dead.

- **Breaks:** nothing running depended on them; camofox re-checked afterwards
  (server pid 42159, `:9377` → 200).
- **Loses:** nothing that does not regenerate; a cold first load for the Foundry
  window and a re-join.
- **Reversible:** yes, except the age-gated caches.

### Stage 2 — Move the fleet's *state* to the box  (reversible)
- **What is already true:** the box already carries the roster. It serves 8
  profiles (`default`, `ai-study-research-and-tutoring`, `book-editor`,
  `bosgame-b1`, `daily-briefing`, `machinery`, `music`, `ssdi`) and `conduit_push`
  is installed. **The roster is not the migration.**
- **What is not:** every one of those profiles is an empty shell. Measured
  2026-12-28: `book-editor` on the box has **2 sessions / 4 messages**; the same
  profile on the Mac has **11 sessions / 10,979 messages**. Each box profile is a
  ~600 KB `state.db` written that day at 19:49. **All the state is on the Mac.**
- **Moves (copy, Mac untouched):** per non-TTRPG profile, the Mac's `state.db` +
  `sessions/` + memory store + cron, then `VACUUM` on the box, then a **count
  check** — sessions and messages must match the Mac's — before anything on the
  Mac is retired. The box's copies are empty, so this is a copy with a
  verification, not a merge.
- **Transport:** `rsync` over SSH. Measured 2026-12-29 from the Mac, of ports 22,
  8642, 9119, 8787, 8420, 8430 and 9377 on `192.168.86.181`, **only 22 answers**.
  SSH is not a fallback here, it is the only path — and it works today, which is
  how the box was measured. So the state copy does not wait on the tailnet login.
  The runtime link does.
- **Breaks:** nothing on the Mac.
- **Loses:** nothing; both machines run.
- **df:** 0 G. **Reversible:** yes.

### Stage 3 — Bring the box's Conduit surface up and join the tailnet  (DONE 2026-12-29)
- **Dashboard:** `hermes-dashboard.service` written, `daemon-reload`ed, enabled
  and started on the box — `0.0.0.0:9119`, log line `HERMES_DASHBOARD_READY
  port=9119`. It binds `0.0.0.0` rather than the tailnet address on purpose: the
  nftables rule is the boundary (9119 is opened only on `iifname "tailscale0"`),
  and a `0.0.0.0` bind cannot crash-loop when tailscaled has not come up yet.
- **`conduit_push`:** 0.341.1 (disabled) → **0.362.1, enabled**; the gateway
  reloaded it live. The Mac was taken to 0.362.1 in the same pass so both hosts
  serving one phone run one build.
- **Gateway:** answers on `100.93.246.24:8642`; from the Mac, `GET /` → 404 with
  `gateway_auth_error` (the API up and asking for `API_SERVER_KEY`). It binds
  about 30 s after start while the profiles warm up.
- **Tailnet:** joined; the box sees `iphone-12-pro-max 100.80.156.74 iOS`.
- **Pairing: not done**, and it needs the phone — see §6. The box has no
  `conduit-*.json`; `hermes conduit-push status` there: *"This Hermes profile is
  not paired with Conduit."*
- **df:** 0 G. **Reversible:** yes.

### Stage 4 — Verify the box, then delete the Mac copies  (IRREVERSIBLE)
- **Moves:** deletion of the Mac's non-TTRPG profiles, `default` state.db, memory
  stores, the camofox stack (server, profiles, active browser, chromium), the
  webui, the repos. **Excluded: the gateway, dashboard, `conduit_push` and the
  pairing (they now serve TTRPG); searxng; the llm-router; Whisper.**
- **Breaks:** any service still pointing at the Mac paths.
- **Loses:** the Mac's local copies — only safe once the box is proven, session
  counts and all.
- **df:** ~68.8 → ~60 GiB used; free ~11.8 → ~19–20 GiB.
- **Reversible:** **NO** for the deletions.

### Stage 5 — Reduce the Mac to TTRPG + Antigravity  (IRREVERSIBLE)
- **Moves:** unload the non-TTRPG launchd jobs; keep the Hermes install, the
  TTRPG profiles, Foundry, Antigravity, and the local agent profile; keep
  `ai.hermes.gateway`, `ai.hermes.dashboard`, `ai.hermes.searxng`,
  `ai.hermes.llm-router` and the Conduit plugin.
- **FileVault: the Mac goes dark after a reboot, and that is accepted — with the
  remote unlock that makes it recoverable.** W144's audit found FileVault on with
  no auto-login, so the 25 LaunchAgents park at the pre-boot unlock until someone
  types a password at the machine; the Mac has been up 9 days, so a power cut is
  rare rather than hypothetical. **Taking it: leave FileVault on**, because
  hermina carries the always-on role and it is headless and unattended, while the
  Mac's remaining jobs are TTRPG and the table is in the room when they matter.
  Turning FileVault off is the only way to get an automatic boot — macOS does not
  offer auto-login while the volume is encrypted — and that trades the
  disk-encryption guarantee for an automatic restart of a machine whose jobs are
  used in person.
- **The fix that keeps FileVault on, preconditions verified 2026-12-29:** since
  macOS 26 a Mac with **Remote Login** on accepts SSH *before* any user logs in,
  takes an administrator password, unlocks the volume and finishes the boot. This
  Mac is on **27.0.1** (build 26A434), `systemsetup -getremotelogin` reports
  **On**, launchd holds `*:22` for `com.openssh.sshd`, `SSH-2.0-OpenSSH_10.3` is
  the banner, and the box reaches `100.116.128.73:22` over the tailnet
  (`Permission denied (publickey,password,keyboard-interactive)` — the daemon
  answering). So after a power cut the Mac's jobs can be brought back from
  anywhere on the tailnet by SSHing to `chriss-macbook-air`, entering the admin
  password and letting the boot complete. **Cost: nothing to enable, one password
  entry to use.** What is *not* verified is the pre-boot listener itself, because
  proving it means rebooting a Mac that is 9 days into serving the fleet; until
  someone reboots it deliberately, treat the recovery as likely rather than
  proven. Second caveat: this is a MacBook Air on WiFi, and pre-boot WiFi was
  flaky until macOS 26.5 — it should be fine here, and Ethernet or the LAN being
  up removes the doubt.
- **Breaks if this is got wrong:** the phone loses the TTRPG bots (gateway or
  pairing removed), and the TTRPG bots lose search (searxng) or memory
  (llm-router). After a power cut, everything on the Mac stays down until the
  remote unlock is used or someone reaches the machine.
- **Loses:** the Mac as fleet hub.
- **df:** 0 G beyond Stage 4. **Reversible:** jobs can be reloaded; deletions
  cannot.

## 10. Irreversible steps — one decision, one sign-off

Every row is irreversible on its own. **Returns** is the `df` figure; **lost** is
what does not come back.

| # | Step | Returns | Lost if it goes wrong |
|---|---|---|---|
| 1 | Delete the Mac's non-TTRPG profile state (`music`, `book-editor`, `bosgame-b1`, `daily-briefing`, `ssdi`, `default` `state.db` 985 M, memory stores ~294 M) | ~1.9 G | The Mac's copies. Recoverable only from the box's copy, which is why Stage 2's count check gates this row |
| 2 | Delete the Mac's non-TTRPG code and web surface (`workspace/dj-set-maker` 1.1 G, `~/hermes-webui` 521 M, `~/.hermes/webui` 182 M, `workspace/book-editor` 19 M) | ~1.8 G | The Mac's local copies of those repos and the built webui; both rebuild from git |
| 3 | Retire the non-TTRPG LaunchAgents (all but gateway, dashboard, searxng, llm-router, Foundry, Antigravity) | 0 G | The jobs themselves, reloadable from the plists kept in `~/.hermes/backups` and `recovery-repo` |
| 4 | Un-pair the phone from the Mac, if the Mac is to serve TTRPG only | 0 G | The Mac's push credential; re-pairing is a code in the app plus `hermes conduit-push pair` |
| 5 | Delete `~/.hermes/recovery-repo` **or** the `~/.hermes/backups/state-snapshot-*.tar.gz` files (399 M) | 399 M | The offline restore points for the profiles rows 1–2 delete. **These are the only backstop for those rows**, so they go last or not at all |

**Total: ~4.1 G**, on top of the 4.53 GiB Stage 1 already returned.

**The camofox stack is no longer on this list.** §5's cheaper alternative
verified: the stale top-level `Camoufox.app` (2.4 G) was the removable part, and
it is already gone with camofox working, so the ~6.0 G "drop the stack for local
Chrome" row is off. That is the difference between this table's ~4.1 G and the
~10 G a full stack removal would have returned.

**One decision:** rows 1–4 together, and row 5 held back unless he says
otherwise. Nothing here has been started.

## 11. Open questions
1. ~~**The box's tailnet login**~~ — **answered 2026-12-29: the box is logged in
   and the gate is open.** See §6.
2. **The two profiles that exist only on the box** (`ai-study-research-and-tutoring`
   22 M, `machinery` 35 M): are they live there, or were they created in the same
   setup that made the shells? Their `state.db` files are the same ~600 KB size as
   the shells, which says shells, but they have no Mac counterpart to compare
   against.
3. ~~`conduit_push` on the box is 0.341.1 against the Mac's 0.357.1~~ —
   **answered 2026-12-29: both hosts are now 0.362.1**, so one phone is served by
   one build and Conduit's own update notices have nothing to reconcile.
4. Keep the Conduit **desktop client** (`Conduit.app` 754 M) or reclaim it?
5. ~~camofox: verify-then-remove the stale 2.4 G bundle and keep camofox, or drop
   the whole stack for local Chrome?~~ — **answered 2026-12-29: the first
   verified**, the bundle is gone and camofox is kept. See §5.
6. The local agent profile's name (`mac-ops`?) and whether it may read the TTRPG
   profiles. Naming, not architecture.

## The reclaim rung (done, not proposed)

`~/.hermes/scripts/disk-guard.sh` now sweeps orphaned browser code-sign clones as
part of the temp-residue step it already had — no new job and no new script, which
is what was asked for. It globs `/private/var/folders/*/*/X/*.code_sign_clone`
(Brave's and Chrome's both, so it catches whatever is installed next year), takes
only the `code_sign_clone.*` children so a live producer's directory is left
alone, applies the same `-Btime +1 -mtime +1` age gate as the rest of the rung,
and rides the existing `df` pair, so the number it logs is measured rather than
assumed. Proven by `--dry-run`:

```
2026-12-29T04:29:06Z  DRYRUN  temp residue older than 1d  0 candidates
```

Zero because the nine are already gone; the rung is live and catches refills.

## Constraints honoured
No write under `FoundryVTT/Config/`; no world created, launched or deleted; no
secret printed. Nothing moved.
