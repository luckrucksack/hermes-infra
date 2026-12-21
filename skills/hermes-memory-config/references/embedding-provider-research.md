# Embedding Provider Research for TencentDB Gateway

## DeepSeek — No Embedding API

**Verified:** July 2026 via the official `/models` endpoint.

DeepSeek's API at `https://api.deepseek.com/models` returns only two models:
- `deepseek-v4-flash`
- `deepseek-v4-pro`

Both are chat/reasoning models with completion endpoints. There is no embeddings endpoint, no `text-embedding-*` model, and no dedicated vector embedding service.

The standard practice for RAG with DeepSeek (per the DeepSeek community) is to use a **separate embedding model** — either a local one (sentence-transformers, node-llama-cpp) or a paid one (OpenAI, Voyage, Cohere).

**Implication:** The `MEMORY_TENCENTDB_LLM_MODEL=deepseek-chat` env var only controls the LLM used for memory extraction/persona generation, not embedding. Do not try to point the embedding config at `https://api.deepseek.com/v1` — it will 404 or return garbage.

### Pitfall: Assume the user's chat provider has embeddings

Do NOT assume the provider Hermes uses for chat (DeepSeek, etc.) also offers
an embedding API. Always verify by checking the provider's `/models` endpoint
or pricing page before recommending them as the embedding backend. DeepSeek
specifically has NO embedding API despite popular assumption — you'll waste
a round-trip if you don't check first.

## Free NVIDIA Model via OpenRouter (discovered Jul 2026)

OpenRouter hosts a **completely free** embedding model that can serve as the TencentDB gateway's embedding backend.

- `nvidia/llama-nemotron-embed-vl-1b-v2:free` — $0/M tokens, 2048d max (Matryoshka)
- Text-only sibling also available: `nvidia/llama-nemotron-embed-1b-v2:free`
- **Matryoshka dimensions:** 384, 512, 768, 1024, 2048
- Recommended: **768** (good quality, reasonable storage footprint)
- **MUST set `sendDimensions: false`** — these models reject the `dimensions` field in request bodies
- 131K context window
- 100% provider uptime on OpenRouter
- Tracks as: `embeddingService: true` on the health check

**Config in `tdai-gateway.yaml`:**
```yaml
memory:
  embedding:
    enabled: true
    provider: openrouter
    apiKey: ${OPENROUTER_API_KEY}
    baseUrl: https://openrouter.ai/api/v1
    model: nvidia/llama-nemotron-embed-vl-1b-v2:free
    dimensions: 2048
    sendDimensions: false
```

**CRITICAL: Matryoshka dimension matching**
This model supports Matryoshka (variable output dimensions: 384/512/768/1024/2048).
BUT with `sendDimensions: false`, the model defaults to **2048** — the configured
`dimensions: 768` is silently ignored and a mismatch occurs at query time:
```
Dimension mismatch for query vector for the "embedding" column. Expected 768 dimensions but received 2048.
```
The vectors stored during capture are 2048d, but the query is built expecting 768d.
**Fix:** either set `dimensions: 2048` (matching the default), or set `sendDimensions: true`
if the model supports it (this one does NOT). Always check gateway logs after restart
to verify the actual embedding dimensions in use.

### Free NVIDIA model — real-world vs benchmarks

Most embedding benchmark comparisons (MTEB) don't have a single score for this 1B model,
but the 8B sibling (llama-embed-nemotron-8b) scored 69.46 MTEB average — ranked #4
on the MMTEB leaderboard as of mid-2026. The 1B is an efficiency-optimized variant.

**Key insight from human feedback:**
Benchmark scores can be misleading. One Reddit user reported Qwen3-Embedding-0.6B
"amazing on benchmarks but really really subpar in real world" — poor semantic
understanding, scores bunched together, matching on irrelevant things (though the
model author claimed this was a pad-token inference bug, fixed in later tooling).

**Tiered approach to choosing:**
| Tier | Model | Cost | Real-world confidence |
|---|---|---|---|
| Free baseline | nvidia/llama-nemotron-embed-vl-1b-v2:free | $0 | Good — NVIDIA NeMo production line |
| Budget paid | openai/text-embedding-3-small | $0.02/M | Proven in production, known MTEB 62.26 |
| Upgrade path | Qwen3-Embedding-4B | $0.02/M | Strong benchmarks (MTEB 69.45), newer |
| Premium | Qwen3-Embedding-8B | ~$0.05/M | MMTEB 70.58, open-weight |

For the typical use case (D&D campaign notes, conversation memory, personal RAG),
even the free NVIDIA model is overkill — the main bottleneck is retrieval quality
from the FTS+hybrid pipeline, not the embedding model ceiling. Stick with free
unless you notice real retrieval failures.

### OpenRouter (paid fallback)
- `baseUrl: https://openrouter.ai/api/v1`
- Models: `openai/text-embedding-3-small` (1536d, ~$0.02/1M)
- Reuses existing OpenRouter API key
- Send dimensions: `true`

### Local Python server
- `sentence-transformers/all-MiniLM-L6-v2` via FastAPI wrapper
- 384 dims, 90MB model, MPS-accelerated on Apple Silicon
- Zero ongoing cost
- Standalone process on port 8421
- Config: `sendDimensions: false` (BGE/MiniLM reject unknown dimensions param)

### Voyage AI (Gemini's recommendation)
- `voyage-4-large`: 0.10/1M tokens — more expensive than OpenRouter
- `voyage-3-lite`: $0.01/1M tokens — cheapest commercial option

## Three-Layer Embedding Lock in Gateway Code

The gateway source has three independent gates that all must pass:

1. **`config.ts` (config parser)**: Blocks `provider: "local"` — treats it as disabled with error message. Only `provider: "none"` (default) or a remote provider string (e.g. "openai", "deepseek", "openrouter") pass through.
2. **`factory.ts` line 99** (`src/core/store/factory.ts`): Gate condition:
   ```typescript
   if (config.embedding.enabled && config.embedding.provider !== "local" && config.embedding.apiKey)
   ```
   All three must be true. Without `apiKey`, embedding is disabled.
3. **`embedding.ts` (fallback)**: Has a fallback to `LocalEmbeddingService` (node-llama-cpp + embeddinggemma-300m) when config is undefined or empty. But `factory.ts` never enters this code path — it constructs the config object before calling `createEmbeddingService`, so the fallback never fires in practice.

**Net effect:** You cannot enable embedding with just `enabled: true`. You need a remote provider with apiKey, baseUrl, model, and dimensions.

## Gateway embedding config (file shape + verification)

**Before building anything:** Research the gateway's own docs first.
Read `~/.memory-tencentdb/node_modules/@tencentdb-agent-memory/memory-tencentdb/README.md`
(especially the embedding config table) and check `config.ts` / `factory.ts`
source to understand what the gateway actually expects. Prefer the standard
approach over custom solutions — in most cases the gateway just needs an
OpenAI-compatible endpoint, not a hand-rolled integration.

The gateway uses an OpenAI-compatible embeddings endpoint. The "local" provider
is blocked at the config parser — use a remote or locally-hosted endpoint.

**CRITICAL:** Embedding config must be nested under `memory:`, NOT at top level.

```yaml
memory:
  embedding:
    enabled: true
    provider: openrouter            # any non-"none" value
    apiKey: ***   # env var expansion supported
    baseUrl: https://openrouter.ai/api/v1
    model: openai/text-embedding-3-small
    dimensions: 1536
    sendDimensions: true
```

OpenRouter uses the existing OpenRouter API key — zero new infrastructure. The
free NVIDIA model tracks as `embeddingService: true` on the health check.

**Paid fallback:** `openai/text-embedding-3-small` (1536d, ~$0.02/1M) and
`openai/text-embedding-3-large` (3072d, ~$0.13/1M).

### Health check after config change

Old memories (stored before embedding was enabled) always search via FTS only —
`strategy: "fts"`. Only new captures after the config change will use
`strategy: "hybrid"`. Test with a fresh `session_key`:

```bash
curl -s -X POST http://127.0.0.1:8420/capture \
  -H "Content-Type: application/json" \
  -d '{"session_key": "verify-embedding", "user_content": "...", "assistant_content": "..."}'
# Wait ~5s for L1 extraction, then search:
curl -s -X POST http://127.0.0.1:8420/search/memories \
  -H "Content-Type: application/json" \
  -d '{"query": "...", "limit": 3}' | python3 -c "import json,sys;print(json.load(sys.stdin).get('strategy','?'))"
# Expected: "hybrid"
```

Check gateway logs after restart to confirm — look for `Embedding OK, dims=N` in
the search output.

### Local embedding server (offline alternative)

A local Python FastAPI server is pre-built at `~/.hermes/embedding-server/server.py`.
Uses `sentence-transformers` with `all-MiniLM-L6-v2` (384d, 90MB, MPS-accelerated).

To switch to local:

```yaml
memory:
  embedding:
    enabled: true
    provider: localhost
    apiKey: ***
    baseUrl: http://127.0.0.1:8421/v1
    model: all-MiniLM-L6-v2
    dimensions: 384
    sendDimensions: false
```

Start the local server first:

```bash
~/.hermes/embedding-server/bin/python3 ~/.hermes/embedding-server/server.py &
```
