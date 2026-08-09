#!/bin/bash
# Start SearXNG (self-hosted metasearch) under launchd.
# Sources ~/.hermes/.env for SEARXNG_URL-style vars, then execs uwsgi.
set -o allexport
if [ -f "$HOME/.hermes/.env" ]; then
  source "$HOME/.hermes/.env"
fi
set +o allexport

export SEARXNG_SETTINGS_PATH="${SEARXNG_SETTINGS_PATH:-$HOME/.hermes/searxng/settings.yml}"

exec "$HOME/.hermes/searxng-venv/bin/uwsgi" --ini "$HOME/.hermes/searxng/uwsgi.ini"
