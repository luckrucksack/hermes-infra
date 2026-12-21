---
name: openrouter-spend-trace
description: Use when tracing where OpenRouter credit went.
version: 1.0.0
author: Hermes
license: MIT
metadata:
  hermes:
    tags: [openrouter, spend, cost, state-db, credits]
    related_skills: [hermes-maintenance, hermes-model-routing]
---

# Tracing OpenRouter spend on this machine

## When to Use

The user asks where the OpenRouter credit went, why a top-up burned fast, or
whether some unrecorded process is billing the account. Not for sizing a single
session's cost while it runs.

## The ledger is per profile, and that is the first trap

Every profile keeps its own `state.db`, each with a `session_model_usage` table
keyed `(session_id, model, billing_provider, billing_base_url, billing_mode, task)`
carrying `api_call_count`, `input_tokens`, `cache_read_tokens`, `cache_write_tokens`,
`output_tokens`, `reasoning_tokens`, `estimated_cost_usd`, `first_seen`, `last_seen`.
All ten profiles bill the **same** OpenRouter key, so a query against
`~/.hermes/state.db` alone reports about two thirds of the bill and the rest looks
like an unrecorded spender. Sum all of them:

```
sqlite3 ~/.hermes/state.db "select sum(estimated_cost_usd) from session_model_usage"
for d in ~/.hermes/profiles/*/state.db; do sqlite3 $d "select sum(estimated_cost_usd) from session_model_usage"; done
```

`hermes insights --days N` works and is pipe-safe, but it reads the default profile
only and flags sessions with no pricing data ("Unknown: 31 session(s)") so it reads
low. Use it for shape, the state.db sum for the number.

## Getting the account side

The key in `~/.hermes/.env` is a normal key, not a management key, so:

- `GET /api/v1/credits` → `{total_credits, total_usage}`. Works.
- `GET /api/v1/key` → `usage`, `usage_daily`, `usage_weekly`, `usage_monthly`. Works.
- `GET /api/v1/activity` → 403 "Only management keys can fetch activity for an
  account". Day-by-day cannot come from OpenRouter unless the user creates a
  management key. Treat the local ledger as the source.

The reliability collector caches the last `/credits` + `/key` read at
`~/.hermes/state/reliability/openrouter.json`; disk-guard logs a `BALANCE` line every
900 s in `~/.hermes/logs/disk-guard.log`. Balance logging only began 2026-12-20, so
it cannot date an older top-up. Top-up dates come from the conversation: search
`messages` for `top-up` / `put more money` and read the `/credits` figure quoted in
the tool result beside it.

## Pricing the tokens

Get live prices per slug from `https://openrouter.ai/api/v1/models` (`pricing` is
per token). Cache reads are discounted, not free: `deepseek/deepseek-v4.1-flash` is
in $0.05/M, out $0.48/M, `input_cache_read` $0.018/M. Price the four components
separately; cache-read is usually the largest line on a long-context fleet, because
every turn re-sends the whole conversation.

## What is NOT a hidden biller (checked 2026-12-20)

- The memory/TDAI gateway at `:8430` runs `LLM_ROUTER_CHAIN="openrouter:openrouter/free,deepseek:deepseek-flash"`.
  `openrouter/free` is OpenRouter's "Free Models Router", pricing `0`/`0`, so its
  ~3,700 calls cost nothing; the second leg is DeepSeek direct, a different account.
- The Gemini key is the free tier; the AI Pro subscription is unreachable by API key.
- `estimated_cost_usd` is an estimate on every row (`actual_cost_usd` is 0, and
  `cost_status` is null on rows the pricing lookup missed). All-time the all-profile
  sum lands within ~1% of OpenRouter's `total_usage`, so trust the totals and not
  the individual rates.

## Attribution caveat

Grouping by `date(first_seen)` puts a whole multi-day session's cost on the day its
row was created, so a windowed reconciliation (top-up to now) can read 15-20% short
without any spend being missing. Reconcile all-time, not per window, when deciding
whether a spender is unrecorded.

## Break the bill down by `task`, not just by model

The `task` column is the cheap axis. Sum `api_call_count/input_tokens/cache_read_tokens/
output_tokens/reasoning_tokens/estimated_cost_usd` grouped by `task` across all ten
ledgers. Measured 2026-12-20 (all-time / last 30 days): the conversation lane (`task`
is the empty string) is 84.1% / 76.6%; **compression is 11.9% / 20.6%** ($12.64 / $12.22);
everything else is under 3% combined (`background_review` 2.6% all-time, `vision` 0.8%,
`cache_warm` 0.5%, `conduit_work_watch`, `camofox_vision`, `title_generation` ~0).
So the only aux slot worth moving is compression; do not spend effort on the rest.

Compression is a **one-shot** call (no cache reuse, no tools) whose cost is almost all
output: ~25k input / ~19k output tokens per call, ~307 calls per 5 days. Its mix is
therefore priced on input+output only, where the cheap-input providers are Relace
($0.03/M in, $0.30/M out) and Wafer ($0.05/$0.48), not the cache-read-cheap ones.

## Provider routing: what is already set, and the aux trap

`provider_routing` in `config.yaml` maps to OpenRouter's `provider` request object:
`{sort, only, ignore, order, require_parameters, data_collection}` plus a per-model
overlay `provider_routing.models."<slug>".<key>`. Read at agent build by the CLI
(`hermes_cli/cli_init_mixin.py`) and the gateway (`gateway/run_config_loaders.py`,
`gateway/session_worker_construct.py`); no restart needed for new sessions.
As of 2026-12-20 the main model is pinned with `only: [DeepInfra]`.

**Aux calls do NOT inherit `provider_routing`** (by design, per the schema comment), so
compression/vision/background_review bounce on OpenRouter's default routing and can land
on a 2-3x endpoint. Pin them per task:

```
hermes config set auxiliary.compression.extra_body.provider.order '["DeepInfra","CoreWeave","InferenceNet"]'
```

`hermes config set` takes nested keys and JSON values. `config.yaml` is **not writable by
file tools** (the agent is refused); always go through `hermes config set` and read back
with `hermes config get`. `auxiliary.<task>.extra_body` is read at
`agent/auxiliary_client.py::_get_task_extra_body` and merged into the request kwargs.

`sort: price` is **not** the cheap lever: it sorts on list prompt price, which picks
Relace ($0.03/M in but $0.0285/M cache-read) and is *worse* on a cache-heavy mix than the
default. Use `order` with the endpoints priced on the measured mix.

## Sticky routing: already correct, do not "fix" it

OpenRouter pins a conversation to one provider via `session_id` (body or `x-session-id`)
or, failing that, the OpenAI-style `prompt_cache_key`. Hermes sends **`prompt_cache_key`**
(`agent/transports/chat_completions.py::_add_prompt_cache_key`), content-addressed from
(cache-scope id, first system message, name-sorted tools) with the scope being the
compression-lineage root, so it survives compression rotation. Proved live 2026-12-20:
two identical requests **with** a `prompt_cache_key` both hit one provider with 98% cache
reads; two **without** one bounced to different providers with 0% cache reads. The fleet's
~90% cache-read share is the same evidence. Note `provider.order` disables sticky routing,
which is fine because a fixed order is deterministic anyway.

## Aux reasoning is ON by default, and turning it off is a config key

The aux schema default is `reasoning_effort: ""` (`config_defaults_auxiliary._aux`), and
`parse_reasoning_effort("")` returns None, so **no reasoning field reaches the wire and the
provider default applies** — i.e. reasoning runs. Only `voice_chat` ships with `"none"`.
Do not read `""` as "thinking off"; the ledger settles it, and non-conversation tasks were
burning 2.64M reasoning tokens per 5-day window (compression 2.27M of it, 27.7% of that
lane's generated tokens).

Turn it off per task, no code change:

```
hermes config set auxiliary.compression.reasoning_effort none
```

`none`/`false`/`disabled` parse to `{"enabled": false}`, which `_get_task_extra_body` folds
into `extra_body.reasoning`; `auxiliary_reasoning_floor` only steps a refused disable back UP
to `low`, so a route that accepts the disable stays off. Verified on the wire (`reasoning:
{"enabled": false}` gives reasoning_tokens 0 against 144 without it) and in the ledger (the
first compression call after the change recorded reasoning_tokens 0 against a 27.7% baseline).
Worth about 5% of the fleet bill, and it also cuts the summarizer's output roughly in half.

## Tier siblings leak into default traffic, and only `ignore` stops them

A model can carry several **service tiers** as separate endpoints: `deepinfra/fp8/flex`,
`deepinfra/fp8`, `deepinfra/fp8/priority`, `parasail/fast`, `crusoe/fp8/fast`, `relace/prime`.
Read them off the endpoint list's `service_tier` field. OpenRouter admits priority endpoints of
an open-weight model served by 2+ providers into **default traffic**, so a request carrying no
`service_tier` can be served and billed at 1.5x to 4.5x without anyone asking (measured:
`deepinfra/fp8/priority` bills exactly 1.5x).

The filters behave differently, and this is the part that is easy to get wrong:

- `provider.only` with a **provider slug** (`["DeepInfra"]`) does **not** exclude the tier
  sibling. Measured 10 of 30 probes served at `priority`.
- `provider.only` with the **standard endpoint tag** (`["deepinfra/fp8"]`) does not hold it
  either. Measured 2 of 8 still at `priority`.
- `provider.order` with an explicit list **does** disable tier admission. Measured 12 of 12 at
  `default`. This is why an aux lane configured with `order` is clean while a main lane
  configured with `only` is not.
- `provider.ignore: ["deepinfra/fp8/priority"]` holds it under either filter. Measured 18 of 18,
  then 20 of 20 with all four priority siblings named.

Config key, in `config.yaml` (`hermes config set` warns it is "not a recognized config key"
because the per-model overlay is missing from the schema; `_provider_preferences_for_agent`,
`chat_completion_helpers.py:458-476`, does read it):

```
hermes config set 'provider_routing.models.<model-id>.ignore' '["provider/tag/priority", ...]'
```

Name **every** priority sibling of the model, not just the one the current pin admits: a later
widening of the pin otherwise lets a 3.5x to 4.5x endpoint in (`parasail/fast` 0.45/0.009/1.80,
`crusoe/fp8/fast` 0.58/0.014/2.40 against a 0.14/0.0042/0.42 standard).

## A short window cannot be measured from this ledger

`session_model_usage` is one row per (session, model, task), and `last_seen` is bumped on
every call, so a slice by `last_seen` attributes a whole multi-day session's cost to that
instant. Measured artifact: a 10-minute `last_seen` slice reported 1,480 conversation calls
and $5.45 against a five-day total of $22.20. Any window shorter than a session is therefore
unmeasurable this way. To measure a config change, take a full snapshot of every row, apply
the change, wait, snapshot again, and diff row by row; new sessions (`first_seen` after the
change) are the only clean post-change sample.

`openrouter/free` works and costs 0 (routes to e.g. `nvidia/nemotron-3.5-super-vl:free`),
but individual `:free` slugs are often 429/400 on the shared pool (`z-ai/glm-5.3:free`,
`google/gemma-4-31b-it:free` both refused). Measured throughput: 20,966 in + 1,251 out in
**23 s, about 54 output tokens/s**. A real 19k-token compression summary would take ~6
minutes against `auxiliary.compression.timeout: 120`, i.e. it would time out and fall back
to the paid model, paying twice. So the free lane can carry only the small-output aux slots
(vision, titles, background_review: ~1.6% of the bill combined), not compression.
