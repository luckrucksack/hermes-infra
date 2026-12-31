#!/bin/bash
# Start SearXNG (self-hosted metasearch) under launchd.
# Sources ~/.hermes/.env for SEARXNG_URL-style vars, then execs uwsgi.
set -o allexport
if [ -f "$HOME/.hermes/.env" ]; then
  source "$HOME/.hermes/.env"
fi
set +o allexport

# Fail loudly, not silently: if the source tree or venv was removed (disk purge,
# update), say so on stderr — launchd captures that into searxng.error.log.
if [ ! -d "$HOME/.hermes/searxng-src/searx" ]; then
  echo "$(date '+%Y-%m-%d %H:%M:%S') FATAL: searxng source tree missing: $HOME/.hermes/searxng-src/searx" >&2
  exit 78
fi
if [ ! -x "$HOME/.hermes/searxng-venv/bin/uwsgi" ]; then
  echo "$(date '+%Y-%m-%d %H:%M:%S') FATAL: uwsgi missing: $HOME/.hermes/searxng-venv/bin/uwsgi" >&2
  exit 78
fi

export SEARXNG_SETTINGS_PATH="${SEARXNG_SETTINGS_PATH:-$HOME/.hermes/searxng/settings.yml}"

exec "$HOME/.hermes/searxng-venv/bin/uwsgi" --ini "$HOME/.hermes/searxng/uwsgi.ini"
