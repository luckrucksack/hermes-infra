#!/bin/bash
# Keep the defining files equal across both Hermes homes, event-driven.
#
# Chris (2026-12-28): "the soul.md files and other similar defining files of both
# hermeses need to stay in sync" and "I always prefer some kind of semantic or
# other event driven trigger over chronological ones." So this is wired to a git
# event (the post-merge hook in the hermes-infra mirror), never a clock.
#
# Source of truth: the hermes-infra git repo. SOUL.md is GENERATED from
# doctrine.md plus the profile's BOT.md (scripts/arch/gen-architecture.py), so it is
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

if [ "$ADOPT" = 1 ]; then
  python3 "$HOME/.hermes/scripts/arch/gen-architecture.py" >/dev/null 2>&1 \
    && echo "regenerated SOUL.md/ARCHITECTURE.md" || echo "WARN: generator failed"
  # host-files.txt names paths that belong to one host only (mac-only/box-only).
  # The consumer deletes the other host's paths from its live home so a manual
  # copy cannot leave them behind; the publisher never runs this branch.
  if [ -f "$REPO/host-files.txt" ]; then
    host_scope="mac-only"
    [ "$(uname -s)" = "Darwin" ] && host_scope="box-only"
    while read -r scope rel _; do
      [ -z "${scope:-}" ] && continue
      case "$scope" in \#*) continue ;; esac
      [ "$scope" = "$host_scope" ] || continue
      target="$LIVE/$rel"
      if [ -e "$target" ] || [ -L "$target" ]; then
        rm -rf "$target" && echo "  pruned other-host path: $rel"
      fi
    done < "$REPO/host-files.txt"
  fi
fi

# ONE canonical skills tree. The Mac's skills-canonical is the owner: the repo's
# skills/ copy is a whitespace-normalised public snapshot (mirror-to-infra's
# normalize()), so it cannot be the byte owner, and pulling it back churned every
# file. The publisher pushes the live tree straight to hermina after the repo
# push. Non-destructive: nothing on the box is deleted, and the union merge of
# 2026-12-31 put every box-only skill into the Mac tree first.
if [ "$PUBLISH" = 1 ] && [ -f "$HOME/.ssh/hermes_b100_ed25519" ]; then
  # --checksum, not rsync's default size+mtime quick check: files that came back
  # through the repo's normalize() have the same size and a fresh mtime, so the
  # quick check skipped them and 8 skills stayed drifted.
  # ttrpg skills are symlinks into the Mac's ~/ttrpg_gm repo; on hermina they
  # would all dangle (the repo exists only on the Mac), and no profile there
  # loads them. Keep them off the box.
  rsync -a --checksum --exclude '/ttrpg' --exclude '.bundled_manifest' --exclude '.hub' --exclude '.archive' --exclude 'node_modules' \
    -e "ssh -i $HOME/.ssh/hermes_b100_ed25519 -o BatchMode=yes -o ConnectTimeout=8" \
    "$LIVE/skills-canonical/" "chriscoon@192.168.86.181:.hermes/skills-canonical/" \
    && echo "skills-canonical pushed to hermina" || echo "WARN: skills push to hermina failed"
fi

if [ "$PUBLISH" = 1 ]; then
  # Union-sync the praise ledger with the peer first, so entries recorded on hermina
  # reach the Mac (hermina cannot push; the Mac is the only publisher).
  [ -x "$HOME/.hermes/bin/praise" ] && "$HOME/.hermes/bin/praise" sync >/dev/null 2>&1
  # The retro lesson ledger rides the same publish path, union by line, both ways.
  [ -x "$HOME/.hermes/bin/retro-sync" ] && "$HOME/.hermes/bin/retro-sync" >/dev/null 2>&1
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
