# Gemini and the Google AI Pro credits

**Status: Gemini is out of the chat and aux chains (routing constitution, 2026-12-14).** Every
auxiliary slot runs `openrouter` / `z-ai/glm-5.3-flash`; the declared rail is
`~/.hermes/aux-rail-policy.json` and `fleet-check --only rail` diffs the live configs against it. The
Gemini key is still live for **memory embeddings** (`gemini-embedding-001`, 2048 dims) — that is the
one dependency left, and the weekly memory-store check watches it.

Everything below is the mechanics of the path, kept because it is measured and because the user may
want it back on the rail. If it is brought back, bring the rail with it: put the slots back in the
policy file and in the configs in the same pass, or the checker will report the difference.

## The 2026-12-07 exception, and why it was retired

- **Gemini-allowance exception (2026-12-07, the owner's standing order).** He pays ~$20/mo for Google AI Pro and wants real monthly use of it. Gemini-first is correct for the *auxiliary* tier (vision, compression, titles, triage, monitor, small classification/draft slots) — this overrides the "no Google closed tiers for routine work" rule for aux slots only. The main rail stays OpenRouter DeepSeek.
  - **The subscription quota is NOT reachable by an AI Studio API key — but the plan's monthly credits are, and that is the path that makes `provider: gemini` usable.** `provider: gemini` = free tier (measured: 20 requests/day **per model**; a 429 names the cap and says "upgrade your tier at ai.dev/rate-limit"). Free-tier buckets are per model, so spread aux slots across distinct models (3.1-flash-lite / 3.5-flash-lite / 3.6-flash / 3-flash-preview) instead of piling every slot on one. The bundled `google` plugin refuses a free-tier key outright for the default provider ("enable billing on your Google Cloud project and regenerate the key"), which is exactly what the credits buy.
  - **AI Pro/Ultra monthly Gemini API credits (verified from Google's own AI Studio docs, 2026-12-14).** Google AI Pro = **$10/month** in promotional Google Cloud credits, Ultra 5x = $40, Ultra 20x = $100; each monthly grant lasts 12 months and they accumulate (Pro banks up to ~$120). They apply to **any paid Gemini API key, in external applications** — so Hermes consumes them through the ordinary `provider: gemini` + `GEMINI_API_KEY` path, no OAuth and no plugin work. Claim flow in AI Studio (left menu → Claim monthly credits): pick project + key → link a Cloud Billing account and buy **at least $5 in Prepay** (a hard requirement — promotional credits only apply while the Prepay paid balance is above $0) → Redeem and Continue (accepts the Google Developer Program ToS, creates the profile automatically) → keep **auto-apply** checked so later grants land without revisiting. Eligibility: personal `@gmail.com` **primary subscriber only**, one Cloud Billing account, once per Google Account; Workspace accounts, AI Plus, and family-plan members cannot claim. Credits spend *before* the $5 deposit. Set a monthly project spend cap on the Spend page or the credits are a floor, not a ceiling.
  - **Order the claim by what it fixes:** the same key also carries the embedding calls, and the memory sidecar's daily-cap wall (a real, recurring failure — one key sat at its cap and a second absorbed 976 requests) disappears once the project is billing-enabled. Wire the paid key into the embedding env first, then add `gemini` as a chat/aux leg behind a working primary.
  - The subscription quota is the `solstice` provider (OAuth, scope `generative-language.peruserquota`, models gemini-4-hydrogen/neon/carbon + flash-lite). It is `hidden=True` until signed in: `hermes auth add solstice --no-browser` prints the consent URL and waits for the 127.0.0.1 callback. Signing in is the *user's* act — it grants a third-party OAuth client access to their Google account, so never click through it for them.
  - Never put Gemini on the **main** turn as a capacity plan: 20 RPD dies mid-session (a 2026-12-07 session burned its day on 503s + 429s). As a `fallback_providers` entry behind a working primary it is fine.
  - Every Gemini-first aux slot needs an explicit `fallback_chain` (OpenRouter), or a 429 breaks the task instead of degrading.
- Quality trumps price for **vision** specifically — screen-parse accuracy matters to the user.
- Verify model facts against the provider's live catalog (`GET /api/v1/models` with the key), never from training memory — the user's cutoff-awareness rule applies doubly to model claims. A `model_not_found` response means the KEY is valid and only the SLUG is stale: re-probe the catalog and pick a live ID (slugs drift without notice — Groq's `llama-3.3-70b-versatile` died while 11 current models remained on the same key). When the target task needs tools, also send one request with a `tools:` array — plain-text success does not prove tool calling works.
- When distinguishing model versions that share similar slug names (e.g. `deepseek/deepseek-v4-flash` vs `deepseek/deepseek-v4.1-flash`), check the provider's model page release date — OpenRouter lists a **Released** date per slug. The former was released Apr 24, 2026; the latter Sep 10, 2026. This confirms which snapshot the slug actually resolves to.

The exception is superseded: one pipe (OpenRouter) is the constitution, and `provider: gemini` costs
a separate credential surface per profile for a rail the fleet no longer runs. The credit claim
below is still worth doing — the credits also pay for the embedding calls, and the free-tier
per-model cap is what bites the memory store first.

## What the allowance actually is (measured, not assumed)

- `provider: gemini` on an AI Studio API key = **free tier**: 20 requests/day **per model**; a 429
  names the cap and points at `ai.dev/rate-limit`. Buckets are per model, so spread slots across
  distinct models rather than piling every slot on one.
- The subscription's own quota is **not** reachable by an AI Studio key. The plan's monthly credits
  are: claim them in AI Studio (project + billing-enabled key + a $5 Prepay deposit), and the credits
  are spent before the card. A billing-enabled key also removes the embedding daily-cap wall.
- Gemini's own `google` provider plugin is bundled; `GEMINI_API_KEY` is the env name.

## The credential trap

Per-profile auxiliary resolution reads the profile's **own** `.env`, not the shared pool, while
`hermes auth list` merges the pool and therefore looks fine. Six of the nine profiles had no
`GEMINI_API_KEY` of their own; `hermes doctor` refused every slot with *"no usable Gemini
credentials"*. Fix: the shared key propagated into each `.env` (mode 600, value never printed). Any
new profile needs the same line before a Gemini route can work.

## Solstice — the subscription allowance, if it is ever wanted

Free tier cannot consume a $20/mo subscription; the subscription is reachable only through
`solstice`, and signing in is a Google OAuth consent the user performs:

```bash
hermes auth add solstice --no-browser --timeout 43200   # 12 h window; prints the consent URL
```

Scope requested: `openid email profile` plus
`https://www.googleapis.com/auth/generative-language.peruserquota` (quota only). It is a per-user
quota, so one sign-in covers the whole fleet; the switchover is one config write per profile
(provider `solstice`, models from the per-user-quota list).

## Re-verify (all still live — they read the key, not the rail)

```bash
python3 ~/.hermes/profiles/music/audits/gemini_probe.py             # what the key reaches today
python3 ~/.hermes/profiles/music/scripts/gemini_usage.py            # month-to-date calls by provider
python3 ~/.hermes/profiles/music/audits/fleet_aux_probe.py ttrpg    # one real call, names the model
hermes auth list                                                    # is solstice signed in?
```

The rail-conformance job this used to feed (music cron `73705b154b5a`) is now the memory-store
check: embedding key present, L1 vector coverage above 90%.
