#!/bin/bash
# Launch the memory-tencentdb gateway for a Hermes profile.
#
# Usage: memory-gateway-launch.sh [profile]
#
# Why the profile is resolved here instead of written into each profile's .env:
# the gateway's namespace IS its data dir. One store per data dir, its search
# API carries no profile field, and its port is what the plugin's supervisor
# probes to decide whether a gateway is already up. Two profiles on one data dir
# therefore read and write each other's memories. `hermes profile create` clones
# .env verbatim (_CLONE_CONFIG_FILES = ["config.yaml", ".env", "SOUL.md"]), so a
# per-profile literal in .env is inherited by every new profile, while a
# derivation cannot be. This file lives in ~/.hermes/scripts/, which `npm
# install` does not touch.
#
# Exists too to keep MEMORY_TENCENTDB_GATEWAY_CMD quote-free: the plugin spawns
# it via shlex.split(), which dies on the nested quoting a naive .env parse
# leaves behind ("No closing quotation").
set -u

# 1. Which profile. Explicit arg wins; else HERMES_HOME (the plugin host child
#    runs with the profile's home); else the default profile.
PROFILE="${1:-}"
if [ -z "$PROFILE" ]; then
  HERMES_HOME_DIR="${HERMES_HOME:-$HOME/.hermes}"
  if [ "$(basename "$(dirname "$HERMES_HOME_DIR")")" = "profiles" ]; then
    PROFILE="$(basename "$HERMES_HOME_DIR")"
  else
    PROFILE="default"
  fi
fi

if [ "$PROFILE" = "default" ]; then
  PROFILE_ENV="$HOME/.hermes/.env"
  DATA_DIR="$HOME/.memory-tencentdb/memory-tdai"
else
  PROFILE_ENV="$HOME/.hermes/profiles/$PROFILE/.env"
  DATA_DIR="$HOME/.memory-tencentdb/$PROFILE-memory"
fi

# Fail loudly on a missing profile env: sourcing nothing leaves the gateway to start
# with no MEMORY_TENCENTDB_* settings at all, which reads as a working service.
if [ ! -f "$PROFILE_ENV" ]; then
  echo "memory-gateway-launch: no env file at $PROFILE_ENV — nothing to launch with" >&2
  exit 1
fi

# 2. The supervisor passes the port and host it will talk to on the child's env.
#    The .env carries the same port, but re-assert the caller's after sourcing so
#    a drifted .env can never leave the gateway bound where the client is not.
IN_PORT="${TDAI_GATEWAY_PORT:-${MEMORY_TENCENTDB_GATEWAY_PORT:-}}"
IN_HOST="${TDAI_GATEWAY_HOST:-${MEMORY_TENCENTDB_GATEWAY_HOST:-}}"

set -a
# shellcheck source=/dev/null
. "$PROFILE_ENV"
set +a

[ -n "$IN_PORT" ] && export TDAI_GATEWAY_PORT="$IN_PORT" MEMORY_TENCENTDB_GATEWAY_PORT="$IN_PORT"
[ -n "$IN_HOST" ] && export TDAI_GATEWAY_HOST="$IN_HOST" MEMORY_TENCENTDB_GATEWAY_HOST="$IN_HOST"

# 3. Refuse a port another profile also declares. A cloned .env hands its source's
#    port to the new profile, which would then read and write the source's store
#    with nothing visible from the outside. Loud and memory-less beats silent and
#    mixed; the fix is one line in this profile's .env.
if [ -n "$IN_PORT" ]; then
  CONFLICT=""
  for OTHER_ENV in "$HOME/.hermes/.env" "$HOME/.hermes/profiles"/*/.env; do
    [ -f "$OTHER_ENV" ] || continue
    [ "$OTHER_ENV" = "$PROFILE_ENV" ] && continue
    if grep -qx "MEMORY_TENCENTDB_GATEWAY_PORT=$IN_PORT" "$OTHER_ENV" 2>/dev/null; then
      CONFLICT="$OTHER_ENV"
      break
    fi
  done
  if [ -n "$CONFLICT" ]; then
    echo "memory-gateway-launch: port $IN_PORT for profile '$PROFILE' is also declared by $CONFLICT." >&2
    echo "memory-gateway-launch: two profiles on one port share one memory store. Give this profile its own MEMORY_TENCENTDB_GATEWAY_PORT (8420-8423 and 8430 are taken)." >&2
    exit 1
  fi
fi

# 4. This profile's store. Exported after sourcing so a stale literal in a cloned
#    .env loses to the derivation.
export TDAI_DATA_DIR="$DATA_DIR"
mkdir -p "$DATA_DIR" 2>/dev/null || true

export PATH="$HOME/.hermes/node/bin:$PATH"

# Embedding-key failover (W62): on HTTP 429 from the primary Gemini key, retry
# once with GEMINI_API_KEY_2. Lives outside node_modules so npm install can't
# wipe it; only loads when present, so a missing file can't break startup.
FAILOVER="$HOME/.hermes/scripts/models/tencentdb-embed-failover.mjs"
if [ -f "$FAILOVER" ]; then
  export NODE_OPTIONS="${NODE_OPTIONS:-} --import file://$FAILOVER"
fi

cd "$HOME/.memory-tencentdb/node_modules/@tencentdb-agent-memory/memory-tencentdb" || {
  echo "memory-gateway-launch: the memory-tencentdb checkout is not installed" >&2
  exit 1
}

exec npx tsx src/gateway/server.ts
