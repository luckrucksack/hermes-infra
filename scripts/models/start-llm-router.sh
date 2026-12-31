#!/bin/bash
# Launch the LLM fallback router with the provider keys from ~/.hermes/.env.
#
# The chain is defined HERE, not in the plist: launchd caches a job's
# EnvironmentVariables at bootstrap, so `launchctl kickstart -k` restarts on the
# OLD env after a plist edit (verified 2026-11-10 — the router came back with a
# single-provider chain). A var set in this script is re-read on every start.
#
# 2026-12-28 (W21): ONE chooser on both machines. Policy = free legs first, one
# cheap paid leg last (Chris's fleet rule: local -> free -> paid last). The
# memory gateway pins deepseek/deepseek-v4.1-flash-1214 in its request, so extraction
# runs the paid leg first and never waits on a free leg; every other caller gets
# the free-first order.
#
# 2026-12-28 (W21): timeouts cut from the old 115s/225s/25s. llm-router.log shows
# real legs answer in 0.4-12s (one 28s outlier on a 41KB prompt). A dead leg must
# be abandoned in seconds, not minutes: per-attempt 15s, whole chain 45s, 5s held
# back per later leg. Worst case is now under a minute, was about four.
set -a
# shellcheck source=/dev/null  # ~/.hermes/.env is generated at runtime, not in the repo
. "$HOME/.hermes/.env" 2>/dev/null
set +a

# Free legs first, the one cheap paid leg last. Groq's 8k TPM rejects long memory
# prompts, so it sits last among the free legs.
export LLM_ROUTER_CHAIN="nous:upstage/solar-mini-4-5:free,nvidia:nvidia/nemotron-3.5-lightning-30b-a3b,openrouter:nvidia/nemotron-3.5-lightning:free,groq:openai/gpt-oss-120b,openrouter:deepseek/deepseek-v4.1-flash-1214"
export LLM_ROUTER_TIMEOUT=15     # per attempt: a leg silent this long is dead
export LLM_ROUTER_DEADLINE=45    # whole chain: never wait a minute for a fallback
export LLM_ROUTER_RESERVE=5      # held back per later leg, so a stall can't starve them
# Interpreter: prefer the checkout venv, else the machine's bundled python. The
# box has no hermes-agent/venv, so the old hardcoded path left its router dead.
PY=""
for c in "$HOME/.hermes/hermes-agent/venv/bin/python3" "$HOME"/.hermes/tools/python-*/bin/python3; do
  [ -x "$c" ] && PY="$c" && break
done
[ -n "$PY" ] || PY="$(command -v python3)"
exec "$PY" "$HOME/.hermes/scripts/models/llm-router.py"
