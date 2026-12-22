#!/usr/bin/env bash
# serve.sh — the network install, for one session. Ctrl-C ends it.
#
#   ./serve.sh                 # proxy-DHCP + TFTP + the answer file over HTTP
#   IFACE=en1 ./serve.sh       # a different interface
#
# Nothing here is permanent: no launchd job, no service, no state beyond the
# generated configs and the log in ./run. When the install is done this script
# stops and the Mac is as it was.
#
# It follows the interface rather than a fixed address. The address is read at
# start, the bootloader config and the answer-file URL are rendered from it, and
# if the address changes while it runs (the Mac joining a different network, for
# instance) the configs are re-rendered and dnsmasq is restarted on the new
# subnet. The HTTP server is bound to every interface, so it does not need
# restarting when the address moves under it.
#
# What it does NOT do: serve the ISO. The kernel command line points the box at
# Canonical's copy, so the Mac never holds 4 GB it does not have. The box
# downloads the image into RAM (it has 16 GB) and installs from that.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ASSETS="$HERE/assets"
SEED="$HERE/../seed"
RUN="$HERE/run"
PORT="${PORT:-8000}"
ISO_URL="${ISO_URL:-http://releases.ubuntu.com/24.04/ubuntu-24.04.5-live-server-amd64.iso}"

step() { printf '\n== %s\n' "$*"; }
die() { echo "refusing: $*" >&2; exit 2; }
log() { printf '%s %s\n' "$(date '+%H:%M:%S')" "$*" | tee -a "$RUN/serve.log"; }

# The interface carrying the default route is the one the box can reach. Asking
# the routing table rather than naming en0 keeps this working when the Mac moves
# between networks, and IFACE= still overrides it.
IFACE="${IFACE:-$(route -n get default 2>/dev/null | awk '/interface:/{print $2}')}"
[[ -n "${IFACE:-}" ]] || die "cannot find the default-route interface; set IFACE=<iface>"

# Address and subnet from the live interface. The network address is computed
# from the netmask rather than assuming a /24, because a mesh hands out whatever
# it likes and a wrong subnet in the proxy-DHCP line is a boot that never comes.
read_ip()  { ipconfig getifaddr "$IFACE" 2>/dev/null || true; }
read_mask() { ifconfig "$IFACE" 2>/dev/null | awk '/inet /{print $4; exit}'; }
net_of() {  # net_of <address> <hex netmask>
  python3 - "$1" "$2" <<'PY'
import ipaddress, sys
addr, mask = sys.argv[1], int(sys.argv[2], 16)
print(ipaddress.IPv4Network(f"{addr}/{ipaddress.IPv4Address(mask)}", strict=False).network_address)
PY
}

step "preflight"
for f in vmlinuz initrd bootx64.efi grubx64.efi unicode.pf2 pxelinux.0 ldlinux.c32; do
  [[ -s "$ASSETS/$f" ]] || die "$ASSETS/$f is missing; run ./fetch-assets.sh first"
done
[[ -s "$SEED/user-data" ]] || die "$SEED/user-data is missing; run ../render-seed.sh first"
grep -q '^autoinstall:' "$SEED/user-data" || die "$SEED/user-data has no autoinstall key"
command -v dnsmasq >/dev/null || die "dnsmasq is not installed (brew install dnsmasq)"
mkdir -p "$RUN" "$ASSETS/grub" "$ASSETS/pxelinux.cfg"

HOST_IP="$(read_ip)"
MASK="$(read_mask)"
[[ -n "$HOST_IP" ]] || die "no IPv4 address on $IFACE; is it joined to the network?"
[[ -n "$MASK" ]] || die "no netmask on $IFACE"
NETWORK="$(net_of "$HOST_IP" "$MASK")"
SEED_URL="http://${HOST_IP}:${PORT}/"
echo "interface $IFACE  address $HOST_IP  netmask $MASK  network $NETWORK"
echo "answer file $SEED_URL (user-data, meta-data)"
echo "image       $ISO_URL"

step "generating configs"
render() {  # render <template> <dest>
  python3 - "$1" "$2" "$ISO_URL" "$SEED_URL" "$HOST_IP" "$IFACE" "$NETWORK" "$ASSETS" <<'PY'
import sys, pathlib
src, dest, iso, seed, ip, iface, net, assets = sys.argv[1:9]
t = pathlib.Path(src).read_text()
for token, value in (("@@ISO_URL@@", iso), ("@@SEED_URL@@", seed), ("@@HOST_IP@@", ip),
                     ("@@IFACE@@", iface), ("@@NETWORK@@", net), ("@@TFTP_ROOT@@", assets)):
    t = t.replace(token, value)
assert "@@" not in t, "unsubstituted placeholder left in " + dest
pathlib.Path(dest).write_text(t)
print(f"  {dest}")
PY
}
render "$HERE/grub.cfg.tmpl" "$ASSETS/grub/grub.cfg"
render "$HERE/pxelinux.cfg.tmpl" "$ASSETS/pxelinux.cfg/default"
render "$HERE/dnsmasq.conf.tmpl" "$RUN/dnsmasq.conf"

step "starting the answer-file server on $SEED_URL"
# Bound to every interface on purpose: the address is allowed to change under it
# (the Mac moving networks), and rebinding would drop the box's transfer.
python3 -m http.server "$PORT" --bind 0.0.0.0 --directory "$SEED" \
  >"$RUN/http.log" 2>&1 &
HTTP_PID=$!
sleep 1
SERVED="$(curl -fsS --max-time 5 "${SEED_URL}user-data" || true)"
if [[ "$SERVED" != *"autoinstall:"* ]]; then
  kill "$HTTP_PID" 2>/dev/null || true
  die "the answer file is not being served; see $RUN/http.log"
fi
echo "  served and checked: ${SEED_URL}user-data"

step "starting proxy-DHCP and TFTP (needs root: port 67)"
# -d, not --keep-in-foreground: on this dnsmasq build (2.93, Homebrew) -k exits
# immediately and silently, because its startup errors go to syslog and nothing
# reads them. -d stays in the foreground and logs to stderr, so the log file is
# the whole story. The redirect is done by this shell as the user, which is what
# we want: the log is ours to read and $RUN is ours to write.
start_dnsmasq() {
  # shellcheck disable=SC2024
  sudo dnsmasq -d -C "$RUN/dnsmasq.conf" >>"$RUN/dnsmasq.log" 2>&1 &
  DNS_PID=$!
}
: >"$RUN/dnsmasq.log"
start_dnsmasq
sleep 2
if ! kill -0 "$DNS_PID" 2>/dev/null; then
  kill "$HTTP_PID" 2>/dev/null || true
  echo "dnsmasq exited immediately; its log:" >&2
  tail -20 "$RUN/dnsmasq.log" >&2
  exit 1
fi
log "serving on $HOST_IP ($IFACE), proxy-DHCP for $NETWORK, TFTP root $ASSETS"

cleanup() {
  echo
  echo "stopping: http server, dnsmasq"
  kill "$HTTP_PID" 2>/dev/null || true
  # -d writes no pid file, so the config path is what identifies this instance.
  sudo pkill -f "dnsmasq -d -C $RUN/dnsmasq.conf" 2>/dev/null || true
  wait "$DNS_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

cat <<NOW

serving. What happens next, and what has to be true for it to work:

  1. the box has to reach the network stack in its firmware. PXE is off by
     default on some mini PCs, and there is no keyboard or monitor here, so if
     it is off no PXEClient request ever arrives.
  2. it has to try the network BEFORE its internal disk. Windows is on that disk
     and its boot entry is intact, so a firmware that boots the disk first never
     gets as far as a network boot. The box's own Windows DHCP does reach this
     Mac (vendor class MSFT 5.0, hostname hoobiegloo), so a box that is powered
     and cabled and still sends no PXEClient is booting the disk, or has network
     boot switched off.
  3. the mesh passing the broadcast is ruled out: those Windows DHCP packets
     arrive here, and client isolation would have hidden them too.

Watch for the box in another terminal:

    tail -f $RUN/dnsmasq.log

A DHCPDISCOVER from its MAC, then a TFTP read of bootx64.efi, means all three
conditions hold and the install is running. Nothing at all means one of them
does not, and the answer is the firmware menu, which needs a keyboard.

If the Mac's address changes, this re-renders and restarts itself; watch for
"address changed" in $RUN/serve.log.
NOW

# Stay alive, and follow the address. This runs in the main shell rather than a
# background subshell so the restarted dnsmasq's pid is the one being watched.
while kill -0 "$DNS_PID" 2>/dev/null; do
  sleep 5
  NOW_IP="$(read_ip)"
  [[ -n "$NOW_IP" ]] || continue
  if [[ "$NOW_IP" != "$HOST_IP" ]]; then
    HOST_IP="$NOW_IP"
    MASK="$(read_mask)"
    [[ -n "$MASK" ]] || continue
    NETWORK="$(net_of "$HOST_IP" "$MASK")"
    SEED_URL="http://${HOST_IP}:${PORT}/"
    log "address changed on $IFACE: now $HOST_IP, network $NETWORK; re-rendering"
    render "$HERE/grub.cfg.tmpl" "$ASSETS/grub/grub.cfg" >/dev/null
    render "$HERE/pxelinux.cfg.tmpl" "$ASSETS/pxelinux.cfg/default" >/dev/null
    render "$HERE/dnsmasq.conf.tmpl" "$RUN/dnsmasq.conf" >/dev/null
    sudo pkill -f "dnsmasq -d -C $RUN/dnsmasq.conf" 2>/dev/null || true
    sleep 1
    start_dnsmasq
    sleep 2
    if kill -0 "$DNS_PID" 2>/dev/null; then
      log "serving on $HOST_IP ($IFACE), proxy-DHCP for $NETWORK"
    else
      log "dnsmasq did not come back after the address change; see $RUN/dnsmasq.log"
      tail -5 "$RUN/dnsmasq.log" >>"$RUN/serve.log" 2>/dev/null || true
    fi
  fi
done
