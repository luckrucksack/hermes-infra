---
name: llm-token-optimization
description: "Reduce token usage in LLM conversations by 50%+ without quality loss. Techniques span Hermes config, provider-level caching, and cutting-edge research (2025-2026). Load this whenever the user wants to cut costs, reduce context pressure, or optimize agent token burn."
---

# LLM Token Optimization

Techniques to dramatically reduce token consumption in LLM conversations — from built-in Hermes config to frontier research. Every technique below targets 50%+ savings without degrading response quality.

## Quick-Start: The Two Commands That Do 60% of the Work

```bash
hermes config set compression.threshold 0.30
hermes config set compression.target_ratio 0.10
```

These lower when Hermes auto-compresses conversation history (from 50% context-full to 30%) and how aggressively (from 20% of original to 10%). Also trigger manually: `/compress`.

## The Full Stack (Priority Order)

### Tier 1: Actionable Now

- **Hermes compression tuning (30-60%):** `compression.threshold` + `compression.target_ratio` in config.yaml. Recommended: threshold 0.30, target_ratio 0.10.
- **Prompt caching — DeepSeek V4 (50-90% on cached portion):** OpenRouter 90% discount on cached prefixes. Use `session_id` for sticky routing. Automatic — no config needed.
- **OpenRouter context compression plugin (20-50%):** `plugins: [{id: "context-compression"}]` — trims middle messages.
- **Reasoning effort control (20-50%):** Set `reasoning_effort` to "medium" or "low" instead of "xhigh". Tool-calling rarely needs extended reasoning.
- **Delegation optimization (30-70%):** Background subagents, batch parallel tasks, leaf roles, cheap summary models.
- **paleo output compression (50-70% on output):** Install on demand (`npx skills add mocasus/paleo -a hermes-agent`; not installed by default). 7 skills for terse output, context trimming, conversation condensing. Trigger: "paleo mode".

### Tier 2: Frontier Research (Not Yet Actionable)

- **Behavior-Equivalent Tokens (80-95% on prompts):** Replace skills with single tokens (3000x reduction, 98% retention) — arXiv:2511.23271
- **Structured Distillation Memory (60-80% on history):** Compress conversation history 11x (371→38 tokens/exchange) — arXiv:2603.13017
- **Entropy Gate Proxy (40-96%):** Near-lossless entropy quenching; deploys as HTTP proxy — arXiv:2606.03739
- **MosaicKV:** 3x memory reduction, 7.3x throughput — two-dimensional KV cache compression — arXiv:2607.00760
- **CoACT (33%):** Action-preserving observation compression for coding agents — arXiv:2607.02911
- **ReasonAlloc:** KV budget allocation for reasoning models, best at 128-512 token budgets — arXiv:2606.11164

## How to Diagnose Token Burn

Check your current token distribution to find where savings live:

**In Hermes:** `/usage` shows current session tokens. High system-prompt tokens → focus on caching + Behavior-Equivalent Tokens. High conversation-history tokens → focus on compression + Structured Distillation.

**On OpenRouter:** Check `usage.prompt_tokens_details.cached_tokens` in API responses — this tells you what's already being cached and what's not.

**Pitfall — don't break the cache:** Changing system prompts, tools, or context files mid-conversation invalidates the prompt cache. Hermes already prevents this, but if you ever edit `SOUL.md` or toggle tools during a session, you'll lose the caching discount.

## Paper Summaries

Detailed paper-by-paper summaries with key results, architecture notes, and actionable takeaways live in `references/token-reduction-papers.md`.

## Installed Tools

**paleo (7 skills, mocasus/paleo ⭐17):** Install via `npx skills add mocasus/paleo -a hermes-agent` — not installed by default (verify: `ls ~/.hermes/skills | grep -i paleo`).

- `paleo` — terse output mode (~50-70% fewer output tokens). Trigger: "paleo mode", "save tokens", "be brief"
- `paleo-auto` — watches session state, auto-enables savings
- `paleo-budget` — hard token cap per task. Trigger: "budget 2000"
- `paleo-trim-context` — proactively trim conversation history
- `paleo-converse` — condense old chat turns, merge duplicates
- `paleo-summary` — compress tool output / logs / diffs. Trigger: "tldr"
- `paleo-json` — minify structured/JSON output. Trigger: "compact json"

Recommended combo: `paleo` + `paleo-auto` daily. Add `paleo-trim-context` for long sessions.

**context-compressor-skill (roman-ryzenadvanced, ⭐1):** Standalone Python compressor for tool output, JSON, logs, code, diffs. 60-95% reduction. Zero dependencies. Not installed — worth evaluating for heavy tool-output sessions. GitHub: https://github.com/roman-ryzenadvanced/context-compressor-skill

## Hidden Cost Factors

These settings silently burn tokens in the background. Each has a one-line fix.

**`reasoning_effort: xhigh`** — forces extended reasoning on every turn. Tool-calling and routine work rarely need it. At DeepSeek rates ($0.44/M) the difference is marginal (~$0.006/session), so `xhigh` is fine. On expensive models ($3/M+), drop to `medium` or `low`. Config: `hermes config set agent.reasoning_effort medium`

**`api_max_retries: 3`** — directly contributed to the July 2026 $8 Kimi K3 disaster. Background review failed and retried 3 times, each sending 100K+ context through a $3/M model. Fix: `hermes config set api_max_retries 1`

**`kanban.auto_decompose: true` + `dispatch_interval_seconds: 60`** — every message triggers a decomposition call. Fix: `hermes config set kanban.auto_decompose false` and `hermes config set kanban.dispatch_interval_seconds 300`

**MCP tools as hidden prompt bloat — CHECK DEFERRAL FIRST.** On current Hermes (2026.7+), MCP tool *schemas* are no longer auto-injected. `tool_search` tiered disclosure defers full schemas (~40K tokens for Composio's 77 Drive tools) and only a name + short-description **listing** rides in the prompt (~1,900 tokens for 77 tools — see `references/tool-search-deferred-loading.md`). Verify deferral is actually active before assuming bloat:

```bash
grep "tool_search activated" ~/.hermes/logs/agent.log | tail -1
# expect: "N core/visible tools kept, M deferred (~X tokens)" — if absent, tools are being injected
hermes mcp list   # active servers + tool counts
```

Three levers, cheapest first:
1. **Force names-only listing** — `hermes config set tools.tool_search.listing_max_tokens 1000` (default 4000). The renderer auto-degrades full → names-only when the block doesn't fit the budget (~775 tokens for 77 tools). No maintenance cost; tool names are self-describing for most MCP tools.
2. **Per-server whitelist/blacklist** — `mcp_servers.<name>.tools.include` / `.exclude` (whitelist wins if both; fnmatch globs supported). A 10-tool whitelist ≈ 250 tokens, but adding an 11th tool later means a config edit + `/reload-mcp`.
3. **Nuclear** — `hermes config set mcp_servers.<name>.enabled false` then `/new`. Re-enable with `hermes mcp configure <name>` when needed. Only for servers you almost never use.

MCP config changes apply via `/reload-mcp` (no restart); toolset changes apply on `/reset`.

**Audit EVERY profile, not just the default.** Secondary profiles routinely sit on factory defaults while the main profile is tuned: check `~/.hermes/profiles/*/config.yaml` for `compression.threshold` (0.50 default vs 0.30 tuned), `prompt_caching.cache_ttl` (5m default vs 30m), and `agent.api_max_retries` (3 vs 1). One grep per profile finds the divergence:
`grep -nE "compression|prompt_caching|cache_ttl|api_max_retries|reasoning_effort" ~/.hermes/profiles/*/config.yaml`

**Memory-backend/gateway cost centers are billed outside the main loop.** If the stack has a memory gateway or memory plugin, check what model extracts memories (env like `TDAI_LLM_MODEL` — keep it on the cheapest capable tier), the extraction cadence (TencentDB default: L1 every 5 turns, persona every 50 memories), recall-injection caps, and BM25/retrieval language (default `zh`/jieba degrades English recall → wasted repeat searches). See the `hermes-memory-config` skill for gateway tuning knobs.

**NEVER point timed/background aux tasks at premium models** — background_review runs every ~30 min, kanban_decomposer can fire 16 calls per run. At $3/M with 100K+ context windows, one aux task run = $0.60-1.50. The July 2026 disaster: three bg-review runs + main model switch burned $8 in 2 hours. Background tasks belong on the cheapest model that can follow instructions.

**Prompt cache TTL:** `hermes config set prompt_caching.cache_ttl 30m` and `hermes config set openrouter.response_cache_ttl 1800` — keeps routes sticky longer, fewer cache resets = more 90% discounts.

**OpenRouter spending limit** — go to openrouter.ai → Settings → set a hard monthly cap. The $8 Kimi K3 disaster was caught at $8 instead of $800 because of this limit. Do this in the dashboard, not in config.

## Forensic Technique: Trace Spend From Logs

When investigating a cost spike, grep `agent.log`:

```bash
# API calls by session, with token counts, cache ratios, latency
grep "<session_id>" ~/.hermes/logs/agent.log | grep "API call"

# Hidden aux task activity (often the real culprit)
grep "<session_id>" ~/.hermes/logs/agent.log | grep -E "bg-review|kanban_decomposer"

# Errors and retries (retries = more spend)
grep "<session_id>" ~/.hermes/logs/agent.log | grep -E "failed|Retrying|402|ERROR"
```

Key fields per line: call number, model, provider, input tokens (`in=`), output tokens (`out=`), cache hit ratio (`cache=`). Multiply uncached input tokens × model price to reconstruct cost.

## Provider-Specific Notes

- **DeepSeek V4 (via OpenRouter):** 1M context window. Prompt caching at 90% discount. Pricing: ~$0.44/M input, $0.87/M output. Supports `reasoning_effort` parameter. At these rates, `xhigh` costs ~$0.006/session extra — keep it. On $3/M+ models, drop to `medium`.
- **DeepSeek native API (2026-08+):** peak/off-peak billing since the Aug 2026 hike — peak = 01:00–04:00 & 06:00–10:00 UTC, off-peak = half of peak — and the historical ~95% cache-hit discount is gone. On the native API treat input tokens as near-full-price: per-turn context (system prompt + memory recall + tool listing) is now the dominant cost, so compression tuning, recall-injection budgets, and cache TTL matter more than output pricing. Re-verify current rates before quoting numbers (pricing docs change fast).
- **OpenRouter:** Context compression plugin (per-request), response caching (beta), sticky routing via `session_id`. **Set a spending limit** at openrouter.ai → Settings — this is the safety net.
- **Hermes built-in:** `compression.threshold` (default 0.50, recommended 0.30), `compression.target_ratio` (default 0.20, recommended 0.10), `/compress` slash command.
- **Config audit checklist:** `references/config-audit-checklist.md` — 10-point checklist to find hidden token burn in any Hermes installation.

## When to Load This Skill

Load whenever the user:
- Asks "why am I burning so many tokens?"
- Wants to reduce API costs
- Hits context window limits frequently
- Asks about cutting-edge LLM efficiency techniques
- Mentions "token reduction", "context compression", or "prompt caching" as a goal
