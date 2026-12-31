#!/bin/bash
# peer-health.sh — is the tailnet up at both ends, and is the peer host alive?
#
# The second machine (the BOSGAME B100, "hermina") runs its own Hermes gateway and
# answers DNS on :53 for part of the house. Nothing on this Mac watched it, so a
# dead box was discovered by whoever happened to notice. This is that watch.
#
# The local end is the peer's other half of the same tailnet. The API server binds
# ONLY the tailnet address (API_SERVER_HOST, a 100.x address): when Tailscale stops
# on this Mac the bind fails, the gateway retries every 300 s, and Conduit dies with
# nothing on screen (pushes still flow by the relay path, so the app looks
# half-alive). So the same watch covers this host's link, and brings Tailscale back
# up when it is down. The two checks share one job on purpose: a new launchd job
# cannot be loaded from inside the supervised gateway, and the local link is the
# same concern as the peer's end of it.
#
# Verdicts, reported as one set:
#   config-unreadable     API_SERVER_HOST is not in the env file (cannot look)
#   local-tailnet-down    no address for API_SERVER_HOST on this host
#   local-api-not-bound   API_SERVER_HOST:API_SERVER_PORT has no listener
#   local-gateway-down    the gateway launchd job has no PID
#   host-unreachable      the peer did not answer at all
#   gateway-port-down     peer's Hermes gateway is not listening on :8642
#   gateway-not-running   peer's gateway_state.json does not say running
#   dns-not-listening     peer's AdGuard Home resolver is not on :53
#   tailscale-logged-out  peer's tailscale says "Logged out"
#
# Silence is the normal state. It notifies ONCE per episode: when the set of
# failing checks changes, and again when they all clear. A host that does not
# answer is reported as "cannot check" with the reason, never as a pass — a probe
# that could not look and a probe that found nothing are different answers.
# A run that had to bring the LOCAL tailnet back up always speaks, even though it
# ends clean: otherwise the guard would heal Tailscale silently and hide that it
# is flapping, which is the whole thing it exists to stop.
#
#   peer-health.sh                 check, notify only on a change
#   peer-health.sh --always        print every verdict, not just failures
#   peer-health.sh --dry-run       print what it would notify, send nothing
#   PEER_HEALTH_TEST=1 ...         mark the message a test and file its episode
#                                  under a *_test key, so proving the path can
#                                  never spend the real episode
#   PEER_HEALTH_ENV=/path          read the API host/port from another env file
#   PEER_HEALTH_TAILSCALE=/path    use a stub tailscale (test seam)
set -u

HOST="${PEER_HOST:-192.168.86.181}"
PEER_USER="${PEER_USER:-chriscoon}"
KEY="${PEER_KEY:-$HOME/.ssh/hermes_b100_ed25519}"
H="$HOME/.hermes"
ENVF="${PEER_HEALTH_ENV:-$H/.env}"
TS="${PEER_HEALTH_TAILSCALE:-${TAILSCALE_BIN:-/usr/local/bin/tailscale}}"
TO="$H/bin/timeout"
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
[ -f "$H/scripts/notify/notify.sh" ] && . "$H/scripts/notify/notify.sh"

# ----------------------------------------------------------------- local end ---
# The address the gateway binds, from the same file the gateway reads.
API_HOST="$(grep -E '^API_SERVER_HOST=' "$ENVF" 2>/dev/null | tail -1 | cut -d= -f2-)"
API_PORT="$(grep -E '^API_SERVER_PORT=' "$ENVF" 2>/dev/null | tail -1 | cut -d= -f2-)"
API_PORT="${API_PORT:-8642}"
lfails=""
ldetail=""
lrecovered=0

addr_present() {
    ifconfig 2>/dev/null | grep -qF "inet ${API_HOST} " && return 0
    "$TS" ip 2>/dev/null | grep -qxF "$API_HOST"
}

if [ -z "$API_HOST" ]; then
    # Cannot even learn what to check. That is not a pass.
    lfails="config-unreadable"
    ldetail="API_SERVER_HOST not found in $ENVF"
else
    if ! addr_present; then
        lfails="$lfails local-tailnet-down"
        if [ -x "$TO" ]; then
            rec="$("$TO" 60 "$TS" up 2>&1 | head -3 | tr '\n' ' ' | cut -c1-160)"
        else
            rec="$("$TS" up 2>&1 | head -3 | tr '\n' ' ' | cut -c1-160)"
        fi
        sleep 4
        if addr_present; then
            lrecovered=1
            lfails="$(printf '%s' "$lfails" | tr ' ' '\n' | grep -v '^local-tailnet-down$' | tr '\n' ' ')"
            ldetail="local tailnet was down; tailscale up brought ${API_HOST} back (${rec:-no output})"
        else
            ldetail="local tailnet down; tailscale up did not restore ${API_HOST} (${rec:-no output})"
        fi
    fi
    if ! lsof -nP -iTCP:"$API_PORT" -sTCP:LISTEN 2>/dev/null | grep -qF "${API_HOST}:${API_PORT}"; then
        lfails="$lfails local-api-not-bound"
        [ -n "$ldetail" ] || ldetail="no listener on ${API_HOST}:${API_PORT} (gateway retries every 300 s)"
    fi
    if ! launchctl list 2>/dev/null | awk '$3=="ai.hermes.gateway"{print $1}' | grep -qE '^[0-9]+$'; then
        lfails="$lfails local-gateway-down"
        [ -n "$ldetail" ] || ldetail="ai.hermes.gateway has no PID"
    fi
fi

# ------------------------------------------------------------------ peer end ---
remote=$(ssh -i "$KEY" -o BatchMode=yes -o StrictHostKeyChecking=no \
              -o ConnectTimeout=8 "$PEER_USER@$HOST" '
    (ss -tln 2>/dev/null | grep -q ":8642 ") && echo "gw-port:up" || echo "gw-port:down"
    grep -q "\"gateway_state\":\"running\"" "$HOME/.hermes/gateway_state.json" 2>/dev/null \
        && echo "gw-state:running" || echo "gw-state:not-running"
    (ss -tln 2>/dev/null | grep -q ":53 ") && echo "dns:listening" || echo "dns:not-listening"
    tailscale status 2>&1 | head -1
' 2>&1) || true

pfails=""
pdetail=""
if ! printf '%s' "$remote" | grep -q '^gw-port:'; then
    # The host did not answer at all: every check is "cannot check", not a pass.
    pfails="host-unreachable"
    pdetail="$(printf '%s' "$remote" | head -1 | cut -c1-160)"
else
    printf '%s' "$remote" | grep -q '^gw-port:up'        || pfails="$pfails gateway-port-down"
    printf '%s' "$remote" | grep -q '^gw-state:running'  || pfails="$pfails gateway-not-running"
    printf '%s' "$remote" | grep -q '^dns:listening'     || pfails="$pfails dns-not-listening"
    printf '%s' "$remote" | grep -q '^Logged out'        && pfails="$pfails tailscale-logged-out"
    pdetail="$(printf '%s' "$remote" | tr '\n' ' ' | cut -c1-200)"
fi

norm() { printf '%s' "$1" | tr ' ' '\n' | grep -v '^$' | sort -u | tr '\n' ' ' | sed 's/ *$//'; }
lfails="$(norm "$lfails")"
pfails="$(norm "$pfails")"
fails="$(norm "$lfails $pfails")"

detail=""
[ -n "$ldetail" ] && detail="local: $ldetail"
[ -n "$pdetail" ] && detail="${detail:+$detail | }peer: $pdetail"

prev="$(cat "$STATE" 2>/dev/null || true)"
[ "$ALWAYS" = 1 ] && say "verdict: failing=[${fails:-none}] previous=[${prev:-none}] recovered=${lrecovered} $detail"

if [ "$fails" != "$prev" ] || [ "$lrecovered" = 1 ]; then
    if [ -n "$fails" ]; then
        if   [ -n "$lfails" ] && [ -n "$pfails" ]; then title="Local link and peer $HOST: ${fails}"
        elif [ -n "$lfails" ];                     then title="Local link: ${fails}"
        else                                            title="Peer host $HOST: ${fails}"
        fi
        body="${detail:-no detail}"
    elif [ "$lrecovered" = 1 ]; then
        title="Local link was down, recovered"
        body="${detail:-tailscale up restored the link}"
    else
        title="Link recovered"
        body="local tailnet up, API server bound on ${API_HOST}:${API_PORT}; peer $HOST answering"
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
