#!/usr/bin/env bash
# Put the box on the tailnet: private access in, exit node out, and the certificate that
# lets a phone use this box as its encrypted DNS server.
#
# Two subcommands, because one of them needs Chris:
#
#   tailscale-node.sh up     install Tailscale, turn on forwarding, join the tailnet.
#                            Joining prints a URL that has to be opened and approved in a
#                            browser once; after that it is automatic forever.
#   tailscale-node.sh cert   fetch the Let's Encrypt certificate for the machine's ts.net
#                            name (tailscale cert) into /opt/AdGuardHome/tls, and install
#                            the monthly timer that renews it and restarts AdGuard Home.
#
# Both are safe to re-run.
set -euo pipefail

TLS_DIR=/opt/AdGuardHome/tls
HOSTNAME_TS="${HOSTNAME_TS:-hermina}"
LAN_ROUTES="${LAN_ROUTES:-192.168.86.0/24}"

log() { printf '%s\n' "== $*"; }
die() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || die "run me as root (sudo $0 $*)"

ts_fqdn() {
    tailscale status --json 2>/dev/null |
        python3 -c 'import json,sys; d=json.load(sys.stdin); print((d.get("Self") or {}).get("DNSName","").rstrip("."))'
}

cmd_up() {
    if ! command -v tailscale >/dev/null; then
        log "installing Tailscale from tailscale.com/install.sh"
        curl -fsSL https://tailscale.com/install.sh | sh
    fi

    # A subnet router and an exit node both forward packets, so the kernel has to allow it.
    cat >/etc/sysctl.d/99-tailscale.conf <<'EOF'
net.ipv4.ip_forward = 1
net.ipv6.conf.all.forwarding = 1
EOF
    sysctl -q --system
    log "ip forwarding: $(sysctl -n net.ipv4.ip_forward) (must be 1)"

    # Optional, and Tailscale's own recommendation for a subnet router or exit node:
    # UDP throughput through the tunnel improves a lot with GRO forwarding on the LAN
    # interface (tailscale.com/blog/quic-udp-throughput, kernel 6.2+ and Tailscale 1.54+).
    # It is off by default here because it is a throughput tweak, not a correctness one,
    # and it has to be re-applied on every boot to stay. To turn it on:
    #   ethtool -K "$(ip route show default | awk '{print $5; exit}')" rx-udp-gro-forwarding on rx-gro-list off
    # and wrap it in a small systemd unit (After=network-online.target) so it survives a
    # reboot, which is the only reason it is not a one-liner here.

    # --accept-dns=false on purpose. If this box accepted the tailnet's DNS and the tailnet
    # also pointed at this box, every query it made would come back to itself. It resolves
    # through its own AdGuard Home instead, which is set up by install-privacy-stack.sh.
    log "joining the tailnet as $HOSTNAME_TS (advertising exit node + $LAN_ROUTES)"
    tailscale up --hostname="$HOSTNAME_TS" \
                 --advertise-exit-node \
                 --advertise-routes="$LAN_ROUTES" \
                 --accept-dns=false \
                 --ssh \
                 --reset
    tailscale status | head -5
    cat <<EOF

Still to do in the Tailscale admin console (browser, once):
  1. Machines -> hermina -> ... -> Edit route settings -> approve $LAN_ROUTES
  2. Machines -> hermina -> ... -> Edit route settings -> approve the exit node
  3. DNS page -> enable "HTTPS Certificates" (needed by: $0 cert)
EOF
}

cmd_cert() {
    command -v tailscale >/dev/null || die "tailscale is not installed; run: $0 up"
    local fqdn
    fqdn="$(ts_fqdn)"
    [ -n "$fqdn" ] || die "tailscale is not logged in yet (run: $0 up, then approve in the browser)"

    mkdir -p "$TLS_DIR"
    # --min-validity 720h: ask for at least 30 days left, so a renewal that fails once is
    # still not an outage. Tailscale's certificates are 90 days and do NOT renew themselves.
    log "requesting a certificate for $fqdn"
    tailscale cert --min-validity 720h \
        --cert-file "$TLS_DIR/$fqdn.crt" \
        --key-file "$TLS_DIR/$fqdn.key" "$fqdn"
    chmod 600 "$TLS_DIR/$fqdn.key"
    openssl x509 -in "$TLS_DIR/$fqdn.crt" -noout -subject -enddate

    log "installing the monthly renewal timer"
    cat >/etc/systemd/system/hermina-tls-renew.service <<EOF
[Unit]
Description=Renew Hermina's tailscale certificate and restart AdGuard Home
After=network-online.target tailscaled.service

[Service]
Type=oneshot
ExecStart=/usr/bin/env bash -c 'set -e; \\
  fqdn=\$(tailscale status --json | python3 -c "import json,sys; print(json.load(sys.stdin)[\\"Self\\"][\\"DNSName\\"].rstrip(\\".\\"))"); \\
  tailscale cert --min-validity 720h --cert-file $TLS_DIR/\$fqdn.crt --key-file $TLS_DIR/\$fqdn.key \$fqdn; \\
  chmod 600 $TLS_DIR/\$fqdn.key; \\
  systemctl restart AdGuardHome'
EOF
    cat >/etc/systemd/system/hermina-tls-renew.timer <<'EOF'
[Unit]
Description=Renew Hermina's tailscale certificate monthly

[Timer]
OnCalendar=monthly
RandomizedDelaySec=1h
Persistent=true

[Install]
WantedBy=timers.target
EOF
    systemctl daemon-reload
    systemctl enable --now hermina-tls-renew.timer
    systemctl list-timers hermina-tls-renew.timer --no-pager | head -3
    log "certificate in place: $TLS_DIR/$fqdn.crt"
    printf 'Now point AdGuard Home at it (install-privacy-stack.sh does this itself):\n'
    printf '  tls.certificate_path  %s/%s.crt\n  tls.private_key_path  %s/%s.key\n  tls.server_name       %s\n' \
        "$TLS_DIR" "$fqdn" "$TLS_DIR" "$fqdn" "$fqdn"
}

case "${1:-}" in
    up)   cmd_up ;;
    cert) cmd_cert ;;
    *)    echo "usage: $0 {up|cert}" >&2; exit 2 ;;
esac
