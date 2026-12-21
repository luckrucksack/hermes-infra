#!/bin/bash
# Launch the memory-tencentdb gateway for a Hermes profile.
# Usage: memory-gateway-launch.sh <profile>
# Exists to keep MEMORY_TENCENTDB_GATEWAY_CMD quote-free: the plugin spawns it
# via shlex.split(), which dies on the nested quoting a naive .env parse leaves
# behind ("No closing quotation").
PROFILE_ENV="$HOME/.hermes/profiles/$1/.env"
# Fail loudly on a missing profile env: sourcing nothing leaves the gateway to start
# with no MEMORY_TENCENTDB_* settings at all, which reads as a working service.
if [ ! -f "$PROFILE_ENV" ]; then
  echo "memory-gateway-launch: no env file at $PROFILE_ENV — nothing to launch with" >&2
  exit 1
fi
set -a
# shellcheck source=/dev/null
. "$PROFILE_ENV"
set +a
export PATH="$HOME/.hermes/node/bin:$PATH"
cd "$HOME/.memory-tencentdb/node_modules/@tencentdb-agent-memory/memory-tencentdb" || {
  echo "memory-gateway-launch: the memory-tencentdb checkout is not installed" >&2
  exit 1
}
exec npx tsx src/gateway/server.ts
