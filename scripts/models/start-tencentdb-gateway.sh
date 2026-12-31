#!/bin/bash
# TencentDB Agent Memory Gateway launcher wrapper (launchd-managed).
# Sources .env for consistent environment (same pattern as start-camofox.sh),
# then starts the memory gateway. KeepAlive restarts it on crash.

set -o allexport
if [ -f "$HOME/.hermes/.env" ]; then
  source "$HOME/.hermes/.env"
fi
set +o allexport

export PATH="$HOME/.hermes/node/bin:/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin"

# Embedding-key failover (W62): on HTTP 429 from the primary Gemini key, retry
# once with GEMINI_API_KEY_2. Lives outside node_modules so npm install can't
# wipe it; only loads when present, so a missing file can't break startup.
FAILOVER="$HOME/.hermes/scripts/models/tencentdb-embed-failover.mjs"
if [ -f "$FAILOVER" ]; then
  export NODE_OPTIONS="${NODE_OPTIONS:-} --import file://$FAILOVER"
fi

cd "$HOME/.memory-tencentdb/node_modules/@tencentdb-agent-memory/memory-tencentdb" || exit 1

exec "$HOME/.hermes/node/bin/npx" tsx src/gateway/server.ts
