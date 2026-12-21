#!/bin/bash
# webui-stale-watchdog.sh
#
# Hermes WebUI fail-closed stale-runtime guard: if the Hermes Agent checkout
# moves to a new git revision after the WebUI process started, the WebUI
# 409s every chat/start ("agent_runtime_stale") until it is restarted.
# This watchdog detects that condition and restarts the WebUI automatically.
#
# Kick triggers:
#   1. Agent HEAD commit time newer than the WebUI process start (forward move).
#   2. Agent HEAD hash changed since the previous run while the WebUI's
#      (pid, start epoch) is unchanged (backward/sideways move — checkout,
#      reset, revert: the guard fires on ANY hash change, but the commit
#      timestamp of an older revision is not newer than the process start).
#
# Caveat: a kick can truncate a turn that is streaming at that moment (the
# stale guard only gates NEW turns). Rare and an accepted availability
# trade; the 409 storm the watchdog prevents is worse.
#
# Healthy -> prints nothing (silent watchdog).
# Stale   -> prints one line and kickstarts the WebUI.
# DRY_RUN=1 -> prints what it would do without doing it.

set -u

AGENT_DIR="${AGENT_DIR:-$HOME/.hermes/hermes-agent}"
LABEL="${LABEL:-ai.hermes.webui}"
UID_NUM="$(id -u)"
STATE_DIR="${STATE_DIR:-$HOME/.hermes/state}"
STATE_FILE="$STATE_DIR/webui-watchdog.state"

# 1. Agent HEAD commit time + hash. No git / not a repo -> stay silent.
HEAD_TS="$(git -C "$AGENT_DIR" log -1 --format=%ct 2>/dev/null)"
HEAD_HASH="$(git -C "$AGENT_DIR" rev-parse HEAD 2>/dev/null)"
if [ -z "$HEAD_TS" ] || [ -z "$HEAD_HASH" ]; then
  exit 0
fi

# 2. WebUI process start time (epoch). Missing process -> kickstart (launchd
#    should keep it alive; this covers a dead label).
PID="$(launchctl list 2>/dev/null | awk -v l="$LABEL" '$3 == l {print $1}')"
if [ -z "$PID" ] || [ "$PID" = "-" ]; then
  if [ -n "${DRY_RUN:-}" ]; then
    echo "webui-stale-watchdog (dry-run): $LABEL not running; would kickstart"
  else
    echo "webui-stale-watchdog: $LABEL not running; kickstarting"
    launchctl kickstart -k "gui/$UID_NUM/$LABEL" 2>/dev/null
  fi
  exit 0
fi

LSTART="$(ps -p "$PID" -o lstart= 2>/dev/null | sed 's/  */ /g')"
[ -z "$LSTART" ] && exit 0

START_EPOCH="$(date -j -f "%a %b %d %T %Y" "$LSTART" +%s 2>/dev/null)"
[ -z "$START_EPOCH" ] && exit 0

mkdir -p "$STATE_DIR"
STALE=0
if [ "$HEAD_TS" -gt "$START_EPOCH" ]; then
  # Trigger 1: agent moved forward after the WebUI started.
  STALE=1
else
  # Trigger 2: HEAD hash moved (any direction) while the same WebUI lives.
  PREV_PID=""
  PREV_START=""
  PREV_HASH=""
  if [ -f "$STATE_FILE" ]; then
    # shellcheck disable=SC1090
    . "$STATE_FILE"
  fi
  if [ "$PREV_PID" = "$PID" ] && [ "$PREV_START" = "$START_EPOCH" ] && [ -n "$PREV_HASH" ] && [ "$PREV_HASH" != "$HEAD_HASH" ]; then
    STALE=1
  fi
fi

# Record current identity for the next run (always, so the comparison is
# stateful across healthy runs too).
{
  echo "PREV_PID=$PID"
  echo "PREV_START=$START_EPOCH"
  echo "PREV_HASH=$HEAD_HASH"
} > "$STATE_FILE"

if [ "$STALE" = "1" ]; then
  HEAD_DATE="$(date -r "$HEAD_TS" '+%Y-%m-%d %H:%M:%S')"
  START_DATE="$(date -r "$START_EPOCH" '+%Y-%m-%d %H:%M:%S')"
  if [ -n "${DRY_RUN:-}" ]; then
    echo "webui-stale-watchdog (dry-run): would kickstart $LABEL (webui started $START_DATE, agent HEAD $HEAD_DATE, hash $HEAD_HASH)"
  else
    echo "webui-stale-watchdog: agent revision changed ($HEAD_DATE, hash $HEAD_HASH) after webui start ($START_DATE); restarting webui"
    launchctl kickstart -k "gui/$UID_NUM/$LABEL" 2>/dev/null
  fi
fi
exit 0
