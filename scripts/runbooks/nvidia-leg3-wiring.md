# Runbook — NVIDIA NIM as the free leg behind OpenRouter

**Status: APPLIED and proven, 2026-12-14.** This file began as a plan and now
records what was actually done, so the next reader inherits the state and not a
proposal. Rollback literals at the bottom.

Target chain, in order:

```
openrouter / deepseek/deepseek-v4.1-flash        (paid, primary, unchanged)
nvidia     / nvidia/nemotron-3-ultra-550b-a55b   (free, no token quota)
nous       / upstage/solar-mini-4-5:free         (free, small model, last)
```

Groq leaves the chat chain: a 30k request returns HTTP 413
`TPM: Limit 8000, Requested 30383`, so as a chat leg it is a safety net that
never opens. Its key and `providers.groq` block stay, for STT and aux work. It
remains last in the router's chain, where prompts are short.

NVIDIA sits second because it is the stronger free leg by a wide margin — same
tier of model as the primary, 2–4 s on a 30k turn — and Nous is the small model
that belongs where it only runs when both better legs are gone. The chain rule
holds: openrouter → nvidia → nous, three distinct providers.

---

## What step zero actually found

`deepseek-ai/deepseek-v4.1-flash` — the id every earlier plan rested on, taken
from a third-party listing — **is not on this account's catalogue.** The
catalogue returns 33 models with no DeepSeek id in it. That is why step zero
existed, and it is the reason the leg was proved before it was wired.

Agent-capable ids on the account: `nvidia/nemotron-3-ultra-550b-a55b`,
`moonshotai/kimi-k3.1-pro`, `z-ai/glm-5.3-flash`, `minimaxai/minimax-m3.1-flash`,
`mistralai/mistral-large-4-1t-a52b`, `stepfun-ai/step-5-preview`,
`thinkingmachines/inkling-2-small`, `thinkingmachines/inkling-2-mini`,
`nvidia/nemotron-3.5-super-vl-120b-a12b`.

## The probe, corrected

`~/.hermes/scripts/checks/test-leg3-30k.sh <base_url> <key> <model> [max_tokens]`

An earlier version of this script printed PASS on a response with
`finish_reason: length` and no tool call — it only checked that the prompt was
30k and the HTTP status was 200. That is a gate weaker than the requirement, the
same false green as `hermes fallback check --live` calling a leg "ready" that
413s on every real turn. The verdict now requires, all together: HTTP 200, no
error payload, `prompt_tokens >= 28000`, `finish_reason == "tool_calls"`, and at
least one tool call whose name is one of the two offered tools and whose
arguments parse as JSON. `finish=length` fails.

Corrected results against `https://integrate.api.nvidia.com/v1`, all at a 30k
prompt and `max_tokens=200`:

| model | trials | latency | verdict |
|---|---|---|---|
| `nvidia/nemotron-3-ultra-550b-a55b` | 3 | 2.34 / 2.54 / 3.53 s | PASS 3/3, `finish=tool_calls`, `read_file` |
| `z-ai/glm-5.3-flash` | 3 | 8.60 / 11.79 / 12.43 s | PASS 2/3 — one run `finish=length` |
| `moonshotai/kimi-k3.1-pro` | 1 | 42–57 s | PASS, but that is a hang, not a fallback |

GLM's earlier single-run failure was not a capability wall, so the corrected gate
demoted it from "disqualified" to "2 of 3, slow, truncates under a tight token
budget". It is a plausible leg for slow non-interactive work, not a chat
fallback. Nemotron carries the turn every time, fastest, and emits one correct
tool call — one call per turn is the normal agent pattern, not a miss.

Nous control at the same gate: HTTP 200, 2.5 s, 30,346 tokens, cost 0,
`finish=tool_calls`, PASS. Leg 2 is not capacity-limited; its weakness is model
depth, not window size.

## Wiring as applied

No `providers.nvidia` block was written: NVIDIA NIM is first-class in Hermes
(`hermes_cli/auth.py:220` — base `https://integrate.api.nvidia.com/v1`, key env
`NVIDIA_API_KEY`, aliases `nim`/`nvidia-nim`/`build-nvidia`). The registry
supplies base URL and api mode; a hand-written block would only add a way to get
them wrong.

1. `NVIDIA_API_KEY` in `~/.hermes/.env`, and in all eight profile `.env` files,
   because `fleet.yaml` diffs each profile's declared env against that profile's
   own file.
2. Chain written to all nine configs with one atomic command each:

```bash
hermes config set fallback_providers '[{"provider":"nvidia","model":"nvidia/nemotron-3-ultra-550b-a55b"},{"provider":"nous","model":"upstage/solar-mini-4-5:free"}]'
# same with -p <profile> for all eight profiles
```

3. Router, three edits: `NVIDIA_API_KEY` in root `.env` (the launcher sources
   it); `"nvidia": "https://integrate.api.nvidia.com/v1"` in `BASES`
   (`scripts/models/llm-router.py:66`); chain in `scripts/models/start-llm-router.sh:20` now
   `openrouter:z-ai/glm-5.3-flash,nous:upstage/solar-mini-4-5:free,nvidia:nvidia/nemotron-3-ultra-550b-a55b,groq:openai/gpt-oss-120b`.
   Restarted with `launchctl kickstart -k gui/501/com.hermes.llm-router`; `/health`
   returns four legs.
4. `fleet.yaml` was edited by hand in `model.chain` and per-profile `env` only;
   those blocks are gone now (both are read from each profile's `config.yaml`).
   `fleet-check --adopt` no longer exists, deliberately: it regenerated the
   declaration from the machine and would have blessed the 74 rail drifts that
   are a separate open question (declared gemini-first vs the live state).

## Proof

End to end, one real Hermes turn on the NVIDIA leg:

```
hermes -z "$(cat /tmp/leg3-prompt.txt)" --provider nvidia \
       -m nvidia/nemotron-3-ultra-550b-a55b --usage-file /tmp/nvidia-leg3.json
→ NEMOTRON-OK deepseek/deepseek-v4.1-flash          (it read config.yaml and answered)
  WALL 15.45 s · model nvidia/nemotron-3-ultra-550b-a55b · provider nvidia
  input 126,066 · output 152 · cache_read 56,992 · cost 0.0 · api_calls 2 · exit text_response(stop)
```

Failover proven, primary deliberately dead: with `model.provider: deepseek`
(that account answers 402), a turn came back in 8.82 s from `provider: nvidia`,
`model: nvidia/nemotron-3-ultra-550b-a55b`, `failed: False`. The model block was
then restored and a control turn answered from `openrouter` again. This is the
check that matters most — a fallback that silently answers from another provider
is invisible in the text and visible only in the receipt.

`hermes fallback check --live`, default profile: nvidia 1547–2376 ms `ready`,
nous 1875–2844 ms `ready`, both `api_mode: chat_completions`. All eight profiles
report the same two legs `ready (static)` with `chat_completions`.

Post-switch re-checks passed: `model` shows `provider: openrouter`,
`base_url: ''`; `provider_routing` still pins `deepseek/deepseek-v4.1-flash` to
`only: [DeepInfra]` and did not follow the fallback leg; `fleet-check --only
model` reports 0 findings.

## Two traps found while proving it

**`--provider X` is not a failover test.** An explicit provider override
bypasses the chain entirely: pointed at groq with a 30k prompt, Hermes refused
locally ("conversation has grown too large… couldn't shrink it enough"), wrote a
receipt with `provider: custom`, 0 tokens, `failed: True`, and never tried the
next leg. To exercise the chain you must break the *primary*, not name another
provider.

**`.env` beats the process environment.** `OPENROUTER_API_KEY=<invalid> hermes
-z …` still answered from OpenRouter at 27k input tokens, because Hermes loads
`.env` over the environment. You cannot simulate a dead primary that way; you can
by pointing `model.provider` at a provider that actually fails.

## Applied state — rollback literals

```
# all nine configs, to go back to the pre-NVIDIA chain:
[{"provider":"nous","model":"upstage/solar-mini-4-5:free"},{"provider":"groq","model":"openai/gpt-oss-120b"}]

# scripts/models/start-llm-router.sh:20
export LLM_ROUTER_CHAIN="openrouter:z-ai/glm-5.3-flash,nous:upstage/solar-mini-4-5:free,groq:openai/gpt-oss-120b"

# fleet.yaml backup
fleet.yaml.bak-20261214-pre-nvidia
# config.yaml + 8 profile configs, pre-change copies
~/.hermes/cache/scratch/pre-nvidia-20261214/   (scratch: prunes after 24 h idle)
```

The `NVIDIA_API_KEY` lines can stay in `.env` harmlessly after a rollback.

## Boundary

NVIDIA's terms scope free NIM access to **prototyping and evaluation**;
production use requires NVIDIA AI Enterprise. A single-user fleet on a free key
is a prototyping backstop, not an unlimited production pipe. If OpenRouter runs
dry and the fleet lives on this leg for days, that is outside the licence's
stated purpose and should be said plainly rather than discovered later.

## Superseded 2026-12-20 (W111)

- **`nvidia/nemotron-3-ultra-550b-a55b` is DEGRADED upstream.** NVIDIA answers
  `400 DEGRADED function cannot be invoked`, and OpenRouter's `:free` variant routes to
  the same dead backend, so a cron job pinned to it fails every run. The 3/3 PASS above
  no longer holds; a recorded PASS is good only for the day it was measured. The live
  NVIDIA leg is `nvidia/nemotron-3.5-lightning-30b-a3b` (30k probe PASS, 1.7 s).
- The chat chain is now five free legs across five providers: nous
  `upstage/solar-mini-4-5:free` → gemini `gemini-3.1-flash-lite` → nvidia
  `nvidia/nemotron-3.5-lightning-30b-a3b` → openrouter
  `nvidia/nemotron-3.5-lightning:free` → groq `openai/gpt-oss-120b`. The first four carry
  a full turn; Groq's free tier is 8,000 TPM / 100 requests a day, so it only serves
  short prompts and sits last.
- `hermes fallback check --live` is a false green for exactly this reason (the trap this
  runbook already names). `scripts/checks/test-leg3-30k.sh` is the gate.
- The warning above about `--provider X` still stands: to test failover, break the primary
  with `config set model.provider`, do not pass `--provider`.
