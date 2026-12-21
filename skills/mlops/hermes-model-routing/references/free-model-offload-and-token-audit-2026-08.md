# Free-model offload & token audit — Aug 2026

Session findings (2026-08-04). Full artifact: `~/workspace/free-model-offload-research-2026-08-04.md`.

## Free-tier landscape (live OpenRouter catalog, 2026-08-04)

- 14 `:free` models total. All tool-capable (supported_parameters includes `tools`) except `nvidia/nemotron-3.5-content-safety:free` (a classifier). None advertise vision.
- Standouts: `nvidia/nemotron-3-ultra-550b-a55b:free` (1M ctx, reasoning, max_completion 65536), `nvidia/nemotron-3-super-120b-a12b:free` (262K), `google/gemma-4-31b-it:free` (262K), `poolside/laguna-s-2.1:free` (262K).
- `tencent/hy3:free` was REMOVED from the catalog (only paid `tencent/hy3`, `tencent/hy3-preview`, `tencent/hunyuan-a13b-instruct` remain). It was configured as the Hermes fallback provider → dead config. Swap candidate: `nvidia/nemotron-3-ultra-550b-a55b:free` (but verify fallback handles tool calls before relying on it).
- Rate caps: OpenRouter docs table is JS-rendered (per-minute and per-day, scaled by lifetime credits purchased). Empirical probe: 8 rapid sequential calls to nemotron-ultra:free → all HTTP 200, correct output, `cost: 0`. Envelope to assume until measured: ~20 RPM / 50–1000 RPD.
- Reasoning models (nemotron-3-ultra) return `message.content` PLUS `message.reasoning` — parse the content field; naive extraction of the whole message can look "empty" if you only inspect certain fields.

## Off-agent batch pipeline pattern (the free tier's real role)

Script or no_agent cron → direct chat/completions call to a free model with one self-contained prompt → markdown artifact in ~/workspace/. High burn (500K–1M tokens/run), zero cost, zero quality impact on the agent because the raw burn never enters agent context — only the distilled artifact does.

Candidates: session-log digest (the "unfinished projects" idea done right), feed/blog summarization, D&D module pre-processing, log-forensics first pass.

## Why the high-burn AUX slots stay on main

- `compression` / `memory_consolidation` — technically free-capable, but they create the agent's memory of conversations; weak-model output degrades future agent output permanently. Quality floor rules them out.
- `background_review` — needs tools (skill file writes) and runs ~500+ calls/day at 30-min cadence → blows free daily caps; weak curation feeds bad lessons forward.
- `vision` — no free vision models + user's standing quality constraint.
- `title_generator` / `session_title` / web fallbacks — tiny, text-only; could go free, savings negligible.

## 24h audit baseline (2026-08-04) — "no leak" reference numbers

- OpenRouter: usage_weekly $0.0019, usage_daily $0, monthly cap $10 / $9.998 remaining. (`/api/v1/generation` returned nothing useful.)
- DeepSeek direct (the real burn): 281 calls, 42.03M in (97.2% cached → 1.17M new), 429,772 out → est ~$1.4–2.0/day at v4-flash rates. Balance $10.82 → ~5–7 day runway.
- Clean: single model (deepseek-v4-flash@deepseek), bg-review dormant (0 completed runs), cron $0 (no-agent watchdogs + check-in job fails pre-inference), vision 0 calls, embeddings $0. Errors in logs = Telegram/Discord connectivity timeouts only (no token cost).
- Log-location facts: API-call lines live in `~/.hermes/logs/agent.log`; gateway.log and hermes-webui.log carry ~none (webui is a frontend; the agent loop runs in the gateway process and logs there).

## Uptime interpretation

Provider status pages show ~90-day availability; 99.59% ≈ 9h/quarter — healthy for a paid API. Local processes are measured via `ps -eo pid,lstart,etime,command`; restarts are usually update-driven (`~/.hermes/logs/update.log` records "Restarted ai.hermes.gateway"). Free-tier endpoints are best-effort regardless of any provider stat.

## Cross-links

- `references/cost-incident-kimi-k3-july-2026.md` — the incident that motivates the "never expensive models on recurring aux" rule.
- `scripts/token-audit.sh` — re-runnable 24h spend audit (OpenRouter key info + DeepSeek balance + agent.log aggregation with cache stats).
