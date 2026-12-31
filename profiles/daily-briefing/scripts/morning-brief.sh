#!/bin/bash
# Morning voice briefing: build the packet, write the spoken script, make the audio.
# Stdout is fed to the cron agent as context; a failure must be loud, not silent.
#
# The cron runner treats ANY non-zero pre-run exit as fatal: the agent turn never
# starts, so the only notice is a line in the job's own chat, which he is not
# reading at seven in the morning (cron/scheduler.py:2150). So this wrapper
# decides what is deliverable, and pushes his phone itself for what is not:
#
#   brief.py 0  clean, or a line the honesty check caught and repaired
#               -> exit 0, call and text go out
#   brief.py 4  the honesty check could not make the script true even by cutting
#               -> exit 0, the delivered text says a line was dropped
#   brief.py 3  audio failed or ran long -> exit 0, AUDIO: none, text still goes out
#   brief.py 2  no source could be read  -> push the phone, then exit 2
#   any other   a crash, a signal, no script -> push the phone, then exit as-is
#
# 2026-12-16 is the failure this exists for: the honesty check cut one sentence,
# brief.py exited 4, the runner read that as fatal, and the morning was silent.
#
# BRIEF_MAX_S is the data step's wall clock. brief.py bounds each stage itself
# (a source that hangs is abandoned at its deadline, the writer and the judge
# each get one budget across all their models, the audio has its own), and this
# is the backstop for anything else. 2026-12-20 ran for two hours eleven minutes
# before a gateway restart tore it down; a briefing that cannot finish in
# minutes says so and pushes his phone instead of running into the morning.
set -o pipefail

BRIEF=/home/chriscoon/.hermes/profiles/daily-briefing/briefing
NOTIFY=/home/chriscoon/.hermes/scripts/notify/notify-push.py
PROFILE=daily-briefing
TITLE="Morning briefing failed"
BRIEF_MAX_S=${BRIEF_MAX_S:-300}
OUTFILE=$(mktemp "${TMPDIR:-/tmp}/morning-brief.out.XXXXXX") || exit 2
ERRFILE=$(mktemp "${TMPDIR:-/tmp}/morning-brief.err.XXXXXX") || exit 2
trap 'rm -f "$OUTFILE" "$ERRFILE"' EXIT

# The phone push, then the machine's own notification centre. notify-push.py
# reads the relay's answer, so what this prints is a delivery or a refusal and
# never an attempt. Level: a briefing that never arrived is not passive news.
notify() {
    local answer rc
    answer=$(NOTIFY_PROFILE="$PROFILE" NOTIFY_LEVEL=time-sensitive "$NOTIFY" "$1" "$2" 2>&1)
    rc=$?
    if [ "$rc" -eq 0 ]; then
        echo "BRIEFING PUSH: delivered — $answer"
    else
        echo "BRIEFING PUSH: NOT DELIVERED (notify-push exit $rc) — $answer"
    fi
}

# $1 stage, $2 exit code, $3 the sentence the phone gets
fail() {
    echo "BRIEFING BROKEN: $3"
    echo "STAGE: $1"
    notify "$TITLE" "$3 The seven o'clock call did not go out."
    exit "$2"
}

cd "$BRIEF" || fail "briefing directory" 2 "The briefing directory is missing at $BRIEF."

# Its own files, so the deadline can be enforced while it runs: the output is
# ours to read even if the child has to be killed.
/usr/bin/python3 "$BRIEF/brief.py" --emit >"$OUTFILE" 2>"$ERRFILE" &
pid=$!
waited=0
while kill -0 "$pid" 2>/dev/null; do
    if [ "$waited" -ge "$BRIEF_MAX_S" ]; then
        kill -TERM "$pid" 2>/dev/null
        sleep 2
        kill -KILL "$pid" 2>/dev/null
        wait "$pid" 2>/dev/null
        cat "$OUTFILE"
        cat "$ERRFILE" >&2
        fail "data step (timeout)" 2 "The briefing's data step hung for ${BRIEF_MAX_S} seconds and was killed, so there was no briefing to give."
    fi
    sleep 1
    waited=$((waited + 1))
done
wait "$pid"
code=$?
cat "$OUTFILE"
cat "$ERRFILE" >&2

case $code in
    0|3|4) ;;
    2) fail "sources" 2 "No source could be read at all, so there was no briefing to give." ;;
    *) fail "brief.py exit $code" "$code" "The briefing's data step failed, so there was no briefing to give." ;;
esac

# The job's contract is the block between SCRIPT: and END SCRIPT: -- that is the
# only thing the turn may deliver. A run that exits 0 without it would end as a
# chat line he never sees, so it fails here instead, out loud, to the phone.
case "$(cat "$OUTFILE")" in
    *"END SCRIPT"*) ;;
    *) fail "script block" 2 "The briefing ran but printed no script block, so there was nothing to deliver." ;;
esac

case $code in
    4) echo "BRIEFING HONESTY NOTE: the honesty check could not make the script true to the sources even by cutting it, so the delivered text says a line was dropped. The call still goes out." ;;
    3) echo "BRIEFING AUDIO NOTE: the audio step failed or ran past the cap, so there is no audio to attach. The script text still goes out." ;;
esac
exit 0
