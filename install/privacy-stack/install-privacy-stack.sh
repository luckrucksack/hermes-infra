#!/usr/bin/env bash
# Hermina: the network privacy stack, unattended.
#
# Installs, in this order: the resolver (unbound), the filter (AdGuard Home) in front of
# it, the tailnet (Tailscale, exit node + subnet router), and the firewall. Every step is
# asserted, not assumed: a step that does not take says so and stops.
#
# Idempotent and re-runnable. Run it again after logging the box into the tailnet and it
# picks up the certificate and turns encrypted DNS on.
#
#   sudo ./install-privacy-stack.sh
#
# Environment:
#   AGH_PASSWORD   password for the AdGuard Home admin UI (generated and printed if unset)
#   LAN_CIDR       default 192.168.86.0/24
#   MESH_IP        default 192.168.86.1   (the mesh, which resolves .lan and proxies DNS)
#   AGH_VERSION    default v1.0.3
#   SKIP_TAILSCALE default unset
#
# What it deliberately does NOT do, because it needs a human in an app:
#   * the Google Home app: point the mesh's DNS at this box, and reserve its address
#   * the Tailscale admin console: approve the subnet route and the exit node
# It prints both at the end, with the exact values to type.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGH_VERSION="${AGH_VERSION:-v1.0.3}"
AGH_DIR=/opt/AdGuardHome
AGH_TLS_DIR="$AGH_DIR/tls"
LAN_CIDR="${LAN_CIDR:-192.168.86.0/24}"
MESH_IP="${MESH_IP:-192.168.86.1}"
TAILNET_FQDN="${TAILNET_FQDN:-}"
SKIP_TAILSCALE="${SKIP_TAILSCALE:-}"

log()  { printf '\n== %s\n' "$*"; }
ok()   { printf '   ok: %s\n' "$*"; }
die()  { printf 'FAIL: %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------------------------
log "0 · preflight"
[ "$(id -u)" -eq 0 ] || die "run me with sudo"
[ "$(uname -s)" = Linux ] || die "this is not Linux"
# shellcheck disable=SC1091
. /etc/os-release
[ "${ID:-}" = ubuntu ] || die "expected Ubuntu, found ${ID:-unknown}"
[ "${VERSION_ID:-}" = 24.04 ] || printf '   note: written for 24.04, this is %s\n' "${VERSION_ID:-?}"
[ "$(uname -m)" = x86_64 ] || die "the pinned AdGuard Home build is amd64; this is $(uname -m)"
MEM_MB=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
[ "$MEM_MB" -ge 1500 ] || die "only ${MEM_MB} MB of RAM; the filter and resolver want ~1 GB"
DISK_MB=$(df -Pm / | awk 'NR==2 {print $4}')
[ "$DISK_MB" -ge 4000 ] || die "only ${DISK_MB} MB free on /"
IFACE=$(ip -4 route show default | awk '{print $5; exit}')
[ -n "$IFACE" ] || die "no default route; is the network cable in?"
BOX_IPS=$(ip -4 -o addr show dev "$IFACE" scope global | awk '{print $4}' | cut -d/ -f1)
BOX_IP=$(head -1 <<<"$BOX_IPS")
[ -n "$BOX_IP" ] || die "$IFACE has no address"
# The box answers on more than one LAN address, and which is which decides what Chris types
# into the app: an address the mesh hands out over DHCP needs a reservation to stay put, an
# address declared in netplan is fixed on the box already. Only the addresses: lists count.
# A comment in that netplan file mentions the other address, which is exactly what fooled the
# first version of this check: it read the comments too and called both addresses static.
NETPLAN_IPS=$(awk '
    /^[[:space:]]*#/ { next }
    /^[[:space:]]*addresses:/ { inlist = 1; next }
    inlist && /^[[:space:]]*-[[:space:]]*[0-9]/ { gsub(/^[[:space:]]*-[[:space:]]*/, ""); sub(/\/.*/, ""); print; next }
    inlist { inlist = 0 }
' /etc/netplan/*.yaml 2>/dev/null | sort -u)
BOX_IP_DHCP=""; BOX_IP_STATIC=""
for a in $BOX_IPS; do
    if grep -qx "$a" <<<"$NETPLAN_IPS"; then
        BOX_IP_STATIC="${BOX_IP_STATIC:-$a}"
    else
        BOX_IP_DHCP="${BOX_IP_DHCP:-$a}"
    fi
done
BOX_IP_STATIC="${BOX_IP_STATIC:-$BOX_IP}"
BOX_IP_DHCP="${BOX_IP_DHCP:-$BOX_IP_STATIC}"
ok "$BOX_IP on $IFACE, ${MEM_MB} MB RAM, ${DISK_MB} MB free"
if [ "$BOX_IP_DHCP" != "$BOX_IP_STATIC" ]; then
    ok "it answers on $BOX_IP_DHCP (the mesh's lease) and $BOX_IP_STATIC (static on the box)"
    DNS_SECONDARY="$BOX_IP_STATIC"
else
    DNS_SECONDARY="(leave empty)"
fi
MAC=$(cat "/sys/class/net/$IFACE/address")
ok "MAC $MAC  (this is what the mesh's DHCP reservation needs)"

# An ISP that hijacks port 53 makes a recursive resolver fail in confusing ways, so this is
# checked before anything is installed. Authoritative answers have the aa flag and no ra.
if command -v dig >/dev/null; then
    root_ans=$(dig @198.41.0.4 . NS +norec +time=3 +tries=1 2>/dev/null)
    if grep -q 'flags: qr aa' <<<"$root_ans"; then
        ok "root servers reachable, port 53 not intercepted"
    else
        printf '   warning: could not confirm direct root-server access; unbound may need\n'
        printf '   a forwarder instead of recursion (see README.md)\n'
    fi
fi

# ---------------------------------------------------------------------------------
log "1 · packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
# unbound-resolvconf would register unbound as the system resolver through resolvconf and
# fight this setup, hence --no-install-recommends.
apt-get install -y -qq --no-install-recommends \
    unbound dns-root-data bind9-dnsutils curl ca-certificates apache2-utils jq nftables openssl
ok "unbound $(unbound -V 2>&1 | head -1 | awk '{print $2}'), nftables, dig, htpasswd in place"

# ---------------------------------------------------------------------------------
log "2 · unbound, the resolver behind the filter"
install -d -m 0755 /etc/unbound/unbound.conf.d /var/lib/unbound
install -m 0644 "$REPO_DIR/unbound.conf" /etc/unbound/unbound.conf.d/agh-recursive.conf
if [ ! -s /var/lib/unbound/root.key ]; then
    unbound-anchor -a /var/lib/unbound/root.key >/dev/null 2>&1 || true
fi
[ -s /var/lib/unbound/root.key ] || die "no DNSSEC trust anchor at /var/lib/unbound/root.key"
chown unbound:unbound /var/lib/unbound/root.key
# so-rcvbuf: 4m needs a bigger kernel socket buffer or unbound warns and silently gets less.
printf 'net.core.rmem_max=8388608\n' >/etc/sysctl.d/99-unbound.conf
sysctl -q --system
unbound-checkconf /etc/unbound/unbound.conf >/dev/null || die "unbound config is invalid"
systemctl enable --now unbound >/dev/null
systemctl restart unbound
sleep 1
# The packaged unit listens on 127.0.0.1:53 by default; the drop-in moves it to 5335, and a
# later scalar wins. Assert it rather than trust it, because 53 is now AdGuard Home's.
if grep -q '127.0.0.1:5335' <<<"$(ss -lunp)"; then
    ok "unbound listening on 127.0.0.1:5335"
else
    die "unbound is not on port 5335 (see: ss -lunp; the drop-in did not override the packaged port)"
fi
if grep -qE '^[0-9]' <<<"$(dig +short +time=5 +tries=1 @127.0.0.1 -p 5335 example.com)"; then
    ok "unbound resolves (recursively, from the root servers)"
else
    # First query after a restart is the slow one: the resolver primes the root zone and
    # validates the trust anchor before it answers. Retry before calling it broken.
    resolved=no
    for _ in $(seq 1 6); do
        sleep 5
        if grep -qE '^[0-9]' <<<"$(dig +short +time=5 +tries=1 @127.0.0.1 -p 5335 example.com)"; then
            resolved=yes
            break
        fi
    done
    if [ "$resolved" = yes ]; then
        ok "unbound resolves (slow first answer after a restart)"
    else
        die "unbound does not resolve; check: journalctl -u unbound -n 50"
    fi
fi
if [ "$(dig +time=5 +tries=1 @127.0.0.1 -p 5335 dnssec-failed.org A | grep -c SERVFAIL)" = 1 ]; then
    ok "DNSSEC validation is on (dnssec-failed.org is rejected)"
else
    die "DNSSEC is not validating; a resolver that accepts a deliberately broken signature is worse than none"
fi

# ---------------------------------------------------------------------------------
log "3 · AdGuard Home $AGH_VERSION"
if [ ! -x "$AGH_DIR/AdGuardHome" ]; then
    tmp=$(mktemp -d)
    # Download under the exact name the release's checksums.txt uses, because sha256sum -c
    # checks the filenames it finds in that file ("./AdGuardHome_linux_amd64.tar.gz").
    tarball=AdGuardHome_linux_amd64.tar.gz
    curl -fsSL -o "$tmp/$tarball" \
        "https://github.com/AdguardTeam/AdGuardHome/releases/download/$AGH_VERSION/$tarball"
    curl -fsSL -o "$tmp/checksums.txt" \
        "https://github.com/AdguardTeam/AdGuardHome/releases/download/$AGH_VERSION/checksums.txt"
    ( cd "$tmp" && grep "$tarball" checksums.txt >want.txt && sha256sum -c want.txt >/dev/null ) \
        || die "AdGuard Home download does not match the published checksum"
    ok "downloaded, sha256 matches the release checksums.txt"
    install -d -m 0755 "$AGH_DIR"
    tar -xzf "$tmp/$tarball" -C "$tmp"
    install -m 0755 "$tmp/AdGuardHome/AdGuardHome" "$AGH_DIR/AdGuardHome"
    rm -rf "$tmp"
else
    ok "already installed: $("$AGH_DIR/AdGuardHome" --version)"
fi

install -d -m 0755 "$AGH_DIR/data" "$AGH_TLS_DIR"

# The certificate, if Tailscale has already handed one over. Without it AdGuard Home still
# serves plain DNS, DoT and DoQ to the house; only the phone's DoH-over-tailnet path needs
# the public name, and that waits for the tailnet login.
if [ -z "$TAILNET_FQDN" ] && command -v tailscale >/dev/null && tailscale status >/dev/null 2>&1; then
    TAILNET_FQDN=$(tailscale status --json 2>/dev/null | jq -r '.Self.DNSName // ""' | sed 's/\.$//')
fi
TLS_STATE=false
if [ -n "$TAILNET_FQDN" ] && [ -s "$AGH_TLS_DIR/$TAILNET_FQDN.crt" ]; then
    TLS_STATE=true
    ok "certificate for $TAILNET_FQDN found; encrypted DNS will be served"
else
    TAILNET_FQDN="${TAILNET_FQDN:-hermina.invalid}"
    printf '   no certificate yet: AdGuard Home will serve plain DNS only.\n'
    printf '   After the tailnet login, run: sudo %s/tailscale-node.sh cert && sudo %s\n' "$REPO_DIR" "$REPO_DIR/install-privacy-stack.sh"
fi

# Re-running must not rotate a password he may already have saved in a browser: reuse the
# one on disk unless a new one was handed in.
if [ -z "${AGH_PASSWORD:-}" ] && [ -s /root/hermina-adguard-password ]; then
    AGH_PASSWORD=$(cat /root/hermina-adguard-password)
fi
AGH_PASSWORD="${AGH_PASSWORD:-$(openssl rand -base64 18)}"
AGH_HASH=$(htpasswd -bnBC 10 "" "$AGH_PASSWORD" | tr -d ':\n')
[ -n "$AGH_HASH" ] || die "could not make a bcrypt hash (apache2-utils)"
# Keep it where root can find it later: the YAML holds only the bcrypt hash, so a password
# that scrolls off the terminal is otherwise unrecoverable, and the only fix would be to
# rewrite the config and restart the filter.
printf '%s\n' "$AGH_PASSWORD" >/root/hermina-adguard-password
chmod 600 /root/hermina-adguard-password

sed -e "s#__ADMIN_PASSWORD_HASH__#${AGH_HASH}#" \
    -e "s#__TAILNET_FQDN__#${TAILNET_FQDN}#g" \
    -e "s#__BOX_LAN_IP__#${BOX_IP_STATIC}#g" \
    -e "s#__TLS_ENABLED__#${TLS_STATE}#" \
    "$REPO_DIR/AdGuardHome.yaml" >"$AGH_DIR/AdGuardHome.yaml.tmp"
# Splice in the extra parent-domain rules where the template has an empty list. They live in
# extra-rules.txt, built by build-extra-rules.py from HaGeZi Multi ULTIMATE, EasyList and
# ULTIMATE's own known-issues file, so the rules and this file cannot drift apart.
grep -q '^user_rules: \[\]$' "$AGH_DIR/AdGuardHome.yaml.tmp" \
    || die "the template has no empty user_rules: [] line to fill"
sed -e "/^user_rules: \[\]\$/r $REPO_DIR/user-rules.yaml" \
    -e '/^user_rules: \[\]$/d' \
    "$AGH_DIR/AdGuardHome.yaml.tmp" >"$AGH_DIR/AdGuardHome.yaml"
rm -f "$AGH_DIR/AdGuardHome.yaml.tmp"
rules_in=$(grep -c "^  - '" "$AGH_DIR/AdGuardHome.yaml")
[ "$rules_in" -ge 30 ] || die "only $rules_in extra rules landed in the config"
ok "$rules_in extra parent-domain rules spliced into the config"
grep -q '__' "$AGH_DIR/AdGuardHome.yaml" && die "a placeholder is still in $AGH_DIR/AdGuardHome.yaml"
# The TLS flag is the one substitution that changes behaviour rather than an address, so
# assert it landed, and assert it landed only where it was meant to. A top-level block runs
# until the next unindented line, which is a precise way to ask "what is in tls:". The
# patterns are anchored to the exact indented line, because a comment in the tls block quotes
# the string this is looking for.
yaml_block() { awk -v k="$1:" '$0 == k { f = 1; next } f && /^[^ ]/ { exit } f' "$2"; }
tls_block=$(yaml_block tls "$AGH_DIR/AdGuardHome.yaml")
stats_block=$(yaml_block statistics "$AGH_DIR/AdGuardHome.yaml")
qlog_block=$(yaml_block querylog "$AGH_DIR/AdGuardHome.yaml")
grep -q "^  enabled: ${TLS_STATE}\$" <<<"$tls_block" \
    || die "the TLS flag did not take in the tls: block of $AGH_DIR/AdGuardHome.yaml"
grep -q '^  enabled: true$' <<<"$stats_block" || die "statistics are disabled in the generated config"
grep -q '^  enabled: true$' <<<"$qlog_block" || die "the query log is disabled in the generated config"
chmod 600 "$AGH_DIR/AdGuardHome.yaml"

install -m 0644 "$REPO_DIR/AdGuardHome.service" /etc/systemd/system/AdGuardHome.service
systemctl daemon-reload
systemctl enable AdGuardHome >/dev/null
systemctl restart AdGuardHome
ok "AdGuardHome.service enabled and started"

# ---------------------------------------------------------------------------------
log "4 · the box's own DNS now goes through the filter"
install -d -m 0755 /etc/systemd/resolved.conf.d
cat >/etc/systemd/resolved.conf.d/00-hermina.conf <<EOF
[Resolve]
# 53 belongs to AdGuard Home. systemd-resolved keeps running as a client of it.
DNSStubListener=no
DNS=127.0.0.1
FallbackDNS=$MESH_IP
EOF
systemctl restart systemd-resolved || true
ln -sf /run/systemd/resolve/resolv.conf /etc/resolv.conf
if grep -q '^nameserver 127.0.0.1' /etc/resolv.conf; then
    ok "/etc/resolv.conf points at the filter"
else
    # systemd-resolved can lose this argument with per-link DNS from DHCP. The box still
    # has to resolve, so write the file directly; nothing else on this machine manages it.
    printf 'nameserver 127.0.0.1\nnameserver %s\nsearch lan\n' "$MESH_IP" >/etc/resolv.conf
    ok "/etc/resolv.conf written directly (resolved's per-link DNS won)"
fi
sleep 2
if getent hosts example.com >/dev/null; then
    ok "the box resolves its own names through AdGuard Home"
else
    die "the box cannot resolve; check: journalctl -u AdGuardHome -n 50"
fi

# ---------------------------------------------------------------------------------
log "5 · tailnet (private access, exit node, subnet router)"
if [ -n "$SKIP_TAILSCALE" ]; then
    ok "skipped (SKIP_TAILSCALE set)"
else
    if ! command -v tailscale >/dev/null; then
        curl -fsSL https://tailscale.com/install.sh | sh
    fi
    cat >/etc/sysctl.d/99-tailscale.conf <<'EOF'
net.ipv4.ip_forward = 1
net.ipv6.conf.all.forwarding = 1
EOF
    sysctl -q --system
    if tailscale status >/dev/null 2>&1; then
        tailscale up --hostname=hermina --advertise-exit-node --advertise-routes="$LAN_CIDR" \
                     --accept-dns=false --ssh --reset
        ok "on the tailnet: $(tailscale ip -4 2>/dev/null | head -1)"
    else
        printf '   Tailscale is installed but this box is not logged in yet, and logging in\n'
        printf '   needs a browser once. Run this, open the URL it prints, approve, then\n'
        printf '   re-run this installer:\n\n'
        printf '     sudo tailscale up --hostname=hermina --advertise-exit-node \\\n'
        printf '          --advertise-routes=%s --accept-dns=false --ssh\n\n' "$LAN_CIDR"
    fi
fi

# ---------------------------------------------------------------------------------
log "6 · firewall"
[ -f /etc/nftables.conf ] && cp --update=none /etc/nftables.conf "/etc/nftables.conf.before-hermina"
sed "s#^define LAN      = .*#define LAN      = ${LAN_CIDR}#" \
    "$REPO_DIR/hermina-firewall.nft" >/etc/nftables.conf
nft -c -f /etc/nftables.conf || die "the firewall ruleset does not parse; nothing was loaded"
systemctl enable nftables >/dev/null
systemctl restart nftables
if grep -q 'hook input' <<<"$(nft list ruleset)"; then
    ok "firewall loaded (default drop, SSH and DNS open to the LAN and tailnet)"
else
    die "the firewall did not load; run: nft list ruleset"
fi

# ---------------------------------------------------------------------------------
log "7 · waiting for the blocklists, then verifying"
# AdGuard Home downloads its lists in the background right after it starts. Verifying
# before they land would report a working filter as broken, so wait for them, bounded.
for i in $(seq 1 24); do
    rules=$(curl -sS -u "chris:$AGH_PASSWORD" http://127.0.0.1:3000/control/filtering/status 2>/dev/null |
            jq -r '[.filters[]? | select(.enabled) | .rules_count] | add // 0' 2>/dev/null)
    case "${rules:-0}" in
        ''|*[!0-9]*) rules=0 ;;
    esac
    if [ "$rules" -gt 100000 ]; then
        ok "$rules blocking rules loaded after $((i * 10))s"
        break
    fi
    [ "$i" = 24 ] && die "the blocklists did not download in four minutes (got ${rules} rules)"
    sleep 10
done

if [ -x "$REPO_DIR/verify-stack.sh" ]; then
    AGH_PASS="$AGH_PASSWORD" AGH_API=http://127.0.0.1:3000 \
        BOX_IP="$BOX_IP_DHCP" BOX_IP_ALT="$BOX_IP_STATIC" \
        "$REPO_DIR/verify-stack.sh" || die "verification failed; see above"
else
    printf '   verify-stack.sh is missing\n'
fi

# ---------------------------------------------------------------------------------
cat <<EOF

================================================================================
 Two things need you, in an app, and then the house is filtered
================================================================================

1. Google Home app (phone, on the house Wi-Fi):

   a. DHCP reservation, so the mesh always hands this box the same address
      Home -> Wi-Fi -> Network settings -> Advanced networking -> DHCP IP reservations
      -> Add IP reservation -> pick the box (MAC $MAC) -> $BOX_IP_DHCP -> Save

   b. Point the network's DNS at the box
      ... Advanced networking -> DNS -> Custom
      Primary:   $BOX_IP_DHCP
      Secondary: $DNS_SECONDARY
      -> Save

   Both are this box. The secondary is deliberately not a public resolver: if this box were
   down, a public secondary would quietly un-filter the whole house, and Google's devices
   would take it. Two addresses on one box fails loudly instead, and the way back is one
   screen, from the phone, over cellular.
   The mesh is a DNS proxy: every device already asks the mesh, and the mesh will now ask
   this box. Nothing else on the house network has to be touched.

2. Tailscale admin console (login.tailscale.com/admin):

   a. Machines -> hermina -> Edit route settings -> approve $LAN_CIDR
   b. Machines -> hermina -> Edit route settings -> approve the exit node
   c. DNS -> enable HTTPS Certificates

   Then, back on the box:
      sudo $REPO_DIR/tailscale-node.sh cert
      sudo $REPO_DIR/install-privacy-stack.sh          # turns encrypted DNS on

3. Optional, on the phone: tailnet-wide filtered DNS wherever you are
      Tailscale admin -> DNS -> Add nameserver -> Custom -> $(tailscale ip -4 2>/dev/null | head -1 || echo '100.x.y.z')
      (that is this box's tailnet address) and turn on "Override local DNS".
   Note this changes DNS for every device in the tailnet, the Mac included.

AdGuard Home admin UI:  http://$BOX_IP:3000   (user chris)
Password:               $AGH_PASSWORD
                        (the same password is in /root/hermina-adguard-password on the box,
                        readable only by root; change it in the UI whenever you like)
EOF
