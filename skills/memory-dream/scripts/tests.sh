#!/usr/bin/env bash
# Test harness for should-dream.sh — isolated (scratch STATE_DIR + temp MEMO),
# never touches real memory. Exits nonzero on any failure.
set -uo pipefail

S="$(cd "$(dirname "$0")" && pwd)/should-dream.sh"
pass=0; fail=0

t() { # t <name> <exit> <out-prefix> -- <cmd...>
  local name="$1" want_exit="$2" want_out="$3"; shift 3; [[ "$1" == "--" ]] && shift
  local out rc
  out=$("$@" 2>&1); rc=$?
  if [[ $rc -eq $want_exit && "$out" == "$want_out"* ]]; then
    echo "PASS $name"; pass=$((pass+1))
  else
    echo "FAIL $name (exit=$rc want=$want_exit out='$out' wantprefix='$want_out')"; fail=$((fail+1))
  fi
}

setup_old() { # stamp state.json well past the weekly floor (INTERVAL_HOURS=168)
  printf '{"last_consolidated_at":%s,"updated_at":"x"}' "$(( $(date +%s) - 700000 ))" > "$STATE_DIR/state.json"
}

TD="$(mktemp -d)"; trap 'rm -rf "$TD"' EXIT
mkdir -p "$TD/state" "$TD/mem" "$TD/profiles"
export MEMORY_DREAM_STATE_DIR="$TD/state" MEMORY_DREAM_MEMORY_FILE="$TD/MEMORY.md"
export MEMORY_DREAM_MEMORIES_DIR="$TD/mem" MEMORY_DREAM_PROFILES_DIR="$TD/profiles"
STATE_DIR="$MEMORY_DREAM_STATE_DIR"; MEMO="$MEMORY_DREAM_MEMORY_FILE"

# 1 — fresh / never-run
printf 'hello' > "$MEMO"
t "fresh-never-run"       0 "due:never-run"            -- env MEMORY_DREAM_BUDGET_CHARS=999 bash "$S" check
t "fresh-over-budget"     0 "due:never-run,memory-full" -- env MEMORY_DREAM_BUDGET_CHARS=3 bash "$S" check

# 2 — interval gate
rm -f "$STATE_DIR/state.json"
t "mark-writes-state"     0 "marked @"                 -- bash "$S" mark
t "after-mark-not-due"    1 "not-due"                  -- env MEMORY_DREAM_BUDGET_CHARS=999 bash "$S" check
setup_old
t "old-timestamp-due"     0 "due:interval"             -- env MEMORY_DREAM_BUDGET_CHARS=999 bash "$S" check

# 3 — volume beats interval inside the window
bash "$S" mark >/dev/null
printf '012345678901234567890123456789' > "$MEMO"   # 30 chars
t "over-budget-due"       0 "due:memory-full"          -- env MEMORY_DREAM_BUDGET_CHARS=10 bash "$S" check
t "under-budget-not-due"  1 "not-due"                  -- env MEMORY_DREAM_BUDGET_CHARS=99 bash "$S" check

# 4 — flag lifecycle
rm -f "$STATE_DIR/due.flag"
t "flag-when-due"         0 "flagged"                  -- env MEMORY_DREAM_BUDGET_CHARS=10 bash "$S" flag
t "flag-file-present"     0 "due.flag"                 -- bash -c "test -f \"\$MEMORY_DREAM_STATE_DIR/due.flag\" && echo due.flag"
t "flag-clears-when-ok"   1 "clear"                    -- env MEMORY_DREAM_BUDGET_CHARS=99 bash "$S" flag
t "flag-file-gone"        0 "gone"                     -- bash -c "! test -f \"\$MEMORY_DREAM_STATE_DIR/due.flag\" && echo gone"

# 5 — mark is atomic, clears flag, releases lock, writes valid JSON
printf '0123456789' > "$MEMO"
env MEMORY_DREAM_BUDGET_CHARS=5 bash "$S" flag >/dev/null
t "mark"                  0 "marked @"                 -- bash "$S" mark
t "mark-clears-flag"      0 "gone"                     -- bash -c "! test -f \"\$MEMORY_DREAM_STATE_DIR/due.flag\" && echo gone"
t "lock-released"         0 "released"                 -- bash -c "! test -d \"\$MEMORY_DREAM_STATE_DIR/.mark.lock\" && echo released"
t "state-valid-json"      0 "json-ok"                  -- bash -c "python3 -c 'import json,os;json.load(open(os.environ[\"MEMORY_DREAM_STATE_DIR\"]+\"/state.json\"))' && echo json-ok"

# 6 — launchd-like stripped env (locale pin)
rm -f "$STATE_DIR/state.json"
t "stripped-env-locale"   0 "due:never-run"            -- env -i HOME="$HOME" PATH=/usr/bin:/bin MEMORY_DREAM_STATE_DIR="$STATE_DIR" MEMORY_DREAM_MEMORY_FILE="$MEMO" MEMORY_DREAM_MEMORIES_DIR="$TD/mem" MEMORY_DREAM_PROFILES_DIR="$TD/profiles" bash "$S" check

# 6b — the other stores count too (USER.md + per-profile), which the guard
# missed until 2026-11-21: default USER.md sat at 97% and four profile stores
# were over budget while `check` still said not-due.
bash "$S" mark >/dev/null
printf '0123456789' > "$MEMO"
t "quiet-when-stores-small" 1 "not-due"                -- env MEMORY_DREAM_BUDGET_CHARS=99 bash "$S" check
printf '012345678901234567890123456789' > "$TD/mem/USER.md"
t "user-md-over-budget"   0 "due:memory-full:USER.md"   -- env MEMORY_DREAM_BUDGET_CHARS=99 MEMORY_DREAM_USER_BUDGET_CHARS=10 bash "$S" check
rm -f "$TD/mem/USER.md"
mkdir -p "$TD/profiles/alpha/memories"
printf '012345678901234567890123456789' > "$TD/profiles/alpha/memories/MEMORY.md"
t "profile-md-over-budget" 0 "due:memory-full:alpha/MEMORY.md" -- env MEMORY_DREAM_BUDGET_CHARS=10 MEMORY_DREAM_USER_BUDGET_CHARS=999 bash "$S" check
rm -rf "$TD/profiles/alpha"

# 7 — status is stable and parseable
printf '0123456789' > "$MEMO"
t "status-stable"         0 "memory_chars="            -- env MEMORY_DREAM_BUDGET_CHARS=99 bash "$S" status

# 8 — usage guard
rm -f "$STATE_DIR/state.json"
t "bad-subcommand"        2 "usage:"                  -- bash "$S" bogus

# 9 — double-mark lock contention (second must be 'busy')
bash "$S" mark >/dev/null
t "mark-busy-on-held-lock" 1 "busy"                    -- bash -c "mkdir \"\$MEMORY_DREAM_STATE_DIR/.mark.lock\"; bash \"$S\" mark; rc=\$?; rmdir \"\$MEMORY_DREAM_STATE_DIR/.mark.lock\"; exit \$rc"

unset MEMORY_DREAM_STATE_DIR MEMORY_DREAM_MEMORY_FILE
echo "# ----"; echo "passed=$pass failed=$fail"
[[ $fail -eq 0 ]]
