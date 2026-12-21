# DeepSeek V4 Flash 0731 — capability profile (2026-08-06)

The user's default main model. Slug `deepseek-v4-flash` has served the
0731 build since 2026-07-31 (official public-beta release, re-post-trained
from the preview). Native DeepSeek API key; no OpenRouter for this model.

## What the 0731 re-post-train changed

Same architecture/size as the preview — the gains are agentic:

- Terminal-Bench 2.1: 56.9 → **82.7** (+25.8)
- Toolathlon (verified): 51.8 → **70.3** (+18.5)
- Other official figures (self-harness, treat as vendor numbers):
  Cybergym 76.7, DeepSWE 54.4, NL2Repo 54.2, DSBench-FullStack 68.7,
  Agent Last Exam 25.2, Automation Bench 25.1

Observable in practice: fewer failed/looped tool calls, better multi-step
agent behavior, more extensive reasoning, better instruction following.
This is the "agent tier" upgrade — the reason the slug was swapped.

## Specs & pricing (native DeepSeek API)

- 284B total / 13B active (MoE), 1M-token context, 384K max output.
- Text-only input. Thinking mode default. Tool calls, JSON mode.
- OpenAI ChatCompletions + Anthropic formats; **Responses API support is
  new (Flash-only; Pro came later)**. Codex-adapted agent support.
- MIT weights on HF (`deepseek-ai/DeepSeek-V4-Flash-0731`); local-run
  viable on consumer hardware (13B active).
- Pricing: $0.14/M in (miss), **$0.0028/M cache hit (98% off)**,
  $0.28/M out. Concurrency 2500.
- ⚠️ Peak/off-peak pricing coming: 2x during Beijing peak hours
  (9:00–12:00, 14:00–18:00 UTC+8 = 6–9pm / 11pm–3am PDT). Once it
  lands, schedule heavy batch work off-peak.

## How to use it to advantage

- **Cache-hit pricing is the strategic lever.** Hermes prompt caching
  means long multi-turn sessions reuse a cached prefix every turn —
  those turns ride the $0.0028/M rate. Long, iterative investigation
  sessions are cheap by design; don't stint on thoroughness.
- **Its strength is agentic tool-calling** — parallel tool batches,
  long terminal sequences, multi-step builds. It is the right default
  for hands-on agent work.
- **Text-only:** screenshots still route through `auxiliary.vision`
  (DeepSeek cannot read pixels). For GUI work, prefer AX trees over
  screenshots where possible.
- **Token-verbose:** more reasoning tokens per task than rivals;
  cost-per-task still wins. Skeptics note it "gets stuck in a reasoning
  pit" on tight output-token limits — keep output budgets generous.

## Watch list

- Benchmarks are self-reported on a custom harness; verify on real loads.
- Some OpenRouter providers had DSML tool-call leaking; the official
  API has the best caching (~99% hit rate per users) — prefer native.
- Regulatory noise about open-weight restrictions is speculation; the
  local-run crowd is buying hardware, but the API is unaffected.
