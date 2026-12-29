#!/bin/bash
# Keep the defining files equal across both Hermes homes, event-driven.
#
# Chris (2026-12-28): "the soul.md files and other similar defining files of both
# hermeses need to stay in sync" and "I always prefer some kind of semantic or
# other event driven trigger over chronological ones." So this is wired to a git
# event (the post-merge hook in the hermes-infra mirror), never a clock.
#
# Source of truth: the hermes-infra git repo. SOUL.md is GENERATED from
# doctrine.md plus the profile's BOT.md (scripts/gen-architecture.py), so it is
# never hand-edited here; the script regenerates it after the sources converge.
#
# Usage:  sync-defining.sh [--apply]
#   no flag : report drift only (exit 1 when drift)
#   --apply : fast-forward the repo, adopt the repo's defining files into the live
#             home (each replaced copy saved as <name>.pre-sync), regenerate
#             SOUL.md/ARCHITECTURE.md, mirror home -> repo, commit and push.
set -u
REPO="$HOME/.hermes/hermes-infra"
LIVE="$HOME/.hermes"
APPLY=0; [ "${1:-}" = "--apply" ] && APPLY=1
FILES=(SOUL.md doctrine.md fleet-rules.md)
[ -d "$REPO/.git" ] || { echo "no repo at $REPO"; exit 2; }

cd "$REPO" || exit 2
git pull --ff-only --quiet 2>/dev/null || echo "note: no fast-forward from origin (offline or diverged)"

# SOUL.md carries a generated ARCH-POINTER line whose timestamp changes on every
# run, so a byte compare would always report drift; normalise it out first.
norm() { grep -v '^Fleet facts: `~/.hermes/ARCHITECTURE.md`' "$1"; }

drift=0
for f in "${FILES[@]}"; do
  [ -f "$REPO/$f" ] || continue
  if ! diff -q <(norm "$REPO/$f") <(norm "$LIVE/$f") >/dev/null; then
    drift=1; echo "DRIFT $f"
    [ "$APPLY" = 1 ] || continue
    cp -p "$LIVE/$f" "$LIVE/$f.pre-sync" 2>/dev/null
    cp -p "$REPO/$f" "$LIVE/$f"
    echo "  adopted repo copy; live copy saved as $f.pre-sync"
  fi
done

if [ "$APPLY" = 1 ]; then
  python3 "$HOME/.hermes/scripts/gen-architecture.py" >/dev/null 2>&1 \
    && echo "regenerated SOUL.md/ARCHITECTURE.md" || echo "WARN: generator failed"
  python3 "$REPO/mirror-to-infra.py" >/dev/null 2>&1 && echo "mirrored home -> repo"
  if ! git diff --quiet || ! git diff --cached --quiet; then
    git add -A
    if git commit -q -m "defining files: sync from $(hostname -s) ($(date -u +%Y-%m-%dT%H:%MZ))"; then
      git push -q origin HEAD 2>/dev/null && echo "published" || echo "WARN: push failed"
    fi
  fi
fi
exit $drift
