# TencentDB Gateway Config + OpenRouter Embeddings

## Config File Search Path

The gateway resolves `tdai-gateway.yaml` in this order:
1. `TDAI_GATEWAY_CONFIG` env var (explicit path)
2. `./tdai-gateway.yaml` in the process CWD
3. `<dataDir>/tdai-gateway.yaml` (default: `~/.memory-tencentdb/memory-tdai/`)

Hermes launches the gateway with CWD at the node_modules dir, so place config
in the data dir for reliability. Set `TDAI_GATEWAY_CONFIG` in `~/.hermes/.env`
to guarantee it survives restarts.

## YAML Structure — Nesting Matters

The gateway config type is `GatewayConfig { memory: MemoryTdaiConfig }`.
Embedding config is a child of `memory`, NOT a top-level key.
Cross-reference config.ts type definitions when in doubt.

```yaml
# ✅ CORRECT
memory:
  embedding:
    enabled: true
    provider: openrouter
    apiKey: ${OPENROUTER_API_KEY}
    baseUrl: https://openrouter.ai/api/v1
    model: openai/text-embedding-3-small
    dimensions: 1536
    sendDimensions: true

# ❌ WRONG — silently ignored
embedding:
  enabled: true
  ...
```

## Env Var Expansion

`${VAR}` in yaml expands at config parse time. Verify the variable exists in
the gateway process environment:
```bash
ps eww <gateway_pid> | tr ' ' '\n' | grep VAR_NAME
```

## Provider Values (from config.ts source)

- `"none"` — embedding disabled (default)
- `"local"` — **blocked at user-config level**, treated as disabled. Internal
  code supports node-llama-cpp but config.ts makes it unreachable.
- Any other string — treated as OpenAI-compatible remote. Requires all of:
  `apiKey`, `baseUrl`, `model`, `dimensions`.

## OpenRouter Embedding Models (tested 2026-07)

Only OpenAI embedding models route on OpenRouter. Test candidates by hitting
`POST /v1/embeddings` directly — `/v1/models` does not list embedding models.

| Model | Dims | Cost/1M | Verdict |
|---|---|---|---|
| `openai/text-embedding-3-small` | 1536 | $0.02 | ✅ Best value for retrieval |
| `openai/text-embedding-3-large` | 3072 | $0.13 | 6.5x cost, marginal MTEB gain |
| `openai/text-embedding-ada-002` | 1536 | $0.10 | Legacy, skip |
| Google, Cohere, Voyage, Jina, Nomic, Mistral | — | — | ❌ All HTTP 400 |

`text-embedding-3-small` is the correct choice for English memory retrieval
via OpenRouter. For local/offline, see `scripts/local-embedding-server.py`.

## Gateway Lifecycle

- Hermes manages the gateway via `MEMORY_TENCENTDB_GATEWAY_CMD` in `.env`
- Hermes itself is launchd-managed (`ai.hermes.gateway.plist`)
- `hermes gateway restart` and `launchctl stop` are **blocked from within
  the gateway process tree** — must restart externally
- On reboot: launchd → Hermes → TencentDB gateway auto-starts

## Verification

```bash
curl -s http://127.0.0.1:8420/health | python3 -c "
import json,sys
d=json.load(sys.stdin)
print(f'embeddingService: {d[\"stores\"][\"embeddingService\"]}')
print(f'vectorStore: {d[\"stores\"][\"vectorStore\"]}')
"
```
