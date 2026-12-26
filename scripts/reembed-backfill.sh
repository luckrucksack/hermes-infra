#!/bin/bash
# One-shot body for the "Finish the memory embedding backfill" cron job.
#
# Why it runs just after local midnight: Google's free-tier embedding quota
# (1000 requests/project/day) resets around 00:05 Pacific, so the backfill gets
# ~800 requests before live traffic spends any. reembed.py is resumable: it
# skips rows the current model already vectorized, so a second run picks up
# exactly where the first stopped.
#
# 2026-12-25 first run: 613 rows (all 244 L1, 369 of 981 L0) before both Google
# projects hit the daily wall. About 612 L0 rows were left for this run.
set -uo pipefail

# The cron environment's PATH is minimal; python3 must be the one with the
# stdlib the script needs (system python3 is 3.9 and predates some syntax).
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:${PATH:-}"

LOG="$HOME/.hermes/logs/reembed-$(date +%Y%m%d).log"
PY="$(command -v python3)"
SCRIPT="$HOME/.hermes/skills/memory-dream/scripts/reembed.py"

if [ -z "$PY" ] || [ ! -f "$SCRIPT" ]; then
  echo "reembed job cannot run: python3='$PY' script='$SCRIPT'"
  exit 1
fi

cd "$HOME" || exit 1
"$PY" "$SCRIPT" --layer both --batch 90 --ipm 90 --reserve 200 >>"$LOG" 2>&1
rc=$?

echo "reembed $(date '+%Y-%m-%d %H:%M') exit=$rc log=$LOG"
grep -E '^(quota|l0:|l1:|reembed)' "$LOG" | tail -4
