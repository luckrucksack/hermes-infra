#!/bin/bash
# mobile-webapp-kick.sh — one-shot: hand the gateway a restart through launchd so it
# reloads webapp.enabled and starts the Webapp listener on 127.0.0.1:9120.
# Fired by the Hermes cron scheduler as a no_agent one-shot. Safe to die once the
# kickstart is handed to launchd (that is the whole point of the deferred path).
LOG="$HOME/.hermes/logs/mobile-setup.log"
mkdir -p "$(dirname "$LOG")"
exec > >(tee -a "$LOG") 2>&1
export PATH="$HOME/.hermes/bin:$PATH"
echo "=== $(date '+%F %T %Z') kick start ==="
echo "webapp.enabled=$(hermes config get webapp.enabled 2>&1 | tail -1)"
echo "webapp.public_url=$(hermes config get webapp.public_url 2>&1 | tail -1)"
bash "$HOME/.hermes/scripts/gateway-restart-deferred.sh"
echo "kick issued rc=$?"
sleep 1
echo "=== $(date '+%F %T %Z') kick done ==="
