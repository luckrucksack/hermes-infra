# Fallback legs outside OpenRouter

What each pipe outside OpenRouter actually does, measured 2026-12-14. Read this when a
fallback leg, a free tier or an off-agent batch job is the question. The rule it exists to
serve: **a chain is only a chain if each leg can answer a real turn.**

A chain is only a chain if each leg can actually answer. Measure each one with a real
request before trusting the config.

- **Groq free tier cannot host a main turn — reproduced 2026-12-14.** A 30,346-token turn to
  `openai/gpt-oss-120b` returns HTTP 413 `tokens per minute (TPM): Limit 8000, Requested 30383`,
  and the response header carries `x-ratelimit-limit-tokens: 8000` (1000 RPM, so requests are never
  the constraint — tokens are). Hermes's fixed overhead is ~15k tokens before the user's words, so
  every real chat request 413s. Groq is an aux leg only; never a `fallback_providers` entry.
- **Nous `upstage/solar-mini-4-5:free` is capacity-fine and capability-small — do not assume the
  chain is broken when it answers badly.** Measured: 30,346-token prompt + system + two tool schemas
  → HTTP 200 in 1.7 s, `tool_calls` returned, `cost: 0`, ctx 524,288. So it carries a full turn;
  what it lacks is reasoning depth, not headroom.
- **Never gate a leg on `hermes fallback check --live` — it sends one minimal request and is blind
  to per-request token caps.** Measured 2026-12-14: it reported the Groq leg `ready` at 952 ms while
  that same leg 413s on every real turn. Gate with a full-size probe instead
  (`~/.hermes/scripts/test-leg3-30k.sh` sends a 30k-token turn with a system prompt and two tool
  schemas and prints a verdict line). A leg that fails the probe must not be wired: wiring it only
  moves the failure deeper. Same lesson in general form — a health check that tests less than the
  real workload is a false green, not a weaker green.
- **NVIDIA NIM is a first-class Hermes provider — do not hand-roll a `providers.nvidia` block.**
  `hermes_cli/auth.py:220` registers it with base `https://integrate.api.nvidia.com/v1`, key env
  `NVIDIA_API_KEY`, aliases `nim` / `nvidia-nim` / `build-nvidia`. The registry already supplies the
  base URL and api mode, so a hand-written block can only override a correct default with a wrong
  host. Profiles inherit the root `~/.hermes/.env`, so one `NVIDIA_API_KEY` line serves all of them —
  verified on a profile whose own `.env` has no `GROQ_API_KEY` yet still resolves Groq auth.
- **The auxiliary layer is a second config surface, and `auxiliary.<slot>.fallback_chain` is a
  third.** Fourteen slots per config (`vision`, `compression`, `skills_hub`, `approval`, `mcp`,
  `title_generation`, `tts_audio_tags`, `triage_specifier`, `kanban_decomposer`,
  `profile_describer`, `monitor`, `background_review`, `curator`, `web_extract`) — 118 entries across
  nine configs. Write them with `hermes config set auxiliary.<slot>.model|provider …`; a fleet-wide
  model switch that only touches `model.default` leaves the aux layer on the old model and nobody
  notices. Check input modalities before moving the `vision` slot (DeepSeek v4.1 flash: text+image).
  Leave the aux `fallback_chain` lists alone when they are cross-provider backstops — the owner's rule is
  at most one model per provider per chain.
- **A model can be pinned in session state, where no config file shows it.** `state.db` → `sessions.model`
  is passed to the run as `session_model` by the desktop/web API (`gateway/platforms/api_server.py:2811`,
  `_stored_session_model`) whenever the client sends no explicit model, so every resumed turn on that
  session keeps the old model while `config.yaml` reads the new one. `model_config` carries the same pin in
  three more shapes: `gateway_runtime.model` (resume pair), `_context_route.model` (a record of what ran,
  rewritten each turn by the live agent), `composer_override_profile.model`. 233 rows held one retired id
  with zero config hits. Verifying a model switch means reading `sessions.model` and `session_model_usage`,
  not just the config; the live agent for an already-loaded session keeps its in-memory model until the
  next gateway start or a per-chat model pick, so state.db alone does not reach it.
  `session_model_usage` is the billing ledger — read it to prove a turn's model and provider, never rewrite it.
  Run `~/.hermes/scripts/check-model-retired.sh <fragment>` instead of grepping configs: it walks the nine
  configs, fleet.yaml, scripts, sessions.model and model_config, webui model caches and the live router
  chain, fails on any LIVE hit, and prints the ledger and backups as HISTORY it never fails on. Its first
  real run found 26 sessions still pinned to a model banned weeks earlier — stale ids survive in session
  rows long after every config is clean, so run it after every model change.
- **The LLM router on :8430 is the memory gateway's model, so it is in the fleet's path whether or
  not the bots call it.** `~/.memory-tencentdb/memory-tdai/tdai-gateway.yaml` sets
  `llm.baseUrl: http://127.0.0.1:8430/v1`, and the router log holds ~2.4k memory-extraction requests
  (median 27 KB payload, up to 596 KB). Leg 1 of `LLM_ROUTER_CHAIN` is therefore what every memory
  write runs on; a fleet-wide "all bots on X" switch must include it unless the router is proven
  dead. Edit `start-llm-router.sh` (launchd caches env in the plist), `launchctl kickstart -k
  gui/$(id -u)/com.hermes.llm-router`, then read `/health` and send one real request to see
  `model_served`. No caller other than the memory gateway exists on this box.
- **A full-turn probe must fail on `finish=length`.** An early `test-leg3-30k.sh` checked only HTTP
  200 and a 30k prompt, so it passed a response that answered nothing and called no tool. The
  verdict now requires `finish_reason == "tool_calls"`, at least one offered tool name, and
  arguments that parse as JSON. Writing the gate looser than the requirement is the same defect as
  a health check that tests less than the workload — and it is usually introduced by the person who
  built the probe, while looking straight at the output.
- **`--provider X` does not test the fallback chain; it bypasses it.** Measured 2026-12-14: pointed
  at a leg that always 413s, Hermes refused locally ("conversation has grown too large… couldn't
  shrink it enough"), wrote a receipt with `provider: custom`, 0 tokens, `failed: True`, and never
  tried the next leg. To prove failover, break the *primary* — set `model.provider` to a provider
  that genuinely fails (a 402 account works) and read `provider` in the usage receipt: the turn
  must land on the first chain leg. Restore the model block after.
- **`.env` beats the process environment.** `OPENROUTER_API_KEY=<bogus> hermes -z …` still answered
  from OpenRouter, because Hermes loads `.env` over the inherited environment. Simulating a dead
  provider needs a config change, not an env prefix.
- **Free-tier survey, from each provider's own docs (2026-12-14):**
  `Mistral` free mode includes **no API usage at all** (keys 402/code 2314 until prepaid credits or
  Pro/Team) — the old "Experiment" tier is gone. `Cerebras` has **no permanently free tier**: $5
  trial credits that expire 30 days after grant and require a verified payment method before the API
  activates. `Chutes` states outright "We do not offer a free tier at this time." `GitHub Models`
  was fully retired 2026-07-30. `Hyperbolic`, `DeepInfra` and `Novita` are pay-as-you-go with no free
  tier (Novita trial credits expire after 365 days; DeepInfra states no expiry, which is not the
  same as a guarantee). `Together` has exactly one Free model, `Ternary Bonsai 27B`, with
  unpublished limits. `SambaNova` free tier is 20 RPM but **20 requests/day and 200,000 tokens/day**
  (gpt-oss-120b, gemma-4-31B) — ~6 full turns/day.
- **The one free leg that can actually carry a full turn: NVIDIA NIM (`build.nvidia.com`).** Free
  for prototyping, no credits since Sept 2025, no card, phone verification required; ~40 RPM
  (unpublished — moderator-quoted), **no token quota at all**, so the only ceiling on a request is
  the model's context window. **The account's catalogue is not the docs' catalogue:** measured
  2026-12-14 it returned 33 model ids with **no DeepSeek id at all**, so the "same model as the
  primary" plan died at step zero and the leg had to be re-picked from what the account actually
  serves. Verified free agent legs on a 30k-token, two-tool-schema probe: `nvidia/nemotron-3-ultra-550b-a55b`
  PASS 3/3 in 2.3–3.8 s with a correct `read_file` call — the pick, and stronger than Nous;
  **SUPERSEDED 2026-12-20 — that id is DEGRADED upstream:** NVIDIA answers 400 `DEGRADED function
  cannot be invoked`, and OpenRouter's `:free` variant routes to the same dead backend, so a cron
  job pinned to it fails every run. A PASS recorded here is only good for the day it was measured;
  re-probe before wiring.
  `z-ai/glm-5.3-flash` PASS 2/3 in 8.6–12.4 s (one run died `finish=length` under a 200-token
  budget); `moonshotai/kimi-k3.1-pro` correct but 42–57 s, which is a hang rather than a fallback.
  Caveats to state: eval/prototyping ToS (production needs AI Enterprise), and the rpm is
  community-measured, so test before wiring.
- **Cloudflare Workers AI free allocation is real but thin: 10,000 Neurons/day** (reset 00:00 UTC),
  300 RPM, no TPM cap. `@cf/qwen/qwen3.8-27b` is free-eligible (262k ctx, tools, vision, ZDR) at
  40,909 neurons/M input / 290,909/M output → a 30k-in/500-out turn ≈ 1,370 neurons ≈ **7 turns/day**.
  Every DeepSeek, GLM-5.3, Kimi and inkling-2-small id on Workers AI requires the Workers Paid plan.
- **Ollama Cloud is a clean independent pipe with no free tier** — it already has a key on this box
  (`OLLAMA_API_KEY`, 27 cloud models incl. `deepseek-v4.1-flash:1017`). **Re-checked 2026-12-20: no
  such key exists** — not in `~/.hermes/.env`, only a comment in `profiles/ttrpg/.env`, and nothing
  listening on :11434 — so the leg cannot resolve and was dropped rather than shipped. Pay-as-you-go at
  $0.30/$1.20/$0.006 (off-peak $0.15/$0.60/$0.003), 3 concurrent requests, no subscription. Worth
  naming only as the paid fallback behind a free leg.

- **Nous Portal is a real free leg and is already authenticated** (`~/.hermes/auth.json`,
  OAuth agent key). `provider: nous` resolves through Hermes's own client with no config
  block. Its catalog is 412 models but only one is free:
  `upstage/solar-mini-4-5:free` — takes a 15k-token prompt in 1s and returns `cost: 0`
  (`cost_details.source: free_path`). Every paid id 404s with
  `insufficient_credits_for_paid_model`, so a paid Nous leg is nominal until credits are
  added at portal.nousresearch.com.
- **DeepSeek direct is the cheapest same-model second pipe.** `deepseek-flash` *is*
  DeepSeek-V4.1-Flash-1017: $0.30/$1.20 peak, $0.15/$0.60 off-peak, cache hit $0.003.
  OpenRouter's flat $0.30/$1.20 is the native peak rate, so native is half price off-peak.
- **Check the balance, not just the key.** `GET https://api.deepseek.com/user/balance`
  returns `is_available: false` and a negative `total_balance` when the pool is dry; a dead
  leg in the chain 402s on every call and wastes a fallback slot silently.
- **Credit expiry, sourced:** DeepSeek top-up balance does not expire (their FAQ);
  Novita's unused credits expire after 365 days; Cerebras's $5 promo credit expires 30
  days after activation. DeepInfra sells prepaid balance with no published expiry and no
  "never expires" promise in its legal docs — quote it as "no stated expiry", not as a
  guarantee.
- **Hand-editing nested `fallback_chain` lists:** `hermes config set` reaches list items by
  index but not a chain of dicts cleanly. When a YAML round-trip edit is unavoidable, back
  up first, keep the file comment-free, and confirm afterwards with `hermes fallback list`
  (it prints the chain it actually resolved) plus a real one-shot through the new leg.
