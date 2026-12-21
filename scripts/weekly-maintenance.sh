#!/bin/bash
# weekly-maintenance.sh — the weekly chores that ride on the memory-dream cron.
#
# Chris's rule (skill update-storage-reclaim, the disk doctrine): no new timers. A
# periodic sweep belongs on a job that already runs, weekly at most.
# The Sunday 06:00 memory-dream job is that job, so this wrapper is the single
# entry point cron calls: it prints the memory digest first (that is what the
# dream pass consumes) and then runs the disk guard in forced mode, which
# sweeps reclaimable bulk even when free space is above the 15 GB threshold.
#
# The guard is still the backstop, not the fix: producers clean up after
# themselves. This pass catches what a producer forgot.
#
# Exit is always 0. A maintenance sweep must never fail the dream pass.

set -uo pipefail

HH=/Users/chriscoon/.hermes
GUARD="$HH/scripts/disk-guard.sh"
DIGEST="$HH/scripts/memory-dream-digest.py"

echo "=== memory digest ==="
if [ -x "$DIGEST" ]; then
    "$DIGEST" "$@" 2>&1
    DIGEST_RC=$?
else
    echo "MISSING: $DIGEST"
    DIGEST_RC=127
fi

echo
echo "=== weekly disk sweep ==="
if [ -x "$GUARD" ]; then
    # The guard writes its findings to its own log and stays silent on stdout.
    # Print only the lines this run produced, so the cron prompt sees exactly
    # what the weekly pass did rather than the whole history.
    MARK=$(wc -l < "$HH/logs/disk-guard.log" 2>/dev/null || echo 0)
    "$GUARD" --force >/dev/null 2>&1
    GUARD_RC=$?
    tail -n +$(( MARK + 1 )) "$HH/logs/disk-guard.log" 2>/dev/null
else
    echo "MISSING: $GUARD"
    GUARD_RC=127
fi

echo
echo "=== weekly-maintenance summary ==="
echo "digest_rc=$DIGEST_RC guard_rc=$GUARD_RC"
df -h /System/Volumes/Data | tail -1 | awk '{print "disk_free=" $4 " (df on /System/Volumes/Data, 1 GB = 1024 MB)  in_use=" $5}'

exit 0
