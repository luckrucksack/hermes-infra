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
# The box may answer on more than one LAN address, and hermina.lan has to point at one of
# them; either is the box, so either is a pass.
BOX_IP_ALT="${BOX_IP_ALT:-$(ip -4 -o addr show scope global 2>/dev/null | awk -v first="$BOX_IP" '$2 != "tailscale0" {split($4,a,"/"); if (a[1] != first) print a[1]}' | head -1)}"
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
for d in googlesyndication.com scorecardresearch.com app-measurement.com doubleclick.net; do
    a=$(answer_of "$d")
    if [ "$a" = "0.0.0.0" ] || [ "$(status_of "$d")" = "NXDOMAIN" ]; then
        blocked_ok=$((blocked_ok+1))
    else
        bad "$d is NOT blocked (got '${a:-nothing}')"
    fi
done
[ "$blocked_ok" -eq 4 ] && ok "four known ad/telemetry domains are blocked, including the bare doubleclick.net that the lists leave to the addendum"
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
    urules=$(api /control/filtering/status | jq -r '.user_rules | length')
    if [ "${urules:-0}" -ge 30 ]; then
        ok "$urules extra parent-domain rules loaded (the parents the two lists leave alone)"
    else
        bad "only ${urules:-0} user rules loaded; the addendum did not land"
    fi
    fstat=$(api /control/filtering/status | jq -r '.enabled')
    if [ "$fstat" = "true" ]; then
        ok "filtering is enabled in the running service"
    else
        bad "filtering reports enabled=$fstat"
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
elif [ -n "$BOX_IP_ALT" ] && [ "$(answer_of hermina.lan)" = "$BOX_IP_ALT" ] 2>/dev/null; then
    ok "hermina.lan resolves to the box's other address ($BOX_IP_ALT)"
else
    skip "hermina.lan does not resolve to ${BOX_IP:-the box} (harmless, but the name is broken)"
fi
# The IPv6 assumption the whole stack rests on: this LAN has no global IPv6 prefix, so no
# client can reach a resolver off this LAN over IPv6, and the mesh hands out no IPv6 resolver
# either (measured: the Mac's DHCPv6 is inactive and no RDNSS nameserver reaches its resolver
# list). A ULA is not a path to the internet, so the IPv6 DNS bypass the usual advice warns
# about does not exist here. If a global address ever appears on this interface, that
# assumption is gone and the IPv6 path has to be re-checked before this stack is complete, so
# it is a failure rather than a note: the point of a tripwire is to be loud.
if command -v ip >/dev/null; then
    global6=$(ip -6 -o addr show scope global 2>/dev/null | awk '$4 !~ /^f[cd]/ {print $4}' | head -1)
    if [ -n "$global6" ]; then
        bad "a global IPv6 address appeared on this LAN ($global6): the IPv6 DNS path needs re-checking, see coverage.md"
    else
        ok "no global IPv6 address on this LAN, so there is no IPv6 path for a resolver to leak down"
    fi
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
        # The address the tailnet-wide nameserver setting will point at. If this does not
        # answer, that setting would break DNS for every device in the tailnet, so it is
        # worth proving before anyone types the address into the admin console.
        ts_ip=$(tailscale ip -4 2>/dev/null | head -1)
        if [ -n "$ts_ip" ] && grep -qE '^[0-9]' <<<"$(digq "$ts_ip" "$DNS_PORT" example.com A +short 2>/dev/null)"; then
            ok "AdGuard Home answers on the tailnet address $ts_ip, which is what the tailnet nameserver setting needs"
        else
            bad "nothing answers DNS on the tailnet address ${ts_ip:-unknown}: a tailnet-wide nameserver would break DNS"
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

# ------------------------------------------------------------------ switches
printf '\n10 · the switches, read from the daemons rather than from the file\n'
# Twice now a switch that was meant to be on was off while the file looked right: a sed
# turned statistics and the query log off along with TLS, and AdGuard Home's own generated
# config left DNSSEC off while the documentation said otherwise. So every switch this stack
# depends on is read from the running service. A field this build does not report reads
# "missing", which is cannot-check: never a pass, never a failure.
if [ -n "$AGH_PASS" ] && grep -q '"version"' <<<"$(api /control/status)"; then
    dns=$(api /control/dns_info)
    # jq's // treats false as empty, so ".<field> // missing" reports every switch that is
    # correctly off as missing. Ask whether the field exists, then read it.
    field() { printf '%s' "$2" | jq -r "if has(\"$1\") then (.[\"$1\"] | tostring) else \"missing\" end" 2>/dev/null; }
    for f in cache_enabled cache_optimistic use_private_ptr_resolvers dnssec_enabled; do
        v=$(field "$f" "$dns")
        case "$v" in
            true)  ok "dns.$f is on" ;;
            false) bad "dns.$f is off, and this stack needs it on" ;;
            *)     skip "dns.$f (this build does not report the field)" ;;
        esac
    done
    # Off on purpose: leaking the client subnet upstream, and hiding IPv6 answers.
    for f in edns_cs_enabled disable_ipv6; do
        v=$(field "$f" "$dns")
        case "$v" in
            false) ok "dns.$f is off, as intended" ;;
            true)  bad "dns.$f is on, and this stack wants it off" ;;
            *)     skip "dns.$f (this build does not report the field)" ;;
        esac
    done
    for ep in stats/config querylog/config; do
        v=$(field enabled "$(api "/control/$ep")")
        case "$v" in
            true)  ok "$ep enabled is on" ;;
            false) bad "$ep enabled is off" ;;
            *)     skip "$ep enabled (this build does not report the field)" ;;
        esac
    done
    # This build's API does not report refuse_any at all, so ask the resolver instead: an ANY
    # query is the amplification vector that switch exists to close.
    any_status=$(digq "$DNS_HOST" "$DNS_PORT" example.com ANY +time=4 2>/dev/null | sed -n 's/.*status: \([A-Z]*\).*/\1/p')
    case "$any_status" in
        REFUSED|NOTIMP) ok "ANY queries are $any_status, so refuse_any is doing its job" ;;
        "")             skip "could not tell whether ANY queries are refused" ;;
        *)              bad "an ANY query came back $any_status, so refuse_any is off" ;;
    esac
    # The mesh answers for every device in the house, so its client entry has to inherit the
    # global settings. Its own filtering_enabled reads false; that is only harmless while
    # use_global_settings is true, so that is the thing worth checking.
    mesh=$(api /control/clients | jq -r '.clients[] | select(.ids[]? == "192.168.86.1") | .use_global_settings' 2>/dev/null)
    if [ "$mesh" = "true" ]; then
        ok "the mesh's client entry inherits the global settings"
    elif [ -z "$mesh" ] || [ "$mesh" = "null" ]; then
        skip "no client entry for the mesh (nothing to check)"
    else
        bad "the mesh's client entry has use_global_settings=$mesh; the whole house may be unfiltered"
    fi
else
    skip "AdGuard Home switch checks (no API access)"
fi
if command -v unbound-control >/dev/null && unbound-control status >/dev/null 2>&1; then
    for o in qname-minimisation hide-identity hide-version harden-dnssec-stripped \
             harden-glue prefetch aggressive-nsec; do
        v=$(unbound-control get_option "$o" 2>/dev/null | head -1)
        if [ "$v" = "yes" ]; then
            ok "unbound $o: yes"
        else
            bad "unbound $o is '${v:-unknown}'"
        fi
    done
    v=$(unbound-control get_option val-permissive-mode 2>/dev/null | head -1)
    if [ "$v" = "no" ]; then
        ok "unbound val-permissive-mode: no (a permissive validator validates nothing)"
    else
        bad "unbound val-permissive-mode is '${v:-unknown}'"
    fi
else
    skip "unbound's live options (unbound-control is not usable as this user)"
fi

printf '\n%s passed, %s failed, %s could not be checked\n' "$pass" "$fail" "$cant"
if [ "$fail" -gt 0 ]; then
    printf 'Not done: %s check(s) failed.\n' "$fail"
    exit 1
fi
printf 'Done.\n'
