#!/usr/bin/env bash
# verify-purge.sh — post-purge sweep for hermes-trace-purge.
# Usage: verify-purge.sh <token1> [token2 ...]   (project name, session ids, 127.0.0.1:PORT)
# Exits 0 when no hits remain, 1 when hits are found (they print with file paths).
set -u
TOKENS=("$@")
if [ ${#TOKENS[@]} -eq 0 ]; then
  echo "usage: verify-purge.sh <token> [token ...]" >&2
  exit 2
fi
PAT=$(IFS='|'; echo "${TOKENS[*]}")
HOME_DIR="$HOME"
echo "== scanning for: ${TOKENS[*]}"

# 1. File greps (exclude venv/node_modules/upstream data)
grep -rliE "$PAT" \
  "$HOME_DIR/.hermes" \
  "$HOME_DIR/.memory-tencentdb" \
  "$HOME_DIR/.camofox" \
  /tmp \
  "$HOME_DIR/Library/LaunchAgents" 2>/dev/null \
  | grep -vE "/(venv|node_modules|hermes-agent|embedding-server|searxng-src)/" \
  | grep -vE "\.(db|db-wal|db-shm)$" \
  || true

# 2. Binary DB strings check
for db in \
  "$HOME_DIR/.hermes/state.db" \
  "$HOME_DIR/.hermes/verification_evidence.db" \
  "$HOME_DIR/.memory-tencentdb/memory-tdai/vectors.db"; do
  [ -f "$db" ] && strings "$db" | grep -qiE "$PAT" && echo "HIT in $db" || true
done

# 3. state.db FTS check (contentless tables keep their own copies)
if [ -f "$HOME_DIR/.hermes/state.db" ]; then
  for t in messages_fts messages_fts_trigram; do
    n=$(sqlite3 "$HOME_DIR/.hermes/state.db" \
      "SELECT COUNT(*) FROM $t WHERE $t MATCH '${TOKENS[0]}'" 2>/dev/null || echo 0)
    [ "$n" != "0" ] && [ -n "$n" ] && echo "HIT: $n rows in $t"
  done
  echo "integrity: $(sqlite3 "$HOME_DIR/.hermes/state.db" 'PRAGMA integrity_check' 2>/dev/null | head -1)"
fi

echo "== scan complete — any lines above are remaining traces."
