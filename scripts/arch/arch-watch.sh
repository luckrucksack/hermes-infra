#!/bin/bash
# arch-watch.sh — keep ~/.hermes/ARCHITECTURE.md true without anyone remembering.
#
# Fired by launchd WatchPaths when what the doc describes changes: config.yaml,
# .env, the cron roster, the plugin and script directories, the profile set and
# each profile's config/cron. Event-driven — there is no timer anywhere, and no
# cron job that can silently stop firing while the laptop sleeps.
#
# Debounce: a burst (one save touching five files, a `hermes config set` that
# rewrites three) coalesces into ONE run — it waits for the inputs to go quiet.
# Lock: an atomic mkdir, stale after 5 minutes, so two fires cannot overlap and a
# killed run cannot silence every future regeneration.
# Silence: it notifies only when the regenerated state actually differs, so the
# doc stays current without becoming a notification source.
# What reaches him: only a watcher that has gone blind — the generator failed, the
# canary or the hook checker is missing, fleet-check itself errored. Routine state
# changes (the doc was regenerated, the finding set moved, a probe flapped, the
# commit gate came back) go to this log and nowhere else: ARCHITECTURE.md already
# records them, and pushing them turns a churning fleet into a chat stream he
# learns to ignore, which is how the notice that mattered gets missed.
set -u

H="$HOME/.hermes"
RUN="$H/run/arch-watch"; mkdir -p "$RUN" "$H/logs"
LOCK="$RUN/lock"; LOG="$H/logs/arch-watch.log"; FAILSIG="$RUN/fail.sig"
ts() { date '+%Y-%m-%d %H:%M:%S'; }
# Routine state change -> log only. notify() is for the cases below where the
# watcher itself is impaired and silence would mean nobody knows it stopped.
book() { printf '%s\t%s — %s\n' "$(ts)" "$1" "$2" >>"$LOG"; }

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

# Watched inputs: files whose mtime changes on an edit, and directories whose
# mtime changes only when an entry is added or removed (so a __pycache__ write
# inside plugins/ does not fire this). The generator writes ARCHITECTURE.md into
# each profile directory, which does NOT change that directory's mtime — no loop.
# fleet.yaml is watched too: editing the declaration must re-run the diff.
# The three repos' .git/hooks directories are watched because a pre-commit hook
# that has been deleted or edited is invisible to everything else — git says
# nothing when a hook file is absent — so the code-guard block below needs the
# event. A directory, not the file: the directory exists either way, so a delete
# still fires.
INPUTS=(
    "$H/config.yaml" "$H/.env" "$H/cron/jobs.json" "$H/fleet.yaml"
    "$H/doctrine.md" "$H/BOT.md"
    "$H/skills-canonical/mlops/hermes-model-routing/SKILL.md"
    "$H/plugins" "$H/scripts" "$H/skills" "$H/profiles" "$H/bin"
    "$HOME/ttrpg_gm/.git/hooks" "$HOME/hermes-webui/.git/hooks"
    "$HOME/Coding/dnd_dictator/.git/hooks"
)
for d in "$H"/profiles/*/; do
    INPUTS+=("${d%/}/config.yaml" "${d%/}/cron/jobs.json" "${d%/}/BOT.md")
done

sig() { for p in "${INPUTS[@]}"; do stat -f '%m:%z' "$p" 2>/dev/null; done | cksum; }

# Quiet for ~10s (5 consecutive identical samples) before acting, capped at 60s.
# One save touching five files, or a `hermes config set` rewriting three, is ONE run.
prev=""; stable=0; i=0
while [ $i -lt 30 ]; do
    cur=$(sig)
    if [ "$cur" = "$prev" ]; then stable=$((stable + 1)); else stable=0; fi
    [ "$stable" -ge 5 ] && break
    prev=$cur; sleep 2; i=$((i + 1))
done

# The generator needs a YAML loader for its bespoke section. The tools python has
# none, so picking it first made that section throw and the except swallowed it:
# the CMDB printed "0 aux slots call gemini first" while the config had ten.
# Pick an interpreter that can actually import yaml.
PY=""
for c in "$H"/tools/python-*/bin/python3 "$H/hermes-agent/venv/bin/python" \
         /opt/homebrew/bin/python3 /usr/bin/python3; do
    [ -x "$c" ] || continue
    if "$c" -c 'import yaml' >/dev/null 2>&1; then PY="$c"; break; fi
done
[ -n "$PY" ] || PY=/usr/bin/python3

out=$("$PY" "$H/scripts/arch/gen-architecture.py" 2>&1); rc=$?

if [ $rc -ne 0 ]; then
    printf '%s\tFAILED rc=%s\n' "$(ts)" "$rc" >>"$LOG"
    printf '%s\n' "$out" | tail -5 >>"$LOG"
    # One notice per distinct failure, and one when it clears. A generator that
    # stays broken while other files churn would otherwise notify on every fire —
    # the same reason fleet-check and canary below dedupe by signature. The
    # signature is the error text, so a NEW failure still speaks immediately.
    fsig=$(printf '%s\n' "$out" | tail -3 | cksum)
    if [ "$fsig" != "$(cat "$FAILSIG" 2>/dev/null)" ]; then
        printf '%s\n' "$fsig" >"$FAILSIG"
        command -v notify >/dev/null 2>&1 && notify "Hermes doc: REGENERATION FAILED" \
            "$(printf '%s' "$out" | tail -3 | tr '\n' ' ' | cut -c1-300)"
    fi
    exit 1
fi

printf '%s\trc=0\n' "$(ts)" >>"$LOG"

# It broke, it stayed broken through however many fires, and now it runs clean:
# say so once, then go quiet again.
if [ -f "$FAILSIG" ]; then
    rm -f "$FAILSIG"
    command -v notify >/dev/null 2>&1 && notify "Hermes doc: regenerating again" \
        "the CMDB generator runs clean — ARCHITECTURE.md is being kept current again"
fi

if printf '%s\n' "$out" | grep -q "CHANGED since last run"; then
    lines=$(printf '%s\n' "$out" | sed -n '/CHANGED since last run/,$p' | tail -n +2 \
        | sed 's/^ *- //' | grep . | head -8)
    n=$(printf '%s\n' "$lines" | grep -c .)
    printf '%s\tnotified %s change(s)\n' "$(ts)" "$n" >>"$LOG"
    printf '%s\n' "$lines" >>"$LOG"
    book "architecture doc updated ($n change(s))" \
        "$(printf '%s' "$lines" | head -6 | tr '\n' ';' | cut -c1-700)"
fi

# fleet-check — the declared shape (~/.hermes/fleet.yaml) against the live machine.
# Same event, same debounce, no timer: it fires because something the declaration
# describes just changed. The baseline run is silent; after that it notifies only
# when the SET of findings changes, so a known drift list cannot become a
# notification source that he learns to ignore.
FC="$H/bin/fleet-check"
FCDIR="$H/run/fleet-check"; FCSIG="$FCDIR/last.sig"
printf '%s\tfleet-check block reached (FC=%s executable=%s)\n' "$(ts)" "$FC" \
    "$([ -x "$FC" ] && echo yes || echo no)" >>"$LOG"
mkdir -p "$FCDIR"
if [ -x "$FC" ]; then
    fc=$("$FC" 2>&1); frc=$?
    printf '%s\n' "$fc" >"$FCDIR/last.txt"
    sig=$(printf '%s\n' "$fc" | sed '1d' | cksum)
    if [ "$frc" -eq 2 ]; then
        printf '%s\tfleet-check TOOL FAILURE\n' "$(ts)" >>"$LOG"
        command -v notify >/dev/null 2>&1 && notify "fleet-check: tool failure (not a clean fleet)" \
            "$(printf '%s' "$fc" | tail -2 | tr '\n' ' ' | cut -c1-300)"
    elif [ -f "$FCSIG" ] && [ "$sig" != "$(cat "$FCSIG" 2>/dev/null)" ]; then
        n=$(printf '%s\n' "$fc" | head -1 | grep -oE '[0-9]+ finding' | grep -oE '[0-9]+')
        printf '%s\tfleet-check changed: %s finding(s)\n' "$(ts)" "${n:-?}" >>"$LOG"
        book "fleet-check: ${n:-?} finding(s)" \
            "$(printf '%s' "$fc" | sed -n '3,8p' | sed 's/^ *//' | tr '\n' ';' | cut -c1-700)"
    fi
    printf '%s\n' "$sig" >"$FCSIG"
fi

# canary — does the fleet still WORK after this change. Same event, same
# debounce, no timer: a config edit is exactly the moment a feature can stop
# doing its job while every port stays up, which is the failure the CMDB cannot
# see. Silent on an unchanged result; it notifies when the set of failing
# probes changes, so a known break cannot become a notification source.
CANARY="$H/bin/canary"
CDIR="$H/run/canary"; CSIG="$CDIR/last.sig"
printf '%s\tcanary block reached (executable=%s)\n' "$(ts)" \
    "$([ -x "$CANARY" ] && echo yes || echo no)" >>"$LOG"
mkdir -p "$CDIR"
if [ -x "$CANARY" ]; then
    cn=$("$CANARY" 2>&1); crc=$?
    printf '%s\n' "$cn" >"$CDIR/last.txt"
    # Signature is the failing evidence only: a passing probe's evidence changes
    # every run (scores, timings) and would notify on every config save.
    csig=$(printf '%s\n' "$cn" | grep '✗' | cksum)
    old=$(cat "$CSIG" 2>/dev/null)
    nfail=$(printf '%s\n' "$cn" | grep -c '✗')
    if [ "$csig" != "$old" ]; then
        if [ "$nfail" -gt 0 ]; then
            printf '%s\tcanary: %s probe(s) failing (rc=%s)\n' "$(ts)" "$nfail" "$crc" >>"$LOG"
            printf '%s\n' "$cn" | grep '✗' >>"$LOG"
            book "canary: $nfail probe(s) failing" \
                "$(printf '%s' "$cn" | grep '✗' | sed 's/^ *✗ //' | tr '\n' ';' | cut -c1-600)"
        elif [ -n "$old" ]; then
            printf '%s\tcanary: all probes pass again\n' "$(ts)" >>"$LOG"
            book "canary: all probes pass again" "the fleet is doing its job, not just answering"
        fi
        printf '%s\n' "$csig" >"$CSIG"
    fi
else
    printf '%s\tcanary MISSING at %s — nothing checks that features work\n' "$(ts)" "$CANARY" >>"$LOG"
    command -v notify >/dev/null 2>&1 && notify "canary is missing" \
        "$CANARY is not executable — the fleet is only being checked for liveness"
fi

# code-guard hook — the commit gate is a gate only while it is installed, and git
# says nothing when a hook file is simply absent. Same event, same debounce, no
# timer: the .git/hooks directories are watched, so a deleted or edited hook fires
# this. The state file carries the word `drift` or `ok`, not a bare checksum: a
# clean run's checksum is not empty, so "non-empty" cannot stand for "was drifting"
# and would notify on every clean run after the first drift.
CG="$H/bin/code-guard-hook-install"
CGDIR="$H/run/code-guard-hook"; CGSTATE="$CGDIR/state"
printf '%s\tcode-guard hook block reached (executable=%s)\n' "$(ts)" \
    "$([ -x "$CG" ] && echo yes || echo no)" >>"$LOG"
mkdir -p "$CGDIR"
if [ -x "$CG" ]; then
    cg=$("$CG" --check 2>&1); cgrc=$?
    printf '%s\n' "$cg" >"$CGDIR/last.txt"
    old=$(cat "$CGSTATE" 2>/dev/null)
    if [ "$cgrc" -ne 0 ]; then
        sig="drift $(printf '%s\n' "$cg" | grep DRIFT | cksum)"
        if [ "$sig" != "$old" ]; then
            printf '%s\tcode-guard hook: drift (rc=%s)\n' "$(ts)" "$cgrc" >>"$LOG"
            printf '%s\n' "$cg" | grep DRIFT >>"$LOG"
            book "commit gate: not installed" \
                "$(printf '%s' "$cg" | grep DRIFT | head -3 | tr '\n' ';' | cut -c1-600)"
            printf '%s\n' "$sig" >"$CGSTATE"
        fi
    else
        case "$old" in
            drift*)
                printf '%s\tcode-guard hook: installed again\n' "$(ts)" >>"$LOG"
                book "commit gate: installed again" \
                    "every repo carries the same hook, and the body and tool are present" ;;
        esac
        printf 'ok\n' >"$CGSTATE"
    fi
else
    printf '%s\tcode-guard-hook-install MISSING at %s\n' "$(ts)" "$CG" >>"$LOG"
    command -v notify >/dev/null 2>&1 && notify "code-guard-hook-install is missing" \
        "$CG is not executable — nothing is checking that the commit gate is installed"
fi

exit 0
