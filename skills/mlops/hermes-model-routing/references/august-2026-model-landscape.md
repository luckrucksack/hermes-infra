# August 2026 Model Landscape: DeepSeek V4-Flash-Vision-Exp & Tencent Hy4 Preview

Researched 2026-08-29. Live catalog data from OpenRouter API, benchmark data from vendor publications, pricing verified against OpenRouter listing.

---

## DeepSeek V4-Flash-Vision-Exp (released Aug 21)

**Key fact: same $0.22/$0.66 pricing as plain V4-Flash.** Images cost ~384 tokens each (~$0.00008/image). Cache hit rate on OpenRouter: 88.9% → effective input ~$0.031/M.

### The real surprise — it's a BETTER text agent than plain V4-Flash

| Benchmark | Vision-Exp | V4-Flash-0731 | Opus-4.8 |
|-----------|-----------|--------------|---------|
| Terminal Bench 2.1 | **83.9** | 82.7 | 85.0 |
| DeepSWE | **59.3** | 54.4 | 58.0 |
| Toolathlon-Verified | **75.9** | 70.3 | 76.2 |
| DSBench-Hard | **63.6** | 59.6 | 71.7 |

Wins 6/7 text-agent benchmarks with non-trivial margins. DeepSeek's "matches V4-Flash on text" framing undersells it.

### The 800×800 ceiling

Every image is resized to ~800×800 equivalent before encoding. That's fine for UI screenshots, rough for dense documents, receipts, or small text. The `detail` parameter's `high`/`original`/`auto` all mean the same thing: standard resize. No high-resolution mode exists.

### Vision consolidation strategy

Instead of running the main agent on V4-Flash + a separate auxiliary vision model (currently Gemini-3-Flash-Preview at $0.50/$3.00/M), you can switch the main model to V4-Flash-Vision-Exp and **drop the auxiliary vision model entirely**. One model, one bill, effectively free vision. The agent sees screenshots inline in context rather than shunting to a separate model.

### Known quirks

- Images accepted in **user messages only** (system/assistant returns 400)
- No FIM completion (irrelevant for agent work)
- No dated build stamp — experimental, could shift underneath you
- Observed 90.4% cache hit rate, P50 85 tok/s, 1.27% tool-call error rate
- Top consumers on OpenRouter: Claude Code (9.58B), pi (4.56B), **Hermes Agent (3.3B)**, DeepSeek multimodal bridge (3.12B)

---

## Tencent Hy4 Preview (released Aug 28)

**Specs:** 770B total / 49B active MoE (256 routed experts, top-8), 1M context, Apache 2.0 open weights

**OpenRouter pricing:** $0.834/M in, $2.501/M out, $0.042 cache hit (~3.8x V4-Flash output cost)

**Verified benchmarks:**
- GPQA Diamond: 92.3
- SWE-bench Multilingual: 82.9% resolved
- SWE-bench Pro: 65.7
- Deep SWE: 64.3

**Verdict: watch and benchmark, don't swap in production yet.**
- Stronger than V4-Flash on hard reasoning/coding, but 3.8x output cost
- No vision capability (still needs separate auxiliary model)
- Preview-phase instability: over-reasoning (burns tokens), over-verification, no dated build
- The Hy3 preview pattern (reportedly jumped 50-100% by final release) suggests waiting
- For current workload (agent tool use, Discord chat, web research), V4-Flash handles this fine at much lower cost

---

## "The Harness Eats the Model" — context for model decisions

This phrase crystallized in August 2026 from converging evidence across multiple labs:

- **LangChain:** Fixed model (GPT-5.2-Codex) outside top 30 on Terminal-Bench 2.0 at 52.8%. Changed only the harness → top 5 at 66.5% (+14 points, zero model change)
- **Anthropic:** Loading every tool schema: 77K tokens. Dynamic discovery: 8.7K tokens (85% cut, accuracy 49%→74%)
- **Cloudflare:** Up to 98.7% token reduction by letting model write TypeScript instead of consuming MCP schemas
- **Cursor:** Same model scores 46% or 80% depending on context discovery design
- **Databricks:** Claude Sonnet 5 cheaper per-token than Opus 4.8 yet *cost more per completed task* ($2.09 vs $1.94) due to exploration overhead
- **dbt Labs:** "The biggest gains were unlikely to come from better models, but from more context"

**Implication for model routing:** The harness (context engineering, tool design, verification loops, session management) determines more variance in both cost and capability than any single model swap. Model selection is the last lever, not the first. Prioritize harness quality (tool discovery, context budgets, verification) ahead of chasing frontier model benchmarks.
