# Vision model research — July 2026 (OpenRouter catalog)

Context: picking Hermes's `auxiliary.vision` model. Hermes uses it for screen captures, browser screenshots, and `vision_analyze`. Metric that matters: GUI/desktop screen-parse accuracy. User constraints: quality over price here; avoid closed American models.

Data pulled live from `GET https://openrouter.ai/api/v1/models` (auth: key from `~/.hermes/.env`). Re-pull before relying on this — model catalogs churn.

## Candidates (non-American, image-input)

- **bytedance/ui-tars-1.5-7b** — purpose-built for GUI environments (desktop, browser, mobile, games), RL-trained on UI understanding. $0.10/M in, $0.20/M out, 128K ctx. Cheapest; 7B size is the open question on complex screens.
- **qwen/qwen3-vl-235b-a22b-instruct** — Qwen's flagship VLM; stated strengths: document parsing, chart/table understanding, perception. 235B total / 22B active. $0.21/M in, $1.90/M out, 131K ctx. Safe open-weight upgrade path.
- **xiaomi/mimo-v2.5** — "Pro-level agentic performance at half the inference cost," omnimodal (text/image/audio/video). $0.14/M in, $0.28/M out, 1M ctx. Newer, less proven.
- **stepfun/step-3.7-flash** — 196B MoE + vision encoder, image+video. $0.20/M in, $1.15/M out, 256K ctx.
- **qwen/qwen3.7-plus** — cost-effective general multimodal. $0.32/M in, $1.28/M out, 1M ctx.
- **z-ai/glm-5v-turbo** — "vision-based coding and agent-driven tasks," image+video. $1.20/M in, $4/M out, 202K ctx.
- **minimax/minimax-m3** — multimodal, 1M ctx, agentic focus. $0.30/M in, $1.20/M out.
- **moonshotai/kimi-k3** — the user's high-end default; multimodal (text+image->text), 2.8T params, 1M ctx, $3/M in, $15/M out. Overkill for routine vision but the sanctioned "frontier" option.

## Baseline being replaced

- **google/gemini-3-flash-preview** — previous pick. $0.50/M in, $3.00/M out, 1M ctx, omnimodal incl. file+audio. Works well but closed-source American, which the user wants to move off.

## Notes

- No public benchmark directly compares UI-TARS vs general VLMs on Hermes-style screenshots; if accuracy complaints appear after switching to a small specialist model, escalate to qwen3-vl-235b or kimi-k3.
- OpenRouter's `/api/frontend/v1/rankings/images` endpoint requires frontend auth — rankings scraping via curl failed; the models-list API is the reliable source.
- Architecture field to check: `architecture.input_modalities` must include `image` for vision duty.
