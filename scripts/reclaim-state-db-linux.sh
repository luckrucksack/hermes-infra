#!/bin/bash
# One-shot reclaim for Linux hosts (Hermina): return state.db's free pages to the OS.
# A VACUUM needs a quiet database, so the gateway and dashboard user units are
# stopped first. Mirrors reclaim-state-db.sh (macOS launchd) for systemd --user.
set -u
H="$HOME"
LOG="$H/.hermes/logs/reclaim-$(date +%Y%m%d-%H%M%S).log"
exec >>"$LOG" 2>&1
DB="$H/.hermes/state.db"
HOST=$(tailscale ip -4 2>/dev/null | head -1)
[ -n "${HOST:-}" ] || HOST=127.0.0.1
health() { curl -sf --max-time 4 "http://$HOST:8642/health" 2>/dev/null | head -c 80; }
free_gib() { df -k / | tail -1 | awk '{printf "%.2f GiB", $4/1048576}'; }
holders() { fuser "$DB" 2>/dev/null | tr '\n' ' '; }

echo "== reclaim start $(date '+%F %T %Z') =="
echo "health host: $HOST"
echo "df before: $(free_gib)"
echo "state.db: $(ls -l "$DB" | awk '{printf "%.1f MB", $5/1048576}') free_pages=$(sqlite3 "$DB" 'PRAGMA freelist_count;' 2>/dev/null) page_size=$(sqlite3 "$DB" 'PRAGMA page_size;' 2>/dev/null)"

systemctl --user stop hermes-dashboard.service hermes-gateway.service 2>&1 | sed 's/^/  stop: /'
for _ in $(seq 1 30); do
  h=$(holders); [ -z "$h" ] && break; sleep 2
done
echo "holders after stop: ${h:-none}"

if [ -n "${h:-}" ]; then
  echo "SKIPPED: a process still holds state.db ($h); not vacuuming under a live writer"
else
  before=$(stat -c %s "$DB")
  sqlite3 "$DB" 'PRAGMA wal_checkpoint(TRUNCATE);' >/dev/null 2>&1
  t0=$(date +%s)
  sqlite3 "$DB" 'VACUUM;' 2>&1 | sed 's/^/  vacuum: /'
  t1=$(date +%s)
  after=$(stat -c %s "$DB")
  echo "  state.db: $((before/1048576)) MB -> $((after/1048576)) MB in $((t1-t0))s"
  echo "  integrity: $(sqlite3 "$DB" 'PRAGMA quick_check;' 2>&1 | head -2 | tr '\n' ' ')"
fi

systemctl --user start hermes-gateway.service hermes-dashboard.service 2>&1 | sed 's/^/  start: /'
for _ in $(seq 1 60); do
  [ -n "$(health)" ] && break; sleep 2
done
echo "gateway health: $(health)"
echo "dashboard http: $(curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:9119/ 2>/dev/null)"
echo "df after:  $(free_gib)"
echo "== reclaim end $(date '+%F %T %Z') =="
echo "LOG=$LOG"
