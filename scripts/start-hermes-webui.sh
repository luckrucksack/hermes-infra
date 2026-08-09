#!/bin/bash
# Hermes WebUI launcher wrapper
# Sources .env for the password and starts the WebUI server.
# This lets the launchd plist stay clean of secrets.

set -o allexport
if [ -f "$HOME/.hermes/.env" ]; then
  source "$HOME/.hermes/.env"
fi
set +o allexport

exec "$HOME/.hermes/hermes-agent/venv/bin/python3" \
  "$HOME/hermes-webui/bootstrap.py" \
  8787 \
  --no-browser \
  --foreground \
  --host 0.0.0.0
