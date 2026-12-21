#!/usr/bin/env bash
# memory-dream guard: ~15ms when cold, POSIX-portable (no flock/lsof deps).
#   check  -> "due:<reason[,reason...]>" (exit 0) | "not-due" (exit 1) | usage (exit 2)
#   flag   -> write a durable due.flag for the agent to pick up (exit per due)
#   status -> machine-readable current state (memory size, last pass, due flag)
#   mark   -> record this pass's timestamp (atomic temp+mv under a mkdir lock)
# Signals are OR'd: interval elapsed OR MEMORY.md over budget. Volume persists
# even inside the interval window — a near-full MEMORY.md degrades every session.
# The interval is a WEEKLY floor, not a daily chore: memory-full is the real
# trigger, and a daily cadence produced no-op passes on a healthy store. A pass
# that finds nothing to change is waste, and this guard exists to prevent that.
#
# Two portability traps (both bite under launchd):
#  1. launchd strips LANG, so `wc -m` falls back to byte counting and
#     false-trips on UTF-8 arrows/markers — pin a UTF-8 locale explicitly.
#  2. `((expr)) && append` under `set -e` ABORTS the script when the expr is
#     false, skipping cleanup (stale flag). Use explicit `if` guards.
set -euo pipefail
export LC_ALL="${LC_ALL:-${LANG:-en_US.UTF-8}}"

STATE_DIR="${MEMORY_DREAM_STATE_DIR:-$HOME/.hermes/memory-dream}"
STATE="$STATE_DIR/state.json"
FLAG="$STATE_DIR/due.flag"
MEMORIES_DIR="${MEMORY_DREAM_MEMORIES_DIR:-$HOME/.hermes/memories}"
PROFILES_DIR="${MEMORY_DREAM_PROFILES_DIR:-$HOME/.hermes/profiles}"
MEMO="${MEMORY_DREAM_MEMORY_FILE:-$MEMORIES_DIR/MEMORY.md}"
INTERVAL_HOURS="${MEMORY_DREAM_INTERVAL_HOURS:-168}" # weekly floor; memory-full is the real trigger
BUDGET_CHARS="${MEMORY_DREAM_BUDGET_CHARS:-2700}" # 3000 char limit x 0.9
USER_BUDGET_CHARS="${MEMORY_DREAM_USER_BUDGET_CHARS:-1620}" # 1800 char limit x 0.9

now=$(date +%s)
mkdir -p "$STATE_DIR"

# Every store that degrades EVERY session if it fills: the default pair plus
# each profile's pair. The guard used to watch MEMORY.md only, so USER.md
# (1334/1375 = 97%) and four profile stores sat over budget while it reported
# not-due — silent degradation is the failure mode this scan exists to catch.
# Emits TAB-separated label / path / budget lines.
memory_targets() {
  local f name
  printf 'MEMORY.md\t%s\t%s\n' "$MEMO" "$BUDGET_CHARS"
  printf 'USER.md\t%s\t%s\n' "$MEMORIES_DIR/USER.md" "$USER_BUDGET_CHARS"
  for f in "$PROFILES_DIR"/*/memories; do
    [[ -d "$f" ]] || continue
    name=$(basename "$(dirname "$f")")
    printf '%s/MEMORY.md\t%s\t%s\n' "$name" "$f/MEMORY.md" "$BUDGET_CHARS"
    printf '%s/USER.md\t%s\t%s\n' "$name" "$f/USER.md" "$USER_BUDGET_CHARS"
  done
}

# Populates DUE_REASONS (array). Shared by check/flag/status so they never drift.
compute_due() {
  DUE_REASONS=()
  if [[ ! -f "$STATE" ]]; then DUE_REASONS+=(never-run); fi
  if [[ -f "$STATE" ]]; then
    last=$(sed -n 's/.*"last_consolidated_at"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p' "$STATE")
    if [[ -n "$last" ]] && (( now - last >= INTERVAL_HOURS * 3600 )); then
      DUE_REASONS+=(interval)
    fi
  fi
  if [[ -f "$MEMO" ]]; then
    size=$(wc -m < "$MEMO" 2>/dev/null || echo 0)
    if (( size > BUDGET_CHARS )); then DUE_REASONS+=(memory-full); fi
  fi
  # Remaining stores (USER.md, profiles) — MEMORY.md already covered above so
  # its reason keeps the bare `memory-full` form existing callers expect.
  local label path budget size2
  while IFS=$'\t' read -r label path budget; do
    [[ "$label" == "MEMORY.md" ]] && continue
    [[ -f "$path" ]] || continue
    size2=$(wc -m < "$path" 2>/dev/null || echo 0)
    if (( size2 > budget )); then DUE_REASONS+=("memory-full:$label"); fi
  done < <(memory_targets)
}

emit_due() {  # 0 = due, 1 = not due, prints reasons joined by comma
  if ((${#DUE_REASONS[@]})); then
    IFS=,; printf 'due:%s\n' "${DUE_REASONS[*]}"; return 0
  fi
  echo "not-due"; return 1
}

case "${1:-check}" in
  check) compute_due; emit_due ;;
  flag)
    compute_due
    if ((${#DUE_REASONS[@]})); then : > "$FLAG"; echo "flagged"; exit 0; fi
    rm -f "$FLAG"; echo "clear"; exit 1
    ;;
  status)
    compute_due
    size=$(wc -m < "$MEMO" 2>/dev/null || echo 0)
    [[ -f "$STATE" ]] && state_json="$(cat "$STATE")" || state_json=none
    [[ -f "$FLAG" ]] && flagged=yes || flagged=no
    printf 'memory_chars=%s\nbudget_chars=%s\nlast_pass=%s\ndue_flag=%s\ndue_reasons=%s\n' \
      "$size" "$BUDGET_CHARS" "$state_json" "$flagged" "${DUE_REASONS[*]:-none}"
    label=""; path=""; budget=""; s=""
    while IFS=$'\t' read -r label path budget; do
      [[ -f "$path" ]] || continue
      s=$(wc -m < "$path" 2>/dev/null || echo 0)
      printf 'store %s %s/%s\n' "$label" "$s" "$budget"
    done < <(memory_targets)
    ;;
  mark)
    lock="$STATE_DIR/.mark.lock"
    mkdir "$lock" 2>/dev/null || { echo "busy" >&2; exit 1; }
    trap 'rmdir "$lock" 2>/dev/null || true' EXIT
    tmp="$STATE.tmp.$$"
    printf '{"last_consolidated_at":%s,"updated_at":"%s"}\n' \
      "$now" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$tmp"
    mv "$tmp" "$STATE"
    rm -f "$FLAG"          # a fresh pass clears any pending flag
    echo "marked @ $now"
    ;;
  *) echo "usage: $0 [check|flag|status|mark]" >&2; exit 2 ;;
esac
