#!/bin/bash
# One-shot deferred gateway restart so a config change (model.default ->
# deepseek-flash) takes effect without cutting off an in-flight Discord reply.
# Fired by the Hermes cron scheduler as a no_agent one-shot job; safe to die
# mid-run once the kickstart has been handed to launchd.
LOG="$HOME/.hermes/logs/gateway-restart-0914.log"
mkdir -p "$(dirname "$LOG")"
sleep 5
echo "$(date '+%Y-%m-%d %H:%M:%S') issuing: launchctl kickstart -k gui/$(id -u)/ai.hermes.gateway" >> "$LOG"
launchctl kickstart -k "gui/$(id -u)/ai.hermes.gateway"
sleep 3
ps -Ao pid,etime,command | grep 'gateway run' | grep -v grep >> "$LOG"
echo "$(date '+%Y-%m-%d %H:%M:%S') done" >> "$LOG"
