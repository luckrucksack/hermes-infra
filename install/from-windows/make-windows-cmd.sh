#!/usr/bin/env bash
# make-windows-cmd.sh — produce the cmd.exe-side artifact: the PowerShell bootstrap.
#
#   ./make-windows-cmd.sh
#
# The machine's own PowerShell cannot start ("The type initializer for
# System.Net.ServicePointManager threw an exception"), so the route to a working
# PowerShell is a portable copy fetched from GitHub and unpacked with tar.exe, which
# ships with Windows 10 and later and needs no PowerShell to run. This bakes in the
# address the bootstrap fetches the installer from, so the box has one address to know.
#
# The cmd.exe-only variant of the installer (install-from-windows.bat) was retired on
# 2026-12-22. It existed because the box's PowerShell could not start, which is exactly
# what this bootstrap solves and what it has now proved on that machine; keeping a
# second, never-run copy of an intricate boot sequence meant every fix had to be made
# twice, and the last fix would have left it installing a boot arrangement already
# measured dead there. It is in git history if it is ever wanted back.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SEED="$HERE/../seed"

# The same interface the netboot server follows: whichever one carries the default
# route, so this keeps working when the Mac moves networks.
IFACE="${IFACE:-$(route -n get default 2>/dev/null | awk '/interface:/{print $2}')}"
[[ -n "${IFACE:-}" ]] || { echo "refusing: cannot find the default-route interface; set IFACE=" >&2; exit 2; }
HOST_IP="$(ipconfig getifaddr "$IFACE" || true)"
[[ -n "$HOST_IP" ]] || { echo "refusing: no IPv4 address on $IFACE" >&2; exit 2; }
SEED_URL="http://${HOST_IP}:${PORT:-8000}/"

for f in user-data meta-data autoinstall.yaml install-from-windows.ps1; do
  [[ -s "$SEED/$f" ]] || { echo "refusing: $SEED/$f is missing; run ../render-seed.sh and ./make-windows-script.sh first" >&2; exit 2; }
done

BOOTSTRAP="${BOOTSTRAP_OUT:-$SEED/bootstrap-pwsh7.cmd}"
python3 - "$HERE/bootstrap-pwsh7.cmd.tmpl" "$BOOTSTRAP" "$SEED_URL" <<'PY'
import pathlib, sys
tmpl, out, seed_url = sys.argv[1:4]
text = pathlib.Path(tmpl).read_text().replace("@@SEED_URL@@", seed_url)
if "@@" in text:
    sys.exit("refusing: a placeholder was left unsubstituted")
# cmd.exe is line-based: it mostly tolerates LF-only files, but CRLF is what it
# expects and a stray CR inside a quoted path is a confusing failure.
pathlib.Path(out).write_bytes(text.replace("\n", "\r\n").encode())
print(f"wrote {out} ({len(text)} bytes, CRLF line endings)")
PY

grep -q 'SEEDURL=http://' "$BOOTSTRAP" || { echo "refusing: the seed URL is not in the bootstrap" >&2; exit 1; }
echo "checked: the seed URL is baked in"
echo
echo "On the box, one line in an Administrator command prompt:"
printf '  curl.exe -o C:\\boot.cmd %sbootstrap-pwsh7.cmd && C:\\boot.cmd\n' "$SEED_URL"
