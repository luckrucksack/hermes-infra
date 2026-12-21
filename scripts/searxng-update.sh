#!/bin/bash
# SearXNG updater watchdog — silent when current, reports when updated.
# SearXNG ships no release tags (git-only project); track origin/master.
set -euo pipefail

SRC="$HOME/.hermes/searxng-src"
VENV="$HOME/.hermes/searxng-venv"
PIP="$VENV/bin/pip"
LABEL="com.hermes.searxng"
URL="http://127.0.0.1:8080/search?q=healthcheck&format=json"

cd "$SRC"
git fetch -q origin
local_sha="$(git rev-parse --short HEAD)"
remote_sha="$(git rev-parse --short origin/master)"

if [ "$local_sha" = "$remote_sha" ]; then
  exit 0  # silent watchdog: nothing to report
fi

git pull -q --ff-only origin master
"$PIP" install -q --no-build-isolation -U -e .
launchctl kickstart -k "gui/$(id -u)/$LABEL" 2>/dev/null || true

# Health check after restart — fail loudly if the update broke it
ok=""
tries=0
while [ "$tries" -lt 5 ]; do
  sleep 3
  if grep -qF '"results"' <<<"$(curl -s -m 20 "$URL")"; then ok=1; break; fi
  tries=$(( tries + 1 ))
done
if [ -n "$ok" ]; then
  echo "SearXNG updated: $local_sha -> $remote_sha (service healthy)"
else
  echo "SearXNG update FAILED: $local_sha -> $remote_sha — service not responding"
  exit 1
fi
