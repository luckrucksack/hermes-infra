#!/bin/bash
# Camofox browser server launcher wrapper
# Sources .env for consistent environment, then starts the Camofox server.
# Consistent with other Hermes launchd wrappers.

set -o allexport
if [ -f "$HOME/.hermes/.env" ]; then
  source "$HOME/.hermes/.env"
fi
set +o allexport

export PORT="${PORT:-9377}"

exec "$HOME/.hermes/node/bin/node" \
  "$HOME/.hermes/camofox-browser/server.js"
