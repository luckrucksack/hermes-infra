# TencentDB Gateway: Cost & Tuning Reference

Verified 2026-08-13 against the live stack (default profile :8420, ttrpg :8421)
and the DeepSeek API price hike announced 2026-08-13 (effective 08-16).

## The cost event (context for why tuning matters)

DeepSeek native API moved to peak/off-peak billing (peak = 01:00–04:00 and
06:00–10:00 UTC; off-peak = half of peak) and gutted the ~95% cache-hit
discount. Practical consequence for the gateway: input tokens are
near-full-price, so per-turn injected context AND every extraction call cost
significantly more. Levers below cut both.

## Where the gateway's token burn lives

1. **Extraction LLM calls** (L1/L2/L3 synthesis): the biggest controllable
   bill; model + cadence knobs below.
2. Recall injection: size of memory context sent into the agent's prompt
   each turn (capped by item count + char budget).
3. Embeddings: separate API; use free-tier or local to zero this out.

## Env inventory (from ~/.hermes/.env, via launchd wrapper)

- `TDAI_LLM_MODEL` extraction model. On OpenRouter format: `deepseek/deepseek-v4-flash` (cheapest capable tier). The old native `deepseek-chat` / `deepseek-flash` names are RETIRED: use `provider/model` format for any OpenRouter endpoint.
- `TDAI_LLM_BASE_URL` / `TDAI_LLM_API_KEY` any OpenAI-compatible endpoint. Default on this stack is OpenRouter.
- `MEMORY_TENCENTDB_LLM_BASE_URL`, `MEMORY_TENCENTDB_LLM_API_KEY`, `MEMORY_TENCENTDB_LLM_MODEL` duplicate set consumed by the Python-side supervisor when spawning profile stores. Keep these in sync with `TDAI_LLM_*`.
- `TDAI_GATEWAY_CONFIG` path to `tdai-gateway.yaml`; MAY contain a literal unexpanded `$HOME` expand before reading.
- `TDAI_GATEWAY_API_KEY` Bearer auth for the v2 admin API.

## Gateway config knobs (tdai-gateway.yaml, nested under `memory:`)

- `memory.embedding` provider/baseUrl/model/dimensions/sendDimensions
  (see SKILL.md Embedding Configuration; Matryoshka mismatch pitfall).
- BM25 language: set `en` for English conversations (default `zh`/jieba
  degrades recall and causes wasted repeat searches). Exact key lives in the
  gateway's config schema, check `config.ts` in the plugin dir.
- `capture.l0l1RetentionDays` L0/L1 pruning; disk-only, not tokens. 0 = keep
  forever (default).

## Cadence defaults (plugin)

- L1 extraction: every 5 turns.
- L2 persona synthesis: every 50 new memories.
- To cut extraction cost: stretch L1 cadence (e.g. every 10 turns): narrative
  facts change slowly and L0 raw is always retained for exact recall. Do NOT
  stretch persona cadence (quality).

## Profile isolation pattern

Each Hermes profile runs its own gateway on its own port with its own data
dir (the default profile on 8420; each named profile on the port in its store's
`.gateway-port` record). A profile's gateway config is NOT under the
profile dir, locate it via `TDAI_GATEWAY_CONFIG` in that profile's `.env`.
A profile whose gateway isn't running is dormant (its memory cron never
fires, empty `profiles/<name>/cron/executions.db` is the diagnostic).

## Extraction provider selection (verified 2026-10-25)

TDAI background work is the easiest class of LLM labor, structured extraction,
classification, summarization, markdown-scene editing. Any competent open model in
the 8–120B range matches or beats the old `deepseek-flash`; the L1/L2/L3 prompts
are not frontier-only. So the provider rule is: **cheapest permanently-free pipe
that still does tool calling** (L2/L3 scene/persona run file read/write/edit tools).

- **Genuinely free ≠ `:free`.** OpenRouter's `:free` variants are promotional:
  ~20 RPM / 50–1000 RPD by lifetime spend, pullable anytime. Fine for embeddings,
  not for a production memory backend the user must not notice.
- **Groq free tier is permanently free** (hosting business, not a promo): open
  models, OpenAI-compatible `/v1/chat/completions`, ~30 RPM / ~500 K tok/day,
  far above TDAI's ~10–50 background calls/day. No card required.
- Model slugs drift: never hardcode from memory. `llama-3.3-70b-versatile`
  is dead on Groq (Oct 2026); the live list for a fresh key was 11 models.
  Probe first: `curl -s -H "Authorization: Bearer $KEY"
  https://api.groq.com/openai/v1/models | jq -r '.data[].id'`, a
  `model_not_found` error means the KEY is fine; only the slug is stale.
- Verify tool calling before committing: the plain-text smoke test passing
  doesn't mean L2/L3 work. Send one request with a `tools:` array and confirm
  `tool_calls` comes back non-empty. Chosen and verified: `openai/gpt-oss-120b`
  (free on Groq, 120 B, tool calls work).

  Capability shape (Oct 2026): elite at tool calling, instruction-following
  (IFBench ~69%), coding (SWE-bench Verified ~62%, LiveCodeBench ~88%) and
  math (AIME ~93–96%); weak at long-horizon agentic work (AA Agentic Index
  ~6%) and prone to hallucination on open-ended generation. Neither weakness
  matters for extraction, it operates on the user's own conversation data
  (knowledge cutoff irrelevant) and needs structure-following, which is its
  strength. As a CHAT model it would be a real downgrade from v4-flash: keep
  it on background/fallback duty, not the front line.
- Local (Ollama) is the privacy play: zero rate limits, nothing leaves the
  machine (matters for the ssdi legal/medical store), but an 8 GB M1 running the
  full stack caps you at ~7–8B Q4 and competes for RAM; Groq wins on this box.
- OpenAI has no permanent free production tier: signup credits died; the
  remaining "free" is an opt-in program gifting daily tokens in exchange for
  sharing your API traffic. Disqualifying on privacy posture alone.

## Audit commands

```bash
# Which model extracts memories
grep -E "^TDAI_LLM_MODEL=" ~/.hermes/.env

# Gateway config + health
cat "$(grep -E '^TDAI_GATEWAY_CONFIG=' ~/.hermes/.env | cut -d= -f2- | tr -d '"'"'"'"'"'"' | sed 's|\$HOME|'"$HOME"'|')"
curl -s http://127.0.0.1:8420/health | python3 -m json.tool

# launchd restart after .env edit
launchctl kickstart -k gui/$(id -u)/com.hermes.tencentdb-gateway
```

## LLM failover router: provider slot notes (HISTORICAL)

These are findings if a slot is ever re-added, not a description of what is live.
The live chain is set only in plist `LLM_ROUTER_CHAIN` and shown by the router's
`/health` (2026-11-10: `openrouter:openrouter/free,deepseek:deepseek-flash`;
Groq, Mistral and Gemini were dropped 2026-11-06).

- **Groq:** its Cloudflare WAF 403s (error 1010) Python's default
  User-Agent, the router must send `User-Agent: curl/8.4.0` or Groq is
  skipped on every request (observed live: 403 then openrouter 200). Groq's
  8k-TPM free tier 413'd extraction payloads >8k tokens, which is why it left
  the chain.
- **Mistral slot lessons (verified 2026-11-01):** (a) mistral.ai TLS fails on
  macOS system Python's thin CA store (`CERTIFICATE_VERIFY_FAILED`), the
  router now runs on the hermes venv python and passes a certifi context;
  (b) the free key rate-limits bursts (429 on sequential probes), Mistral is
  a fallback slot, never the sole/head provider; (c) [historical, Mistral is
  no longer in the chain] ordering was groq-first: groq answered small
  payloads in ~300ms, mistral caught the big ones groq 413s on,
  openrouter/free was last resort (slow: 11–39s).
- **Gemini slot:** AQ.-prefixed keys are valid (verify via
  `GET /v1beta/models?key=` → 200); NEVER trust model names in error text.
  gemini-3.8-flash is a real catalog model but ~30s for a tiny request on this
  key, so the router code bans it (`BANNED_GEMINI_MODELS={"gemini-3.8-flash"}`;
  other Gemini models stay allowed); slot model stays gemini-3.5-flash, ~2s.
  `gemini-flash-latest` alias TIMES OUT (HTTP 000). functionCall-bearing
  payloads get 400 `missing thought_signature` from flash models, so gemini
  only serves tool-free requests and falls through to openrouter on extraction
  payloads (by design, harmless).
- Scripting against the router: gpt-oss-120b is a reasoning model:
  responses carry `message.reasoning` plus `message.content`; content can be
  empty when `max_tokens` runs out on reasoning (`finish_reason: "length"`).
  Budget max_tokens for reasoning + answer, and when content is empty fall
  back to the `reasoning`/`reasoning_content` field (or its last JSON block).
  Groq free tier 413s requests beyond the model context (big inputs + big
  max_tokens) and 429s on TPM bursts; keep scripted batches small (≤4 pairs
  for judgment calls) with backoff retries, the router then falls to
  openrouter/free, which is slow (26–92s observed). Pattern proven in
  `~/.hermes/scripts/memory/memory-contradiction-scan.py`.
- **Embeddings: NO cross-model fallback, watchdog instead.** The store is
  fixed at 2048 dims (vec0) and vectors live in one space, a mistral-embed
  (1024d) fallback would corrupt inserts/retrieval silently. Insurance is
  `event-watch.sh` probing :8420/health each tick (embedding service status),
  the watchdog wakes me the moment it flips. Keep OpenRouter nemotron as the
  single embedding provider.
- **Document OCR:** `~/.hermes/scripts/mac/mistral-ocr.py` mistral-ocr-latest
  (free key) via curl with local pymupdf fallback (installed in the tools
  python); exits 1 loudly if both fail. Mistral OCR share the key's throttle:
  a 429 surfaces as empty markdown → script falls back and says which engine
  served.

Router logs one line per attempt to `~/.hermes/logs/llm-router.log`; its own
`/health` shows the active chain. Restart:
`launchctl kickstart -k gui/$(id -u)/com.hermes.llm-router`.
