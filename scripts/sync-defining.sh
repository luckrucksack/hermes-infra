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
# ARCHITECTURE.md is generated PER MACHINE (it describes that machine's fleet),
# so it is never published from here: publishing it would make the two homes
# fight over one file. Each home regenerates its own.
#
# Modes:
#   (none)   report drift only; exit 1 when drift
#   --pull   fast-forward the repo, adopt its defining files into the live home
#            (each replaced copy saved as <name>.pre-sync), regenerate SOUL.md.
#            The consumer role: never publishes. Use on the box.
#   --apply  --pull, then mirror home -> repo, commit and push. The publisher
#            role: use on the Mac, or on whichever home owns a change.
set -u
REPO="$HOME/.hermes/hermes-infra"
LIVE="$HOME/.hermes"
MODE="${1:-report}"
case "$MODE" in
  report|--pull|--apply) ;;
  *) echo "usage: sync-defining.sh [--pull|--apply]"; exit 2 ;;
esac
# --apply NEVER adopts: the publisher's live home is the source of truth, and an
# adopt step here silently reverted a just-made live edit on 2026-12-31 (the
# repo copy was older, so doctrine.md lost the edit before it was mirrored).
# Only --pull adopts, because the consumer box has no edits of its own.
ADOPT=0; PUBLISH=0
[ "$MODE" = "--pull" ] && ADOPT=1
[ "$MODE" = "--apply" ] && PUBLISH=1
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
    [ "$ADOPT" = 1 ] || continue
    cp -p "$LIVE/$f" "$LIVE/$f.pre-sync" 2>/dev/null
    cp -p "$REPO/$f" "$LIVE/$f"
    echo "  adopted repo copy; live copy saved as $f.pre-sync"
  fi
done

# The bespoke skills tree has ONE owner: the repo's skills/ directory (mirrored
# from the Mac's skills-canonical by mirror-to-infra.py). --pull adopts it
# non-destructively: every file the repo carries overwrites the live copy, and
# skills the repo never carries (bundled, hub, the generated routing block) are
# left alone. Without this the two canonical trees drifted apart: 9 skills
# existed only on hermina and 12 differed in content.
if [ "$ADOPT" = 1 ] && [ -d "$REPO/skills" ]; then
  n=$(rsync -a --itemize-changes "$REPO/skills/" "$LIVE/skills-canonical/" 2>/dev/null | grep -c '^[<>ch]' || true)
  echo "skills-canonical: $n path(s) adopted from repo"
fi

if [ "$ADOPT" = 1 ]; then
  python3 "$HOME/.hermes/scripts/gen-architecture.py" >/dev/null 2>&1 \
    && echo "regenerated SOUL.md/ARCHITECTURE.md" || echo "WARN: generator failed"
fi

if [ "$PUBLISH" = 1 ]; then
  # Union-sync the praise ledger with the peer first, so entries recorded on hermina
  # reach the Mac (hermina cannot push; the Mac is the only publisher).
  [ -x "$HOME/.hermes/bin/praise" ] && "$HOME/.hermes/bin/praise" sync >/dev/null 2>&1
  python3 "$REPO/mirror-to-infra.py" >/dev/null 2>&1 && echo "mirrored home -> repo"
  if ! git diff --quiet || ! git diff --cached --quiet; then
    git add -A
    if git commit -q -m "defining files: sync from $(hostname -s) ($(date -u +%Y-%m-%dT%H:%MZ))"; then
      "$HOME/.hermes/bin/infra-push" >/dev/null 2>&1 && echo "published + peer notified" || echo "WARN: push/notify failed"
    fi
  else
    echo "nothing to publish"
  fi
fi
exit $drift
