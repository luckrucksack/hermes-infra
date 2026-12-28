#!/bin/bash
# Launch the LLM fallback router with the provider keys from ~/.hermes/.env.
#
# The chain is defined HERE, not in the plist: launchd caches a job's
# EnvironmentVariables at bootstrap, so `launchctl kickstart -k` restarts on the
# OLD env after a plist edit (verified 2026-11-10 — the router came back with a
# single-provider chain). A var set in this script is re-read on every start.
set -a
# shellcheck source=/dev/null  # ~/.hermes/.env is generated at runtime, not in the repo
. "$HOME/.hermes/.env" 2>/dev/null
set +a

# 3-deep chain (2026-11-16): cheap paid primary -> different pipe -> different
# model on the first pipe. openrouter/free was dropped: a free-pool stall cost
# the whole chain's budget, and the free route is not a durable bet.
# 2026-12-14 (W78): deepseek direct is out of balance (-$0.02), so the old second
# leg 402'd on every call and the third leg was OpenRouter again -- one provider
# owning two of three legs. Now (W79): cheap OR -> free Nous (outside OR) -> free
# Groq, three different providers, no dead leg. Groq's 8k TPM caps very long
# memory prompts, so it sits last.
# 2026-12-14 (W47): NVIDIA NIM added as leg 3. Free, no token quota, and the
# strongest free model offered (Nemotron 3 Ultra 550B; 2.3-3.8s on a 30k-token
# probe, tool calls correct). Groq stays last: its 8k TPM cap rejects long
# prompts outright, so it can only serve the small ones.
# 2026-12-14: leg 1 swapped from z-ai/glm-5.3-flash to deepseek/deepseek-v4.1-flash
# — Chris: "Switch all bots to DeepSeek via openrouter." This router is the
# memory gateway's LLM (tdai-gateway.yaml llm.baseUrl = 127.0.0.1:8430/v1), so its
# leg 1 is what every memory-extraction call runs on.
# 2026-12-14 (same day, corrected): chat stays DeepSeek via OpenRouter, background
# layer runs GLM 5.3 flash. Memory extraction is background summarising, and GLM is
# cheaper on both listed axes ($0.042/M in, $0.184/M out vs $0.050/$0.480), so leg 1
# goes back to GLM with the other legs as cross-provider backstops.
# 2026-12-17 (W91, user correction): the fleet is ONE model — deepseek/deepseek-v4.1-flash
# on OpenRouter. No GLM, no Nous, no NVIDIA, no Groq leg; one OpenRouter leg only.
# 2026-12-20 (W111, user instruction): "five deep, no models from the same provider, free".
# The one-leg chain died with OpenRouter's balance, so leg 1 stays the fleet primary and
# five free legs from five different providers back it: nous, gemini, nvidia, openrouter
# (:free — $0, so a dry balance cannot take it out; same provider as leg 1, hence last but
# one), groq (free tier caps at 8000 tokens/min and these payloads are 127-667 KB, so it is
# last and will 413 on the big ones). LLM_ROUTER_RESERVE is set below to make the chain fit
# the deadline: 25 * (6-1) = 125s held back, leaving leg 1 a 100s cap inside the 225s chain
# deadline (gateway TDAI_LLM_TIMEOUT_MS is 240s). At the old RESERVE=60 a 6-leg chain held
# back 300s > the deadline and the loop broke before trying any provider.
# 2026-12-27 (user instruction): "i just wANT DEEPSEEK 4.1 in all off them."
# OpenRouter balance verified at ~$22.06 ($170 credits / $147.94 used). Put
# openrouter:deepseek/deepseek-v4.1-flash as leg 1; keep the 5 free legs from
# different providers behind it so memory extraction still survives a blip.
export LLM_ROUTER_CHAIN="openrouter:deepseek/deepseek-v4.1-flash,nvidia:nvidia/nemotron-3.5-lightning-30b-a3b,nous:upstage/solar-mini-4-5:free,gemini:gemini-3.1-flash-lite,openrouter:nvidia/nemotron-3.5-lightning:free,groq:openai/gpt-oss-120b"
export LLM_ROUTER_RESERVE=25
exec "$HOME/.hermes/hermes-agent/venv/bin/python3" "$HOME/.hermes/scripts/llm-router.py"
