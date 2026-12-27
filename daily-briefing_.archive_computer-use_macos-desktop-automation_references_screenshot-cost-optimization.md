# Screenshot Token Cost Optimization

Deep-dive analysis of where tokens and dollars go in a `computer_use` capture
cycle, and how to cut 90%+ of that cost without losing capability. Written
against Hermes Agent + cua-driver as of July 2026.

## Token Burn Anatomy (per capture)

| Component | Raw Size | Tokens (est.) | % of Total |
|---|---|---|---|
| AX tree (1430 elements, markdown) | ~600K chars | ~150,000 | 70% |
| Screenshot base64 PNG (617KB) | ~200K chars | ~50,000 | 23% |
| JSON elements array (1430 items) | ~86K chars | ~21,000 | 10% |
| Vision analysis text from aux model | ~200 chars | ~50 | <1% |
| Element index summary (100 elements) | ~6K chars | ~1,500 | <1% |

**Key insight:** Vision model API costs are negligible (~$0.0000007/screenshot).
The real cost is the AX tree entering the main model's context window — both
in dollars and context budget consumed.

## Known Bug: max_elements Ignored in Aux Vision Path

**File:** `tools/computer_use/tool.py`, line 823-833

When screenshots route through `auxiliary.vision` (which happens whenever the
main model is text-only, e.g. DeepSeek), `_route_capture_through_aux_vision()`
returns the **full** `cap.elements` array — it ignores `max_elements`. Only
the `summary` text respects the cap.

```python
# BUG: line 829 — cap.elements is NOT truncated
"elements": [_element_to_dict(e) for e in cap.elements],
```

Compare with the text-only fallback path (line 653) which correctly uses
`visible_elements = cap.elements[:max_elements]`.

**Impact:** 1,430 elements (21K tokens) leak into every capture response
even when `max_elements=100`. Fixing this eliminates ~93% of the elements array.

## Optimization Levers (Ranked)

### 1. Fix elements array cap (code fix)
Truncate `cap.elements` to `visible_elements` in `_route_capture_through_aux_vision`.
~21K → ~1.5K tokens per capture.

### 2. Switch aux vision to Google native free tier
```bash
hermes config set auxiliary.vision.provider google
hermes config set auxiliary.vision.model gemini-3.1-flash-lite
```
Set `GOOGLE_API_KEY` in `~/.hermes/.env`. Free tier: 1,500 requests/day.
Eliminates OpenRouter markup; vision cost → $0.

### 3. Use `max_elements=30` by default
The model should pass `max_elements=30` on captures. Raise to 100 only when
`truncated_elements > 0` in the response. Saves ~70% on element index text.

### 4. Use `mode='ax'` when screenshot isn't needed
Pass `mode='ax'` to skip image capture entirely. Saves image capture latency,
aux vision call, and image resize time. Use when the element index from the
previous capture is still valid.

### 5. Expose `query` param for AX tree filtering (requires code change)
cua-driver's `get_window_state` supports a `query` parameter that filters the
AX tree to matching elements (case-insensitive substring). Exposing this in
Hermes' schema would let the agent ask for just `query="button"` or
`query="textfield"` instead of capturing the full tree. 95%+ reduction.

### 6. Expose `include_screenshot` param (requires code change)
cua-driver's `get_window_state` supports `include_screenshot=false` to skip
the screenshot grab. Useful when just re-indexing elements before a click.

## Vision Model Pricing (OpenRouter, July 2026)

| Model | $/M Input | Free Tier? | UI Reading |
|---|---|---|---|
| Gemini 3 Flash Preview | $0.0005 | ✅ Google native | Excellent |
| Gemini 2.5 Flash Lite | $0.00025 | ✅ Google native | Good |
| Gemma 4 26B | $0.00006 | ✅ Free model | Good |
| Qwen3.6-Flash | $0.0001875 | ❌ | Good |
| Qwen3-VL-8B | $0.000117 | ❌ | Moderate |
| GLM-4.6V | $0.0003 | ❌ | Good |
| MiniMax-M3 | $0.0003 | ❌ | Good |
| Llama 3.2 11B Vision | $0.000345 | ❌ | Moderate |

**Winner:** Google Gemini 2.5 Flash Lite (native, free tier).

## Local Models on Apple Silicon

Not recommended for M1 8GB systems:
- RAM pressure with browser + cua-driver + model simultaneously
- Accuracy significantly worse than Gemini Flash for UI element detection
- 2-5s latency vs 0.3-0.5s for API models
- miniCPM-V 8B (~5GB RAM) is the only borderline-viable option

Local models make sense for 16GB+ systems doing offline/batch work only.

## Projected Savings (10-cap session)

| Metric | Before | After | Reduction |
|---|---|---|---|
| Tokens | ~1,712,580 | ~15,000 | 99.1% |
| Dollars | ~$0.51 | ~$0.0045 | 99.1% |

Assumes: bug fix applied, Google free tier, max_elements=30, mode='ax' where possible.
