# Context & Memory Architecture for LLM Agents (July 2026)

## Current Hermes setup
- **TencentDB memory**: conversation history → structured memory (what happened, decisions, preferences). NOT document retrieval.
- **Embedding server**: local sentence-transformers on port 8421 (all-MiniLM-L6-v2, 384 dims). Running but not wired to any retrieval pipeline.
- **Context compression**: lossy summarization when context fills up.

## RAG is dead — what replaced it

### CAG (Cache-Augmented Generation)
Pre-load knowledge into the KV cache once, use all session. Works because models now have 1M+ context (DeepSeek V4, Kimi K3). For D&D: load the current adventure chapter at session start. No retrieval latency, no missed context.

### GraphRAG (Microsoft)
Build knowledge graph from documents → community detection → summarize each community. Good for global questions ("what factions exist?"), bad for needle-in-haystack ("what's the goblin's AC?").

### Agentic Retrieval
Agent iteratively searches, reflects, re-searches. More like a human DM flipping through the Monster Manual. Not pre-scripted retrieval.

### MemGPT / Letta
LLM manages its own context like virtual memory. Decides what to keep in "RAM" (context) vs "disk" (external storage). Self-directed.

### Memory3 / Titans (Google DeepMind)
New architectures with native long-term memory modules. Not bolted-on RAG — memory is part of the model itself.

## Chinese ecosystem
- **Moonshot/Kimi**: K3, 1M context, long-context research is world-class
- **Zhipu/GLM**: GLM-5 series, agent-native multimodal
- **Baidu**: ERNIE with knowledge-enhanced generation (structured knowledge graphs, not just retrieval)
- **MiniMax**: long-context agentic, 1M+ token windows

## Recommended hybrid for D&D DM use case
1. **CAG for current session** — pre-load current chapter into context
2. **Embedding search for library** — wire the existing embedding server to index all modules, semantic search when party goes off-script
3. **Graph extraction for world state** — pre-process modules into structured graph (locations→connections, NPCs→factions, items→locations). Cheap to query, no token burn.
