#!/usr/bin/env bash
# Probe POST /api/chat/start for a given session id through the webui's own
# cookie auth. Distinguishes the Hermex failure modes by status + error body:
#   403 "Read-only imported sessions..." -> gateway-owned messaging session
#       (live OR session_reset corpse) — Hermex cannot run turns there, by design
#   409 agent_runtime_stale           -> webui needs kickstart (see SKILL.md)
#   404 "Session not found"           -> no such session anywhere
#   200 + stream_id                   -> writable webui session
#
# CAUTION: on a writable session this STARTS A REAL AGENT TURN with the probe
# message (and bills tokens). Prefer a bogus session id when all you need is
# the 403-vs-404 distinction.
#
# Usage: chat-start-probe.sh <session_id> [message]
set -euo pipefail
PORT="${HERMES_WEBUI_PORT:-8787}"
SID="${1:?usage: chat-start-probe.sh <session_id> [message]}"
MSG="${2:-probe}"
PW="$(grep -E '^HERMES_WEBUI_PASSWORD=' "$HOME/.hermes/.env" | cut -d= -f2-)"
if [ -z "$PW" ]; then echo "HERMES_WEBUI_PASSWORD not found in ~/.hermes/.env" >&2; exit 1; fi
COOKIE="$(mktemp)"
trap 'rm -f "$COOKIE"' EXIT
curl -s -c "$COOKIE" -X POST "http://127.0.0.1:$PORT/api/auth/login" \
  -H 'Content-Type: application/json' -d "{\"password\":\"$PW\"}" -o /dev/null \
  -w 'login: %{http_code}\n'
curl -s -b "$COOKIE" -X POST "http://127.0.0.1:$PORT/api/chat/start" \
  -H 'Content-Type: application/json' \
  -d "{\"session_id\":\"$SID\",\"message\":\"$MSG\"}" \
  -w '\nchat/start: HTTP %{http_code}\n' | head -c 1000
echo
