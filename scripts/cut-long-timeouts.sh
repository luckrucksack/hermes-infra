#!/bin/bash
# Cut the fleet's long, unexplained timeouts to nimble values (W21, 2026-12-28).
#
# Chris: "Any timeouts must be for a reason. And as short as possible without
# endangering anything." Each value below carries its reason. Idempotent:
# running it again writes the same values.
#
# Usage:  cut-long-timeouts.sh [hermes-home ...]
#   With no argument it does the active home ($HERMES_HOME or ~/.hermes).
#   Pass a profile home (e.g. ~/.hermes/profiles/ttrpg) to do that one.
#   A wrapper may loop over every ~/.hermes/profiles/*/.
set -u
set_kv() {  # key value reason
  HERMES_HOME="$1" hermes config set "$2" "$3" --force >/dev/null 2>&1 \
    && printf '  %-46s = %-6s # %s\n' "$2" "$3" "$4" \
    || printf '  FAILED %s\n' "$2"
}

do_home() {
  local home="$1"
  echo "== $home"
  # Value                                        reason
  set_kv "$home" auxiliary.curator.timeout       180  "skill curation is background; 10 min was absurd"
  set_kv "$home" auxiliary.web_extract.timeout   120  "page extraction; 2 min is plenty"
  set_kv "$home" auxiliary.kanban_decomposer.timeout 90 "task decomposition is one small call"
  set_kv "$home" approvals.timeout               300  "an approval prompt must not sit 15 min"
  set_kv "$home" browser.dialog_timeout_s         60  "a browser dialog unanswered for a minute is gone"
  set_kv "$home" stt.providers.metal.timeout     120  "local whisper on a short clip"
  set_kv "$home" code_execution.timeout          180  "a tool-loop cell; 3 min of silence is a hang"
  set_kv "$home" kanban.dispatch_stale_timeout_seconds 3600 "a stale dispatch is stale after an hour"
  set_kv "$home" agent.clarify_timeout           600  "a question to Chris should not sit 20 min"
}

if [ "$#" -gt 0 ]; then
  for h in "$@"; do do_home "$h"; done
else
  do_home "${HERMES_HOME:-$HOME/.hermes}"
fi
