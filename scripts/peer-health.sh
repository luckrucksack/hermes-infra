#!/bin/bash
# peer-health.sh — is the peer host alive? Speak only when the answer changes.
#
# The second machine (the BOSGAME B100, "hermina") runs its own Hermes gateway and
# answers DNS on :53 for part of the house. Nothing on this Mac watched it, so a
# dead box was discovered by whoever happened to notice. This is that watch.
#
# One SSH round trip, four verdicts:
#   1. the peer answers at all            (its ssh is key-only by design)
#   2. its Hermes gateway is listening on :8642
#   3. that gateway reports itself running (gateway_state.json)
#   4. its AdGuard Home resolver is listening on :53
#   5. it is on the tailnet (tailscale status is not "Logged out")
#
# Silence is the normal state. It notifies ONCE per episode: when the set of
# failing checks changes, and again when they all clear. A host that does not
# answer is reported as "cannot check" with the reason, never as a pass — a probe
# that could not look and a probe that found nothing are different answers.
#
#   peer-health.sh                 check, notify only on a change
#   peer-health.sh --always        print every verdict, not just failures
#   peer-health.sh --dry-run       print what it would notify, send nothing
#   PEER_HEALTH_TEST=1 ...         mark the message a test and file its episode
#                                  under a *_test key, so proving the path can
#                                  never spend the real episode
set -u

HOST="${PEER_HOST:-192.168.86.181}"
PEER_USER="${PEER_USER:-chriscoon}"
KEY="${PEER_KEY:-$HOME/.ssh/hermes_b100_ed25519}"
H="$HOME/.hermes"
STATE_DIR="$H/state"
LOG="$H/logs/peer-health.log"
mkdir -p "$STATE_DIR" "$H/logs"

ALWAYS=0; DRY=0
for a in "$@"; do
    case "$a" in
        --always)  ALWAYS=1 ;;
        --dry-run) DRY=1 ;;
    esac
done
TEST="${PEER_HEALTH_TEST:-0}"
if [ "$TEST" = "1" ]; then STATE="$STATE_DIR/peer-health_test.state"
else                     STATE="$STATE_DIR/peer-health.state"; fi

ts() { date '+%Y-%m-%d %H:%M:%S'; }
say() { printf '%s\t%s\n' "$(ts)" "$*" | tee -a "$LOG"; }

# shellcheck source=/dev/null
[ -f "$H/scripts/notify.sh" ] && . "$H/scripts/notify.sh"

remote=$(ssh -i "$KEY" -o BatchMode=yes -o StrictHostKeyChecking=no \
              -o ConnectTimeout=8 "$PEER_USER@$HOST" '
    (ss -tln 2>/dev/null | grep -q ":8642 ") && echo "gw-port:up" || echo "gw-port:down"
    grep -q "\"gateway_state\":\"running\"" "$HOME/.hermes/gateway_state.json" 2>/dev/null \
        && echo "gw-state:running" || echo "gw-state:not-running"
    (ss -tln 2>/dev/null | grep -q ":53 ") && echo "dns:listening" || echo "dns:not-listening"
    tailscale status 2>&1 | head -1
' 2>&1) || true

fails=""
detail=""
if ! printf '%s' "$remote" | grep -q '^gw-port:'; then
    # The host did not answer at all: every check is "cannot check", not a pass.
    fails="host-unreachable"
    detail="$(printf '%s' "$remote" | head -1 | cut -c1-160)"
else
    printf '%s' "$remote" | grep -q '^gw-port:up'        || fails="$fails gateway-port-down"
    printf '%s' "$remote" | grep -q '^gw-state:running'  || fails="$fails gateway-not-running"
    printf '%s' "$remote" | grep -q '^dns:listening'     || fails="$fails dns-not-listening"
    printf '%s' "$remote" | grep -q '^Logged out'        && fails="$fails tailscale-logged-out"
    detail="$(printf '%s' "$remote" | tr '\n' ' ' | cut -c1-200)"
fi
fails="$(printf '%s' "$fails" | tr ' ' '\n' | grep -v '^$' | sort | tr '\n' ' ' | sed 's/ *$//')"

prev="$(cat "$STATE" 2>/dev/null || true)"
[ "$ALWAYS" = 1 ] && say "verdict: failing=[${fails:-none}] previous=[${prev:-none}] $detail"

if [ "$fails" != "$prev" ]; then
    if [ -z "$fails" ]; then
        title="Peer host recovered"
        body="$HOST: every check is passing again"
    else
        title="Peer host $HOST: ${fails}"
        body="${detail:-no detail}"
    fi
    [ "$TEST" = "1" ] && title="[test] $title"
    if [ "$DRY" = 1 ]; then
        say "WOULD NOTIFY: $title — $body"
    else
        say "NOTIFY: $title — $body"
        notify "$title" "$body"
        printf '%s' "$fails" >"$STATE"
    fi
fi

[ -n "$fails" ] && exit 1
exit 0
