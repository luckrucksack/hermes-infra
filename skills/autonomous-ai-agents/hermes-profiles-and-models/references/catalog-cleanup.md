# Model Catalog Cleanup for Native Providers

When the model picker shows stale, dated, or irrelevant catalog entries alongside your native provider models.

## How catalog entries leak into the picker

The Hermes model catalog (at `model_catalog.url`) is a curated JSON manifest grouped by provider section. Even when your CURRENT provider is native (e.g. `deepseek`), the picker shows ALL catalog entries from ALL provider sections — not just your current provider's.

Example: the `deepseek-v4-flash-0731` "dated snapshot of v4-flash" lives under `openrouter` and `nous` provider sections in the catalog, but it still pollutes the picker when your provider is native `deepseek`.

## Investigation: find what's in the catalog

```bash
# Dump all flash-related entries and which provider sections they're under
curl -s https://hermes-agent.nousresearch.com/docs/api/model-catalog.json | python3 -c "
import json, sys
data = json.load(sys.stdin)
for provider_name, provider_data in data.get('providers', {}).items():
    for m in provider_data.get('models', []):
        mid = m.get('id', '')
        if 'flash' in mid.lower():
            print(f'{provider_name:>15} | {mid} | {m.get(\"description\",\"\")}')
"
```

## Targeted fix: exclude specific providers from the catalog

```bash
hermes config set model_catalog.excluded_providers '["openrouter", "nous"]'
```

This filters OUT all catalog entries from the listed providers while keeping the catalog enabled for others.

## What breaks? Nothing important.

- **Native provider models**: unaffected — they come from the provider's `/v1/models` API, not the catalog
- **Fallback providers**: unaffected — configured directly in `fallback_providers`, not through the catalog
- **Auxiliary models** (vision, compression, curator, etc.): unaffected — same reason
- **Model aliases**: unaffected — they're user-defined and resolve before the catalog

## Anti-pattern: DON'T disable the entire catalog

```bash
# WRONG — nukes every curated model across all providers
hermes config set model_catalog.enabled false
```

This is overkill and hides models you might want from providers you DO use. Use `excluded_providers` for targeted filtering instead.
