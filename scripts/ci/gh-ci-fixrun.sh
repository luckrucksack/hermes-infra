#!/bin/bash
# gh-ci-fixrun.sh — one headless triage-and-fix run, started by gh-ci-handle.py.
#
# It exists as its own script so the handler can detach it: the handler must
# finish in seconds (launchd fires it per event burst), while a fix run can take
# half an hour. When the run ends, this script sends exactly one line saying so.
#
# Args: <repo> <pr-number> <branch> <prompt-file> <log-path>
set -u

REPO="${1:-}"; NUM="${2:-}"; BRANCH="${3:-}"; PROMPT_FILE="${4:-}"; RUNLOG="${5:-}"
PROFILE="${GH_CI_FIX_PROFILE:-music}"
BUDGET="${GH_CI_FIX_BUDGET:-1800}"

[ -f "$PROMPT_FILE" ] || exit 0
mkdir -p "$(dirname "$RUNLOG")" 2>/dev/null

notify() {
    local title="$1" body="$2"
    # Conduit first, Discord second, banner last; the helper reports which one
    # actually took it, and says nothing when none did.
    "$HOME/.hermes/scripts/notify/notify-push.py" "$title" "$body" >/dev/null 2>&1 && return 0
    return 1
}

PROMPT=$(cat "$PROMPT_FILE")
started=$(date +%s)

printf '=== gh-ci-fixrun %s %s#%s (%s) started %s ===\n' \
    "$PROFILE" "$REPO" "$NUM" "$BRANCH" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$RUNLOG"

"$HOME/.hermes/bin/timeout" "$BUDGET" hermes -p "$PROFILE" -z "$PROMPT" >>"$RUNLOG" 2>&1
rc=$?

elapsed=$(( $(date +%s) - started ))
printf '=== finished rc=%s after %ss ===\n' "$rc" "$elapsed" >>"$RUNLOG"

# The last lines of a run are the summary the prompt asked for. Strip the
# update-warning banner and blank lines so the message is the answer.
tail_line=$(grep -v -e '^⚠' -e '^  Gateways' -e '^  Run `hermes update`' -e '^$' "$RUNLOG" \
    | tail -3 | tr '\n' ' ' | cut -c1-400)

if [ "$rc" -eq 124 ]; then
    notify "Fix run timed out: $REPO#$NUM" \
        "The fix run for $BRANCH hit its ${BUDGET}s budget and was stopped. Log: $RUNLOG"
else
    notify "Fix run finished: $REPO#$NUM" "$tail_line"
fi

# The prompt is spent; its log is the record.
rm -f "$PROMPT_FILE" 2>/dev/null
exit 0
