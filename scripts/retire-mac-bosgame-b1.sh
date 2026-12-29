#!/bin/bash
# retire-mac-bosgame-b1.sh — remove the Mac's copy of Hermina's Bot, after the
# box's copy is verified. Run detached and delayed on purpose: the profile it
# deletes is the one this workstream's Bot Chat runs in, so the report has to be
# written before the deletion lands.
#
# Order is the point: verify on the box, delete on the Mac only if every check
# passed, log the result, then write a marker on the box so the box can tell the
# work happened without reading the Mac.
#
#   RETIRE_DELAY=180 ~/.hermes/scripts/retire-mac-bosgame-b1.sh
#
# Exit: 0 deleted and marked; 1 a check failed and nothing was deleted.
set -u

DELAY="${RETIRE_DELAY:-180}"
LOG="$HOME/.hermes/logs/retire-bosgame-b1.log"
MARKER="hermes-retire-bosgame-b1.done"
PEER="chriscoon@192.168.86.181"
SSH="ssh -i $HOME/.ssh/hermes_b100_ed25519 -o ConnectTimeout=8 -o BatchMode=yes $PEER"

log() { printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$LOG"; }

log "retire: armed, waiting ${DELAY}s so the report is written first"
sleep "$DELAY"
log "retire: starting"

# ---- 1. verify the box's copy. Nothing is deleted unless every line passes.
ok=1
check() {  # check <label> <remote command>
  if out=$($SSH "$2" 2>&1); then log "verify ok   $1: $out"; else log "verify FAIL $1: $out"; ok=0; fi
}
check "memory store present"  "du -sh ~/.memory-tencentdb/bosgame-b1-memory | cut -f1"
check "store answers tonight" "grep -l 'five legs' ~/.memory-tencentdb/bosgame-b1-memory/conversations/*.jsonl | head -1"
check "session store"         "sqlite3 ~/.hermes/profiles/bosgame-b1/state.db 'select (select count(*) from sessions)||\" sessions, \"||(select count(*) from messages)||\" messages\";'"
check "profile listed"        "PATH=\$HOME/.local/bin:\$PATH hermes profile list | grep -c bosgame-b1"
check "display name"          "head -1 ~/.hermes/profiles/bosgame-b1/BOT.md"

if [ "$ok" -ne 1 ]; then
  log "retire: ABORTED — a verification failed, nothing was deleted on the Mac"
  exit 1
fi

if [ "${RETIRE_VERIFY_ONLY:-0}" = "1" ]; then
  log "retire: verify-only run, nothing deleted"
  exit 0
fi

# ---- 2. delete, with the supported command (rm alone does not stick: the
# generator re-creates the directory from its own state, and the gateway adds a lock)
log "retire: deleting the Mac's profile with hermes profile delete -y bosgame-b1"
if del=$(PATH="$HOME/.hermes/bin:$PATH" hermes profile delete -y bosgame-b1 2>&1); then
  log "retire: delete returned 0: $(printf '%s' "$del" | tail -2 | tr '\n' ' ')"
else
  log "retire: DELETE FAILED: $del"
  exit 1
fi

after=$(PATH="$HOME/.hermes/bin:$PATH" hermes profile list 2>&1 | grep -c bosgame-b1 || true)
log "retire: profiles matching bosgame-b1 after delete: $after"

# ---- 3. marker on the box
if $SSH "printf '%s deleted on the Mac at %s UTC; box copy verified first\n' bosgame-b1 \"$(date -u +%FT%TZ)\" > ~/$MARKER" 2>>"$LOG"; then
  log "retire: marker written on the box: ~/$MARKER"
else
  log "retire: could not write the box marker (the deletion still happened)"
fi

log "retire: done"
exit 0
