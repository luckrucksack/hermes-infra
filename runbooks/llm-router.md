# The LLM router: one chooser, both homes

`~/.hermes/scripts/llm-router.py` is an OpenAI-compatible fallback router. It
fronts the TencentDB memory gateway, whose config (`tdai-gateway.yaml` and the
`TDAI_LLM_*` keys in `~/.hermes/.env`) points at `http://127.0.0.1:8430/v1`.
It runs as a service on both machines: launchd `com.hermes.llm-router` on the
Mac, systemd user `hermes-llm-router` on the box. `start-llm-router.sh` owns the
chain, because launchd caches a job's environment at bootstrap.

## Policy

Free legs first, one cheap paid leg last, matching the fleet rule
(local, then free, then paid). Every attempt logs one line, so a fallback is
never silent. A request that names a model present in the chain gets that leg
FIRST, with the rest behind it: the memory gateway pins
`deepseek/deepseek-v4.1-flash`, so extraction never waits on a free leg.

## Chain (both homes)

```
nous:upstage/solar-mini-4-5:free          free
nvidia:nvidia/nemotron-3.5-lightning-30b-a3b  free
openrouter:nvidia/nemotron-3.5-lightning:free free
groq:openai/gpt-oss-120b                  free (8k TPM, so it sits last of the free)
openrouter:deepseek/deepseek-v4.1-flash   paid, the one cheap leg
```

A provider with no key is skipped, so a machine only runs the legs it can pay
for. Groq's 8k tokens-per-minute cap rejects long memory prompts, which is why it
is last among the free legs.

## Timeouts, and the reason beside each

Every value is short on purpose: a dead leg is abandoned in seconds, not minutes.

| Setting | Value | Reason |
|---|---|---|
| `LLM_ROUTER_TIMEOUT` | 15s | per attempt. `llm-router.log` shows real legs answer in 0.4-12s, so 15s catches a hang without cutting a working call. |
| `LLM_ROUTER_DEADLINE` | 45s | whole chain. Five legs at a 15s worst case would be 75s; the reserve keeps the total under a minute. |
| `LLM_ROUTER_RESERVE` | 5s | held back per later leg, so a stalling primary cannot starve the fallbacks. At the old 60s a 6-leg chain held back 300s and the loop broke before trying any provider. |
| gateway `timeoutMs` / `TDAI_LLM_TIMEOUT_MS` | 60000ms | was 240000 (4 min). Sits above the router's 45s chain deadline with headroom. |
| memory package `l1-extractor` / `l1-dedup` / `persona-generator` | 30s | was a hardcoded 180s. Reapplied after any reinstall by `scripts/patch-memory-timeouts.py`. |
| memory package `scene-extractor` | 60s | was a hardcoded 300s (the five-minute hang). Same re-apply script. |

Two ceilings live in update-managed code and cannot be set from config, so each
carries a re-apply script that must run after a reinstall or an update:
`scripts/patch-memory-timeouts.py` (the memory package) and
`scripts/patch-compression-floor.py` (Hermes's own compression floor, cut 300s to
120s; measured 2026-12-28: real compressions ran 5.4s to 61.7s, so 120s is about
twice the slowest seen).

## Provider keys

The fleet shares the OpenRouter, Groq, NVIDIA and Nous keys so either home can
run the free legs. Each home keeps its own copy in `~/.hermes/.env`; the value is
never printed and never leaves the machine it is on.

The Nous key is the exception to "a static copy works": on the Mac it is an OAuth
access token out of `~/.hermes/auth.json`, and it expires. When it does, the box's
router stops listing that leg (`[router] chain: ...` loses `nous`), the leg is
simply skipped, and the chain keeps running on the rest. To bring it back, copy
the Mac's current `providers.nous.access_token` into the box's `NOUS_API_KEY` and
restart `hermes-llm-router`. The durable fix is a credential issued to the box
(its own Nous login on that machine), so no token is shared at all.
