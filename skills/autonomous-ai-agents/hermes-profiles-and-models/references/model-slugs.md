# Known Provider Model Slugs

This is a living reference. Provider/model slugs change over time — verify with `hermes model` or the provider's documentation when a slug doesn't work.

## Nous Portal

| Model | Slug | Notes |
|-------|------|-------|
| Tencent Hy3 (free) | `tencent/hy3:free` | Two-week promo; `:free` suffix is REQUIRED |
| Tencent Hy3 (paid) | `tencent/hy3` | No suffix = paid meter |
| Various OpenRouter | `openrouter/<model>` | Mirrors OpenRouter's model slug format |

Slugs are passed as `model.default` in `config.yaml`. The provider key is `nous`.

## DeepSeek (via OpenRouter — this user's primary pipe)

Provider key: `openrouter`. The OpenRouter catalog auto-discovers models; config aliases
are for CLI `/model` shortcuts, not WebUI visibility. These are the relevant versioned
snapshots — verify release dates against the provider's page before acting on the slug.

| Slug | Display label | Release | Approx cost /1M | Notes |
|------|--------------|---------|-----------------|-------|
| `deepseek/deepseek-v4-flash` | DeepSeek V4 Flash (0423) | Apr 24, 2026 | $0.09 / $0.18 | Old flash, cheapest agent model |
| `deepseek/deepseek-v4.1-flash` | DeepSeek V4.1 Flash | Sep 10, 2026 | $0.006 / $13.11 | New CED arch, beats V4 Pro |
| `deepseek/deepseek-v4-pro` | DeepSeek V4 Pro (0423) | Apr 24, 2026 | $0.88 / $1.76 | Old Pro |
| `deepseek/deepseek-v4-pro-0813` | DeepSeek V4 Pro (0813) | Aug 12, 2026 | $0.25 / $8.00 | New Pro, GA version |

`deepseek/deepseek-v4.1-pro` does NOT exist on OpenRouter (404). No v4.1 Pro has been
released as of Oct 2026.

## Native DeepSeek API

Provider key: `deepseek`. API base: `https://api.deepseek.com/v1`. Auth: `DEEPSEEK_API_KEY`.  
Native slugs omit the `deepseek/` prefix: `deepseek-v4-flash`, `deepseek-chat`, etc.  
These DO NOT work under the `openrouter` provider and vice versa.

| Model | Slug | Notes |
|-------|------|-------|
| DeepSeek V4 Pro | `deepseek-v4-pro` | Full-capability model |
| DeepSeek V4 Flash | `deepseek-v4-flash` | Faster/lighter variant, rolling latest |

Verify available models directly: `curl -s https://api.deepseek.com/v1/models -H "Authorization: Bearer $DEEPSEEK_API_KEY"`

The Hermes model catalog may show additional entries like `deepseek-v4-flash-0731` (a frozen OpenRouter snapshot). These do NOT exist on the native DeepSeek API and will fail if selected while using the `deepseek` provider. Use model aliases to pin to the confirmed model names above.

## OpenRouter

Use the OpenRouter model slug (e.g. `anthropic/claude-sonnet-4`, `google/gemini-3-flash-preview`) with provider key `openrouter`.

## Fallback Chain Config Pattern

```yaml
model:
  default: tencent/hy3:free
  provider: nous
  context_length: 256000
fallback_providers:
  - provider: deepseek
    model: deepseek-chat
```

`fallback_providers` is an array at the top level of `config.yaml`. Hermes tries the primary model first; if it fails (rate limit, down, exhausted) it walks the fallback list in order.
