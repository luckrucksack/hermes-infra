#!/bin/bash
# system-probe — canonical LIVE state dump.
#
# Run BEFORE acting on any prior artifact (survey, analysis doc, memory).
# Prior artifacts are point-in-time snapshots; this is current reality.
# Writes the latest probe to ~/.hermes/state-probe-latest.txt and prints it.
#
# Usage: bash system-probe.sh
set -u
OUT="$HOME/.hermes/state-probe-latest.txt"

{
echo "=== SYSTEM PROBE $(date '+%Y-%m-%d %H:%M:%S %Z') ==="

echo "--- services (launchd, hermes-family: PID EXIT LABEL) ---"
launchctl list 2>/dev/null | grep -iE "hermes|tencentdb|camofox|searxng|foundry" | awk '{print $1"\t"$3}'

echo "--- listening ports (ADDR PROCESS PID) ---"
lsof -iTCP -sTCP:LISTEN -P -n 2>/dev/null | awk '$9 ~ /:(8420|8642|8787|9377|30000|8080)$/ {print $9, $1, $2}' | sort -u

echo "--- disk ---"
echo "free space (df: the filesystem's own free figure, 1 GB = 1024 MB):"
df -h /System/Volumes/Data 2>/dev/null | tail -1 | awk '{print "  " $4 " free of " $2 ", " $5 " in use"}'
echo "accounted for on disk (du: what each path adds up to, which is not free space):"
for d in "$HOME/.hermes/backups" "$HOME/.hermes/state.db" "$HOME/.hermes/state-snapshots" /Library/Frameworks/Python.framework "$HOME/.hermes"; do
  du -sh "$d" 2>/dev/null | awk -v p="$d" '{print "  " $1 "\t" p}'
done

echo "--- backups inventory ---"
ls -lh "$HOME/.hermes/backups/" 2>/dev/null | tail -n +2 | awk '{print $5"\t"$9}'

echo "--- scripts present ($(ls "$HOME/.hermes/scripts/" 2>/dev/null | wc -l | tr -d ' ')) ---"
ls "$HOME/.hermes/scripts/" 2>/dev/null | tr '\n' ' '; echo

echo "--- cron roster ---"
hermes cron list 2>/dev/null | grep -E "Name|Schedule" | head -20

echo "--- git pack (hermes-agent) ---"
du -sh "$HOME/.hermes/hermes-agent/.git" 2>/dev/null | awk '{print $1 " accounted for on disk (du), which is not free space"}'
} > "$OUT" 2>/dev/null

cat "$OUT"
