#!/bin/bash
# disk-guard.sh — keep the Data volume off the floor.
#
# Event-driven, not a 15-minute timer: launchd (Mac) and systemd (Hermina) run
# this once at boot/login, and ~/.hermes/agent-hooks/disk-guard-trigger.sh is
# an on_session_start shell hook that wakes it when a session opens (debounced,
# detached). The weekly deeper sweep rides that same wake-up (sweep_if_due).
# No cron, no interval: the guard runs when work is actually happening.
#
# What it does, in order:
#
#   0. housekeeping() runs on EVERY tick. Logs and scratch grow whether or not
#      there is room for them, so gating that on disk pressure would be the bug
#      rather than the fix.
#   1. rung 0 reports what is holding space invisibly: an attached disk image
#      whose backing file is gone, and files deleted but still open by a live
#      process. Neither shows up in a directory listing and neither can be freed
#      by deleting a name. An orphaned image is ejected, because the kernel holds
#      its blocks until it is and nothing else will ever release them. Deleted-
#      but-open files are reported and never killed: the process holding them is
#      not ours to kill. Measured live 2026-12-16 — an image deleted by the
#      scratch prune was still attached as /dev/disk4 with an orphaned
#      diskimages-helper holding 293 MB; ejecting returned 281 MB, and no rung
#      in the old ladder could have seen it.
#   2. The light pass runs below THRESHOLD_GB (15 GB): residue, logs, orphaned
#      mounts, superseded snapshots. Only things whose rebuild costs nothing.
#   3. The full ladder runs below PANIC_GB (5 GB): Class A (temp, logs, crash
#      reports, installed payloads), Class B (package and build caches),
#      Class C (browser and Electron caches, model caches). These cost a
#      re-download to rebuild, so they are held back until the disk is
#      genuinely short — burning a warm cache to win room you already have is
#      the waste the old ladder's own header warned about.
#   4. Either pass walks rungs until free space reaches TARGET_GB, not until it
#      is barely over the trigger. Stopping at the trigger is how a disk sits at
#      5 GB for hours while the guard fires every 15 minutes and frees just
#      enough to fire again.
#   5. A full pass that won less than POOL_FLOOR_MB is not repeated. It did not
#      fail: it found the pool empty, and sweeping the same empty rungs every
#      fifteen minutes is the treadmill of step 4 wearing the ladder's own
#      clothes. The pass leaves a mark at the free-space level it ended on, and
#      the ladder runs again only when free space has fallen POOL_REFILL_MB
#      below that mark, which means something new is filling and the pool may
#      have restocked. Logged POOL-SPENT, and the alert says so in those words,
#      because at that point the next move is a person's and not the guard's.
#
# Every rung logs a `df` pair. `du` accounts for apparent size; `df` is what the
# filesystem gave back, and only `df` may be called "freed". A rung that frees
# nothing logs PURGED-NOGAIN instead of claiming a win, because a log full of
# "PURGED ... delta +0 MB" is how a guard looks busy while the disk fills.
#
# Plain words, so a line does not need a lookup. Sizes are what macOS itself
# prints, in Finder and in `df -h`: 1 GB = 1024 MB, 1 MB = 1024 KB. A line says
# `disk free` when it quotes the filesystem's own free-space figure — the two
# numbers either side of the arrow are the `df` pair, the reading before and the
# reading after. A line says `measured ... on disk` when it quotes what a folder
# accounts for, which is the `du` figure, and that number is never space
# returned: on APFS a folder can measure 725 MB and give back almost nothing,
# because its blocks are shared with a copy of itself.
#
# Notifications: one alert per condition, not one per tick. An alert repeats at
# most every NOTIFY_REPEAT_S (6h) and the state clears only once free space is
# back over RECOVER_GB, so the alarm cannot flap. It is sent at interruption
# level `time-sensitive` (Conduit relay 0.20+) so it breaks through a Focus
# mode: 30 alerts that were never seen were 30 alerts that never mattered. The
# relay's answer is read and logged verbatim — `delivered: false` is a failure
# in the log, never an "ok" — and when the relay refuses, the Mac's own
# notification centre is the fallback, because a notifier that reports success
# while the relay refused is the silent failure this guard exists to prevent.
#
# The balance: prepaid OpenRouter credit, read on the same tick and pushed
# through the same path, because nothing else on this machine watches it and the
# way it runs out is the fleet going quiet mid-task. One push per episode per
# level (SPEND_FLOOR_USD, then SPEND_PARK_USD), carrying the number and the time
# it was read. A read that cannot run says so and pushes nothing, so a false zero
# never sends him topping up a full account.
#
# Never touches, with the reason:
#   ~/.hermes/cache/pruned    archived tool outputs for the running session
#   ~/.hermes/installs        live Python environments
#   ~/.hermes/backups         his call, always
#   ~/.hermes/state.db*       the session store
#   ~/.hermes/.env            credentials
#   ~/.hermes/config.yaml     the live config
#   the newest *pre-update* snapshot, and any snapshot tree with no verified
#   archive beside it — a snapshot is the only copy of something.
#   ~/Library/Caches/camoufox — named "Caches", but it is the browser bundle
#   itself (Camoufox.app, 2.4 GB) and it is running right now; deleting it costs
#   a 2.4 GB re-download and breaks the fleet's browser. Names are not content.
#   ~/.cache/codex-runtimes — the ChatGPT desktop app's Codex helpers re-provision
#   it, so deleting it forces the same 1.2 GB re-download.
#   node@24 (Homebrew) — the runtime Foundry VTT serves from.
#   Foundry, ~/ttrpg_gm, ~/workspace/book-editor, the iCloud review folder and
#   the source PDF — real work, not caches.
#
# The standing order this implements, so the rules live with the code:
#   * notify once per episode when space runs low, never once per tick;
#   * at the low trigger, run the whole protocol rather than the convenient part;
#   * walk to a stated target, and never stop merely because the trigger cleared;
#   * when it stops short, say so with the honest number and what is still hidden;
#   * when the pool is spent, say that instead of sweeping again, and hand the
#     next move to a person.
#
# Deliberately not in the ladder, and the test each one failed:
#   ~/Library/Biome/streams (165 MB) and ~/Library/DuetExpertCenter/streams
#   (143 MB) hold learned on-device personalization — Siri's proactive context and
#   the notification-ranking experts. Their contents are numeric event blobs, not
#   caches: deleting them loses behaviour the machine learned rather than a
#   download it can repeat. Measured 2026-12-16.
#   Brave's installed components (WidevineCdm 20 MB, Safe Browsing 18 MB, and the
#   extension-id directories) are code, not caches: deleting one disables a
#   feature until Chrome refetches it, which is a worse trade than the megabytes.
#   Credential copies (.env.bak-*, .env.pre-update*) are never swept by this job.
#   A sweeper that deletes credentials can delete the only copy of a live key, and
#   a stale copy may hold a key the live file no longer carries. They are pruned by
#   the step that wrote them, once the change it was protecting is confirmed.
#
#   --force        run the whole ladder even if free space is fine (proof/tests)
#   --dry-run      list every candidate with its size; delete nothing
#   --test-notify  send one clearly-labelled Conduit message, then exit
#   --spend-check  read the prepaid balance and run only the spend alert

set -u

OS="$(uname -s)"
if [ "$OS" = "Linux" ]; then
    VOLUME="${DISK_GUARD_VOLUME:-/}"
    THRESHOLD_GB=${DISK_GUARD_THRESHOLD_GB:-50}
    PANIC_GB=${DISK_GUARD_PANIC_GB:-20}
    TARGET_GB=${DISK_GUARD_TARGET_GB:-35}
    RECOVER_GB=${DISK_GUARD_RECOVER_GB:-35}
    POOL_FLOOR_MB=${DISK_GUARD_POOL_FLOOR_MB:-256}
    POOL_REFILL_MB=${DISK_GUARD_POOL_REFILL_MB:-512}
    LEAK_MB_PER_HR=${DISK_GUARD_LEAK_MB_PER_HR:-100}
else
    VOLUME="${DISK_GUARD_VOLUME:-/System/Volumes/Data}"
    # The light-pass trigger: below this the guard tidies residue, logs, orphaned
    # mounts and superseded snapshots on every tick, because those cost nothing to
    # rebuild. It is not an installability floor — a macOS major installer wants
    # roughly 40 GB, which this container cannot offer at all.
    THRESHOLD_GB=${DISK_GUARD_THRESHOLD_GB:-15}
    # The escalation mark: at or below this the full ladder runs.
    PANIC_GB=${DISK_GUARD_PANIC_GB:-5}
    TARGET_GB=${DISK_GUARD_TARGET_GB:-8}
    RECOVER_GB=${DISK_GUARD_RECOVER_GB:-8}
    POOL_FLOOR_MB=${DISK_GUARD_POOL_FLOOR_MB:-256}
    POOL_REFILL_MB=${DISK_GUARD_POOL_REFILL_MB:-512}
    LEAK_MB_PER_HR=${DISK_GUARD_LEAK_MB_PER_HR:-50}
fi
# Units. Every figure below is binary, because df reports in 1024-byte blocks:
# KB is 1024 bytes, MB is 1024 KB, and GiB is 1024 MB. GiB is written out rather
# than shortened to GB because a GB is decimal and about 7% larger, and the gates
# this machine meets speak decimal GB: a macOS installer asking for 15 GB needs
# about 14 GiB free. The KB pair on every line is the raw df reading, so a line
# can be checked without trusting the rounded figure beside it.
# A low reading has to hold to be believed. One instantaneous sample cannot tell a
# real fill from a fast one, and burning a warm cache on a dip that had already
# recovered hands the pipeline a re-download — the treadmill again, this time set
# off by a reading instead of a real file. Measured 2026-12-18: df fell 187 MB over
# 180 s while the container's own "Capacity In Use By Volumes" rose by the same
# 187 MB and the eleven WAL files the two gateways hold stayed byte-identical at
# 94,570,832 B across all nineteen samples. The dip was real allocation, so the fix
# is confirmation rather than a purgeable-excluding reading: there was no purgeable
# in it to exclude. This is how long the second sample waits, and it is spent only
# when the first reading is already below the mark.
PANIC_CONFIRM_S=${DISK_GUARD_PANIC_CONFIRM_S:-20}
# An alert is re-sent at most this often while the condition holds, and the
# alert state clears only once free space is back over the recovery mark.
NOTIFY_REPEAT_S=${DISK_GUARD_REPEAT_S:-21600}
# A failed send is retried on the next tick rather than held for the repeat
# window: a notifier that failed must keep trying, loudly.
NOTIFY_RETRY_S=${DISK_GUARD_RETRY_S:-900}
# Notify floor: a sweep that reclaims less than this is logged, not announced.
NOTIFY_MB=${DISK_GUARD_NOTIFY_MB:-100}
# A fall of this much free space between two ticks is an episode worth naming, so
# the next "what ate it" has an answer instead of only "it is gone again".
DROP_REPORT_MB=${DISK_GUARD_DROP_REPORT_MB:-500}
# The red alert. A fall this fast is an episode, not a low reading, and the point
# is to hear about it while it is happening rather than after the disk is full.
# Measured 2026-12-21: 7.5 GB fell in three hours and the only notice came from
# the low-space path afterwards, once, because that path is silenced for 6h.
DROP_ALERT_REPEAT_S=${DISK_GUARD_DROP_ALERT_REPEAT_S:-7200}
# Log files above this size are truncated to the last KEEP_KB, in place.
LOG_TRUNCATE_MB=${DISK_GUARD_LOG_TRUNCATE_MB:-64}
LOG_KEEP_KB=8192

HH="${DISK_GUARD_HERMES_HOME:-$HOME/.hermes}"
LOGDIR=$HH/logs
LOG=$LOGDIR/disk-guard.log
SCRATCH=$HH/cache/scratch
PRUNED=$HH/cache/pruned
BACKUPS=$HH/backups
STATE=$HH/state/disk-guard.state
HISTORY=$HH/state/disk-free-history.tsv
# The installer's workspace. It builds a fresh ~730 MB copy of its own Python
# environment per attempt and never removes the old ones, which made it the single
# biggest family of trash on this machine (measured 2026-12-21: 4.8 GB).
INSTALLS=""
for _d in "$HH"/installs/*/; do [ -d "$_d" ] && { INSTALLS="${_d%/}"; break; }; done
PY="$HH/hermes-agent/venv/bin/python3"
PY_FALLBACK=""
for _p in "$HH"/tools/python-*/bin/python3 "$(command -v python3 || true)"; do
    [ -x "$_p" ] && { PY_FALLBACK="$_p"; break; }
done
[ -x "$PY" ] || PY="$PY_FALLBACK"
# A rung that hangs must not hold the whole job: each external command gets a
# ceiling. Absolute path first — launchd/systemd give a minimal PATH.
if [ -x /opt/homebrew/bin/timeout ]; then
    TO=/opt/homebrew/bin/timeout
else
    TO="$(command -v timeout || true)"
fi

# ------------------------------------------------------------- spend floor ----
# The prepaid OpenRouter balance. Nothing else on this machine watches it, and
# the way it runs out is the fleet going quiet mid-task. The check rides the tick
# this guard already has: no new job, no second timer, one HTTPS call, and a push
# only when the number crosses a line.
#
# Two lines, and they are the whole policy:
SPEND_FLOOR_USD=${SPEND_FLOOR_USD:-4.00}   # fire at or below this
SPEND_PARK_USD=${SPEND_PARK_USD:-2.00}     # fire again at or below this
# An episode is one dip. Each level pushes once, and both re-arm only when a
# top-up lifts the balance back over the floor, so a balance sitting at $3.90 for
# a week pushes once rather than every fifteen minutes.
#
# The read is honest about its own failure. An endpoint that cannot be reached
# logs BALANCE-CANNOT with the reason and pushes nothing, because a false zero
# would send him topping up an account that was never empty.
SPEND_URL=https://openrouter.ai/api/v1/credits
SPEND_KEY_VAR=OPENROUTER_API_KEY
SPEND_TIMEOUT_S=${SPEND_TIMEOUT_S:-10}
# Proof aid, not a mode: SPEND_ALERT_TEST=1 marks the pushed message as a test, so
# a forced threshold can be proven end to end without sending a false alarm in
# the voice of a real one.
SPEND_TEST=${SPEND_ALERT_TEST:-0}

FORCE=0
DRY=0
TEST_NOTIFY=0
SPEND_ONLY=0
for arg in "$@"; do
    case "$arg" in
        --force) FORCE=1 ;;
        --dry-run) DRY=1 ;;
        --test-notify) TEST_NOTIFY=1 ;;
        --spend-check) SPEND_ONLY=1 ;;
    esac
done

mkdir -p "$LOGDIR" "$HH/state" 2>/dev/null

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
free_kb() { df -k "$VOLUME" 2>/dev/null | awk 'NR==2{print $4}'; }
# Swap is disk. On this 8 GB machine the swapfiles under /System/Volumes/VM grow
# to several GB under memory pressure, so free space falls with no file behind it
# and no deletion can bring it back. Measured 2026-12-21: five 1 GB swapfiles,
# 3855 MB in use, free space swinging 7 GB in three hours with nothing large on
# disk to explain it. Any report about "what ate it" is wrong without this number.
swap_used_mb() {
    if [ "$OS" = "Linux" ]; then
        awk '/^SwapTotal:/{t=$2} /^SwapFree:/{f=$2} END{if(t>0) printf "%d", (t-f)/1024; else print 0}' /proc/meminfo 2>/dev/null
    else
        sysctl -n vm.swapusage 2>/dev/null \
            | awk '{for(i=1;i<=NF;i++) if($i=="used"){gsub(/M/,"",$(i+2)); printf "%d", $(i+2)}}'
    fi
}
gb() { awk -v k="$1" 'BEGIN{printf "%.2f", k/1048576}'; }
mb() { awk -v k="$1" 'BEGIN{printf "%.1f", k/1024}'; }
bounded() { if [ -n "$TO" ]; then "$TO" "$@"; else shift; "$@"; fi; }
# A live holder beats the age rule. Measured 2026-12-16: three execute_code
# kernels were running out of their own temp directories, and the kernel's
# runner script lives inside the directory it runs from — an idle-but-alive
# kernel older than a day would have had its own runner deleted under it.
held_open() { pgrep -f -- "$1" >/dev/null 2>&1; }

BEFORE=$(free_kb)
if [ -z "${BEFORE:-}" ]; then
    printf '%s\tERROR\tcannot read the free-space figure for %s\n' "$(ts)" "$VOLUME" >>"$LOG"
    exit 1
fi

ACTED=0
FREED_TOTAL=0
ESCALATED=0
# Set by confirm_panic() only when a low reading held across two samples.
PANIC_CONFIRMED=0
# Set when the ladder was held back because its pool is known to be empty.
POOL_SKIPPED=0
# What the escalation's own rungs gave back, measured as one df pair across
# class_b and class_c. Separate from FREED_TOTAL, which also carries the
# housekeeping above the ladder.
LADDER_GAIN=0
# Set only when a pass walked every class. A pass that stopped after Class B
# stopped because it reached the target, which means it found room and there may
# be more below — so it is not evidence that the pool is empty.
LADDER_FULL=0

# ------------------------------------------------------------------ state ----
# A few lines of plain text, not a database: which alert is standing, when it
# was last sent, when it was last attempted, where the last spent pass ended and
# what it returned. Plain text so a person can read it.
state_get() {
    [ -f "$STATE" ] || return 0
    grep -m1 "^$1=" "$STATE" 2>/dev/null | cut -d= -f2-
}
state_set() {
    local tmp="$STATE.tmp"
    { [ -f "$STATE" ] && grep -v "^$1=" "$STATE" 2>/dev/null
      printf '%s=%s\n' "$1" "$2"
    } >"$tmp" 2>/dev/null && mv "$tmp" "$STATE"
}

# ----------------------------------------------------------------- notify ----
# $1 title, $2 body, $3 level (passive|active|time-sensitive)
# Returns 0 only when the relay answered delivered:true. Everything else is a
# failure this script says out loud.
notify() {
    local title="$1" body="$2" level="${3:-active}" interp rc
    if [ "$DRY" = "1" ]; then
        printf '%s\tNOTIFY-DRYRUN\t%s\tlevel=%s\n' "$(ts)" "$title" "$level" >>"$LOG"
        return 0
    fi
    interp="$PY"
    [ -x "$interp" ] || interp="$PY_FALLBACK"
    "$interp" - "$title" "$body" "$level" "$HH" <<'PYEOF' >>"$LOG" 2>&1
import json, sys
title, body, level, hh = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "active"), sys.argv[4]
sys.path.insert(0, f"{hh}/hermes-agent")
sys.path.insert(0, f"{hh}/plugins")
try:
    from conduit_push import client, events, session_titles
    name = session_titles.bot_name() or "default"
    event = events.push_event(
        "response.ready",
        identifier=events.event_id("disk-guard"),
        profile="default",
        profile_name=name,
        title=title,
        body=body,
        level=level,
    )
    answer = client.send_now(event)
    verdict = "delivered" if answer.get("delivered") is True else "NOT-DELIVERED"
    print("NOTIFY\t%s\t%s\tlevel=%s\tanswer=%s"
          % (verdict, title, level, json.dumps(answer, sort_keys=True)))
    sys.exit(0 if answer.get("delivered") is True else 3)
except Exception as error:
    print("NOTIFY\tfailed\t%s\t%s: %s" % (title, type(error).__name__, error))
    sys.exit(4)
PYEOF
    rc=$?
    [ "$rc" -eq 0 ] && return 0
    # The relay refused, answered something we cannot read, or nothing answered.
    # Say it in the log, then take the last-resort path: a macOS banner. That
    # path is suppressed by default (display.mac_notifications in config.yaml)
    # but this is the one caller that forces it, because a low-space alert whose
    # phone push was refused is exactly the case the fleet rule keeps the
    # machine's own notification centre as a second path for.
    printf '%s\tNOTIFY-FALLBACK\trelay rc=%s, local fallback\n' "$(ts)" "$rc" >>"$LOG"
    if [ "$OS" = "Darwin" ] && "$HOME/.hermes/bin/mac-banner" "$title" "$body" --force >/dev/null 2>&1; then
        printf '%s\tNOTIFY-FALLBACK-DELIVERED\tbanner\t%s\n' "$(ts)" "$title" >>"$LOG"
    elif [ "$OS" = "Linux" ] && command -v notify-send >/dev/null 2>&1 && notify-send "$title" "$body" >/dev/null 2>&1; then
        printf '%s\tNOTIFY-FALLBACK-DELIVERED\tnotify-send\t%s\n' "$(ts)" "$title" >>"$LOG"
    else
        printf '%s\tNOTIFY-FAILED\tno path delivered\t%s\n' "$(ts)" "$title" >>"$LOG"
    fi
    return 1
}

# alert <identity> <level> <title> <body>
# The dedup and hysteresis gate. An alert that is already standing is not
# repeated inside the repeat window; a failed attempt is retried next tick.
alert() {
    local id="$1" level="$2" title="$3" body="$4" repeat="${5:-$NOTIFY_REPEAT_S}" now last_sent last_attempt
    now=$(date +%s)
    last_sent=$(state_get "last_sent_$id"); last_sent=${last_sent:-0}
    last_attempt=$(state_get "last_attempt_$id"); last_attempt=${last_attempt:-0}

    if [ "$last_sent" -gt 0 ] && [ $(( now - last_sent )) -lt "$repeat" ]; then
        printf '%s\tNOTIFY-SUPPRESSED\t%s\tlast sent %ss ago; it repeats at most every %ss\n' \
            "$(ts)" "$id" "$(( now - last_sent ))" "$repeat" >>"$LOG"
        return 0
    fi
    if [ "$last_attempt" -gt "$last_sent" ] && [ $(( now - last_attempt )) -lt "$NOTIFY_RETRY_S" ]; then
        printf '%s\tNOTIFY-SUPPRESSED\t%s\tlast attempt failed %ss ago; it retries every %ss\n' \
            "$(ts)" "$id" "$(( now - last_attempt ))" "$NOTIFY_RETRY_S" >>"$LOG"
        return 0
    fi

    state_set "last_attempt_$id" "$now"
    if notify "$title" "$body" "$level"; then
        state_set "last_sent_$id" "$now"
        state_set "alert_active" "$id"
    fi
}

# Re-arm: the standing alert clears only when the disk is genuinely comfortable
# again, not the moment it creeps back over the trigger.
recover() {
    local active; active=$(state_get alert_active)
    [ -n "$active" ] || return 0
    if [ "$(free_kb)" -ge $(( RECOVER_GB * 1048576 )) ]; then
        state_set "alert_active" ""
        printf '%s\tALERT-CLEARED\t%s\tdisk free is back over %s GiB\n' "$(ts)" "$active" "$RECOVER_GB" >>"$LOG"
    fi
}

# ---------------------------------------------------------- spend reading ----
# Prints the dollars left and returns 0, or returns 1 with SPEND_CANNOT set to
# the reason it could not look. The key is never printed and never reaches argv:
# curl reads its header from a config on stdin, so `ps` shows nothing worth
# taking. The answer is two numbers in one line of JSON, so it is read with sed
# and awk rather than by starting an interpreter.
spend_read() {
    local key body pair
    SPEND_CANNOT=""
    if [ ! -f "$HH/.env" ]; then
        SPEND_CANNOT="no $HH/.env to read the key from"
        return 1
    fi
    key=$(sed -n "s/^${SPEND_KEY_VAR}=//p" "$HH/.env" | head -n1 \
        | sed -e 's/^"//' -e 's/"$//' -e 's/[[:space:]]*$//')
    if [ -z "$key" ]; then
        SPEND_CANNOT="no ${SPEND_KEY_VAR} in $HH/.env"
        return 1
    fi
    body=$(printf 'header = "Authorization: Bearer %s"\n' "$key" \
        | curl -s --max-time "$SPEND_TIMEOUT_S" -K - "$SPEND_URL" 2>/dev/null)
    pair=$(printf '%s' "$body" | tr -d ' \n' \
        | sed -n 's/.*"total_credits":\([0-9.]*\).*"total_usage":\([0-9.]*\).*/\1 \2/p')
    if [ -z "$pair" ]; then
        SPEND_CANNOT="unreadable answer from $SPEND_URL (${#body} bytes, no credits pair)"
        return 1
    fi
    printf '%s' "$pair" | awk '{printf "%.2f", $1 - $2}'
}

# check_spend — the whole spend policy, on the tick this job already has.
check_spend() {
    local left now local_now level fired prefix rc sfx
    # A test writes its own episode keys, so proving the path can never spend the
    # real episode and leave him unalerted on the night the balance really falls.
    sfx=""
    [ "$SPEND_TEST" = "1" ] && sfx="_test"
    if ! left=$(spend_read); then
        printf '%s\tBALANCE-CANNOT\t%s\tfloor $%s\tnothing pushed; a check that could not run is not a zero balance\n' \
            "$(ts)" "${SPEND_CANNOT:-spend read failed inside a subshell}" "$SPEND_FLOOR_USD" >>"$LOG"
        return 0
    fi
    now=$(date +%s)
    local_now=$(date +'%H:%M %Z')
    printf '%s\tBALANCE\t$%s\tread %s\tfloor $%s\tpark $%s\n' \
        "$(ts)" "$left" "$local_now" "$SPEND_FLOOR_USD" "$SPEND_PARK_USD" >>"$LOG"
    # A dry run says what it would send and writes nothing, so the episode it
    # would have spent is still there for the real tick.
    live=1
    [ "$DRY" = "1" ] && live=0
    if [ "$live" = "1" ]; then
        state_set spend_balance "$left"
        state_set spend_read_at "$now"
        # The floor is written down where it is used, so the page reads one
        # number instead of keeping a copy that can drift from this one.
        state_set spend_floor "$SPEND_FLOOR_USD"
        state_set spend_park "$SPEND_PARK_USD"
    fi

    # Re-arm. A top-up is the only thing that clears an episode, so the line
    # cannot flap and a balance that sits under it cannot nag.
    if awk -v l="$left" -v f="$SPEND_FLOOR_USD" 'BEGIN{exit !(l > f)}'; then
        if [ "$(state_get spend_fired_floor)" = "1" ] || [ "$(state_get spend_fired_park)" = "1" ]; then
            printf '%s\tBALANCE-REARMED\t$%s is back over the $%s floor\tthe next dip pushes again\n' \
                "$(ts)" "$left" "$SPEND_FLOOR_USD" >>"$LOG"
        fi
        if [ "$live" = "1" ]; then
            state_set spend_fired_floor 0
            state_set spend_fired_park 0
            state_set spend_fired_floor_test 0
            state_set spend_fired_park_test 0
        fi
        return 0
    fi

    level=floor
    if awk -v l="$left" -v p="$SPEND_PARK_USD" 'BEGIN{exit !(l <= p)}'; then
        level=park
    fi
    fired=$(state_get "spend_fired_$level$sfx"); fired=${fired:-0}
    if [ "$fired" = "1" ]; then
        printf '%s\tBALANCE-HELD\t$%s\tthis episode already pushed at the %s level\tnothing repeated\n' \
            "$(ts)" "$left" "$level" >>"$LOG"
        return 0
    fi

    prefix=""
    [ "$SPEND_TEST" = "1" ] && prefix="TEST: "
    if [ "$level" = "park" ]; then
        notify "${prefix}Prepaid credit nearly gone" \
            "Prepaid credit \$$left as of $local_now, at or below the \$$SPEND_PARK_USD park level. Work stops when it reaches zero. Top up: openrouter.ai/settings/credits" \
            "time-sensitive"
        rc=$?
    else
        notify "${prefix}Prepaid credit is low" \
            "Prepaid credit \$$left as of $local_now, at or below the \$$SPEND_FLOOR_USD floor. Top up: openrouter.ai/settings/credits" \
            "active"
        rc=$?
    fi
    if [ "$live" = "0" ]; then
        printf '%s\tBALANCE-DRYRUN\t$%s\tlevel %s\tnothing sent, no episode spent\n' \
            "$(ts)" "$left" "$level" >>"$LOG"
        return 0
    fi
    if [ "$rc" = "0" ]; then
        state_set "spend_fired_$level$sfx" 1
        if [ "$level" = "park" ]; then
            state_set "spend_fired_floor$sfx" 1
        fi
        printf '%s\tBALANCE-PUSHED\t$%s\tlevel %s\tthe relay answered delivered; the episode is spent until a top-up\n' \
            "$(ts)" "$left" "$level" >>"$LOG"
    else
        printf '%s\tBALANCE-PUSH-REFUSED\t$%s\tlevel %s\tnot delivered; see the NOTIFY line above and the banner fallback; the next tick retries\n' \
            "$(ts)" "$left" "$level" >>"$LOG"
    fi
}

# prune_copies — the backstop for the writers we do not own. Something on this
# machine mints per-profile config.yaml copies beside the live file on every
# config write and that writer is not ours to patch, so the order that keeps the
# two newest of each family and drops the rest runs here, on the tick this job
# already has. Counts, not paths: a manifest per deleted copy would build the
# pile it exists to prevent, so this line is the record.
prune_copies() {
    local pruner="$HH/bin/prune-credential-backups" mode out rc
    mode="--apply"
    [ "$DRY" = "1" ] && mode="--dry-run"
    if [ ! -x "$pruner" ]; then
        printf '%s\tCOPIES-CANNOT\t%s is missing or not executable\tnothing pruned; a check that cannot run is not a clean pile\n' \
            "$(ts)" "$pruner" >>"$LOG"
        return 0
    fi
    out=$("$pruner" "$mode" --quiet --no-manifest 2>&1)
    rc=$?
    if [ "$rc" != "0" ]; then
        printf '%s\tCOPIES-CANNOT\t%s exited %s\t%s\n' \
            "$(ts)" "$pruner" "$rc" "$(printf '%s' "$out" | tail -n1)" >>"$LOG"
        return 0
    fi
    printf '%s\tCOPIES\t%s\t%s\t%s\n' "$(ts)" "$mode" "$out" \
        "$([ "$mode" = "--dry-run" ] && echo 'nothing deleted' || echo 'two newest kept per family, newest dropped-keyname copy kept for .env')" >>"$LOG"
}

if [ "$TEST_NOTIFY" = "1" ]; then
    notify "disk-guard self-test" "The alert path works. Disk free $(gb "$BEFORE") GiB. No files were touched." "time-sensitive"
    rc=$?
    printf '%s\tSELFTEST\tdisk free %s GiB\tnotify rc=%s\n' "$(ts)" "$(gb "$BEFORE")" "$rc" >>"$LOG"
    exit "$rc"
fi

# The spend check on its own, so the balance path can be run and read without
# walking the disk ladder. This is how it was proven, and it is the reproduce
# line the reliability page cites.
if [ "$SPEND_ONLY" = "1" ]; then
    check_spend
    exit 0
fi

# ------------------------------------------------------- protected / rungs ----
# Refuses any target under the protected paths, so a future edit cannot quietly
# aim the guard at the live environments.
protected() {
    case "$1" in
        "$PRUNED"|"$PRUNED"/*) return 0 ;;
        "$INSTALLS"|"$INSTALLS"/*) return 0 ;;
        "$BACKUPS"|"$BACKUPS"/*) return 0 ;;
        "$HH/state.db"*|"$HH/.env"|"$HH/config.yaml") return 0 ;;
        "$HH/searxng-src"|"$HH/searxng-src"/*) return 0 ;;
        "$HH"/profiles/*/sessions|"$HH"/profiles/*/sessions/*) return 0 ;;
        "$HH"/profiles/*/memories|"$HH"/profiles/*/memories/*) return 0 ;;
        "$HH"/profiles/*/state.db*|"$HH"/profiles/*/.env) return 0 ;;
        "$HOME/.cache/codex-runtimes"|"$HOME/.cache/codex-runtimes"/*) return 0 ;;
        "$HOME/models"|"$HOME/models"/*) return 0 ;;
        # The live speech-to-text model the `metal` command provider loads on every
        # transcription — ~/.hermes/models/whisper/ggml-large-v3-turbo-q5_0.bin,
        # 547 MB, wired at config.yaml stt.providers.metal.command. Deleting it is
        # not a reclaim: hermes-voice-stt refuses to run without it and the file
        # comes straight back over the network. Measured 2026-12-18 — deleted at
        # 00:26Z, re-created 574,041,195 bytes at 00:37:59Z.
        "$HH/models"|"$HH/models"/*) return 0 ;;
    esac
    return 1
}

# reclaim <label> <path>  — rm -rf a whole rebuildable directory
reclaim() {
    local label="$1" path="$2" before after delta measured
    [ -e "$path" ] || { printf '%s\tSKIP\t%s\tabsent\n' "$(ts)" "$label" >>"$LOG"; return 0; }
    if protected "$path"; then
        printf '%s\tREFUSED\t%s\tprotected path\n' "$(ts)" "$label" >>"$LOG"; return 0
    fi
    measured=$(du -sk "$path" 2>/dev/null | awk '{print $1}')
    if [ "$DRY" = "1" ]; then
        printf '%s\tDRYRUN\t%s\tmeasured %.2f GiB on disk\t%s\n' "$(ts)" "$label" \
            "$(awk -v k="${measured:-0}" 'BEGIN{printf "%.2f", k/1048576}')" "$path" >>"$LOG"
        return 0
    fi
    before=$(free_kb)
    rm -rf "$path" 2>/dev/null
    after=$(free_kb)
    delta=$(( after - before ))
    ACTED=1
    FREED_TOTAL=$(( FREED_TOTAL + delta ))
    if [ "$delta" -gt 0 ]; then
        printf '%s\tPURGED\t%s\tdisk free %s -> %s KB\tchange %+d MB\n' \
            "$(ts)" "$label" "$before" "$after" "$(( delta / 1024 ))" >>"$LOG"
    else
        # Says what happened without claiming a gain: the space was already
        # accounted elsewhere (a copy sharing its blocks, a hard link, a cache),
        # or nothing was there to free. The measured figure is what the folder
        # accounted for, which is not the same thing as space returned.
        printf '%s\tPURGED-NOGAIN\t%s\tdisk free %s -> %s KB\tchange %+d MB\tthe folder measured %.1f MB on disk, which is not space returned\n' \
            "$(ts)" "$label" "$before" "$after" "$(( delta / 1024 ))" \
            "$(awk -v k="${measured:-0}" 'BEGIN{printf "%.1f", k/1024}')" >>"$LOG"
    fi
}

# truncate_log <path>  — reclaims the space and keeps the descriptor valid.
# Deleting a log a live process holds open frees nothing and loses the output.
truncate_log() {
    local f="$1" before after delta size
    [ -f "$f" ] || return 0
    size=$(wc -c <"$f" 2>/dev/null || echo 0)
    [ "$size" -gt $(( LOG_TRUNCATE_MB * 1048576 )) ] || return 0
    if [ "$DRY" = "1" ]; then
        printf '%s\tDRYRUN\tlog over %s MB\tmeasured %.1f MB on disk\t%s\n' "$(ts)" "$LOG_TRUNCATE_MB" \
            "$(awk -v k="$size" 'BEGIN{printf "%.1f", k/1048576}')" "$f" >>"$LOG"
        return 0
    fi
    before=$(free_kb)
    tail -c $(( LOG_KEEP_KB * 1024 )) "$f" > "$f.trim" 2>/dev/null && cat "$f.trim" > "$f" && rm -f "$f.trim"
    after=$(free_kb)
    delta=$(( after - before ))
    ACTED=1
    FREED_TOTAL=$(( FREED_TOTAL + delta ))
    printf '%s\tPURGED\tlog over %s MB cut back to the last %s KB\tdisk free %s -> %s KB\tchange %+d MB\t%s\n' \
        "$(ts)" "$LOG_TRUNCATE_MB" "$LOG_KEEP_KB" "$before" "$after" "$(( delta / 1024 ))" "$f" >>"$LOG"
}

# The gates. `over_threshold` is the light-pass trigger; `need_more` is the
# target the ladder keeps walking toward.
over_threshold() { [ "$(free_kb)" -ge $(( THRESHOLD_GB * 1048576 )) ]; }
need_more() { [ "$(free_kb)" -lt $(( TARGET_GB * 1048576 )) ]; }
at_panic() { [ "$(free_kb)" -lt $(( PANIC_GB * 1048576 )) ]; }

# confirm_panic — the low reading has to hold before the ladder is believed.
# Returns 0 and sets PANIC_CONFIRMED=1 only when free space is still below PANIC_GB
# PANIC_CONFIRM_S later. A dip that has recovered by the second sample is logged as
# a phantom and the ladder is held. The cost of waiting is PANIC_CONFIRM_S seconds;
# the cost of being wrong is a warm cache deleted under a pipeline that then
# re-downloads it, which is the failure this guard already caused once.
confirm_panic() {
    PANIC_CONFIRMED=0
    at_panic || return 1
    local first second
    first=$(free_kb)
    sleep "$PANIC_CONFIRM_S"
    second=$(free_kb)
    if at_panic; then
        PANIC_CONFIRMED=1
        printf '%s\tPANIC-CONFIRMED\tdisk free %s -> %s KB\tthe low reading held for %s s\trunning the full ladder\n' \
            "$(ts)" "$first" "$second" "$PANIC_CONFIRM_S" >>"$LOG"
        return 0
    fi
    printf '%s\tPANIC-PHANTOM\tdisk free %s -> %s KB\tit recovered above the %s GiB mark within %s s\tthe ladder was held\n' \
        "$(ts)" "$first" "$second" "$PANIC_GB" "$PANIC_CONFIRM_S" >>"$LOG"
    return 1
}

# ------------------------------------------------------- episode memory ------
# A spent pool is not a failure and not a reason to sweep again. The mark is the
# free-space level the last spent pass ended on; the ladder is held while free
# space sits at or above that level less POOL_REFILL_MB, and released when it
# falls past it, because a further fall means something new is filling. Leaving
# the panic band clears the mark outright: the pressure that emptied the pool has
# ended, so the next low reading is a new episode whose contents nobody knows.
pool_mark_kb() { state_get pool_spent_kb; }

pool_is_spent() {
    local mark now
    mark=$(pool_mark_kb)
    [ -n "$mark" ] || return 1
    now=$(free_kb)
    [ "$now" -ge $(( mark - POOL_REFILL_MB * 1024 )) ]
}

pool_restock() {
    [ -n "$(pool_mark_kb)" ] || return 0
    state_set "pool_spent_kb" ""
    state_set "pool_spent_gain_mb" ""
    printf '%s\tPOOL-RESTOCKED\tdisk free is back over the %s GiB mark\tthe next low reading is a new episode\n' \
        "$(ts)" "$PANIC_GB" >>"$LOG"
}

# ------------------------------------------------------- growth reporting -----
# What ate it. Free space can fall several GB and come back on its own between two
# ticks, and a guard that only says "it is gone again" answers nothing — measured
# 2026-12-15: an 8 GB fall released by itself at 23:56Z with no line naming it.
# The walk is bounded and runs only on a real fall, because a full $HOME walk
# measured 30 s on 2026-12-16: far too slow every 900 s, fine once an episode.
growth_report() {
    local drop_mb="$1" started elapsed
    printf '%s\tDROP\tfree space fell %s MB since the previous tick\tdisk free now %s GiB\n' \
        "$(ts)" "$drop_mb" "$(gb "$(free_kb)")" >>"$LOG"
    started=$(date +%s)
    bounded 90 find "$HOME" -xdev -newermt '-20 minutes' -size +200M -type f -print0 2>/dev/null \
        | xargs -0 du -sk 2>/dev/null | sort -rn | head -5 \
        | while read -r k p; do
              printf '%s\tGROWTH\t%.1f MB measured on disk\t%s\n' "$(ts)" \
                  "$(awk -v k="$k" 'BEGIN{print k/1024}')" "$p" >>"$LOG"
          done
    elapsed=$(( $(date +%s) - started ))
    printf '%s\tGROWTH-PROBE\twalked %s in %ss, files over 200 MB touched in the last 20 minutes\n' \
        "$(ts)" "$HOME" "$elapsed" >>"$LOG"
}

# Superseded versions of a component store: keep the newest N, delete the rest.
# The same shape as a superseded snapshot tree — the data is not user state, the
# older copies are the same kind of payload downloaded again and again. Brave's
# certificate-revocation store had 63 versions and 578 MB on 2026-12-16 while
# Chrome's had 3, so this is one component updater that never prunes.
reclaim_superseded_versions() {
    local label="$1" dir="$2" keep="${3:-1}" before after delta n=0 victim newest target
    [ -d "$dir" ] || { printf '%s\tSKIP\t%s\tabsent\n' "$(ts)" "$label" >>"$LOG"; return 0; }
    newest=$(ls -1t "$dir" 2>/dev/null | head -"$keep")
    while IFS= read -r victim; do
        # Two guards, doing different jobs. The shape test rejects anything that is not a
        # plain child name. The length test rejects an empty victim, which would name the
        # store itself — measured: `rm -rf "$dir/$victim"` with an empty victim deletes the
        # whole store — and it states that guarantee in the form SC2115 can read, so the
        # check verifies the safety instead of taking a comment's word for it.
        target="$dir/$victim"
        [ "${#target}" -gt "${#dir}" ] || continue
        case "$victim" in */*|.|..) continue ;; esac
        case "$newest" in *"$victim"*) continue ;; esac
        if [ "$DRY" = "1" ]; then
            printf '%s\tDRYRUN\t%s\t%s\n' "$(ts)" "$label" "$target" >>"$LOG"
            n=$(( n + 1 )); continue
        fi
        [ "$n" = "0" ] && before=$(free_kb)
        rm -rf -- "$target" 2>/dev/null && n=$(( n + 1 ))
    done < <(ls -1t "$dir" 2>/dev/null | tail -n +$(( keep + 1 )))
    if [ "$DRY" = "1" ]; then
        printf '%s\tDRYRUN\t%s\t%s superseded versions would go\n' "$(ts)" "$label" "$n" >>"$LOG"
        return 0
    fi
    [ "$n" -gt 0 ] || return 0
    after=$(free_kb); delta=$(( after - before ))
    ACTED=1; FREED_TOTAL=$(( FREED_TOTAL + delta ))
    printf '%s\t%s\t%s (%s superseded versions)\tdisk free %s -> %s KB\tchange %+d MB\n' \
        "$(ts)" "$( [ "$delta" -gt 0 ] && echo PURGED || echo PURGED-NOGAIN )" \
        "$label" "$n" "$before" "$after" "$(( delta / 1024 ))" >>"$LOG"
}

# Superseded runtime generations of the installer's own environment. The pointer
# file is the authority on which one is live, never the newest mtime, because a
# generation can be rebuilt after the one in use. One spare survives for rollback,
# and nothing younger than INSTALL_GEN_DAYS is touched, so a copy a run is still
# building is never a candidate.
INSTALL_GEN_DAYS=${DISK_GUARD_INSTALL_GEN_DAYS:-3}

install_gen_live() {
    local kind="$1" f
    case "$kind" in
        environments)
            f="$INSTALLS/facts.json"
            [ -s "$f" ] && sed -n 's|.*environments/\([0-9a-f][0-9a-f]*\).*|\1|p' "$f" | head -n1 ;;
        test-environment)
            f="$INSTALLS/test-environment/active.json"
            [ -s "$f" ] && grep -oE 'gen-[0-9a-f]{8,}' "$f" | head -n1 ;;
    esac
}

prune_install_generations() {
    local kind="$1" root live spare victim target n=0 before after delta
    root="$INSTALLS/$kind"
    [ -d "$root" ] || { printf '%s\tSKIP\t%s generations\tabsent\n' "$(ts)" "$kind" >>"$LOG"; return 0; }
    live=$(install_gen_live "$kind")
    if [ -z "$live" ]; then
        # Fail safe: with no readable pointer there is no way to tell the live copy
        # from a spare, and guessing here deletes the environment the machine runs on.
        printf '%s\tSKIP\t%s generations\tno live generation readable from the pointer file, nothing touched\n' "$(ts)" "$kind" >>"$LOG"
        return 0
    fi
    spare=""
    for cand in "$root"/*; do
        [ -e "$cand" ] || continue
        [ "$(basename "$cand")" = "$live" ] && continue
        if [ -z "$spare" ] || [ "$cand" -nt "$spare" ]; then spare=$cand; fi
    done
    while IFS= read -r victim; do
        [ -n "$victim" ] || continue
        [ "$victim" = "$live" ] && continue
        [ "$victim" = "$spare" ] && continue
        target="$root/$victim"
        [ -d "$target" ] || continue
        [ "${#target}" -gt "${#root}" ] || continue
        case "$victim" in */*|.|..) continue ;; esac
        [ -n "$(find "$target" -maxdepth 0 -mtime +$INSTALL_GEN_DAYS 2>/dev/null)" ] || continue
        if [ "$DRY" = "1" ]; then
            printf '%s\tDRYRUN\t%s generation\t%s\n' "$(ts)" "$kind" "$target" >>"$LOG"
            n=$(( n + 1 )); continue
        fi
        [ "$n" = "0" ] && before=$(free_kb)
        rm -rf -- "$target" 2>/dev/null && n=$(( n + 1 ))
    done < <(ls -1 "$root" 2>/dev/null)
    [ "$DRY" = "1" ] && { printf '%s\tDRYRUN\t%s generations\t%s superseded would go\n' "$(ts)" "$kind" "$n" >>"$LOG"; return 0; }
    [ "$n" -gt 0 ] || return 0
    after=$(free_kb); delta=$(( after - before ))
    ACTED=1; FREED_TOTAL=$(( FREED_TOTAL + delta ))
    printf '%s\t%s\t%s generations (%s superseded)\tdisk free %s -> %s KB\tchange %+d MB\n' \
        "$(ts)" "$( [ "$delta" -gt 0 ] && echo PURGED || echo PURGED-NOGAIN )" "$kind" "$n" "$before" "$after" "$(( delta / 1024 ))" >>"$LOG"
}

# ----------------------------------------------------------- rung 0 ---------
# What holds space invisibly. Both halves are report-only except the eject: a
# deleted-but-mounted image is the one case where the kernel gives the blocks
# back for free, and an image whose backing file is gone can never be used again.

orphaned_mounts() {
    [ "$OS" = "Darwin" ] || return 0
    local dev img before after delta
    while IFS=$'\t' read -r dev img; do
        [ -n "${dev:-}" ] || continue
        [ -n "${img:-}" ] || continue
        [ -e "$img" ] && continue                      # a live image is not ours
        # No location test. The line above is the whole safety property: the
        # backing file is gone, so the image can never be mounted again and the
        # blocks it holds are unreachable until it is ejected. Restricting this to
        # $HH/* cost 480 MB of mounted installers sitting in /Volumes on
        # 2026-12-21 while the guard walked past them.
        if [ "$DRY" = "1" ]; then
            printf '%s\tDRYRUN\torphaned mount\t%s\tbacking file gone\n' "$(ts)" "$dev" >>"$LOG"
            continue
        fi
        before=$(free_kb)
        diskutil eject "$dev" >/dev/null 2>&1
        sleep 1
        after=$(free_kb)
        delta=$(( after - before ))
        if [ "$delta" -gt 0 ]; then
            ACTED=1
            FREED_TOTAL=$(( FREED_TOTAL + delta ))
            printf '%s\tEJECTED\t%s\t%s\tdisk free %s -> %s KB\tchange %+d MB\n' \
                "$(ts)" "$dev" "$img" "$before" "$after" "$(( delta / 1024 ))" >>"$LOG"
        else
            printf '%s\tEJECT-FAILED\t%s\t%s\tbacking file gone, still attached\n' \
                "$(ts)" "$dev" "$img" >>"$LOG"
        fi
    done < <(hdiutil info 2>/dev/null | awk '
        /^image-path/ { sub(/^image-path[ \t]*:[ \t]*/, ""); img=$0 }
        /\/dev\/disk/ { for (i = 1; i <= NF; i++)
                            if ($i ~ /^\/dev\/disk[0-9]+$/) { print $i "\t" img; break } }')
}

# Deleted but still open. Reported, never killed: these belong to Apple daemons
# (linkd rebuilding its LaunchServices store, chronod, Siri) and to whatever a
# person is running. Naming them is what lets a "still short" line be honest
# instead of pretending the ladder ran out of options.
# Prints "total_mb<TAB>largest_mb<TAB>command", or nothing when there is none.
deleted_open_stats() {
    # Dedup by NODE (inode) detected from lsof header, so one deleted file held
    # open across many descriptors (e.g., dashboard holding 61 fds to retired
    # state.db files) is counted once instead of 61 times.
    lsof +L1 2>/dev/null | awk '
        NR == 1 {
            node_col = 9; size_col = 7
            for (i = 1; i <= NF; i++) {
                if ($i == "NODE") node_col = i
                if ($i == "SIZE/OFF") size_col = i
            }
            next
        }
        $size_col + 0 > 1048576 {
            node = $node_col
            if (!(node in seen)) {
                seen[node] = 1
                total += $size_col
                if ($size_col + 0 > max) { max = $size_col + 0; who = $1 }
            }
        }
        END { if (total > 0) printf "%.0f\t%.0f\t%s", total / 1048576, max / 1048576, who }'
}

deleted_open() {
    local line
    line=$(deleted_open_stats)
    [ -n "$line" ] || return 0
    printf '%s\tHIDDEN\tfiles deleted but still held open %s MB (unique inodes), the largest %s MB held by %s\tonly the holding program exiting gives these back\n' \
        "$(ts)" "$(printf '%s' "$line" | cut -f1)" "$(printf '%s' "$line" | cut -f2)" \
        "$(printf '%s' "$line" | cut -f3)" >>"$LOG"
}

# The sentence an alert carries so it is never vague about why the disk is still
# full. Only measured things go in it.
hidden_summary() {
    local line cfox out
    line=$(deleted_open_stats)
    out=""
    if [ -n "$line" ]; then
        out="Still held: $(printf '%s' "$line" | cut -f1) MB in files deleted but still open (unique inodes) by a running program, the largest $(printf '%s' "$line" | cut -f2) MB held by $(printf '%s' "$line" | cut -f3)."
    fi
    if [ "$OS" = "Darwin" ]; then
        cfox=$(du -sk "$HOME/Library/Caches/camoufox" 2>/dev/null | awk '{print $1}')
        if [ -n "${cfox:-}" ] && [ "$cfox" -gt 524288 ]; then
            out="$out $(awk -v k="$cfox" 'BEGIN{printf "%.1f", k/1048576}') GiB in ~/Library/Caches/camoufox is the browser bundle itself and is running right now, so it is not deleted."
        fi
    fi
    [ -n "$out" ] || out="Nothing is being held open."
    printf '%s' "$out"
}

# ------------------------------------------------------------- housekeeping ---
# Age-based cleanup runs on EVERY tick, not only when the disk is full.
housekeeping() {
    local before after delta n f

    # Its own log, so the alarm cannot become the bloat.
    if [ -f "$LOG" ] && [ "$(wc -c <"$LOG" 2>/dev/null || echo 0)" -gt 1048576 ]; then
        tail -c 262144 "$LOG" > "$LOG.trim" 2>/dev/null && cat "$LOG.trim" > "$LOG" && rm -f "$LOG.trim"
        printf '%s\tROTATED\town log trimmed to last 256 KB\n' "$(ts)" >>"$LOG"
    fi

    # The installer's superseded copies are pruned on every tick, not only under
    # panic. Trash that is only collected when the disk is already full is the
    # cycle that fills it: this family grows on every update attempt.
    [ -n "$INSTALLS" ] && { prune_install_generations environments; prune_install_generations test-environment; }

    if [ "$DRY" = "1" ]; then
        printf '%s\tDRYRUN\tlogs older than 7d\t%s candidates\n' "$(ts)" \
            "$(find "$LOGDIR" -type f -name "*.log" -mtime +7 ! -name "disk-guard.*" 2>/dev/null | wc -l | tr -d ' ')" >>"$LOG"
        printf '%s\tDRYRUN\tlogs over %s MB\t%s candidates\n' "$(ts)" "$LOG_TRUNCATE_MB" \
            "$(find "$LOGDIR" -type f -name "*.log" -size +$(( LOG_TRUNCATE_MB * 1024 ))k 2>/dev/null | wc -l | tr -d ' ')" >>"$LOG"
        printf '%s\tDRYRUN\tscratch older than 3d\t%s entries\n' "$(ts)" \
            "$(if [ "$OS" = "Darwin" ]; then find "$SCRATCH" -mindepth 1 -maxdepth 1 -Btime +3 -mtime +3 2>/dev/null; else find "$SCRATCH" -mindepth 1 -maxdepth 1 -mtime +3 2>/dev/null; fi | wc -l | tr -d ' ')" >>"$LOG"
        printf '%s\tDRYRUN\ttemp residue older than 1d\t%s candidates\n' "$(ts)" \
            "$(tmp_residue_count)" >>"$LOG"
        return 0
    fi

    # Logs older than a week are emptied, never unlinked.
    before=$(free_kb)
    n=0
    while IFS= read -r f; do
        : > "$f" 2>/dev/null && n=$(( n + 1 ))
    done < <(find "$LOGDIR" -type f -name "*.log" -mtime +7 ! -name "disk-guard.*" 2>/dev/null)
    after=$(free_kb)
    delta=$(( after - before ))
    if [ "$n" -gt 0 ]; then
        ACTED=1
        FREED_TOTAL=$(( FREED_TOTAL + delta ))
        # The verb follows the action, like every other rung: emptying 22 files
        # while free space fell 802 MB (measured 2026-12-20) is not a win, and
        # logging it as PURGED was the same defect the ladder's own rule names.
        printf '%s\t%s\tlogs older than 7d emptied (%s files)\tdisk free %s -> %s KB\tchange %+d MB\n' \
            "$(ts)" "$( [ "$delta" -gt 0 ] && echo PURGED || echo PURGED-NOGAIN )" \
            "$n" "$before" "$after" "$(( delta / 1024 ))" >>"$LOG"
    fi

    # A log that is still growing is still needed; one that is 142 MB is not
    # readable and not being read. Truncate in place, keep the last 8 MB.
    # Measured 2026-12-16: ~/.hermes/logs held 242 MB, of which
    # tencentdb-gateway.log was 142 MB and dashboard.log 16 MB.
    for f in "$LOGDIR"/*.log; do
        [ -f "$f" ] || continue
        case "$f" in "$LOG") continue ;; esac
        truncate_log "$f"
    done

    if [ -d "$SCRATCH" ]; then
        before=$(free_kb)
        n=0
        # -maxdepth 1: an active work directory must never be gutted file by file. Without it,
        # `-mindepth 1 -mtime +3` reached INSIDE fresh directories and deleted their old-mtime
        # contents — which is exactly what a tarball extraction into scratch looks like, because
        # tar restores the original mtimes. It ate a 239 MB evidence tree mid-task that way.
        # -Btime: age is measured from when the work started (birth), so freshly created work
        # that happens to contain old files is not mistaken for idle. Both must be old: a
        # directory created days ago but written today is in use.
        while IFS= read -r f; do
            rm -rf "$f" 2>/dev/null && n=$(( n + 1 ))
        done < <(if [ "$OS" = "Darwin" ]; then find "$SCRATCH" -mindepth 1 -maxdepth 1 -Btime +3 -mtime +3 2>/dev/null; else find "$SCRATCH" -mindepth 1 -maxdepth 1 -mtime +3 2>/dev/null; fi)
        after=$(free_kb)
        delta=$(( after - before ))
        if [ "$n" -gt 0 ]; then
            ACTED=1
            FREED_TOTAL=$(( FREED_TOTAL + delta ))
            # The verb follows the action; the df pair carries the truth. "PURGED"
            # over a zero delta is the line that made the old log look busy.
            printf '%s\t%s\tscratch older than 3d (%s entries)\tdisk free %s -> %s KB\tchange %+d MB\n' \
                "$(ts)" "$( [ "$delta" -gt 0 ] && echo PURGED || echo PURGED-NOGAIN )" \
                "$n" "$before" "$after" "$(( delta / 1024 ))" >>"$LOG"
        fi
    fi

    tmp_residue_sweep
}

# The system temp dir. An ALLOWLIST, not a sweep of everything: this directory
# also holds live Apple daemon state (com.apple.WebKit.Networking, Safari's
# CacheDeleteExtension, LaunchServices) and a running browser's profile. Only
# producers we can name are touched, and only when both birth and mtime are over
# a day old, so anything in use is out of reach by construction.
#
# pytest's basetemp is the one that actually filled this disk: 341 trees /
# 6.1 GB by 2026-12-13. Its retention pin (tmp_path_retention_policy = "none",
# applied as ~/.hermes/patches/0002-pytest-tmp-retention.patch) removes a
# session's tree when the session ends, but a run killed by a tool timeout or a
# stray pkill never gets there and nothing else looks at this directory. A dead
# process cannot own its own cleanup, so this is the backstop, on an existing
# job rather than a new timer, and 24h idle matches the rule the parallel runner
# already uses for its own roots (scripts/run_tests_parallel.py:_sweep_killed_run_roots).
TMP_RESIDUE_NAMES='hermes_kernel_* hermes-completion-* hermes-snap-*.sh playwright_firefoxdev_profile-*'

# Browser code-signing clones. Chrome and Brave copy their own bundle to
# <temp root>/X/<bundle id>.code_sign_clone/code_sign_clone.XXXXXX, sign the copy
# and, on a clean exit, remove it; a browser that is killed, or an update that
# fails, leaves the copy behind and nothing else looks in that directory. Note
# the root: on this Mac TMPDIR is .../T/ and the clones land in .../X/, so the
# $TMPDIR sweep below cannot see them (checked 2026-12-28). Nine accumulated
# between Dec 19 and Dec 27 without anyone noticing.
#
# The size is a trap. Measured 2026-12-28: nine orphans, 1.5-2.2 GB each as `du`
# reported them, 14.7 GB across the tree — and deleting all nine returned
# 1.47 GiB measured as a df pair (free 6,575,804 -> 8,118,968 KB), because most
# of each clone is blocks shared with the installed browser. About 165 MB per
# clone is the honest number; `du` here is apparent size and the df pair is the
# only authority.
#
# Age gate, same as the rest of this rung: signing takes seconds, so -Btime +1
# -mtime +1 cannot reach a clone in use, and held_open is the second belt for a
# browser that holds one open longer.
CODE_SIGN_CLONE_GLOB='/private/var/folders/*/*/X/*.code_sign_clone'

tmp_residue_find() {
    local tmp="${TMPDIR:-/tmp}" name base d
    # pytest's basetemp: the directory itself belongs to the producer, and its
    # children are one per pytest process. Deleting the parent would take live
    # runs with it, so the age gate applies to each child.
    base="$tmp/pytest-of-$(id -un)"
    if [ -d "$base" ]; then
        if [ "$OS" = "Darwin" ]; then
            find "$base" -mindepth 1 -maxdepth 1 -Btime +1 -mtime +1 2>/dev/null
        else
            find "$base" -mindepth 1 -maxdepth 1 -mtime +1 2>/dev/null
        fi
    fi
    for name in $TMP_RESIDUE_NAMES; do
        if [ "$OS" = "Darwin" ]; then
            find "$tmp" -mindepth 1 -maxdepth 1 -name "$name" -Btime +1 -mtime +1 2>/dev/null
        else
            find "$tmp" -mindepth 1 -maxdepth 1 -name "$name" -mtime +1 2>/dev/null
        fi
    done
    find "$tmp" -mindepth 1 -maxdepth 1 -name 'hermes-webui-test-server-*.log' -mtime +1 2>/dev/null
    # Browser code-signing clones (macOS only; see CODE_SIGN_CLONE_GLOB).
    if [ "$OS" = "Darwin" ]; then
        for d in $CODE_SIGN_CLONE_GLOB; do
            [ -d "$d" ] || continue
            find "$d" -mindepth 1 -maxdepth 1 -name 'code_sign_clone.*' -Btime +1 -mtime +1 2>/dev/null
        done
    fi
}

tmp_residue_count() { tmp_residue_find | wc -l | tr -d ' '; }

tmp_residue_sweep() {
    local before after delta n=0 entry
    before=$(free_kb)
    while IFS= read -r entry; do
        [ -n "$entry" ] || continue
        if held_open "$entry"; then
            printf '%s\tKEEP\t%s\tstill held open by a live process\n' "$(ts)" "$entry" >>"$LOG"
            continue
        fi
        rm -rf "$entry" 2>/dev/null && n=$(( n + 1 ))
    done < <(tmp_residue_find)
    after=$(free_kb)
    delta=$(( after - before ))
    if [ "$n" -gt 0 ]; then
        ACTED=1
        FREED_TOTAL=$(( FREED_TOTAL + delta ))
        printf '%s\t%s\ttemp residue older than 1d (%s entries)\tdisk free %s -> %s KB\tchange %+d MB\n' \
            "$(ts)" "$( [ "$delta" -gt 0 ] && echo PURGED || echo PURGED-NOGAIN )" \
            "$n" "$before" "$after" "$(( delta / 1024 ))" >>"$LOG"
    fi
}

# ------------------------------------------------------- leak slope ----------
# Track free-space history across ticks so a slow leak (e.g. 50-100 MB/hr) is
# caught before the disk hits PANIC, not just a sudden 500 MB drop in one tick.
record_and_check_slope() {
    local now_epoch rate_line slope_mb_hr span_h
    now_epoch=$(date +%s)
    if [ "$DRY" = "0" ]; then
        printf '%s\t%s\n' "$now_epoch" "$BEFORE" >>"$HISTORY"
        # Keep the last 288 rows (~3 days at 15 min intervals)
        if [ "$(wc -l <"$HISTORY" 2>/dev/null || echo 0)" -gt 300 ]; then
            tail -n 288 "$HISTORY" >"$HISTORY.tmp" && mv "$HISTORY.tmp" "$HISTORY"
        fi
    fi
    [ -f "$HISTORY" ] || return 0
    rate_line=$(awk -v now="$now_epoch" -v cur="$BEFORE" '
        NF == 2 && $1 ~ /^[0-9]+$/ && $2 ~ /^[0-9]+$/ {
            age = now - $1
            if (age >= 3600 && age <= 93600 && age > best24_age) { best24_age = age; best24_kb = $2 }
            if (age >= 3600 && age <= 25200 && age > best6_age)  { best6_age = age;  best6_kb = $2 }
        }
        END {
            if (best24_age > 0) {
                r24 = (cur - best24_kb) / 1024 / (best24_age / 3600)
                r6 = (best6_age > 0) ? (cur - best6_kb) / 1024 / (best6_age / 3600) : r24
                printf "%.1f\t%.1f\t%.1f\n", r6, r24, best24_age / 3600
            }
        }' "$HISTORY" 2>/dev/null)
    [ -n "$rate_line" ] || return 0
    local r6 r24
    r6=$(printf '%s' "$rate_line" | cut -f1)
    r24=$(printf '%s' "$rate_line" | cut -f2)
    span_h=$(printf '%s' "$rate_line" | cut -f3)
    printf '%s\tRATE\t6h=%s MB/hr\t%sh=%s MB/hr\tlimit=-%s MB/hr\n' \
        "$(ts)" "$r6" "$span_h" "$r24" "$LEAK_MB_PER_HR" >>"$LOG"
    if [ "$DRY" = "0" ] && awk -v s="$span_h" -v r="$r24" -v lim="$LEAK_MB_PER_HR" 'BEGIN{exit !(s >= 6.0 && r <= -lim)}'; then
        slope_mb_hr=$(awk -v r="$r24" 'BEGIN{printf "%.0f", -r}')
        printf '%s\tLEAK-RATE\tfree space falling %s MB/hr over %sh\trun leak-scan to find the writer before reclaiming\n' \
            "$(ts)" "$slope_mb_hr" "$span_h" >>"$LOG"
        alert "leak-rate" "active" "Disk free space leaking (${slope_mb_hr} MB/hr)" \
            "Disk free $(gb "$BEFORE") GiB, falling ${slope_mb_hr} MB/hr over ${span_h}h. Run leak-scan before the reclaim ladder."
    fi
}


housekeeping
record_and_check_slope

# What ate it. Free space can fall several GB and come back on its own between two
# ticks, and a guard that only reports "it is gone again" answers nothing. When a
# tick sees a fall of DROP_REPORT_MB or more since the previous tick, name the
# files behind it before the ladder runs, so the answer is in the log whether or
# not the ladder reclaims anything.
PREV_FREE=$(state_get last_free_kb)
if [ "$DRY" = "0" ] && [ -n "${PREV_FREE:-}" ]; then
    DROP_KB=$(( PREV_FREE - BEFORE ))
    if [ "$DROP_KB" -ge $(( DROP_REPORT_MB * 1024 )) ]; then
        growth_report "$(( DROP_KB / 1024 ))"
        DROP_GB=$(awk -v k="$DROP_KB" 'BEGIN{printf "%.1f", k/1048576}')
        SWAP_MB=$(swap_used_mb)
        alert "fastdrop" "time-sensitive" "Disk space is falling fast" \
            "$(gb "$BEFORE") GiB free, down $DROP_GB GiB since the last check. Swap holds ${SWAP_MB:-0} MB of that, which is low RAM and not files. The biggest files that grew are named in the disk-guard log." \
            "$DROP_ALERT_REPEAT_S"
    fi
fi

# --------------------------------------------------------------- ladder ------
# Class A: nothing here costs anything to rebuild.

# A launchd service's StandardOutPath is opened once, at process start. If that
# path is ever replaced — a fresh file created at the same name — the service
# keeps writing to the orphaned inode, and every path-based sweep (this guard's
# own truncate_log) then truncates a file nobody writes. Measured 2026-12-24: the
# TencentDB gateway's log path was recreated on 2026-12-19 and its node held the
# old inode, which grew to 563 MB over five days, about 113 MB a day, while the
# live path sat at 1.9 MB and stayed under every size gate. Only closing the fd
# returns the blocks, so the service is restarted. The allowlist is deliberate
# and short: a kickstart is safe and idempotent for these two, and they are the
# only services here whose stdout is a large, always-open file.
ORPHAN_LOG_SERVICES=${DISK_GUARD_ORPHAN_LOG_SERVICES:-"com.hermes.tencentdb-gateway com.hermes.camofox"}
# The mark. Measured 2026-12-24: the TencentDB gateway's log orphan reached
# 563 MB in five days, and the headless browser's process tree was holding
# 2.3 GB of deleted profile files (measured as a df pair across its restart,
# 7.88 -> 10.14 GiB free) while no directory listing showed any of it. Below
# this the restart is not worth a browser's state; above it, the space is real.
ORPHAN_HELD_MB=${DISK_GUARD_ORPHAN_HELD_MB:-512}
# Restarting the same service more than once per window is churn, not reclaim:
# a service that holds the blocks again a minute later is a producer to fix, not
# a service to bounce every tick.
ORPHAN_RESTART_S=${DISK_GUARD_ORPHAN_RESTART_S:-21600}

# The launchd pid is the shell wrapper; the writers are its children. Expanding
# to the whole tree is what lets the rung see the browser's profile files, which
# no single pid owns.
service_tree() {
    local root="$1" all p
    all="$root"
    while :; do
        p=$(ps -Ao pid=,ppid= 2>/dev/null | awk -v set="$all" '
            BEGIN { n = split(set, a, " "); for (i = 1; i <= n; i++) m[a[i]] = 1 }
            ($2 in m) && !($1 in m) { print $1 }')
        [ -n "$p" ] || break
        all="$all $(printf '%s' "$p" | tr '\n' ' ')"
    done
    printf '%s' "$all"
}

restart_orphan_log_holders() {
    [ "$OS" = "Darwin" ] || return 0
    local label pid tree held before after last now
    for label in $ORPHAN_LOG_SERVICES; do
        pid=$(launchctl list "$label" 2>/dev/null | sed -n 's/.*"PID" = \([0-9]*\).*/\1/p')
        [ -n "${pid:-}" ] || continue
        tree=$(service_tree "$pid")
        # Deduped by inode: one dead file on two descriptors is one file. lsof is
        # filtered by the pid set rather than run as `lsof -p`, because `-p` with
        # an unmatched pid silently lists the whole machine — a first cut of this
        # rung read 734 MB for a service holding none.
        held=$(lsof +L1 2>/dev/null | awk -v set="$tree" '
            BEGIN { n = split(set, a, " "); for (i = 1; i <= n; i++) m[a[i]] = 1 }
            ($2 in m) && $7 + 0 > 1048576 && !seen[$8]++ { t += $7 }
            END { print t + 0 }')
        [ "${held:-0}" -gt $(( ORPHAN_HELD_MB * 1048576 )) ] || continue
        if [ "$DRY" = "1" ]; then
            printf '%s\tDRYRUN\t%s holds %.1f MB in deleted-but-open files\trestart would release it\n' \
                "$(ts)" "$label" "$(awk -v k="$held" 'BEGIN{print k/1048576}')" >>"$LOG"
            continue
        fi
        now=$(date +%s)
        last=$(state_get "orphan_restart_$label"); last=${last:-0}
        if [ "$last" -gt 0 ] && [ $(( now - last )) -lt "$ORPHAN_RESTART_S" ]; then
            printf '%s\tHELD\t%s holds %.1f MB in deleted files\trestarted %ss ago; it will not be bounced again inside %ss\n' \
                "$(ts)" "$label" "$(awk -v k="$held" 'BEGIN{print k/1048576}')" \
                "$(( now - last ))" "$ORPHAN_RESTART_S" >>"$LOG"
            continue
        fi
        before=$(free_kb)
        launchctl kickstart -k "gui/$(id -u)/$label" >/dev/null 2>&1
        sleep 3
        after=$(free_kb)
        state_set "orphan_restart_$label" "$now"
        ACTED=1
        FREED_TOTAL=$(( FREED_TOTAL + (after - before) ))
        printf '%s\tRESTARTED\t%s released deleted-but-open files\tdisk free %s -> %s KB\tchange %+d MB\theld %.1f MB in %s\n' \
            "$(ts)" "$label" "$before" "$after" "$(( (after - before) / 1024 ))" \
            "$(awk -v k="$held" 'BEGIN{print k/1048576}')" "$label" >>"$LOG"
    done
}

light_pass() {
    orphaned_mounts
    deleted_open
    restart_orphan_log_holders
}

# The deeper weekly sweep (storage-sweep.sh) rides every wake-up of the guard
# instead of a timer of its own. It cannot sit inside light_pass: the light
# pass only runs when free space is below the threshold, and a box with plenty
# of room (Hermina, 422 GiB free) never enters it. The sweep stamps its own
# last run, so the Mac's weekly-maintenance job and this path never both run it
# inside one week.
sweep_if_due() {
    local stamp last now
    [ "$DRY" = "0" ] || return 0
    [ -x "$HH/scripts/disk/storage-sweep.sh" ] || return 0
    stamp="$HH/state/storage-sweep.last"
    last=$(cat "$stamp" 2>/dev/null); last=${last:-0}
    case "$last" in ''|*[!0-9]*) last=0 ;; esac
    now=$(date +%s)
    [ $(( now - last )) -ge "${SWEEP_EVERY_S:-604800}" ] || return 0
    printf '%s\tSWEEP-DUE\tlast deeper sweep %s days ago\trunning storage-sweep.sh from the guard wake-up\n' \
        "$(ts)" "$(( (now - last) / 86400 ))" >>"$LOG"
    bounded 1800 /bin/bash "$HH/scripts/disk/storage-sweep.sh" >>"$LOG" 2>&1 || true
}

# Class B: package and build caches. A re-download, not a rebuild.
# Sizes are the measurement of 2026-12-16 on this machine, so the order is the
# evidence's order and not a habit's.
class_b() {
    # uv's own cache. `uv cache clean` cleans whatever UV_CACHE_DIR points at,
    # and unset that is ~/.cache/uv while Hermes fills $HH/cache/uv.
    if command -v uv >/dev/null 2>&1 && [ "$DRY" = "0" ]; then
        local before after delta
        before=$(free_kb)
        UV_CACHE_DIR="$HH/cache/uv" bounded 120 uv cache clean --force >/dev/null 2>&1
        after=$(free_kb)
        delta=$(( after - before ))
        ACTED=1
        FREED_TOTAL=$(( FREED_TOTAL + delta ))
        if [ "$delta" -gt 0 ]; then
            printf '%s\tPURGED\tuv cache ($HH/cache/uv)\tdisk free %s -> %s KB\tchange %+d MB\n' \
                "$(ts)" "$before" "$after" "$(( delta / 1024 ))" >>"$LOG"
        else
            printf '%s\tPURGED-NOGAIN\tuv cache ($HH/cache/uv)\tdisk free %s -> %s KB\tchange %+d MB\n' \
                "$(ts)" "$before" "$after" "$(( delta / 1024 ))" >>"$LOG"
        fi
    else
        reclaim "uv cache ($HH/cache/uv)" "$HH/cache/uv"
    fi
    if [ "$OS" = "Darwin" ]; then
        reclaim "pip cache" "$HOME/Library/Caches/pip"
        reclaim "npm cache" "$HOME/.npm/_cacache"
        reclaim "pnpm store" "$HOME/Library/pnpm/store"
        reclaim "pnpm store ($HH/cache/pnpm)" "$HH/cache/pnpm"
        reclaim "homebrew cache" "$HOME/Library/Caches/Homebrew"
        reclaim "cargo registry cache" "$HOME/.cargo/registry/cache"
    else
        reclaim "pip cache" "$HOME/.cache/pip"
        reclaim "npm cache" "$HOME/.npm/_cacache"
        reclaim "pnpm store ($HH/cache/pnpm)" "$HH/cache/pnpm"
        reclaim "cargo registry cache" "$HOME/.cargo/registry/cache"
    fi
}

# Class C: browser, Electron and model caches. Held back to the escalation
# because every one of these costs a download to rebuild — a model cache costs
# gigabytes of it. ~/Library/Caches/camoufox is deliberately absent: it holds
# the running browser bundle, not a cache, and deleting it breaks the fleet.
class_c() {
    reclaim "torch cache" "$HOME/.cache/torch"
    # NOT swept: huggingface cache holds live speech/local models.
    if [ "$OS" = "Linux" ]; then
        reclaim "chrome-tv cache" "$HOME/.cache/chrome-tv"
        reclaim "mozilla cache" "$HOME/.cache/mozilla"
        reclaim "brave cache" "$HOME/.cache/BraveSoftware"
        reclaim "playwright browser cache" "$HOME/.cache/ms-playwright"
        reclaim "uv cache (~/.cache/uv)" "$HOME/.cache/uv"
        return 0
    fi
    reclaim "electron cache" "$HOME/Library/Caches/electron"
    reclaim "brave cache" "$HOME/Library/Caches/com.brave.Browser"
    reclaim "chrome cache" "$HOME/Library/Caches/Google/Chrome"
    reclaim "firefox cache" "$HOME/Library/Caches/Firefox"
    reclaim "firefox update cache" "$HOME/Library/Caches/Mozilla"
    reclaim "safari cache" "$HOME/Library/Caches/com.apple.Safari"
    reclaim "vscode cache" "$HOME/Library/Caches/com.microsoft.VSCode"
    reclaim "vscode cached data" "$HOME/Library/Application Support/Code/CachedData"
    reclaim "cursor cache" "$HOME/Library/Caches/Cursor"
    reclaim "slack cache" "$HOME/Library/Caches/com.tinyspeck.slackmacgap"
    reclaim "discord cache" "$HOME/Library/Caches/com.hnc.Discord"
    reclaim "zen cache" "$HOME/Library/Caches/zen"
    reclaim "playwright browser cache" "$HOME/Library/Caches/ms-playwright"
    reclaim_superseded_versions "brave certificate-revocation (superseded)" \
        "$HOME/Library/Application Support/BraveSoftware/Brave-Browser/CertificateRevocation" 1
    reclaim_superseded_versions "chrome certificate-revocation (superseded)" \
        "$HOME/Library/Application Support/Google/Chrome/CertificateRevocation" 1
    reclaim "brave component crx cache" "$HOME/Library/Application Support/BraveSoftware/Brave-Browser/component_crx_cache"
    reclaim "brave extension crx cache" "$HOME/Library/Application Support/BraveSoftware/Brave-Browser/extensions_crx_cache"
    reclaim "chrome component crx cache" "$HOME/Library/Application Support/Google/Chrome/component_crx_cache"
    reclaim "chrome extension crx cache" "$HOME/Library/Application Support/Google/Chrome/extensions_crx_cache"
    reclaim "google updater crx cache" "$HOME/Library/Application Support/Google/GoogleUpdater/crx_cache"
    for idx in "$HOME"/Library/Containers/com.apple.mediaanalysisd/Data/Library/Caches/PFScene*.index; do
        [ -e "$idx" ] && reclaim "photos scene index $(basename "$idx")" "$idx"
    done
    reclaim "media analysis cache" \
        "$HOME/Library/Containers/com.apple.mediaanalysisd/Data/Library/Caches/com.apple.mediaanalysisd"
    reclaim "uv cache (~/.cache/uv)" "$HOME/.cache/uv"
}

# 4. superseded snapshot trees — only when a verified archive exists
superseded_snapshots() {
    local snapdir parent base newest archive
    while IFS= read -r snapdir; do
        [ -n "$snapdir" ] || continue
        parent=$(dirname "$snapdir")
        base=$(basename "$snapdir")
        newest=$(ls -1d "$parent"/*pre-update* 2>/dev/null | sort | tail -1)
        [ "$snapdir" = "$newest" ] && continue
        archive=$(ls -1 "$BACKUPS"/state-snapshot-*-"$(echo "$base" | cut -d- -f1)".tar.gz 2>/dev/null | head -1)
        if [ -z "$archive" ] || ! gzip -t "$archive" 2>/dev/null; then
            printf '%s\tKEEP\t%s\tno verified archive beside it, so it is not deleted\n' "$(ts)" "$snapdir" >>"$LOG"
            continue
        fi
        reclaim "superseded snapshot $(basename "$parent")" "$snapdir"
    done < <(find "$HH/state-snapshots" "$HH"/profiles/*/state-snapshots \
                  -maxdepth 1 -type d -name "*pre-update*" 2>/dev/null)
}

# ------------------------------------------------------------------ policy ---
if ! over_threshold || [ "$FORCE" = "1" ]; then
    [ "$FORCE" = "1" ] && [ "$DRY" = "1" ] && printf '%s\tNOTE\tforced dry run\n' "$(ts)" >>"$LOG"

    light_pass
    superseded_snapshots

    # Back over the panic mark: the pressure that emptied the pool has ended, so
    # whatever the rungs hold now is unknown again and the mark is cleared. A
    # forced run never clears it — a look is not a state change.
    if [ "$FORCE" = "0" ] && ! at_panic; then
        pool_restock
    fi

    if [ "$DRY" = "1" ] && [ "$FORCE" = "0" ]; then
        # A dry run never sleeps and never acts, so it keeps the instantaneous test.
        ESCALATED=1
        if at_panic; then
            printf '%s\tDRYRUN\tescalation ladder would run\tdisk free %s GiB is below the %s GiB mark\n' \
                "$(ts)" "$(gb "$(free_kb)")" "$PANIC_GB" >>"$LOG"
        else
            printf '%s\tDRYRUN\tescalation ladder\tdisk free %s GiB is over the %s GiB mark; a real tick would stop at the light pass\n' \
                "$(ts)" "$(gb "$(free_kb)")" "$PANIC_GB" >>"$LOG"
        fi
    elif [ "$FORCE" = "1" ] || confirm_panic; then
        ESCALATED=1
        if [ "$FORCE" = "0" ] && pool_is_spent; then
            POOL_SKIPPED=1
            printf '%s\tPOOL-SPENT\tdisk free %s GiB\tthe last full pass ended at %s GiB and returned %s MB, and free space has not fallen %s MB below that since, so the rungs hold nothing new\tthe ladder is not run again; nothing left to take automatically\n' \
                "$(ts)" "$(gb "$(free_kb)")" "$(gb "$(pool_mark_kb)")" \
                "$(state_get pool_spent_gain_mb)" "$POOL_REFILL_MB" >>"$LOG"
        else
            if [ "$FORCE" = "1" ] && [ "$PANIC_CONFIRMED" = "0" ]; then
                printf '%s\tESCALATE\tforced run, disk free %s GiB is over the %s GiB mark\trunning the full ladder toward %s GiB\n' \
                    "$(ts)" "$(gb "$(free_kb)")" "$PANIC_GB" "$TARGET_GB" >>"$LOG"
            else
                printf '%s\tESCALATE\tdisk free %s GiB is below the %s GiB mark\trunning the full ladder toward %s GiB\n' \
                    "$(ts)" "$(gb "$(free_kb)")" "$PANIC_GB" "$TARGET_GB" >>"$LOG"
            fi
            LADDER_BEFORE=$(free_kb)
            class_b
            if need_more; then
                class_c
                LADDER_FULL=1
            fi
            LADDER_AFTER=$(free_kb)
            LADDER_GAIN=$(( LADDER_AFTER - LADDER_BEFORE ))
            if [ "$DRY" = "0" ] && [ "$FORCE" = "0" ] && [ "$LADDER_FULL" = "1" ]; then
                if [ "$LADDER_GAIN" -lt $(( POOL_FLOOR_MB * 1024 )) ]; then
                    state_set "pool_spent_kb" "$LADDER_AFTER"
                    state_set "pool_spent_gain_mb" "$(( LADDER_GAIN / 1024 ))"
                    printf '%s\tPOOL-EMPTY\tthe full pass returned %+d MB, under the %s MB floor\tdisk free is %s GiB here; the ladder is held until free space falls %s MB below it or the disk comes back over the %s GiB mark\n' \
                        "$(ts)" "$(( LADDER_GAIN / 1024 ))" "$POOL_FLOOR_MB" \
                        "$(gb "$LADDER_AFTER")" "$POOL_REFILL_MB" "$PANIC_GB" >>"$LOG"
                else
                    state_set "pool_spent_kb" ""
                    state_set "pool_spent_gain_mb" ""
                fi
            fi
        fi
    fi
fi

# The deeper weekly sweep, on every wake-up when its 7-day stamp says it is due.
sweep_if_due

# ------------------------------------------------------------- the finish ----
AFTER=$(free_kb)
REMAINING=$(gb "$AFTER")
# The next tick compares against where this one ended, so a fall that happens
# while the guard is running is not charged to the following tick.
state_set "last_free_kb" "$AFTER"
state_set "last_run" "$(date +%s)"

if [ "$ACTED" = "1" ]; then
    # Two honest numbers, both from a df reading and each labelled: `change` is
    # the whole tick, `the rungs returned` is what the guard's own deletions
    # gave back. They differ when something else allocated or freed during the
    # same seconds, which is why neither is written as the other.
    printf '%s\tSUMMARY\tdisk free %s -> %s KB\tchange %+d MB\tthe rungs returned %+d MB\tnow %s GiB free\n' \
        "$(ts)" "$BEFORE" "$AFTER" "$(( (AFTER - BEFORE) / 1024 ))" "$(( FREED_TOTAL / 1024 ))" "$REMAINING" >>"$LOG"
elif [ "$POOL_SKIPPED" = "1" ]; then
    : # POOL-SPENT above already says it; nothing was attempted.
elif ! over_threshold; then
    printf '%s\tBELOW-THRESHOLD\tdisk free %s -> %s KB\tfree %s GiB\tbelow the %s GiB threshold\tlight pass only; the cache ladder runs below %s GiB\n' \
        "$(ts)" "$BEFORE" "$AFTER" "$REMAINING" "$THRESHOLD_GB" "$PANIC_GB" >>"$LOG"
else
    printf '%s\tOK\tdisk free %s -> %s KB\tfree %s GiB\tthreshold %s GiB\n' \
        "$(ts)" "$BEFORE" "$AFTER" "$REMAINING" "$THRESHOLD_GB" >>"$LOG"
fi

# Stopping short is stated, never dressed up. The hidden-space report from rung
# 0 is what makes the sentence honest instead of vague.
if [ "$ESCALATED" = "1" ] && [ "$DRY" = "0" ] && need_more; then
    if [ "$POOL_SKIPPED" = "1" ]; then
        # The ladder was held, so saying it ran would be false. What is short is
        # stated without claiming a pass that did not happen.
        printf '%s\tSHORT\tdisk free %s GiB, which is under the %s GiB target\tthe full ladder was held back because its pool is spent; see the HIDDEN line above for what is still held open\n' \
            "$(ts)" "$REMAINING" "$TARGET_GB" >>"$LOG"
    else
        printf '%s\tSHORT\tdisk free %s GiB after the full ladder, which aims for %s GiB\t%s\n' \
            "$(ts)" "$REMAINING" "$TARGET_GB" \
            "see the HIDDEN line above for what is still held open; the rest is protected, live, or yours to decide" >>"$LOG"
    fi
fi

if [ "$DRY" = "0" ]; then
    if [ "$POOL_SKIPPED" = "1" ]; then
        # The one alert that asks for a person. The ladder has nothing left to
        # take, so saying "critically low" without saying "and I have run out of
        # moves" is the kind of half-truth this guard exists to avoid.
        alert "pool-spent" "time-sensitive" "Disk low, and nothing left to reclaim automatically" \
            "Disk free ${REMAINING} GiB. The last full pass returned $(state_get pool_spent_gain_mb) MB and free space has not fallen further since, so running it again would return nothing. $(hidden_summary) What is left is protected, live, or yours to decide."
    elif [ "$PANIC_CONFIRMED" = "1" ]; then
        # One alert per condition, not one per tick: 30 pushes nobody saw is the
        # behaviour this replaces. Time-sensitive so a Focus mode cannot swallow it.
        alert "critical" "time-sensitive" "Disk critically low" \
            "Disk free ${REMAINING} GiB after the full ladder, which aims for ${TARGET_GB} GiB. $(hidden_summary)"
    elif [ "$ACTED" = "1" ] && [ "$FREED_TOTAL" -ge $(( NOTIFY_MB * 1024 )) ]; then
        if need_more; then
            alert "reclaimed-short" "active" "Disk guard freed space, still short" \
                "Returned $(awk -v k="$FREED_TOTAL" 'BEGIN{printf "%.2f", k/1048576}') GiB. Disk free ${REMAINING} GiB, aiming for ${TARGET_GB} GiB. $(hidden_summary)"
        else
            alert "reclaimed" "active" "Disk guard freed space" \
                "Returned $(awk -v k="$FREED_TOTAL" 'BEGIN{printf "%.2f", k/1048576}') GiB. Disk free ${REMAINING} GiB."
        fi
    else
        printf '%s\tQUIET\tunder the %s MB notify floor, so this is logged and not announced\n' "$(ts)" "$NOTIFY_MB" >>"$LOG"
    fi
fi

recover

# The balance, on the same tick. Last on purpose: a disk emergency is the louder
# thing and this must not delay it.
check_spend

# After the spend check: the pile that grows back between passes, held down by
# the same wake-up rather than a second timer.
prune_copies

# Loud in the one place a person can see it without reading the log: launchd
# reports the last exit status. A guard that exits 0 while the disk is critical
# is the green line over a full disk this whole script exists to avoid.
if [ "$DRY" = "0" ] && at_panic; then
    exit 1
fi
exit 0
