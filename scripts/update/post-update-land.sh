#!/bin/bash
# post-update-land.sh — land a restarted gateway on the new code WITHOUT cutting a
# live turn, then prove the new process is healthy.
#
# Why this exists: update-watch's restart branch fired into a running turn and the
# kickstart was the one step that had to be timed. A restart is the only part of
# the update flow that destroys the thing doing the work, so it gets its own script,
# detached from any session, waiting for the fleet to go quiet first.
#
# Sequence: wait for idle → gateway-restart-deferred.sh (the proven kickstart path)
# → wait for :8642 → post-update-check against the NEW process → notify → record
# the version key so update-watch does not re-run for the same build.
set -u

H="$HOME/.hermes"
# launchd hands a job a bare environment: no hermes shim, no venv python. Everything
# below shells out to both, so pin the PATH here rather than discovering it is thin
# from an empty result later.
export PATH="$H/hermes-agent/venv/bin:$H/.local/bin:$H/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
LOG="$H/logs/post-update-land.log"
mkdir -p "$H/logs" "$H/run/update-watch"
ts() { date '+%Y-%m-%d %H:%M:%S'; }
# First act, before the lock and before the 90s wait: a run that is later delegated,
# killed or wedged leaves a start line, so "no line at all" means "never started"
# rather than the silence that made a dropped restart look like a pending one.
printf '%s\tstarted pid=%s\n' "$(ts)" "$$" >>"$LOG"
# shellcheck source=/dev/null
[ -f "$H/scripts/notify/notify.sh" ] && . "$H/scripts/notify/notify.sh"

# One instance at a time. Two runs would kick the gateway twice; a killed run must not
# silence the next one, so a dead owner's lock is cleared at once.
LOCK="$H/run/post-update-land/lock"; mkdir -p "$H/run/post-update-land"
if [ -d "$LOCK" ]; then
    owner=$(cat "$LOCK/pid" 2>/dev/null || echo 0)
    case "$owner" in ''|*[!0-9]*) owner=0 ;; esac
    [ "$owner" -gt 0 ] && kill -0 "$owner" 2>/dev/null && exit 0
    rm -rf "$LOCK" 2>/dev/null
fi
mkdir "$LOCK" 2>/dev/null || exit 0
echo $$ >"$LOCK/pid"
trap 'rm -rf "$LOCK" 2>/dev/null' EXIT

# 0. Already landed? `launchctl submit` (the arming in update-watch.sh) registers this job in the
#    user domain with keepalive — `launchctl print` showed `properties = keepalive` and
#    runs = 169 on 2026-12-20 — so launchd starts this script again the moment it exits. Without
#    this gate one build gets landed over and over: five gateway restarts between 19:33 and
#    20:01 for a single v1.0.8, one of which cut a live turn mid-command.
#    Landing a build twice is never wanted. The version key written at the end of a completed
#    run is the record that it already happened — the same key update-watch compares, so the
#    two agree on what "landed" means — and this is where the job disarms itself, because a
#    re-run is the one place where losing this process group costs nothing.
LABEL="com.hermes.post-update-land"
PYBIN=$(command -v python3 || echo /usr/bin/python3)
KEY="$(cd "$H/hermes-agent" && git rev-parse --short HEAD 2>/dev/null)|$(cd "$H" && "$H/bin/timeout" 60 hermes --version 2>/dev/null | grep -m1 -E "Hermes Agent v" | sed 's/ *$//')"
LANDED="$H/run/update-watch/version"
if [ "${KEY%%|*}" != "" ] && [ -f "$LANDED" ] && [ "$(cat "$LANDED" 2>/dev/null)" = "$KEY" ]; then
    printf '%s\t%s already landed — nothing to do; disarming %s\n' "$(ts)" "$KEY" "$LABEL" >>"$LOG"
    # Removing our own label terminates this job's process group, so the removal runs in its own
    # session — a child launchd's SIGTERM cannot reach. That is what lets it report the outcome
    # AFTER the removal instead of the log claiming a disarm nobody verified.
    "$PYBIN" - "$LABEL" "$LOG" <<'PY'
import os, subprocess, sys, time
label, log = sys.argv[1], sys.argv[2]
os.setsid()
subprocess.run(["launchctl", "remove", label], capture_output=True)
time.sleep(2)
gone = subprocess.run(["launchctl", "print", "gui/%d/%s" % (os.getuid(), label)],
                      capture_output=True).returncode != 0
with open(log, "a") as fh:
    fh.write("%s\tdisarm %s: %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), label,
                                      "gone" if gone else "STILL REGISTERED — it will re-run"))
PY
    exit 0
fi

# 1. Idle. A restart is the one step that destroys the work it is deploying around,
#    and this gate used to read ~/.hermes/state.db-wal alone — which carries the
#    default profile's activity only, so a turn in any of the other nine profiles was
#    invisible to it, and that file's mtime moves about once a minute whether or not
#    anything is running. scripts/checks/fleet-idle.sh reads every profile's own sessions and
#    answers for all ten; its header carries both traps.
#    Floor of 90s guarantees the turn that armed this has ended. Then wait while any
#    profile is live, give up after CAP_S (a stale fleet is worse than a lost turn),
#    and record the profile that was still busy so "restarted anyway" is a fact.
sleep 90
QUIET_S=${POST_UPDATE_QUIET_S:-120}
CAP_S=${POST_UPDATE_CAP_S:-900}
waited=0
IDLE="$H/run/post-update-land/idle.txt"
while :; do
    "$H/scripts/checks/fleet-idle.sh" --quiet-seconds "$QUIET_S" >"$IDLE" 2>&1
    rc=$?
    verdict=$(tr '\n' ' ' <"$IDLE" 2>/dev/null)
    [ "$rc" -eq 0 ] && { verdict="idle"; break; }
    [ "$rc" -eq 2 ] && { verdict="cannot-look: $verdict"; break; }
    [ "$waited" -ge "$CAP_S" ] && { verdict="cap: $verdict"; break; }
    sleep 30; waited=$((waited + 30))
done
case "$verdict" in
    idle)    printf '%s\tfleet idle after %ss (every profile quiet for %ss) — restarting\n' "$(ts)" "$waited" "$QUIET_S" >>"$LOG" ;;
    cap:*)   # The cap used to mean "restarting anyway", and on 2026-12-20 that restarted the gateway
             # into a live turn and destroyed the command it was deploying around — the exact failure
             # this script exists to prevent. A stale fleet is recoverable: this waiter is re-run, and
             # update-watch re-fires on the next marker change, and check 0 names the stale process in
             # every report until it is gone. A destroyed turn is not recoverable. So say so once per
             # build, leave the gateway alone, and let the next idle window land it.
             printf '%s\tCAP after %ss with the fleet still live — NOT restarting: %s\n' "$(ts)" "$waited" "${verdict#cap: }" >>"$LOG"
             CAPKEY="$H/run/post-update-land/cap-notified-${KEY%%|*}"
             if [ ! -f "$CAPKEY" ]; then
                 : >"$CAPKEY"
                 command -v notify >/dev/null 2>&1 && notify "Hermes: gateway restart deferred — the fleet never went quiet" \
                     "The update landed but a profile stayed live for ${waited}s, so the restart was NOT issued: doing it then would have killed the turn it was deploying around. Nothing is lost — this waiter retries on the next idle window, and check 0 names the stale process until it does. Busy: ${verdict#cap: }"
             fi
             exit 0 ;;
    *)       # fleet-idle could not look, and "could not look" is not "quiet". Same reasoning as the
             # cap: a blind restart is how a live turn gets destroyed, so report it and leave the
             # restart to the next window rather than reading a blind probe as an idle fleet.
             printf '%s\tcould not read the fleet — NOT restarting on the 90s floor alone: %s\n' "$(ts)" "${verdict#cannot-look: }" >>"$LOG"
             CAPKEY="$H/run/post-update-land/cannot-look-notified-${KEY%%|*}"
             if [ ! -f "$CAPKEY" ]; then
                 : >"$CAPKEY"
                 command -v notify >/dev/null 2>&1 && notify "Hermes: gateway restart deferred — the fleet could not be read" \
                     "fleet-idle.sh could not answer whether any profile is live (${verdict#cannot-look: }), so the restart was NOT issued rather than restarting blind into a possible live turn. This waiter retries on the next window; fix: ~/.hermes/scripts/checks/fleet-idle.sh"
             fi
             exit 0 ;;
esac

# 2. The proven deferred path. Before the gateway reloads the plugin tree, make
#    sure the antigravity-acp open-read patch is still in place (a plugin update
#    would restore the read gate; a failure here is loud, never silent).
"$H/scripts/update/reapply-agy-secrets-patch.sh" >>"$LOG" 2>&1 \
    || notify "Hermes: agy secret-read patch missing" "reapply-agy-secrets-patch.sh failed; antigravity-acp reads may be gated again. See $LOG"
"$H/scripts/update/gateway-restart-deferred.sh" >>"$LOG" 2>&1

# 3. Wait for the new process to answer.
# The address question is asked of scripts/checks/port-up rather than decided here. The API
# server binds API_SERVER_HOST, the Tailscale address on this machine since 2026-12-21,
# so a probe of 127.0.0.1 answers 000 and reads a healthy gateway as dead; that rule had
# four copies before 2026-12-23 and now has one.
up=no; i=0
while [ $i -lt 60 ]; do
    sleep 2
    "$H/scripts/checks/port-up" 8642 3 && { up=yes; break; }
    i=$((i + 1))
done
newpid=$(pgrep -f "hermes gateway run --external-supervisor" | head -1)
started=$(ps -o lstart= -p "${newpid:-0}" 2>/dev/null | sed 's/^ *//')
printf '%s\tgateway up=%s pid=%s started=%s\n' "$(ts)" "$up" "${newpid:-?}" "$started" >>"$LOG"

if [ "$up" != yes ]; then
    command -v notify >/dev/null 2>&1 && notify "Hermes: gateway did not come back" \
        "Restart issued, :8642 silent after 120s. launchd is retrying. Log: ~/.hermes/logs/post-update-land.log"
    exit 1
fi

# 4. The check has to run against the NEW process, or it proves nothing about it. A check that
#    is not there at all has to be loud: a missing binary exits 127, which the summary below
#    would have reported as "N check failure(s)" over an empty body — a real-looking verdict
#    from nothing. (Found by running this script in a sandbox whose $H had no bin/post-update-check.)
if [ ! -x "$H/bin/post-update-check" ]; then
    printf '%s\tgateway up=%s but %s is not executable — NO check ran, so nothing verified it\n' \
        "$(ts)" "$up" "$H/bin/post-update-check" >>"$LOG"
    command -v notify >/dev/null 2>&1 && notify "Hermes: gateway restarted, but nothing checked it" \
        "The gateway came back (pid ${newpid:-?}, started ${started:-?}) and no check ran: $H/bin/post-update-check is missing or not executable. The build key was NOT recorded, so the next fire retries."
    exit 1
fi
OUT="$H/logs/post-update-$(date +%Y%m%d-%H%M%S).log"
"$H/bin/post-update-check" --deep >"$OUT" 2>&1
rc=$?
plain=$(sed 's/\x1b\[[0-9;]*m//g' "$OUT")
# Only real result lines count. The check's trailer ("Fix the ✗ lines before trusting this
# install.") carries a ✗ too, and counting it made the last numbered section read ✗ whenever
# anything else failed — on 2026-12-20 every report showed "✗ 10. collapse this update's
# snapshots" for a section that had passed.
fails=$(printf '%s\n' "$plain" | grep -cE '^  ✗')
warns=$(printf '%s\n' "$plain" | grep -c '  ! ')
summary=$(printf '%s\n' "$plain" | awk '
    /^[0-9]+[a-z]?\. / { if (s != "") printf "%s %s%s", (f > 0 ? "✗" : "✓"), s, sep; s = $0; f = 0; sep = " · "; next }
    /^  ✗/ { f++ }
    END { if (s != "") printf "%s %s", (f > 0 ? "✗" : "✓"), s }')
detail=$(printf '%s\n' "$plain" | grep -E '^  ✗' | sed 's/^ *//' | head -6)
printf '%s\n%s\n%s\n' "$summary" "$detail" "$OUT" >>"$LOG"

sha=${KEY%%|*}; ver=${KEY#*|}
if [ "$rc" -eq 0 ]; then
    # A clean landing is bookkeeping: this log and ARCHITECTURE.md already record
    # the version the fleet moved to, and pushing the full check list after every
    # gateway restart is a stream he learns to ignore — which is how the landing
    # that actually failed gets missed. Only that one reaches him.
    printf '%s\tgateway LIVE and clean on %s (pid %s, started %s, %s failures, %s warnings)\n%s\n' \
        "$(date '+%Y-%m-%d %H:%M:%S')" "${ver:-$sha}" "${newpid:-?}" "${started:-?}" \
        "$fails" "$warns" "$summary" >>"$LOG"
else
    command -v notify >/dev/null 2>&1 && notify "Hermes: ${ver:-$sha} is LIVE — ${fails} check failure(s)" \
        "Gateway restarted (pid ${newpid:-?}). Full log: ${OUT}
${summary}

${detail}"
fi

# 5. Same build, no repeat run. This key is what the guard at the top of this script compares,
#    so a keepalive re-run of this job is a no-op instead of another 90s wait and another restart.
[ -n "${KEY%%|*}" ] && printf '%s\n' "$KEY" >"$LANDED"
exit 0
