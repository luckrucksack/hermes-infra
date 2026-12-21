# Verified findings — July 20, 2026 session

## Model identity verification

The critical failure: agent changed config to `moonshotai/kimi-k3`, told user "continue here," and let user believe the switch happened. The WebUI picker showed kimi-k3 (new default) while the session still ran DeepSeek.

**Verification protocol:**
1. `hermes config show` → confirms configured default
2. State explicitly: "config is set to X, but this session was started before the change — it is still running Y"
3. Never say "we're using X now" unless a new session has been started after the config change

## OpenRouter catalog behavior

- Model catalog fetched from `https://hermes-agent.nousresearch.com/docs/api/model-catalog.json`
- 1-hour TTL, filters by tool-calling support and free pricing
- Newly released models (like Kimi K3, released July 16) may not appear for hours/days
- `/model <name>` uses the catalog — fails with "no matches" for unlisted models
- `hermes config set model.default <id>` bypasses the catalog — works for any valid OpenRouter model ID

## WebUI vs session model split

The WebUI's model picker (visible in screenshots) reads from config and shows the new default. The running session's model is fixed at session start. Two systems, two states. The picker is NOT evidence of what model is currently processing messages.

## Slash command reliability

`/model` exists in `hermes_cli/commands.py` as `CommandDef("model", "Switch model (persists by default)", "Configuration", args_hint="[model] [--provider name] [--global|--session] [--refresh]")`. But WebUI slash command passthrough is not guaranteed — test in the actual surface before recommending.

## Kimi K3 on OpenRouter (verified July 20, 2026)

- ID: `moonshotai/kimi-k3`
- Price: $3/M input, $15/M output
- Context: 1,048,576 tokens
- Architecture: `{"modality": "text+image->text", "input_modalities": ["text", "image"], "output_modalities": ["text"]}`
- Description: "2.8T parameter open-weight multimodal reasoning model from Moonshot AI. Suited for complex coding, knowledge work, and long-horizon agentic workflows."
