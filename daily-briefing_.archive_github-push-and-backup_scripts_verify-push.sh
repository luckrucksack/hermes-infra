#!/usr/bin/env bash
# Verify a local repo's push actually landed on its GitHub remote.
# Exit codes: 0 = in sync, 1 = no remote, 2 = remote empty (created-but-not-pushed), 3 = diverged.
# Usage: verify-push.sh [repo-dir] [remote-name]
set -euo pipefail
cd "${1:-.}"
REMOTE_NAME="${2:-origin}"

if ! git remote get-url "$REMOTE_NAME" >/dev/null 2>&1; then
  echo "no remote '$REMOTE_NAME' configured"; exit 1
fi
BRANCH=$(git rev-parse --abbrev-ref HEAD)
LOCAL=$(git rev-parse HEAD)
REMOTE_REF=$(git ls-remote "$REMOTE_NAME" "refs/heads/$BRANCH" | awk '{print $1}')

if [ -z "$REMOTE_REF" ]; then
  echo "REMOTE EMPTY — '$REMOTE_NAME' has no '$BRANCH' ref: repo created but push never landed"
  exit 2
fi
if [ "$REMOTE_REF" = "$LOCAL" ]; then
  echo "IN SYNC: local $BRANCH $LOCAL == remote $REMOTE_REF"
else
  echo "DIVERGED: local $BRANCH $LOCAL != remote $REMOTE_REF"
  exit 3
fi

if command -v gh &>/dev/null; then
  OWNER_REPO=$(git remote get-url "$REMOTE_NAME" | sed -E 's|.*github\.com[:/]||; s|\.git$||')
  gh repo view "$OWNER_REPO" --json visibility,createdAt,pushedAt || true
fi
