# Token Reduction Papers & Provider Details

Research conducted July 2026. All papers are on arXiv and freely accessible.

---

## Paper 1: Entropy Gate (arXiv:2606.03739, June 2026)

**Title:** "Entropy Gate: Entropy Quenching for Near-Lossless Token Compression in LLM Pipelines"

**Key results:**
- Phase 1 heuristic: 40-60% compression with near-lossless semantic preservation
- Context deduplication alone: 50-70% savings on repeated blocks
- Combined with external memory: 88-96% total reduction for agentic workloads
- Deploys as OpenAI-compatible HTTP proxy (stateless, model-agnostic)
- Output-side quenching further reduces response overhead

**How it works (simplified):** Models token "information energy" using statistical, structural, and positional components. Progressively freezes out low-energy tokens via a cooling schedule. A fidelity gate halts when quality would degrade.

**Status:** Paper only (June 2026). Not yet open-sourced. Watch for GitHub release.

---

## Paper 2: MosaicKV (arXiv:2607.00760, July 2026)

**Title:** "MosaicKV: Serving Long-Context LLM with Dynamic Two-D KV Cache Compression"

**Key results:**
- Up to 16× attention speedup
- 4.8× lower decode latency
- 7.3× higher throughput
- 3× memory reduction
- Only 1.76% average accuracy loss on LongBench and RULER

**How it works:** Compresses KV cache in both sequence and channel dimensions simultaneously, using non-uniform importance distribution. Identifies important elements per KV vector and selects compression strategies at segment granularity. Uses underutilized GPU/CPU for compressed cache management.

**Status:** Paper only (July 2026). Infrastructure-level — requires model serving changes.

---

## Paper 3: CoACT (arXiv:2607.02911, July 2026)

**Title:** "CoACT: Action-Preserving Observation Compression for Coding Agents"

**Key results:**
- Reduces total token consumption by 33.0% on SWE-bench Verified
- Maintains task-solving effectiveness close to uncompressed agent
- Tested with three agentic models

**How it works:** Trains a lightweight compressor that shortens environment observations (like terminal output, file contents) before they enter the context. Uses "Next-Action Preservation" (NAP): a compressed observation must induce the same next action as the raw one. Training: teacher model generates candidates, action-preservation reward filters them, length-reduction reward picks the best.

**Status:** Paper only (July 2026).

---

## Paper 4: Behavior-Equivalent Token (arXiv:2511.23271, Nov 2025)

**Title:** "Behavior-Equivalent Token: Single-Token Replacement for Long Prompts in LLMs"

**Key results:**
- Up to 3000× reduction in prompt length
- Retains ~98% of downstream performance
- No model internals access needed
- No auxiliary compression models needed
- No labeled responses needed

**How it works:** Three-stage training framework that learns a single [BE] token for each prompt:
1. Trains [BE] to encode natural-language content via reconstruction
2. Distills the prompt's downstream behavior into the token
3. Replaces the entire prompt with just [BE] at inference time

**Why this matters for Hermes:** Skills that are thousands of tokens could become single tokens. Drastic system prompt reduction.

**Status:** Paper only (Nov 2025).

---

## Paper 5: Structured Distillation (arXiv:2603.13017, March 2026)

**Title:** "Structured Distillation for Personalized Agent Memory: 11x Token Reduction with Retrieval Preservation"

**Key results:**
- Compresses exchanges from 371 to 38 tokens (11×)
- Best distilled config reaches 96% of verbatim MRR (0.717 vs 0.745)
- Best cross-layer setup slightly EXCEEDS best verbatim baseline (MRR 0.759)
- BM25 configurations degrade; vector search holds up

**How it works:** Each conversation exchange is compressed into a compound object with four fields:
- `exchange_core` — what happened
- `specific_context` — relevant details
- `thematic_room_assignments` — which topic it belongs to
- `files_touched` — regex-extracted file references

At 38 tokens per exchange, thousands of exchanges fit in a single prompt. Full verbatim source still available for drill-down.

**Status:** Paper with open-source implementation. Code: https://github.com/Process-Point-Technologies-Corporation/searchat

---

## Paper 6: ReasonAlloc (arXiv:2606.11164, June 2026)

**Title:** "ReasonAlloc: Hierarchical Decoding-Time KV Cache Budget Allocation for Reasoning Models"

**Key results:**
- Training-free (plug-and-play with existing token-eviction policies)
- Largest gains at small budgets (128-512 tokens)
- Specifically tested on DeepSeek-R1-Distill models
- Discovers "Reasoning Wave" — architecture-driven demand pattern in attention

**How it works:** Two-level budget allocation:
1. Offline layer-wise: captures "Reasoning Wave" pattern (how attention demand varies across layers)
2. Online head-wise: reallocates resources to information-rich heads during decoding

**Status:** Paper only (June 2026).

---

## Paper 7: KV Cache Recycling (arXiv:2512.11851, Dec 2025)

**Title:** "KV Cache Recycling to Expand Usable Context Capacity in Low Parameter LLMs"

**Key results:**
- Consistent speedups when prefix overlap exists between prompts
- No material degradation in output semantics
- No model modifications needed

**How it works:** Caches past KV activations, matches new prompts to cached entries via sentence embeddings. When a cached prompt is an exact prefix of new input, reuses the cached KV states and continues decoding from there.

**Status:** Paper only (Dec 2025). Tested on DialoGPT-medium (345M).

---

## Paper 8: LongGen / "A Little Goes a Long Way" (arXiv:2410.01485, Oct 2024)

**Title:** "A Little Goes a Long Way: Efficient Long Context Training and Inference with Partial Contexts"

**Key results:**
- 1.55× training speedup, 36% wall-clock time reduction
- 62% KV cache memory reduction during inference
- 1.67× prefilling speedup, 1.41× decoding speedup
- Extends context from 4K to 128K with 5B tokens of training

**How it works:** Hybrid attention architecture:
- 1/3 layers use full attention (maintains quality)
- 2/3 layers use efficient patterns: window attention + attention sink + blockwise sparse
- GPU-friendly memory access patterns for real efficiency gains

**Status:** Published (Oct 2024). Tested on Llama-2 7B and 70B.

---

## OpenRouter: Context Compression Plugin

**Documentation:** https://openrouter.ai/docs/guides/features/message-transforms

**What it does:** Removes or truncates messages from the MIDDLE of the prompt when the conversation exceeds context limits. Keeps the beginning (important context) and end (recent conversation).

**Key detail from OpenRouter docs:**
> "The middle of the prompt is compressed because LLMs pay less attention to the middle of sequences."

This is based on the well-documented "lost in the middle" phenomenon — models naturally focus on beginnings and endings more than middles.

**How to enable:**
```json
{
  "plugins": [{"id": "context-compression"}],
  "messages": [...],
  "model": "deepseek/deepseek-chat"
}
```

**Additional behavior:**
- For Anthropic Claude (max 1000 messages): when exceeded, keeps half from start and half from end
- For endpoints ≤8K context: context compression is ON by default
- For image-only models: skipped (preserves reference images)
- Works with any model

---

## OpenRouter: Prompt Caching

**Documentation:** https://openrouter.ai/docs/guides/best-practices/prompt-caching

**Providers that support caching (and their minimum token requirements):**
- DeepSeek: 90% discount on cached tokens
- Anthropic Claude: 90% discount, minimum varying by model
- OpenAI: varies by model
- Grok (xAI): supported
- Moonshot AI: supported
- Groq: supported
- Alibaba Qwen: supported

**Key optimization: Provider Sticky Routing**
Use `session_id` to ensure consecutive requests hit the same provider server — caching works at the server level, so routing to different servers resets the cache.

---

## Hermes Compression Config Reference

From `hermes-agent` skill and `config.yaml`:

```yaml
compression:
  enabled: true          # Enable/disable auto-compression
  threshold: 0.50        # Trigger when context is this % full (0-1)
  target_ratio: 0.20     # Compress oldest messages to this % of original
```

**How compression works in Hermes:**
1. Agent loop monitors context size
2. When `threshold` is reached, an auxiliary model compresses the oldest messages
3. Compressed version replaces full text at `target_ratio` of original size
4. Manual trigger available via `/compress` slash command
5. Auxiliary model handles quality — if it fails, check `auxiliary.*` config

**Diagnostic commands:**
```bash
hermes config | grep compression    # View current settings
hermes config set compression.threshold 0.30   # Lower trigger
hermes config set compression.target_ratio 0.10  # More aggressive
```
