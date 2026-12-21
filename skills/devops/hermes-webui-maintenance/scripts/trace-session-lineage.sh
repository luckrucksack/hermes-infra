#!/bin/bash
# Trace a Hermes session's compression lineage in ~/.hermes/state.db and list
# the currently open (live) webui/api_server sessions.
# Usage: trace-session-lineage.sh <session_id>
# Exit 0 always; prints the chain and the live sessions.
set -euo pipefail

DB="${HERMES_HOME:-$HOME/.hermes}/state.db"
SID="${1:?usage: trace-session-lineage.sh <session_id>}"

if [[ ! -f "$DB" ]]; then
  echo "state.db not found at $DB" >&2
  exit 1
fi

echo "=== lineage of $SID (gateway state.db is authoritative) ==="
sqlite3 -header -column "$DB" "
WITH RECURSIVE chain(id, parent_session_id, started_at, ended_at, end_reason, depth) AS (
  SELECT id, parent_session_id, started_at, ended_at, end_reason, 0
  FROM sessions WHERE id = '$SID'
  UNION ALL
  SELECT s.id, s.parent_session_id, s.started_at, s.ended_at, s.end_reason, c.depth + 1
  FROM sessions s JOIN chain c ON s.parent_session_id = c.id
)
SELECT id,
       datetime(started_at, 'unixepoch', 'localtime') AS started,
       datetime(ended_at, 'unixepoch', 'localtime')   AS ended,
       end_reason,
       depth
FROM chain ORDER BY depth;
"

echo ""
echo "=== currently open webui/api_server sessions (candidates for 'live continuation') ==="
sqlite3 -header -column "$DB" "
SELECT id, datetime(started_at, 'unixepoch', 'localtime') AS started, message_count
FROM sessions
WHERE ended_at IS NULL AND source IN ('webui', 'api_server')
ORDER BY started_at DESC LIMIT 8;
"

echo ""
echo "=== webui sidecar lineage flags (may be stale vs state.db — check pre_compression_snapshot) ==="
WEBUI_DIR="${HERMES_HOME:-$HOME/.hermes}/webui/sessions"
if [[ -d "$WEBUI_DIR" ]]; then
  for sid in "$SID" $(sqlite3 "$DB" "SELECT parent_session_id FROM sessions WHERE id='$SID' AND parent_session_id IS NOT NULL" 2>/dev/null); do
    if [[ -f "$WEBUI_DIR/$sid.json" ]]; then
      python3 - "$WEBUI_DIR/$sid.json" <<'PY'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
    print(f"{d.get('session_id')}: pre_compression_snapshot={d.get('pre_compression_snapshot')} parent={d.get('parent_session_id')}")
except Exception as e:
    print(f"could not read {sys.argv[1]}: {e}")
PY
    fi
  done
else
  echo "(no webui session dir)"
fi
