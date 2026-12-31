#!/bin/bash
# update-watch.sh — run the post-update check the moment the install's version changes.
#
# Fired by launchd WatchPaths on the checkout's version markers (package.json,
# .git/HEAD, the branch ref), so it catches an update from the Desktop app, the
# CLI, or a command nobody saw. No timer, no cron job to forget.
#
# It waits for the update to finish before probing (a WatchPaths fire lands in the
# middle of the checkout, not after it), then:
#   1. runs ~/.hermes/bin/post-update-check — live probes, not config reads;
#   2. regenerates ARCHITECTURE.md so the doc describes the version that just landed;
#   3. notifies one line per section, pass or fail;
#   4. restarts the gateway itself ONLY when staleness is the sole failure — that is
#      the one case where the fix is unambiguous. Anything else is reported, not
#      papered over.
# The version key is recorded, so a re-fire of the same version is silent.
set -u

H="$HOME/.hermes"
RUN="$H/run/update-watch"; mkdir -p "$RUN" "$H/logs"
LOCK="$RUN/lock"; STATE="$RUN/version"; LOG="$H/logs/update-watch.log"
ts() { date '+%Y-%m-%d %H:%M:%S'; }

# shellcheck source=/dev/null
[ -f "$H/scripts/notify/notify.sh" ] && . "$H/scripts/notify/notify.sh"

# One instance at a time. The lock carries the owner's pid: a run that was killed
# (launchd bootout, a reboot) leaves a dead pid and is cleared at once, instead of
# silencing every future regeneration until a timeout expires.
if [ -d "$LOCK" ]; then
    owner=$(cat "$LOCK/pid" 2>/dev/null || echo 0)
    case "$owner" in ''|*[!0-9]*) owner=0 ;; esac
    [ "$owner" -gt 0 ] && kill -0 "$owner" 2>/dev/null && exit 0
    rm -rf "$LOCK" 2>/dev/null
fi
mkdir "$LOCK" 2>/dev/null || exit 0
echo $$ >"$LOCK/pid" 2>/dev/null
trap 'rm -rf "$LOCK" 2>/dev/null' EXIT

# 1. The update itself owns the checkout until it exits. Firing mid-update would
#    probe a half-written tree and report failures that are not real.
#    The pattern is anchored: a bare `pgrep -f "hermes update"` also matches the
#    gateway, whose embedded launcher source quotes the phrase "hermes update".
i=0
while pgrep -f "[ /]hermes update( |$)" >/dev/null 2>&1 && [ $i -lt 120 ]; do sleep 10; i=$((i + 1)); done

# 2. Wait for the version markers to go quiet (the checkout keeps writing for a
#    while after the pull: venv sync, desktop build, plist refresh).
sig() { for p in "$H/hermes-agent/package.json" "$H/hermes-agent/.git/HEAD" \
                   "$H/hermes-agent/.git/refs/heads/main"; do
            stat -f '%m:%z' "$p" 2>/dev/null; done | cksum; }
prev=""; i=0
while [ $i -lt 30 ]; do
    cur=$(sig)
    [ -n "$prev" ] && [ "$cur" = "$prev" ] && break
    prev=$cur; sleep 2; i=$((i + 1))
done

# 3. Identity of what is installed now.
SHA=$(cd "$H/hermes-agent" && git rev-parse --short HEAD 2>/dev/null)
VER=$(cd "$H" && "$H/bin/timeout" 60 hermes --version 2>/dev/null | grep -m1 -E "Hermes Agent v" | sed 's/ *$//')
KEY="$SHA|$VER"
[ -z "$SHA" ] && exit 0
if [ -f "$STATE" ] && [ "$(cat "$STATE" 2>/dev/null)" = "$KEY" ]; then
    exit 0
fi

printf '%s\tchecking %s\n' "$(ts)" "$KEY" >>"$LOG"

# 4. The check. ANSI stripped: the notification is plain text.
raw=$("$H/bin/post-update-check" 2>&1); rc=$?
out=$(printf '%s\n' "$raw" | sed 's/\x1b\[[0-9;]*m//g')
# Only real result lines count: the check's trailer also contains a ✗.
fails=$(printf '%s\n' "$out" | grep -cE '^  ✗')
warns=$(printf '%s\n' "$out" | grep -c '  ! ')

# 4b. Layer 2 — the update path restarts the webui it invalidated, and proves it.
#     `hermes update` moves the agent checkout and touches no launchd service. The webui
#     captures the agent HEAD at boot and then refuses EVERY turn with 409
#     agent_runtime_stale until restarted (the guard is right: half-old modules). Layer 1
#     (launchd WatchPaths, com.hermes.webui-watchpaths) catches the ref change within
#     seconds; this is the explicit deploy-path hook, so the update that invalidated the
#     webui is the thing that restarts it even when that WatchPaths job is not loaded, and
#     the report says which happened. webui-stale-watchdog.sh owns the staleness test and
#     the kickstart (one predicate, two triggers): run against a fresh process it no-ops,
#     so a Layer-1 restart that already happened costs nothing.
WEBUI_LINE=""
webui_fresh() {   # 0 = the running webui started at or after the agent HEAD commit
    local pid lstart epoch head_ts
    pid=$(launchctl list 2>/dev/null | awk '$3 == "ai.hermes.webui" {print $1}')
    [ -n "$pid" ] && [ "$pid" != "-" ] || return 1
    lstart=$(ps -p "$pid" -o lstart= 2>/dev/null | sed 's/  */ /g')
    [ -n "$lstart" ] || return 1
    epoch=$(date -j -f "%a %b %d %T %Y" "$lstart" +%s 2>/dev/null)
    head_ts=$(git -C "$H/hermes-agent" log -1 --format=%ct 2>/dev/null)
    [ -n "$epoch" ] && [ -n "$head_ts" ] && [ "$epoch" -ge "$head_ts" ]
}
if [ "$(uname -s)" != "Darwin" ]; then
    : # launchd-only layer: a Linux home (hermina) has no ai.hermes.webui launchd job
elif [ ! -x "$H/scripts/services/webui-stale-watchdog.sh" ]; then
    WEBUI_LINE="webui: NOT CHECKED — $H/scripts/services/webui-stale-watchdog.sh is missing or not executable, so a stale webui will 409 every turn"
elif webui_fresh; then
    printf '%s\twebui already on the new code (layer 1 restarted it)\n' "$(ts)" >>"$LOG"
else
    if [ "${UPDATE_WATCH_NO_RESTART:-0}" = "1" ]; then
        wout=$(DRY_RUN=1 "$H/scripts/services/webui-stale-watchdog.sh" 2>&1)
        WEBUI_LINE="webui: rehearsal, NOT restarted${wout:+ — $wout}"
    else
        wout=$("$H/scripts/services/webui-stale-watchdog.sh" 2>&1)
        # Fresh process is not enough: it takes ~10s to bind :8787 (measured 2026-12-31:
        # pid started, http 000 for ten seconds). The verdict means "fresh AND answering",
        # asked of port-up rather than a hardcoded loopback curl.
        i=0
        while [ $i -lt 20 ] && { ! webui_fresh || ! "$H/scripts/checks/port-up" 8787 3 >/dev/null 2>&1; }; do
            sleep 2; i=$((i + 1))
        done
        if webui_fresh && "$H/scripts/checks/port-up" 8787 3 >/dev/null 2>&1; then
            WEBUI_LINE="webui: restarted on the new code, :8787 answering"
        else
            WEBUI_LINE="webui: STILL STALE or not answering after the restart hook — 409s until fixed: launchctl kickstart -k gui/$(id -u)/ai.hermes.webui"
        fi
    fi
    printf '%s\twebui hook: %s%s\n' "$(ts)" "$WEBUI_LINE" "${wout:+ | $wout}" >>"$LOG"
fi
case "$WEBUI_LINE" in
    *"NOT CHECKED"*|*"STILL STALE"*)
        # Its own notification, before any gateway branch can exit: a webui left stale
        # refuses every turn and nothing else in this run would say so.
        command -v notify >/dev/null 2>&1 && notify "Hermes: webui stale after the update" \
            "$WEBUI_LINE" ;;
esac

# 5. The doc describes the version that just landed, not the one before it.
PY=$(ls -d "$H"/tools/python-*/bin/python3 2>/dev/null | head -1)
[ -x "${PY:-}" ] || PY="$H/hermes-agent/venv/bin/python"
[ -x "$PY" ] || PY=/usr/bin/python3
"$PY" "$H/scripts/arch/gen-architecture.py" >>"$LOG" 2>&1

# 6. One line per section, pass or fail.
summary=$(printf '%s\n' "$out" | awk '
    /^[0-9]+[a-z]?\. / { if (s != "") printf "%s %s%s", (f > 0 ? "✗" : "✓"), s, sep; s = $0; f = 0; sep = " · "; next }
    /^  ✗/ { f++ }
    END { if (s != "") printf "%s %s", (f > 0 ? "✗" : "✓"), s }
')
detail=$(printf '%s\n' "$out" | grep -E '^  ✗' | sed 's/^ *//' | head -6)

if [ "$rc" -eq 0 ]; then
    body="Update clean: ${VER:-$SHA} (${fails} failures, ${warns} warnings).
${summary}"
else
    body="Update problems: ${VER:-$SHA} (${fails} failures, ${warns} warnings).
${summary}

${detail}"
fi

# 6b. The weekly drift report was a cron job that fired into the void (it reported
#     "restart to pick it up" for two days and nobody saw it). It runs here now,
#     on the event that actually creates drift, and its verdict rides the same
#     notification.
drift=$("$H/bin/timeout" 300 "$H/bin/drift-check" 2>&1 | grep -E "^(VERDICT|agent|webui|proc)" | tr '\n' ' ' | cut -c1-400)
[ -n "$drift" ] && body="$body
drift: $drift"
[ -n "$WEBUI_LINE" ] && body="$body
$WEBUI_LINE"

printf '%s\n' "$body" >>"$LOG"

# 7. Staleness alone is unambiguous: the code is fine, it just is not loaded.
#    UPDATE_WATCH_NO_RESTART=1 exercises everything but the kickstart (a rehearsal
#    must not restart the gateway a live session is running inside).
if [ "${UPDATE_WATCH_NO_RESTART:-0}" = "1" ]; then
    command -v notify >/dev/null 2>&1 && notify \
        "Hermes update check (rehearsal, no restart)" "$body"
    printf '%s\trehearsal: %s failures\n' "$(ts)" "$fails" >>"$LOG"
    exit 0
fi
# A stale gateway is its own emergency, not a tie-breaker against other failures.
# This gate used to read "nothing is wrong EXCEPT the fleet is stale"; on 2026-12-20 it
# closed on unrelated lines (an unapplied patch, a cert error) and left the gateway serving
# pre-update modules for four hours. The cost was silent: every cron dispatch queued a turn,
# the session drain task called a symbol the landed commit added and the running module did
# not have, the drain died, and the job still recorded "ok" — the 07:00 briefing was
# dispatched on time and never ran. Nothing else restarts the gateway: post-update-land is
# the only path and this branch is its only caller, so a detected stale process delegates
# the restart whatever else is failing. The other ✗ lines ride the same notification, and a
# new process that cannot come up is proven and reported by post-update-land (louder than a
# stale one that answers HTTP and breaks whatever touches a moved symbol).
stale=$(printf '%s\n' "$out" | grep -cE '^  ✗.*serving pre-update modules')
other=$(printf '%s\n' "$out" | grep -E '^  ✗' | grep -v "serving pre-update modules" | grep -vc "hermes doctor")
if [ "$stale" -ge 1 ]; then
    [ "$other" -gt 0 ] && printf '%s\tstale gateway with %s other failure(s) — delegating the restart anyway\n' "$(ts)" "$other" >>"$LOG"
    # The restart itself belongs to post-update-land: it waits for the fleet to go
    # idle before kicking, then proves the NEW process and notifies. This branch used
    # to kickstart the gateway inline and cut a live turn doing it.
    # It is launched DETACHED, not through a launchd label: this job is launchd-owned,
    # so the child is reparented to launchd when this script exits and survives the
    # gateway restart it performs. No plist to load, no label to forget.
    # launchctl submit, not nohup: a nohup child still belongs to THIS job's process group, and
    # launchd SIGTERMs that group when the job exits. Measured twice, 2026-12-12 19:39 and again
    # 2026-12-20 09:05 (the lander's `sleep 90` logged "Terminated: 15" and no restart followed).
    # Submitted, the lander is launchd's own child in the user domain and outlives this script.
    # The cost of `submit` is that it registers the job with keepalive, so launchd starts the
    # lander again every time it exits — `launchctl print` showed `properties = keepalive` and
    # runs = 169 on 2026-12-20, which is what turned one landing into five gateway restarts
    # between 19:33 and 20:01 (one of them cut a live turn). That is the lander's problem to
    # absorb, not this arming's: post-update-land.sh opens with a guard on the version key, so a
    # re-run for a build it has already landed is a no-op that disarms the job. Nothing here
    # needs to disarm it, and nothing here may assume it is gone — the guard logs what it found.
    _LABEL="com.hermes.post-update-land"
    launchctl remove "$_LABEL" 2>/dev/null
    launchctl submit -l "$_LABEL" -- /bin/bash "$H/scripts/update/post-update-land.sh" 2>>"$LOG"
    # A detached child of a launchd job is not automatically safe: if it dies with the
    # job's process group, the delegation leaves no trace at all and the gateway stays on
    # old code while this log claims the restart was "delegated". That is what happened on
    # 2026-12-12 19:39 — delegated, no process, no start line, no restart. So prove the
    # child is alive instead of trusting the fork.
    sleep 3
    if launchctl print "gui/$(id -u)/$_LABEL" >/dev/null 2>&1; then
      # No key is written here, on purpose. The lander owns it (post-update-land.sh records the
      # build only after it has restarted the gateway and proven the new process), and the old
      # proof here was `kill -0 $!` three seconds after the fork: exactly the window in which a
      # doomed child is still alive. On 2026-12-20 09:05 that proof passed, this script wrote
      # the key, the lander died with the job seconds later, and the build was silenced with the
      # gateway still stale. The key means "a restart happened", so only the restart may write it.
      printf '%s\tdelegated the restart to post-update-land (launchd job $_LABEL, registered; the lander records the build)\n' "$(ts)" >>"$LOG"
    else
      rm -f "$STATE"
      printf '%s\tDELEGATION FAILED (no launchd job $_LABEL): gateway still on old code, no build key recorded so the next fire re-checks\n' "$(ts)" >>"$LOG"
    fi
    exit 0
fi

command -v notify >/dev/null 2>&1 && notify \
    "$([ "$rc" -eq 0 ] && echo 'Hermes update: CLEAN' || echo 'Hermes update: PROBLEMS')" "$body"

printf '%s\n' "$KEY" >"$STATE"
exit 0
