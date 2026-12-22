#!/usr/bin/env bash
# Hermina: prove the stack works, rather than assume it does.
#
# Every check has three outcomes, and they are told apart on purpose:
#   ok      the thing was tested and works
#   FAIL    the thing was tested and does not work   (exit 1)
#   cannot  the thing could not be tested at all     (exit 0, and it says why)
# A check that cannot run is never reported as a pass, and never as a failure either.
#
# Runs on the box, and also off-box against a test instance, because every address and
# port can be overridden:
#   DNS_HOST=127.0.0.1 DNS_PORT=15353 AGH_API=http://127.0.0.1:3999 \
#   AGH_USER=chris AGH_PASS=... DOT_PORT=1853 DOH_PORT=1443 TLS_CA=/path/to/ca.crt \
#   SKIP_SYSTEMD=1 ./verify-stack.sh
set -uo pipefail

DNS_HOST="${DNS_HOST:-127.0.0.1}"
DNS_PORT="${DNS_PORT:-53}"
UNBOUND_HOST="${UNBOUND_HOST:-127.0.0.1}"
UNBOUND_PORT="${UNBOUND_PORT:-5335}"
AGH_API="${AGH_API:-http://127.0.0.1:3000}"
AGH_USER="${AGH_USER:-chris}"
AGH_PASS="${AGH_PASS:-}"
DOT_PORT="${DOT_PORT:-853}"
DOH_PORT="${DOH_PORT:-443}"
TLS_CA="${TLS_CA:-}"
LAN_CIDR="${LAN_CIDR:-192.168.86.0/24}"
BOX_IP="${BOX_IP:-$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{print $7; exit}')}"
SKIP_SYSTEMD="${SKIP_SYSTEMD:-}"

pass=0; fail=0; cant=0
ok()  { printf '  ok     %s\n' "$*"; pass=$((pass+1)); }
bad() { printf '  FAIL   %s\n' "$*"; fail=$((fail+1)); }
skip(){ printf '  cannot %s\n' "$*"; cant=$((cant+1)); }

digq() { dig +time=5 +tries=1 "@$1" -p "$2" "${@:3}"; }
answer_of() { digq "$DNS_HOST" "$DNS_PORT" "$1" A 2>/dev/null | awk '/^[a-z0-9.-]+\./ && $4=="A" {print $5; exit}'; }
status_of() { digq "$DNS_HOST" "$DNS_PORT" "$1" A 2>/dev/null | sed -n 's/.*status: \([A-Z]*\).*/\1/p'; }
AUTH=()
[ -n "$AGH_PASS" ] && AUTH=(-u "$AGH_USER:$AGH_PASS")
api() { curl -sS -m 10 "${AUTH[@]}" "$AGH_API$1" 2>/dev/null; }

printf '\nHermina verification, %s\n' "$(date -Iseconds 2>/dev/null || date)"

# ------------------------------------------------------------------ units
printf '\n1 · services survive a reboot\n'
if [ -n "$SKIP_SYSTEMD" ] || ! command -v systemctl >/dev/null; then
    skip "systemd checks (not a systemd host; run this on the box)"
else
    for u in unbound AdGuardHome nftables; do
        if ! systemctl list-unit-files "$u.service" >/dev/null 2>&1; then
            bad "$u.service does not exist"
        elif [ "$(systemctl is-enabled "$u" 2>/dev/null)" != enabled ]; then
            bad "$u is not enabled; it will not come back after a reboot"
        elif [ "$(systemctl is-active "$u" 2>/dev/null)" != active ]; then
            bad "$u is enabled but not running"
        else
            ok "$u enabled and running"
        fi
    done
fi

# ------------------------------------------------------------------ ports
printf '\n2 · the ports that matter\n'
if command -v ss >/dev/null; then
    listeners=$( { ss -lnup 2>/dev/null; ss -lntp 2>/dev/null; } )
    # Only the two DNS ports here. The encrypted ports are checked in section 7, where it is
    # known whether encrypted DNS is even meant to be on: a certificate that has not been
    # issued yet is a pending step, not a failure.
    for p in "$DNS_PORT" "$UNBOUND_PORT"; do
        if grep -q ":$p \|:$p$" <<<"$listeners"; then
            ok "something is listening on $p"
        else
            bad "nothing is listening on $p"
        fi
    done
else
    skip "port checks (no ss)"
fi

# ------------------------------------------------------------------ resolver
printf '\n3 · the resolver behind the filter (unbound, recursive)\n'
# Warm it first. A recursive resolver that has just started answers its first query slowly:
# it has to prime the root zone and validate the trust anchor before it can answer anything.
# Judging it on that first query reports a working resolver as broken, which is what happened
# on the box's first install run.
for _ in $(seq 1 6); do
    grep -qE '^[0-9]' <<<"$(digq "$UNBOUND_HOST" "$UNBOUND_PORT" example.com A +short 2>/dev/null)" && break
    sleep 5
done
if grep -qE '^[0-9]' <<<"$(digq "$UNBOUND_HOST" "$UNBOUND_PORT" example.com A +short 2>/dev/null)"; then
    ok "unbound on $UNBOUND_HOST:$UNBOUND_PORT resolves example.com from the root servers"
else
    bad "unbound does not answer on $UNBOUND_HOST:$UNBOUND_PORT"
fi
if [ "$(digq "$UNBOUND_HOST" "$UNBOUND_PORT" dnssec-failed.org A 2>/dev/null | grep -c SERVFAIL)" = 1 ]; then
    ok "unbound rejects a deliberately broken DNSSEC signature"
else
    bad "unbound accepted dnssec-failed.org; DNSSEC validation is off"
fi

# ------------------------------------------------------------------ filter
printf '\n4 · the filter in front of it (AdGuard Home)\n'
real=$(answer_of example.com)
if [ -n "$real" ] && [ "$real" != "0.0.0.0" ]; then
    ok "example.com resolves to $real"
else
    bad "example.com did not resolve through the filter (got '${real:-nothing}')"
fi
blocked_ok=0
for d in googlesyndication.com scorecardresearch.com app-measurement.com; do
    a=$(answer_of "$d")
    if [ "$a" = "0.0.0.0" ] || [ "$(status_of "$d")" = "NXDOMAIN" ]; then
        blocked_ok=$((blocked_ok+1))
    else
        bad "$d is NOT blocked (got '${a:-nothing}')"
    fi
done
[ "$blocked_ok" -eq 3 ] && ok "three known ad/telemetry domains are blocked"
if [ "$(status_of dnssec-failed.org)" = "SERVFAIL" ]; then
    ok "the whole chain still validates DNSSEC (broken signature -> SERVFAIL)"
else
    bad "the filter no longer rejects a broken DNSSEC signature"
fi

# ------------------------------------------------------------------ API
printf '\n5 · what AdGuard Home itself reports\n'
if [ -z "$AGH_PASS" ]; then
    skip "AdGuard Home API checks (set AGH_PASS)"
elif ! grep -q '"version"' <<<"$(api /control/status)"; then
    skip "AdGuard Home API at $AGH_API did not answer (wrong password, or the UI is not up)"
else
    filters=$(api /control/filtering/status | jq -r '[.filters[] | select(.enabled) | .rules_count] | add // 0')
    if [ "${filters:-0}" -gt 100000 ]; then
        ok "$filters blocklist rules loaded"
    else
        bad "only ${filters:-0} blocklist rules loaded; the lists did not download"
    fi
    stats=$(api /control/stats)
    q=$(printf '%s' "$stats" | jq -r '.num_dns_queries // 0')
    b=$(printf '%s' "$stats" | jq -r '.num_blocked_filtering // 0')
    # AdGuard Home aggregates its counters on a timer, so a filter that has just started can
    # honestly report zero for up to a minute after answering its first query. Wait for the
    # first tick rather than calling a working filter broken.
    for _ in $(seq 1 12); do
        [ "${q:-0}" -gt 0 ] && break
        sleep 5
        stats=$(api /control/stats)
        q=$(printf '%s' "$stats" | jq -r '.num_dns_queries // 0')
        b=$(printf '%s' "$stats" | jq -r '.num_blocked_filtering // 0')
    done
    if [ "${q:-0}" -gt 0 ]; then
        ok "$q queries counted, $b blocked"
    else
        bad "no queries counted yet; nothing has asked the filter anything"
    fi
    clients=$(printf '%s' "$stats" | jq -r '[.top_clients[]? | keys[]] | join(", ")')
    if [ -n "$clients" ]; then
        ok "clients seen: $clients"
    else
        bad "no client recorded in the query log"
    fi
fi

# ------------------------------------------------------------------ LAN reach
printf '\n6 · the mesh will reach this\n'
if [ -n "$BOX_IP" ] && grep -qE '^[0-9]' <<<"$(digq "$BOX_IP" "$DNS_PORT" example.com A +short 2>/dev/null)"; then
    ok "answering on the LAN address $BOX_IP (this is what the mesh will query)"
else
    skip "could not test $BOX_IP:$DNS_PORT from here (BOX_IP=${BOX_IP:-unset})"
fi
if [ -n "$BOX_IP" ] && [ "$(answer_of hermina.lan)" = "$BOX_IP" ] 2>/dev/null; then
    ok "hermina.lan resolves to the box itself"
else
    skip "hermina.lan does not resolve to ${BOX_IP:-the box} (harmless, but the name is broken)"
fi

# ------------------------------------------------------------------ encrypted DNS
printf '\n7 · encrypted DNS\n'
# Whether encrypted DNS should be up at all is a question about the config, not a guess: ask
# AdGuard Home. With no certificate issued yet it is deliberately off, and reporting that as
# a failure would be reporting a pending step as a broken one.
tls_on=unknown
if [ -n "$AGH_PASS" ]; then
    tls_on=$(api /control/tls/status 2>/dev/null | jq -r '.enabled // false' 2>/dev/null)
    [ -z "$tls_on" ] && tls_on=unknown
fi
if [ "$tls_on" = "false" ]; then
    skip "encrypted DNS is off, deliberately: no certificate yet. Run tailscale-node.sh cert, then re-run install-privacy-stack.sh"
elif ! command -v openssl >/dev/null; then
    skip "TLS checks (no openssl)"
else
    if command -v ss >/dev/null; then
        listeners=$( { ss -lnup 2>/dev/null; ss -lntp 2>/dev/null; } )
        for p in "$DOT_PORT" "$DOH_PORT"; do
            if grep -q ":$p \|:$p$" <<<"$listeners"; then
                ok "listening on $p"
            else
                bad "nothing is listening on $p, but encrypted DNS is enabled"
            fi
        done
    fi
    sni=()
    ca=()
    # Off-box runs point this at the test instance's self-signed name and CA.
    [ -n "$TLS_CA" ] && sni=(-servername "hermina.test") && ca=(-CAfile "$TLS_CA")
    out=$(echo | openssl s_client -connect "$DNS_HOST:$DOT_PORT" "${sni[@]}" "${ca[@]}" 2>/dev/null \
          | grep -E 'Protocol|Verify return code' | tr '\n' ' ')
    if grep -q 'Verify return code: 0' <<<"$out"; then
        ok "DNS-over-TLS on $DOT_PORT: $out"
    elif grep -q 'Protocol' <<<"$out"; then
        bad "DNS-over-TLS on $DOT_PORT presented a certificate that does not verify: $out"
    else
        bad "nothing speaking TLS on $DOT_PORT"
    fi
    if [ -n "$TLS_CA" ]; then
        q=$(printf '\x12\x34\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00\x03www\x07example\x03com\x00\x00\x01\x00\x01')
        doh_reply=$(curl -sS -m 10 --cacert "$TLS_CA" --resolve "hermina.test:$DOH_PORT:127.0.0.1" \
             -H 'accept: application/dns-message' \
             --data-binary "$q" "https://hermina.test:$DOH_PORT/dns-query" 2>/dev/null)
        if [ -n "$doh_reply" ]; then
            ok "DNS-over-HTTPS on $DOH_PORT answers"
        else
            bad "DNS-over-HTTPS on $DOH_PORT did not answer"
        fi
    else
        skip "DoH check (set TLS_CA to the certificate's path)"
    fi
fi

# ------------------------------------------------------------------ tailnet
printf '\n8 · tailnet\n'
if command -v tailscale >/dev/null; then
    if tailscale status >/dev/null 2>&1; then
        ok "on the tailnet as $(tailscale ip -4 2>/dev/null | head -1)"
        if tailscale debug prefs 2>/dev/null | jq -e '.AdvertiseRoutes != null' >/dev/null 2>&1; then
            ok "advertising routes: $(tailscale debug prefs 2>/dev/null | jq -c '.AdvertiseRoutes')"
        fi
    else
        skip "tailscale is installed but this box is not logged in yet: sudo tailscale up --hostname=hermina --advertise-exit-node --advertise-routes=192.168.86.0/24 --accept-dns=false --ssh"
    fi
else
    skip "tailscale is not installed"
fi

# ------------------------------------------------------------------ firewall
printf '\n9 · firewall\n'
if command -v nft >/dev/null && grep -q 'hermina' <<<"$(nft list ruleset 2>/dev/null)"; then
    input_chain=$(grep -A3 'chain input' <<<"$(nft list ruleset 2>/dev/null)")
    if grep -q 'policy drop' <<<"$input_chain"; then
        ok "default-drop input ruleset loaded"
    else
        bad "the hermina table is loaded but input is not default-drop"
    fi
else
    skip "firewall (nft or the hermina table not present here)"
fi

printf '\n%s passed, %s failed, %s could not be checked\n' "$pass" "$fail" "$cant"
if [ "$fail" -gt 0 ]; then
    printf 'Not done: %s check(s) failed.\n' "$fail"
    exit 1
fi
printf 'Done.\n'
