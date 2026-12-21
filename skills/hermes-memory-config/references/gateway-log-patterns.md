# Gateway Log Patterns

## Correct embedding startup (embedding enabled)

```
[memory-tdai][factory] Store created: backend=sqlite, dbPath=.../vectors.db, dimensions=1536, embedding=enabled, bm25=enabled
[memory-tdai] [core] Stores initialized: backend=sqlite, embedding=openrouter
```

Health check: `"embeddingService": true`

## Debug: hybrid search with dimension mismatch

```
[hybrid-vec] Embedding OK, dims=2048, searching top-9...
[memory-tdai][sqlite] [L1-search] FAILED (non-fatal, returning empty): Dimension mismatch for query vector for the "embedding" column. Expected 768 dimensions but received 2048.
[hybrid-vec] Vector search returned 0 candidates
RESULT (strategy=fts): returning N memories
```

**Fix:** `dimensions` in `tdai-gateway.yaml` was set to 768 but model outputs 2048 (because `sendDimensions: false` means the model ignores the config and uses its default). Change `dimensions: 768` → `dimensions: 2048` and restart.

## Debug: FTS fallback on new captures

If `strategy: "fts"` appears even for freshly captured data, check gateway logs for the dimension-mismatch line above. The embed call succeeds but the vector store rejects different-sized vectors.

## Correct hybrid search (working)

```
[hybrid-vec] Embedding OK, dims=2048, searching top-9...
[memory-tdai][sqlite] [L1-search] START topK=9, retrieveCount=19, queryEmbeddingDims=2048, queryNorm=1.0000
[hybrid-vec] Vector search returned N candidates
RESULT (strategy=hybrid): returning N memories
```

## Wrong: config at top level (silently ignored)

When `embedding:` is at YAML top level instead of `memory.embedding:`, the
gateway initializes with no errors but embedding stays disabled:

```
[memory-tdai][factory] Store created: backend=sqlite, dbPath=.../vectors.db, dimensions=0, embedding=disabled, bm25=enabled
[memory-tdai] [core] Stores initialized: backend=sqlite, embedding=none
```

Health check: `"embeddingService": false`

## Wrong: EADDRINUSE after full init

Gateway does all init THEN tries to bind. If old process holds port:

```
[tdai-gateway] Timer Scanner started (...)
[tdai-gateway] Pipeline Worker started
Gateway startup failed: Error: listen EADDRINUSE: address already in use 127.0.0.1:8420
```

Fix: `kill -9 $(lsof -ti :8420)` before restarting.
