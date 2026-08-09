#!/bin/bash
# Watchdog: truncate Hermes gateway/camofox logs that outgrow 50MB.
# Silent when nothing to do (no_agent cron pattern: empty stdout = no delivery).
MAX_MB=50
for f in \
  "$HOME/.hermes/logs/tencentdb-gateway.log" \
  "$HOME/.hermes/logs/tencentdb-gateway.error.log" \
  "$HOME/.hermes/logs/camofox.log" \
  "$HOME/.hermes/logs/memory_tencentdb/gateway.stdout.log"; do
  if [ -f "$f" ]; then
    size_mb=$(( $(stat -f%z "$f") / 1048576 ))
    if [ "$size_mb" -gt "$MAX_MB" ]; then
      : > "$f"
      echo "truncated $f (was ${size_mb}MB)"
    fi
  fi
done
