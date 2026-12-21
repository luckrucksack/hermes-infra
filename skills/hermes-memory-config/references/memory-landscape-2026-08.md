# Agent-memory landscape notes (2026-08-11, updated 2026-11-04)

Researched while discussing "Tencent's newer agent memory system" with the
user. Not adopted; tracked for comparison. Sources: hy-memory.com,
Snseam/awesome-agent-memory (products/hy-memory.md), Tencent Hunyuan X post,
TencentDB-Agent-Memory GitHub releases, r/hermesagent, and live integration
docs from memory.hunyuan.tencent.com/hermes.

## Tencent Hy-Memory

- Positioning: OpenClaw shared memory plugin ("Remember once, accompany
  everywhere") based on Tencent Hunyuan's high-dimensional cognitive memory
  evolution framework. Released by the TencentDB team under the Hunyuan brand,
  May 2026.
- Layers: 6-layer memory kernel — L1 raw traces, L2 atomic facts, L3 identity
  profile, L4–L6 mind & intent. Dual System1/System2 + three-layer evolutionary
  chain.
- Architecture: sidecar Python process; post-chat async capture (extraction of
  facts/preferences), pre-chat auto-recall injected into context; example
  storage = Chroma; each userId is an isolated memory namespace.
- Model deps: Hunyuan 3.0 Preview recommended as extraction model, OpenAI-
  compatible API, BGE-M3 embeddings — so the pipeline could point at DeepSeek
  or a local endpoint instead.
- Install (Hermes): `pip install "hermes-hy-memory[init]"`, then
  `hermes-hy-memory init` (interactive 4-step wizard). Docs at
  memory.hunyuan.tencent.com/hermes. Uses sidecar HTTP server for durable
  writes. Six layers (L1-L6), pro/ultra modes need LLM key, lite is
  write-only.
- Vendor claims (self-reported, NOT independently reproduced): 70%+ fewer
  memories, 45%+ higher info density per memory, 35% less token usage on
  ultra-long contexts, 20% faster updates. LongMemEval/PersonaMem numbers from
  the official site only.
- **Cost model (corrected 2026-08-31):** the `hermes-hy-memory` PyPI plugin
  is MIT-licensed and free. The only costs are the same API calls your
  current TencentDB gateway already makes: extraction LLM (e.g.
  `deepseek-v4-flash`, ~$0.037/day) and embedder (e.g. free OpenRouter tier
  or qwen3-embedding-8b). The $0.037/day figure from real-world fleet reports
  is the extraction API bill, NOT a plugin fee — do NOT misrepresent Hy-Memory
  as a paid service.
- **User decision (2026-08-31):** evaluated and rejected. "Don't switch to
  hy-mem". The session concluded it's younger, rougher maturity, closed
  development (no public GitHub repo, no issue tracker), and the existing
  TencentDB gateway is proven at 28+ days stable runtime with zero failures.
  Stick with current TencentDB Agent Memory stack.
- Provenance risk: as of 2026-05-31 the official site's GitHub link did not
  resolve to a concrete repository; only the site + OpenClaw install path were
  evidence. Open item: hunt the actual source (Tencent-Hunyuan GitHub org,
  OpenClaw marketplace package contents).
- Hermes relevance: r/hermesagent post (2026-08-11) claims a fleet swap from
  Mnemosyne to Hy-Memory — integration exists but is hours old. Reddit blocks
  extraction; use the JSON API to read it if we ever need the wiring details.

## TencentDB Agent Memory v2.0

- Released 2026-08-07; MIT; TencentCloud/TencentDB-Agent-Memory on GitHub
  (~11.8K stars at write-up).
- Team-level memory hub: four reusable assets — Chat Memory, Skill, LLM-Wiki,
  Code-Graph — versioned, permissioned (ACLs), shared across agents/frameworks;
  agent loadouts.
- In-family upgrade path for our gateway (currently v1-era, port 8420, no MCP
  endpoint). Next releases: zero-config cold start, faster Wiki generation,
  Skill export, Codex support.

## agentmemory (iii.dev / rohitg00) — evaluated 2026-11-02, verdict recorded 2026-11-04

- ~30K stars, Apache-2.0, built for Claude Code/Cursor/Codex/OpenCode.
  Hermes provider adapter = single-maintainer; upstream integration issue
  NousResearch/hermes-agent#6715 still OPEN, P3, since 2026-04-09 (last
  bump 2026-10-17) — not merged into Hermes core/catalog.
- Local service: hybrid BM25+vector+knowledge-graph search, Ebbinghaus
  decay, contradiction detection, auto-forget, token-budgeted context
  injection (~1.9K tokens), memory viewer :3113, 43 MCP tools, cross-agent
  shared store.
- 95.2% R@5 on LongMemEval-S = vendor's own claim, unverified (rule:
  evals are load-bearing — reproduce before trusting).
- VERDICT: do not switch. TDAI already covers capture/recall/hybrid
  search/heat-based scene priority/per-profile isolation (physical
  per-port gateways, stronger than agentmemory's namespacing). No importer
  (re-seed from scratch), new daemon + viewer = new surface to babysit,
  adapter unmerged upstream, single-maintainer risk.
- BORROW (ideas, not the daemon): (1) contradiction detection — the one
  lifecycle step TDAI truly lacks (write-time dedup exists via
  conflictRecallTopK, but no conflict/contradiction sweep; memory-dream +
  hygiene patch decay and merging by hand); (2) cross-agent memory — only
  if OpenCode shows a real pain; runs at $0 OpenCode-only, never touches
  TDAI. Do NOT adapt: knowledge graph (Graphiti already parked — see
  temporal-facts-graphiti.md) and Ebbinghaus decay scoring (gateway search
  ignores metadata/priority; our supersede-with-reason + scene heat is the
  achievable equivalent).

## Assessment vs our stack

- Hy-Memory's core promise (centralized memory shared across agents) cuts
  against our hard per-profile isolation rule (ttrpg store must never re-enter
  default store). Adopting it would need a namespacing story at least as strong
  as our current per-port/per-profile gateways.
- Benchmark claims are exactly the "evals for load-bearing" case — verify
  before trusting.
- The boring alternative is v2.0 of the product we already run; evaluate
  upgrade path (asset model, API shape) before considering a cross-product
  migration.
- We already borrow Hy-Memory's ideas in principle (pre-chat recall, post-chat
  capture, evolution chains — see Operating Principles in SKILL.md).

## Provenance of the five operating principles (verified 2026-08-03)

These five rules are the current state of the art for agent-memory hygiene.
Verified against: Hindsight four-lever framework (May 2026), Stanley Yang's
"Memory Consolidation for Long-Running AI Agents", Tencent Hy-Memory evolution
chains, Anthropic's "Effective context engineering for AI agents" (Nov 2025),
and arXiv 2607.17545 "Retain or Consolidate?" (Jul 2026) — all converge; nothing
newer contradicts them.
