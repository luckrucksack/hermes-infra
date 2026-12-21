#!/bin/bash
# event-notify.sh — raised by launchd WatchPaths when timeouts.log changes.
#
# Event-driven, never polled: launchd starts this job only when the log file
# or the events directory is modified. There is no timer anywhere.
#
# Coalescing: launchd can fire several times for one burst of writes. An
# atomic mkdir lock makes the first instance the only one that reads, and it
# notifies ONCE for every new line it finds. Later instances in the same
# burst find nothing new and exit silently.
#
# The single `sleep 1` is a debounce so a burst finishes landing before it is
# read. It is not a polling loop — it runs at most once per launchd fire.

set -u

EV=$HOME/.hermes/events
LOG=$EV/timeouts.log
STATE=$EV/.notify-offset
LOCK=$EV/.notify.lock
RUNLOG=$HOME/.hermes/logs/event-notify.log

mkdir -p "$(dirname "$RUNLOG")" 2>/dev/null

# One instance at a time; a burst's later fires are absorbed by the first.
# A lock left behind by a killed run would silence every future notification,
# so a stale one is cleared rather than trusted.
if [ -d "$LOCK" ]; then
    lock_mtime=$(stat -f%m "$LOCK" 2>/dev/null || echo 0)
    case "$lock_mtime" in ''|*[!0-9]*) lock_mtime=0 ;; esac
    [ $(( $(date +%s) - lock_mtime )) -gt 60 ] && rmdir "$LOCK" 2>/dev/null
fi
if ! mkdir "$LOCK" 2>/dev/null; then
    exit 0
fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

[ -f "$LOG" ] || exit 0

# Wait for the burst to go QUIET, rather than for a fixed time. Each timed-out
# command costs its own duration, so a burst has no predictable length; a fixed
# sleep splits it. Bounded to ~8s so a pathological writer cannot hold the
# notification forever. This still only runs when launchd fires — no timer.
i=0
while [ "$i" -lt 4 ]; do
    before=$(stat -f%m "$LOG" 2>/dev/null)
    sleep 2
    after=$(stat -f%m "$LOG" 2>/dev/null)
    [ "$before" = "$after" ] && break
    i=$((i + 1))
done

size=$(stat -f%z "$LOG" 2>/dev/null) || exit 0
case "$size" in ''|*[!0-9]*) exit 0 ;; esac

# First ever run: adopt the current end of the file instead of notifying for
# history that predates the notifier.
if [ ! -f "$STATE" ]; then
    printf '%s\n' "$size" >"$STATE" 2>/dev/null
    exit 0
fi

last=$(cat "$STATE" 2>/dev/null || echo 0)
case "$last" in ''|*[!0-9]*) last=0 ;; esac
[ "$size" -lt "$last" ] && last=0   # log rotated or truncated
[ "$size" -le "$last" ] && exit 0   # nothing new since last notification

new=$(tail -c +$((last + 1)) "$LOG" 2>/dev/null)
[ -z "$new" ] && exit 0

printf '%s\n' "$size" >"$STATE" 2>/dev/null

count=$(printf '%s\n' "$new" | grep -c .)
# The 3-line cap lives inside awk rather than a trailing `head -3`: head closes
# the pipe early, the upstream printf takes SIGPIPE, and the noise lands in
# event-notify.err, which nothing bounds.
names=$(printf '%s\n' "$new" | awk -F'\t' 'NF>=2 {print $2}' | cut -c1-40 \
    | awk 'NR<=3 {s = (NR==1 ? $0 : s" | "$0)} END {print s}')
extra=$((count - 3))
[ "$extra" -lt 0 ] && extra=0

if [ "$count" -eq 1 ]; then
    msg="timeout: $names"
elif [ "$extra" -gt 0 ]; then
    msg="$count timeouts: $names (+$extra more)"
else
    msg="$count timeouts: $names"
fi

ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)

# The banner goes through mac-banner, which suppresses it unless
# display.mac_notifications is 'on' in config.yaml. So a timeout now reaches the
# log and the events file and nowhere else — the timeout line is a symptom to
# read, not an alarm to ring. (terminal-notifier is not installed here either;
# the wrapper covers both paths.)
"$HOME/.hermes/bin/mac-banner" "Hermes: command timed out" "$msg" >/dev/null 2>&1
rc=$?

printf '%s\tfired\tcount=%s\tosascript_rc=%s\t%s\n' "$ts" "$count" "$rc" "$msg" >>"$RUNLOG" 2>/dev/null

# Bound the log. Nothing reclaims events/ (the guard leaves that directory
# alone by design), so on a machine this tight an unbounded append is a slow
# leak. Keep the newest lines and reset the offset to the rewritten file, so
# the truncation itself never re-notifies. Written in place (same inode) to
# avoid a redundant WatchPaths fire.
if [ "$size" -gt 262144 ]; then
    tail -n 500 "$LOG" >"$LOG.tmp" 2>/dev/null \
        && cat "$LOG.tmp" >"$LOG" 2>/dev/null \
        && rm -f "$LOG.tmp"
    printf '%s\n' "$(stat -f%z "$LOG" 2>/dev/null || echo 0)" >"$STATE" 2>/dev/null
fi

exit 0
