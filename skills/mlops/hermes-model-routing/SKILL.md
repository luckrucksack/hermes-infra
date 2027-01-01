---
name: hermes-model-routing
description: "Use when choosing or changing which model serves a task."
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [mlops, hermes, model, routing]
---

# Hermes Model Routing

## When to Use

Use when choosing or changing which model serves a task.

Governs how to pick and set models for Hermes's two-tier system. For CLI/config syntax the bundled
`hermes-agent` skill and https://hermes-agent.nousresearch.com/docs stay authoritative; this skill
carries the *selection methodology*, the user's standing constraints, and the fleet's declared rail.
Depth lives in `references/` read the one the task needs rather than recalling it.

## Routing policy

The built rail is the generated block at the end of this page, rendered from `~/.hermes/config.yaml`
on every rebuild. The config is the only place a model id belongs; this page states policy only.

- **The primary stays put.** He chose the September build and reverted a switch to the newer slug:
  "Not the fucking newest one. Who gave anyone permission to run the newest one?" A question about
  the model is not an instruction to change it, and a working fleet's model is never changed unasked.
- **At most one leg per provider in a chain.** A provider standing behind itself is one outage
  counted twice. `fleet-check --only rail` enforces the sanctioned provider set and this rule
  against `~/.hermes/aux-rail-policy.json`.
- **Two tiers:** the main turn and the auxiliary slots. Each slot takes `{provider, model}`, and
  `auxiliary.<slot>.fallback_chain` is a third surface. Free-tier batch work is off-agent, never a
  recurring aux slot.
- **Gemini is out of the chat chain** as a primary; it remains a sanctioned fallback leg, and its
  key still serves memory embeddings (`gemini-embedding-001`). The AI Pro credit path is in
  `references/gemini-ai-pro-credits.md` if it is ever wanted back.
- **Superseded rules, kept because the reason matters.** The 2026-12-14 constitution put the aux
  slots on `openrouter` / `z-ai/glm-5.3-flash` with NVIDIA and Nous as fallback-only legs. The
  2026-12-17 correction collapsed the fleet to one model and one leg on the primary's provider,
  which left no leg OpenRouter could not take down with it and cost twenty minutes of silence. GLM,
  the NVIDIA Nemotron 3 Ultra leg, the dead direct-DeepSeek leg and the Gemini aux primaries are
  all out of every chain now.

## Apply changes with the CLI, never by hand

`hermes config set` is the only writer. Never hand-edit or `patch` a Hermes config file: the
`patch`/`write_file` tools refuse any path under a Hermes home ("Agent cannot modify
security-sensitive configuration"), and the CLI preserves comments and key order. Dotted paths reach
leaf keys and list items:

```bash
hermes config set model.provider openrouter
hermes config set model.default deepseek/deepseek-v4.1-flash      # or auxiliary.vision.model ...
hermes config set model.aliases.v4.1-flash-1017 deepseek/deepseek-v4.1-flash-1017
hermes config set fallback_providers.0.provider nvidia            # list index in the path
hermes -p <profile> config set model.default <id>                 # identical, per profile
```

`hermes model`, `hermes fallback add` and `hermes setup` are interactive pickers, unusable inside
an agent run. Confirm each profile with `hermes config get model` (resolved, post-merge) and the
chain with `hermes fallback list`, then prove it serves traffic with a real one-shot: a config read
proves nothing (see the identity pitfall below).

## Selection methodology (user-corrected: follow this order)

Do NOT bucket tasks by cost first; the user rejected cost-minimization framing.

1. Capability floor: what does the task minimally need? (vision needs image input;
   background_review needs strong reasoning).
2. Value per task: where does extra quality actually pay off? Titles and compression are
   low-stakes; review and decomposition feed downstream work quality.
3. Cost last: among models that clear the capability bar at adequate quality, pick the cheaper
   one. Present the total-cost impact of the whole assignment, not per-task penny-pinching.

Present recommendations as prose plus compact per-item bullet blocks. Never tables, iPhone
overflow is a standing user pet peeve, enforced session-wide.

## Standing user constraints

- **No closed-source American models** for routine work (no OpenAI/Anthropic/Google closed tiers).
  Prefer Chinese LLMs on cost-effectiveness.
- For a **one-off reasoning task** (complex analysis, architecture, research synthesis) frontier
  firepower is allowed: `moonshotai/kimi-k3` (open-weight, 1M ctx, ~$3/$15 per M via OpenRouter).
  Never on a recurring background aux slot: see the cost pitfall.
- **Vision: quality trumps price.** Screen-parse accuracy is what the user notices.
- **Verify model facts against the provider's live catalog** (`GET /api/v1/models` with the key),
  never from training memory. `model_not_found` means the KEY is valid and the SLUG is stale,
  re-probe and pick a live id (Groq's `llama-3.3-70b-versatile` died while 11 current models stayed
  on the same key). When the task needs tools, send one request with a `tools:` array too: plain-text
  success does not prove tool calling.
- **Version disambiguation:** when slugs look alike (`deepseek/deepseek-v4-flash` vs
  `deepseek/deepseek-v4.1-flash`), read the provider's **Released** date for each (Apr 24 vs
  Sep 10, 2026) to confirm which snapshot the slug resolves to.

## Reasoning-effort (thinking) level: dial it by verification cost

Effort is a separate axis from *which* model serves a task. Dial it by **how expensive verification
is**, not by how important the task feels.

- **Verifiable-by-looking work → the default tier is already right.** Broad
  filesystem/config/inventory sweeps are dozens of cheap independent probes, each checkable against
  reality. Extra deliberation changes no decision, and scratchpad tokens are output tokens: the top
  tier buys latency and bill, not accuracy.
- **Single-shot, unverifiable reasoning → raise it.** Tangled multi-constraint design, architecture
  calls, long-form analysis, hidden coupling: when reasoning is the only oracle, spend on it.
- This user's default: high for agentic/tool work; xhigh only for the single-shot cases above.
  He lowers the knob himself when work feels over-deliberated, don't talk it back up without a
  reason tied to this rule.
- **`ultra` is a Hermes-internal tier, not a wire level: it clamps to `max`** (`ultra` is refused
  by every wire; `agent/reasoning_effort.py` says so). Measured on 1017 across 439 calls: no step
  change in reasoning tokens at the switch, and the apparent gap tracked context size. When the user
  wants "more reasoning", the honest levers are context budget, task decomposition, or a different
  model.
- **A session's effort level lives in `sessions.model_config`, not config.yaml.** The composer's
  per-session (model, reasoning, service_tier) pick is deliberately never written to config, and each
  session row stamps the level in force at creation, so one chat alternates ultra/high stamps while
  config.yaml reads `high` throughout. Diagnose "did my reasoning change stick?" from
  `sessions.model_config` and the price/token ledger, never from the config file alone.

## Vision model selection

The pick lives in `auxiliary.vision`; Hermes uses it for screen captures, `vision_analyze` and
browser screenshots, so accuracy on GUI/desktop content is the metric. Re-pull the catalog before
recommending, vision models churn fast. Landscape and comparisons:
`references/vision-model-research.md`; the consolidation option and its caveats:
`references/august-2026-model-landscape.md`.

## Moving between pipes for the same model version

"Switch to <provider>" from this user is usually about **funding runway**, not unit price. Settle
both questions before reporting a switch as a saving:

1. **What is left in each pool.** `scripts/token-audit.sh` prints the native DeepSeek balance, the
   OpenRouter key's `limit_remaining` / `usage_monthly`, and the last-N-hours burn from agent.log.
   Bare endpoints: `GET https://api.deepseek.com/user/balance`,
   `GET https://openrouter.ai/api/v1/key`.
2. **Same version, same hour.** Native DeepSeek is time-tiered (off-peak is half of peak; peak is
   01:00–04:00 and 06:00–10:00 UTC, weekdays). OpenRouter's DeepSeek SKUs are flat and sit at about
   native's *peak* rate, so a same-version native→OpenRouter move costs ~2x off-peak and saves
   nothing at peak. It relocates spend onto a funded pool. Report runway, not "cheaper".
3. **Check the cap, not just the balance.** An OpenRouter key can carry a hard monthly spend limit
   (`limit` + `limit_reset`/`resets_at`). Landing on a key whose cap is below the monthly burn moves
   the wall from mid-week to mid-month, state the reset date.
4. Name cheaper same-family levers instead of silently downgrading: older/aliased Flash
   snapshots, `~deepseek/<family>-latest` router aliases, as an explicit quality-for-cost trade
   with a live A/B.

Leave the fallback chain pointing at the **other** pipe: after a native→OpenRouter move set
`fallback_providers.0` back to the native id, and vice versa. A fallback that duplicates the new
primary buys nothing.

## Pitfalls

- **Profile model config: mirror the working main-profile block verbatim: read it, don't recall
  it.** A profile config with a bare model id and no provider may lack provider/alias resolution.
  Copy the live `model:` block's *shape* (`default`, `provider`, an `aliases:` map), substituting
  current ids, and never leave a stale pair behind after a provider move. A profile may carry **no**
  `model:` block at all, then it inherits the main one and `hermes -p <p> config show` echoes the
  main block; setting the keys is a deliberate per-profile pin, not a fix. Back up next to the file
  (`cp config.yaml config.yaml.bak-<date>-<change>`), apply with `hermes config set`, then state the
  two caveats (running process restarts; existing sessions keep their pin).
- **Never dump the OpenRouter key into scratch files.** Read it from `~/.hermes/.env` at runtime.
- Config edits are live for auxiliary routes; a running session's main model is not.
  `_load_config_impl` keys its cache on a stat signature of config.yaml, so a write invalidates it
  in-process and `auxiliary.*` changes (including `fallback_chain`) take effect on the next task
  call. What does NOT move: a live session's own `model`/`model_provider` pin and the gateway's
  per-turn main-model resolution. Say which one you changed before claiming "restart needed".
- **`.env` overrides CLI and process env.** `OPENROUTER_API_KEY=<bogus> hermes -z …` still answered
  from OpenRouter. Simulating a dead provider needs a config change, not an env prefix.
- **Auxiliary keys must match Hermes's expected names exactly**; a typo silently falls back to the
  main model.
- **A model can be pinned in session state where no config file shows it.** `state.db` →
  `sessions.model` is passed as `session_model` by the desktop/web API
  (`gateway/platforms/api_server.py:2811`) whenever the client sends no explicit model, so every
  resumed turn keeps the old model while config.yaml reads the new one; `model_config` carries the
  same pin in three more shapes. Run `~/.hermes/scripts/models/check-model-retired.sh <fragment>` instead of
  grepping configs, it walks the nine configs, fleet.yaml, scripts, sessions.model and
  `model_config`, webui model caches and the live router chain, fails on any LIVE hit, and prints the ledger and backups as HISTORY it never fails on. A first real run found 26 sessions still pinned to a model banned weeks earlier, so run it after every model change. It reads EVERY profile's `state.db` as well as the root one (profile pins were invisible to it before 2026-12-17, the ttrpg pin lived there). It sorts hits three ways: LIVE (config primary, script code, session pin, router leg 0) fails; DECLARED (only in `fallback_providers`, `auxiliary.<slot>.fallback_chain`, `fleet.yaml` `profiles.<p>.model.chain`, or router legs beyond leg 0, with a provider listed in `aux-rail-policy.json` `fallback_legs`) is reported and never fails; an unreadable policy allows nothing. `session_model_usage` is the billing ledger, read it to prove a turn's model, never rewrite it; it also shows a fallback leg being *called* for a session whose pin is fine.
- **The LLM router on :8430 is the memory gateway's model**, so it is in the fleet's path whether or
  not the bots call it (`tdai-gateway.yaml` → `llm.baseUrl: http://127.0.0.1:8430/v1`; leg 1 of
  `LLM_ROUTER_CHAIN` serves every memory write). A fleet-wide "all bots on X" switch must include it
  unless the router is proven dead. Edit `start-llm-router.sh` (launchd caches env in the plist),
  `launchctl kickstart -k gui/$(id -u)/com.hermes.llm-router`, then read `/health` and send one real
  request to see `model_served`.
- Model identity is verifiable: verify a switch with a real call, not a config read.
  `hermes -p <profile> -z "Reply with exactly the two characters: OK" --usage-file /tmp/u.json`
  reports  `provider`, `model`, `completed`, `api_calls` and `estimated_cost_usd`. **A full-turn probe must
  fail on `finish=length`**, require `finish_reason == "tool_calls"`, at least one offered tool
  name, and arguments that parse as JSON. A probe that checks only HTTP 200 and a big prompt passes a
  response that answered nothing and called no tool, which is the same defect as a health check that
  tests less than the workload. The provider field
  names whichever pipe actually served it. The WebUI picker, the running session and the gateway
  process each hold their own resolution, so none stands in for the receipt. Do not let the user
  believe a switch happened when it didn't, that caused a critical trust failure in July 2026.
- **A failed provider auth probe falls back silently.** Hermes answers from `fallback_providers`
  without saying so: the reply looks normal, the receipt names the *fallback* provider, and the only
  trace is `~/.hermes/logs/errors.log` (`Primary provider auth failed`). A plugin whose launch ladder
  pins an absolute launcher path has no PATH fallback, so deleting that file demotes the provider with
  no error anywhere else. Read the receipt's `provider` field and grep errors.log before calling a
  provider functional, and retract any earlier reading that named a different provider than the one
  requested: that was the fallback answering.
- **A config switch does not move conversations that already exist.** Every session row stores its
  own pin (WebUI sidecars at `~/.hermes/webui/sessions/<id>.json`; the same fields on `state.db`),
  and a resumed chat restores it. Say this plainly when the request is "switch it for everything",
  and offer a repin instead of implying old chats moved. Repin while the chat is idle: interactive
  chats live only in `profiles/<p>/state.db` → `sessions` (`source` webui/desktop, `archived=0`), and
  a config change alone never moves them (a TTRPG profile sat on a `:free` pin after config said
  1214). Update `model` and the `model_config` copies (`model`, `provider`, `base_url`, `api_mode`,
  nested `_context_route` and `gateway_runtime`) in one UPDATE; leave oneshot/subagent rows as
  history; prove it with a `-p <profile> -z` receipt and re-read the row.
- **The running gateway keeps the old config until it restarts, and that restart is the USER's
  action.** Agent-initiated gateway restarts are refused by design (SIGTERM-respawn guard), in-process
  and from a cron `no_agent` script. Do not hunt for a workaround: hand the user `hermes gateway
  restart` from a shell outside the gateway and name the blast radius (the gateway carries the
  messaging channels; the WebUI is a separate service and is unaffected).
- **The OpenRouter catalog has a 1-hour TTL and filters by tool-calling support.** If `/model <name>`
  fails with "no matches", the catalog has not refreshed with a newly-released model, the
  `hermes config set model.default <id>` path bypasses the catalog, so use it directly.
- **`/model` exists but may not work in all surfaces** (`CommandDef("model", …)` in
  `hermes_cli/commands.py`; WebUI passthrough is not guaranteed). Test before recommending.
- **A fallback to a provider Hermes has no native overlay for needs an explicit route.** A bare
  `{provider: groq, model: <id>}` has no base URL or key and resolution silently fails; write
  `providers.groq: {api: …, key_env: GROQ_API_KEY}` plus the `fallback_providers` entry. A
  native-provider fallback (e.g. `provider: deepseek`) is a direct call to that vendor, stripping it
  is required whenever the standing rule is "everything through one pipe".
- A tier move is decided by each profile's `default:` line, but audit the aliases too.
  `model.aliases` entries are only `/model <alias>` shortcuts, nothing runs on them automatically,
  so checking only aliases misreports the live model, and checking only `default:` leaves a
  cheap-profile alias that still invokes the wrong tier on request. For "use X everywhere except
  profile Z": read every profile's `model.default` AND repoint the alias in every non-carve-out
  profile.
- CRITICAL: never assign an expensive model to a recurring background aux task.
  `background_review` runs every ~30 minutes with 4–16 API calls, each sending the full conversation
  (100K+ tokens); `kanban_decomposer` fires every 60 seconds when `auto_decompose` is on. At Kimi K3
  rates that burned $7+ in under three hours with no user-facing activity.
  `references/cost-incident-kimi-k3-july-2026.md` has the forensic detail. **Rule: background_review
  and kanban_decomposer stay on the main model or a cheaper one, never at $1+/M.**
- **Alias values MUST carry the provider prefix.** A bare `deepseek/…` value misparses as the native
  provider and 400s. Correct: `openrouter/deepseek/deepseek-v4.1-flash-1017`. Verify with a real
  one-shot (`hermes -z "Reply OK" --usage-file /tmp/u.json -m <alias>`) and read `provider` in the
  receipt: `openrouter` means right, `deepseek` means the prefix is missing.
- Aliases carry the full version/date numbers from the model name (user rule, 2026-11-09):
  `v4.1-flash-1017`, `v4-flash-0731`, `v4-pro-0813` never `v41-flash` or `v4-flash`. Write the
  WHOLE map in one JSON value (`hermes config set model.aliases '{…}' --force`): a dotted path
  through an alias key phantom-splits at the dot.
- NVIDIA NIM is a first-class Hermes provider: never hand-roll a `providers.nvidia` block.
  `hermes_cli/auth.py` registers it with base `https://integrate.api.nvidia.com/v1`, key env
  `NVIDIA_API_KEY`, aliases `nim` / `nvidia-nim` / `build-nvidia`. The registry already supplies the
  base URL and api mode, so a hand-written block can only override a correct default with a wrong
  host. Profiles inherit the root `~/.hermes/.env`, so one `NVIDIA_API_KEY` line serves all of them.
- GLM-5 through the `zai-coding-plan` endpoint is OpenAI-compatible: `custom:zai-coding-plan`
  with `base_url: https://api.z.ai/api/coding/paas/v4` and `/chat/completions`. `provider:
  custom:zai` routes to the Anthropic endpoint and 404s.
- **OpenRouter catalog shape:** `supported_parameters` is a **LIST** of strings, so test
  `'tools' in sp`, never `sp.get('tool_calls')` a dict-style parse returns False for every model
  and makes you wrongly conclude nothing supports tools.
- **Per-provider endpoint pricing is served as STRINGS** (`endpoints[].pricing.prompt` =
  `"0.0000000434"`), so jq arithmetic silently fails. The same response carries `input_cache_read`
  for cache-heavy agent workloads judge routes by cache-read price, not headline in/out. The
  models-list `pricing` is the cheapest route, not what your traffic pays.
- **Pin a serving host with `provider_routing.models.<id>.only`** (a list; `smart_model_routing` is
  wizard-only noise nothing reads). Ids containing dots cannot be written via a dotted path, set the
  whole subtree as JSON with `--force`. Pin per-model, never global `only:`, which would break other
  models on the same provider.
- **What Hermes actually bills for 1017 on OpenRouter (verified Dec 2026): in $0.02 / out $0.20 /
  cache-read $0.001 per M**, that triple reproduces `estimated_cost_usd` exactly across sessions.
  Use it for cost math instead of the vendor's $0.15/$0.60. **Lineage: 0423 → 0731 →
  v4.1-flash-0910 → v4.1-flash-1017 (live).** Vendor-direct is NOT automatically cheaper, OpenRouter
  routes undercut the vendor for a cache-heavy mix, so price the actual mix per route rather than
  assuming. Per-host routes and rates: `references/deepseek-v4-flash-0731.md`.
- **Free `:free` variants churn without notice** (`tencent/hy3:free` was removed while still
  configured as the fallback provider, dead config, silent failure). Verify any `:free` id against
  the live catalog before relying on it.
- Free-tier rate caps live only in JS-rendered docs: probe empirically instead of trusting the
  page. The one free leg that carries a full agent turn is NVIDIA NIM; the rest of the survey, the
  measured per-model buckets, and the credit-expiry facts are in
  `references/fallback-legs-outside-openrouter.md`.
- **A leg that reads 'ready' is not a leg that can serve.** `hermes fallback check --live` and a
  small-prompt tool call both report ready for a model that dies on a real turn: every Groq
  free-tier chat model caps at **8,000 TPM and 100 requests/day**, so a 30k-token fleet turn gets
  413 `TPM: Limit 8000` and 413 classifies as context overflow, so the turn compacts instead of
  failing over. Run `scripts/checks/test-leg3-30k.sh <base> <key> <model>` before wiring any leg; it is the
  only probe that catches this.
- **Free tier's sweet spot is OFF-AGENT batch pipelines, not aux slots.** A script or cron calls a
  free model directly (measured 2026-12-20: 1M-ctx `nvidia/nemotron-3.5-lightning:free` passes a 30k
  tool probe; `nvidia/nemotron-3-ultra-550b-a55b` is now DEGRADED upstream and returns 400) with one
  self-contained prompt and writes an artifact: zero cost, zero quality impact, because the raw burn
  never enters agent context. High-burn agent processes stay on main, compression and
  memory_consolidation shape future output (quality floor) and background_review would blow free
  daily caps at its 30-minute cadence. See
  `references/free-model-offload-and-token-audit-2026-08.md`.
- **Token-spend auditing: `scripts/token-audit.sh`** (OpenRouter key info + DeepSeek balance +
  last-24h agent.log aggregation with cache stats and estimated cost). API-call lines live in
  **agent.log** (not gateway.log; webui.log has almost none, the webui is a frontend). Line format:
  `API call #N: model=.. provider=.. in=N out=N total=N latency=Ns cache=A/B (P%)` `cache=` sits
  AFTER `total=` and `latency=`, so a regex expecting contiguous `out=… cache=` matches nothing.

- Cache-read price decides the bill on a cache-heavy agent workload, not headline in/out.
  Measured 2026-12-18 across the ten profiles' agent.logs: 918M prompt tokens, 861M of them cache
  reads, so the cached class is ~94% of everything sent. The same DeepSeek family spans $0.0003 to
  $0.02 per M cache read depending on which host OpenRouter routes to, and the NVIDIA 550B fallback
  leg sits at $0.06/M, about 30x the cheapest. A session pinned to the fallback leg is therefore
  the expensive leak: `check-model-retired.sh nemotron` found 26 live pins and 474 calls had run on
  that leg. Audit sessions, not just configs.

## References

| Topic | File |
|---|---|
| Fallback legs outside OpenRouter: what each free/paid pipe really does, measured | `references/fallback-legs-outside-openrouter.md` |
| Gemini / Google AI Pro credits: status, free-tier caps, the claim flow, solstice OAuth | `references/gemini-ai-pro-credits.md` |
| Context & memory architecture (RAG, CAG, GraphRAG, what is installed) | `references/context-memory-architecture.md` |
| The July 2026 background-review cost incident, forensics | `references/cost-incident-kimi-k3-july-2026.md` |
| Free-model offload and token audit | `references/free-model-offload-and-token-audit-2026-08.md` |
| Vision model research (July 2026 landscape, UI-TARS, Qwen3-VL) | `references/vision-model-research.md` |
| August 2026 model landscape, vision consolidation, harness-vs-model | `references/august-2026-model-landscape.md` |
| Free/cheap API provider survey (Aug–Sep 2026) | `references/free-api-providers-2026-09.md` |
| Session findings: catalog behaviour, identity protocol, Kimi K3 specs | `references/session-findings-2026-07-20.md` |
| DeepSeek lineage and per-host routing | `references/deepseek-v4-flash-0731.md` |

When the user asks about RAG, document retrieval or giving the agent access to reference material
(D&D modules, knowledge bases), start at `references/context-memory-architecture.md`: simple RAG is
superseded, long-context + CAG covers most cases, and the embedding server is installed but not wired
to retrieval.

<!-- ROUTING:START (generated from ~/.hermes/config.yaml by gen-architecture.py; do not edit) -->
## The rail, as built

Generated from `~/.hermes/config.yaml` (sha256 `26452af883e7`) by `gen-architecture.py`; a rebuild rewrites this block, so do not edit inside it.

- Main: `openrouter` / `deepseek/deepseek-v4.1-flash-1214`
- Aliases: none
- Main fallback chain (6 legs): `gonka` / `deepseek-ai/DeepSeek-V4-Flash-0731` -> `nous` / `upstage/solar-mini-4-5:free` -> `gemini` / `gemini-3.1-flash-lite` -> `nvidia` / `nvidia/nemotron-3.5-lightning-30b-a3b` -> `openrouter` / `nvidia/nemotron-3.5-lightning:free` -> `groq` / `openai/gpt-oss-120b`
- Auxiliary slots: 15
  - `gemini` / `gemini-3.1-flash-lite` (12): compression, conduit_work_watch, curator, kanban_decomposer, mcp, monitor, profile_describer, skills_hub, triage_specifier, tts_audio_tags, vision, web_extract
  - `llamacpp` / `qwen2.5-1.5b-instruct` (1): title_generation
  - `nous` / `upstage/solar-mini-4-5:free` (1): background_review
  - `openrouter` / `nvidia/nemotron-3.5-lightning:free` (1): approval
- Auxiliary fallback chain (every slot, 4 legs): `nous` / `upstage/solar-mini-4-5:free` -> `nvidia` / `nvidia/nemotron-3.5-lightning-30b-a3b` -> `openrouter` / `nvidia/nemotron-3.5-lightning:free` -> `groq` / `openai/gpt-oss-120b`
- Profile differences: eberron-campaign leaves 1 aux slot(s) unset: conduit_work_watch; extremophilia-actual-play leaves 1 aux slot(s) unset: conduit_work_watch; ttrpg leaves 1 aux slot(s) unset: conduit_work_watch
<!-- ROUTING:END -->
