# Free & Cheap AI API Providers (Researched 2026-08-31)

Investigated during the v0.21.0 update session when the user asked about
"crazy deals" and new LLM aggregators with "Go" in the name.

## The "Go" providers (both NOT usable as Hermes backends)

- **Command Code Go** ($1/month, $10 credits): CLI-only at the Go tier. No
  OpenAI-compatible API key. GOAT ($10/mo) or higher required for API access.
  Not usable as a Hermes provider at the budget tier.
- **OpenCode Go** ($10/month): Subscription to the OpenCode coding agent.
  Curated Chinese models (GLM-5.2, DeepSeek V4 Flash, Hy4). Not an API
  router — no OpenAI-compatible endpoint for external agents.

## Newly added Hermes providers (v0.21.0 catalog)

- **Ramp Router** (router.com): Unified API to switch between Google, AWS,
  Together AI, Baseten, Crusoe. Free routing through end of 2026, $26 free
  credits for new users. Enterprise-oriented (Ramp = fintech). Worth testing
  as a fallback if OpenRouter gets expensive.
- **Nebius Token Factory**: ~$1 trial credit for 60+ open-source models.
  OpenAI-compatible. DeepSeek V4 Flash runs on it. Needs card on file.
- **CommandCode Provider API**: $15/mo pay-as-you-go plan. All models at
  list price (no markup). ZDR support. Not tested on this stack.

## Free providers (no API key, or free tier usable with Hermes)

- **z.ai / GLM** (native Hermes `zai` provider): GLM-4.7-Flash and
  GLM-4.5-Flash are completely free via API, no credit card. Just set
  `GLM_API_KEY` in `.env`. Already a first-class Hermes provider.
- **Groq**: Free forever, no credit card needed. 30 RPM / 14,400 requests/day.
  Llama and open models at very high speeds. OpenAI-compatible endpoint.
  Good auxiliary/fallback candidate.
- **Google AI Studio** (via OPENAI-COMPATIBLE endpoint): Gemini models,
  generous free tier. Hermes supports Google via native provider or
  custom OpenAI-compatible endpoint.
- **NVIDIA NIM**: Free tier, enterprise-grade models. Requires signup.
- **BazaarLink**: Free AI API key with auto:free routing. Not independently
  verified on this stack.
- **AIMLAPI.com**: 1000+ models free tier, claims no credit card needed.
  Not independently verified.

## Free-tier API directory (2026-08-21)

`mnfst/awesome-free-llm-apis` on GitHub lists 34+ providers with permanent
free tiers. Prioritize for Hermes: OpenAI-compatible endpoint + no-card
signup. The top candidates are already above.

## Cost philosophy for this user

- Current stack (OpenRouter default, DeepSeek fallback) is winning.
  Switching providers saved ~50% after the 08-22 DeepSeek price hike.
- Free tiers are best used off-agent (direct API calls from cron/scripts)
  rather than as auxiliary model slots, where rate caps and latency
  variability are tolerable.
- z.ai's free Flash models are the most underutilized asset: native Hermes
  provider, zero setup cost, already supported.
