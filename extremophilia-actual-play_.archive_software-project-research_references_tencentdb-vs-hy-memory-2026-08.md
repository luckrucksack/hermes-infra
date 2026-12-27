# TencentDB Agent Memory vs Hy-Memory — AI-DM backend decision (researched 2026-08-13)

Full cited artifact: `~/workspace/ai-dm-memory-backend-deep-dive-2026-08-13.md` (13 sources, verify-green).

## Decision

**Stay on TencentDB Agent Memory** in the `ttrpg` profile (gateway :8421). Revisit Hy-Memory ONLY if:
- `hermes-hy-memory` (Rycen7822) gains official Tencent maintenance or sustained community velocity (7★, last push 2026-07-05 — quiet),
- the user measures real context-cost pain that Hy-Memory's 35% token claim would fix,
- a TencentDB→Hy-Memory importer appears (there is none today; only `import-from-openclaw`).

## What each is

- **TencentDB Agent Memory v2.0.0** (Tencent Cloud, MIT, self-hosted Docker): 4 assets — Chat Memory (L0 raw → L1 atoms → L2 scenarios → L3 persona), Skill (built on Hermes skill code), Wiki (doc ingestion, Karpathy LLM-wiki inspired), CodeGraph. Official Hermes support (npm `@tencentdb-agent-memory/memory-tencentdb` v1.0.1, 2026-07-14); gateway-sidecar architecture (:8420 pattern). BM25 default language is Chinese — set "en" for English campaigns. PersonaMem 48%→76%; WideSearch −61.4% tokens (incl. short-term tool-log compression), success 33%→50%.
- **Hy-Memory** (Tencent Hunyuan's official plugin, MIT): 6 layers L1 raw traces → L6 forward intents; System1 writes L1–L4 online, System2 writes L5/L6 in background ("sleep replay"); evolution chains via `supersedes` pointers (causal attitude arcs, conflict resolution: old fades, new solidifies); modes Lite (zero-LLM writes) / Pro / Ultra (embedded Kuzu graph). npm `openclaw-hy-memory` v1.2.4 (2026-07-22); PyPI `hy-memory` 1.2.21. LongMemEval 85.2% #1 vs mem0/Graphiti; PersonaMem 76.91% (≈tie with TencentDB). Self-disclosed eval: Kimi-K2.5 memory model, DeepSeek-V3.2 judge, 2025-Q4/2026-Q1, Pro mode. Launch claims: 70%+ fewer memories, 45%+ info density, **35% less token usage** on ultra-long contexts (NOT "70% token shrinkage" — the earlier write-up conflated these).

## Hermes integration reality

- Hermes bundles 8–9 providers (Honcho, OpenViking, Mem0, Hindsight, Holographic, RetainDB, ByteRover, Supermemory, Memori); one active at a time; built-in MEMORY.md always alongside. NEITHER candidate is bundled.
- TencentDB → Hermes: official Tencent support, active npm publishes.
- Hy-Memory → Hermes: community provider plugin `hermes-hy-memory` — managed venv worker (chromadb/kuzu), LLM routed through Hermes auxiliary client, `hy_memory(action=...)` tool, dashboard :18999, auto-capture disabled for cron/flush/subagent. Needs an OpenAI-compatible embedder (e.g., BAAI/bge-m3 via SiliconFlow, or local Ollama).

## Campaign-workload mapping (short form)

- NPC/attitude causal arcs → Hy-Memory evolution chains win.
- Rulebooks/world-lore docs → TencentDB Wiki wins (Hy has no doc layer).
- Persona/player tracking → statistical tie; Hy's L6 next-intent prediction unique.
- Verbatim session evidence → both retain raw (TencentDB L0 / Hy L1 raw traces).
- Post-session consolidation → Hy System2 "sleep replay" vs TencentDB async L2/L3 synthesis.
- Neither integrates with Foundry — both are agent-side; Foundry (:30000) stays the mechanics source of truth; memory holds narrative state + pointers only.

## Watch items

- `hermes-hy-memory` repo activity (last push 2026-07-05).
- OpenClaw issue #92743: Hy-Memory autoRecall fed full conversation envelope as search query (noisy/expensive recall; hotfixed locally) — adapter-quality exemplar.
