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

cd "$HOME/.memory-tencentdb/node_modules/@tencentdb-agent-memory/memory-tencentdb" || exit 1

exec "$HOME/.hermes/node/bin/npx" tsx src/gateway/server.ts
