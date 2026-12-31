#!/bin/bash
# One-shot reclaim: return state.db's free pages to the OS.
# A VACUUM needs a quiet database, so every process holding state.db is stopped
# first, and the dashboard holds it alongside the gateway. The gateway API binds
# to the Tailscale address, not loopback, so readiness is checked there.
set -u
H="$HOME"
UID_N=$(id -u)
LOG="$H/.hermes/logs/reclaim-$(date +%Y%m%d-%H%M%S).log"
exec >>"$LOG" 2>&1
HERMES="$H/.local/bin/hermes"
DB="$H/.hermes/state.db"
HOST=$(/Applications/Tailscale.app/Contents/MacOS/Tailscale ip -4 2>/dev/null | head -1)
[ -n "${HOST:-}" ] || HOST=127.0.0.1
health() { curl -sf --max-time 4 "http://$HOST:8642/health" 2>/dev/null | head -c 80; }
free_gib() { df -k /System/Volumes/Data | tail -1 | awk '{printf "%.2f GiB", $4/1048576}'; }
holders() { lsof -t "$DB" 2>/dev/null | tr '\n' ' '; }

echo "== reclaim start $(date '+%F %T %Z') =="
echo "health host: $HOST"

sleep 90
echo "== acting $(date '+%F %T %Z') =="
echo "df before: $(free_gib)"
echo "state.db: $(ls -l "$DB" | awk '{printf "%.1f MB", $5/1048576}') free_pages=$(sqlite3 "$DB" 'PRAGMA freelist_count;' 2>/dev/null) page_size=$(sqlite3 "$DB" 'PRAGMA page_size;' 2>/dev/null)"

"$HERMES" gateway stop
launchctl bootout "gui/$UID_N/ai.hermes.dashboard" 2>&1 | sed 's/^/  dashboard stop: /'
for _ in $(seq 1 30); do
  h=$(holders); [ -z "$h" ] && break; sleep 2
done
echo "holders after stop: ${h:-none}"

if [ -n "${h:-}" ]; then
  echo "SKIPPED: a process still holds state.db ($h); not vacuuming under a live writer"
else
  before=$(ls -l "$DB" | awk '{print $5}')
  sqlite3 "$DB" 'PRAGMA wal_checkpoint(TRUNCATE);' >/dev/null 2>&1
  t0=$(date +%s)
  sqlite3 "$DB" 'VACUUM;' 2>&1 | sed 's/^/  vacuum: /'
  t1=$(date +%s)
  after=$(ls -l "$DB" | awk '{print $5}')
  echo "  state.db: $((before/1048576)) MB -> $((after/1048576)) MB in $((t1-t0))s"
  echo "  integrity: $(sqlite3 "$DB" 'PRAGMA quick_check;' 2>&1 | head -2 | tr '\n' ' ')"
fi

launchctl bootstrap "gui/$UID_N" "$H/Library/LaunchAgents/ai.hermes.dashboard.plist" 2>&1 | sed 's/^/  dashboard restart: /'
"$HERMES" gateway start
for _ in $(seq 1 60); do
  [ -n "$(health)" ] && break; sleep 2
done
echo "gateway health: $(health)"
echo "dashboard http: $(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:9119/ 2>/dev/null)"
echo "df after:  $(free_gib)"
echo "== reclaim end $(date '+%F %T %Z') =="
if [ -z "$(health)" ]; then
  # Headless-first: the macOS notification this used to post needs a logged-in
  # GUI session, which is the one thing a screenless host does not have. notify
  # reaches him through Discord (no window needed) and only falls back to the
  # banner when display.mac_notifications is on.
  if [ -f "$H/.hermes/scripts/notify/notify.sh" ]; then
    # shellcheck source=/dev/null
    . "$H/.hermes/scripts/notify/notify.sh"
    notify "Hermes reclaim: gateway down" "state.db reclaim finished but the gateway is not answering"
  fi
fi
