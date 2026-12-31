#!/bin/bash
# apply-local-patches.sh — put this checkout's local fixes back after `hermes update`.
#
# An update lands a new tree. A local fix that was never upstreamed disappears with it, and
# the failure it fixed comes back silently — the briefing that invented a sentence because
# its data script died, in this machine's case. This script re-applies the patches in
# ~/.hermes/patches and refuses to guess about anything:
#
#   * A patch whose marker is already in the code is SKIPPED, not applied a second time.
#     "Applied twice" is a corrupt file, and a patch that has been re-applied over itself
#     usually fails halfway rather than cleanly.
#   * A patch whose marker is absent gets `git apply --check` first. If the check fails the
#     script names the patch, prints the exact command that failed, and exits non-zero.
#     Nothing is force-applied and nothing is half-applied.
#   * A patch with no marker is a FAILURE, not a skip. An unmarked patch cannot be tested
#     for presence, so applying it is a coin flip on corrupting a file.
#
# The marker lives inside the patch as a commit trailer, so a patch explains itself and
# there is no sidecar to drift out of sync with it:
#
#     Hermes-Patch-Marker: <path in the repo>:<string that exists only when applied>
#
# Usage:
#   apply-local-patches.sh             # apply what is missing, report what was skipped
#   apply-local-patches.sh --dry-run   # report only, change nothing
#
# Exit 0 = every patch is present, whether applied now or already there.
# Exit 1 = at least one patch is missing and could not be applied.
# Exit 2 = this is not a git checkout, or the patch directory is unusable.
set -uo pipefail

REPO="${HERMES_REPO:-$HOME/.hermes/hermes-agent}"
PATCHES="${PATCHES_DIR:-$HOME/.hermes/patches}"
DRY=0
case "${1:-}" in
  --dry-run) DRY=1 ;;
  -h|--help) awk 'NR>1 && /^#/ {sub(/^# ?/,""); print; next} NR>1 {exit}' "$0"; exit 0 ;;
  "") ;;
  *) echo "apply-local-patches: unknown argument: $1" >&2; exit 2 ;;
esac

[ -d "$REPO/.git" ] || { echo "apply-local-patches: $REPO is not a git checkout" >&2; exit 2; }
cd "$REPO" || exit 2

shopt -s nullglob
files=("$PATCHES"/*.patch)
if [ ${#files[@]} -eq 0 ]; then
  echo "apply-local-patches: no patches in $PATCHES"
  exit 0
fi

err=$(mktemp "${TMPDIR:-/tmp}/apply-local-patches.XXXXXX") || exit 2
trap 'rm -f "$err"' EXIT

applied=0; present=0; failed=0
for p in "${files[@]}"; do
  name=$(basename "$p")
  marker=$(awk '/^Hermes-Patch-Marker: /{sub(/^Hermes-Patch-Marker: /,""); print; exit}' "$p")
  if [ -z "$marker" ]; then
    echo "FAIL  $name: no 'Hermes-Patch-Marker:' trailer — cannot tell whether it is already in the code" >&2
    failed=$((failed+1)); continue
  fi
  mfile=${marker%%:*}
  mneedle=${marker#*:}
  if [ -f "$mfile" ] && grep -qF -- "$mneedle" "$mfile"; then
    echo "ok    $name: already in the code ($mfile carries '$mneedle')"
    present=$((present+1)); continue
  fi
  if ! git apply --check "$p" 2>"$err"; then
    echo "FAIL  $name: does not apply to this tree." >&2
    echo "      git apply --check $(printf '%q' "$p")" >&2
    sed 's/^/      /' "$err" >&2
    failed=$((failed+1)); continue
  fi
  if [ "$DRY" = 1 ]; then
    echo "would apply $name (marker absent, --check passes)"
    continue
  fi
  if git apply "$p"; then
    echo "APPLIED $name"
    applied=$((applied+1))
  else
    echo "FAIL  $name: git apply failed after --check passed — the tree changed under it" >&2
    failed=$((failed+1))
  fi
done

echo "--- ${applied} applied, ${present} already present, ${failed} failed"
[ "$failed" -eq 0 ] || exit 1
exit 0
