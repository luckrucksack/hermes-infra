#!/usr/bin/env bash
# make-windows-batch.sh — produce the cmd.exe version of the Windows prep.
#
#   ./make-windows-batch.sh
#
# Unlike the PowerShell version, this one does not embed the answer file: a .bat
# cannot carry YAML without turning into an echo-quoting minefield, and the seed
# is already being served over HTTP by ../netboot/serve.sh. So it downloads the
# three answer files at run time, and this script's only job is to bake in the
# address to fetch them from.
#
# The output goes into install/seed/ because that directory is what the HTTP
# server serves: the box fetches the .bat from the same URL it fetches the answer
# file from, so there is one address to know and nothing to copy by hand.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SEED="$HERE/../seed"
OUT="${1:-$SEED/install-from-windows.bat}"

# The same interface the netboot server follows: whichever one carries the
# default route, so this keeps working when the Mac moves networks.
IFACE="${IFACE:-$(route -n get default 2>/dev/null | awk '/interface:/{print $2}')}"
[[ -n "${IFACE:-}" ]] || { echo "refusing: cannot find the default-route interface; set IFACE=" >&2; exit 2; }
HOST_IP="$(ipconfig getifaddr "$IFACE" || true)"
[[ -n "$HOST_IP" ]] || { echo "refusing: no IPv4 address on $IFACE" >&2; exit 2; }

for f in user-data meta-data autoinstall.yaml; do
  [[ -s "$SEED/$f" ]] || { echo "refusing: $SEED/$f is missing; run ../render-seed.sh first" >&2; exit 2; }
done

python3 - "$HERE/install-from-windows.bat.tmpl" "$OUT" \
  "http://${HOST_IP}:${PORT:-8000}/" \
  "${ISO_URL:-http://releases.ubuntu.com/24.04/ubuntu-24.04.5-live-server-amd64.iso}" <<'PY'
import pathlib, sys
tmpl, out, seed_url, iso_url = sys.argv[1:5]
text = pathlib.Path(tmpl).read_text()
text = text.replace("@@SEED_URL@@", seed_url).replace("@@ISO_URL@@", iso_url)
if "@@" in text:
    sys.exit("refusing: a placeholder was left unsubstituted")
# A .bat has to survive being run by cmd.exe, which is line-based: LF-only files
# mostly work but CRLF is what it expects, and a stray CR in a quoted path is a
# confusing failure. Write it the way cmd wants it.
pathlib.Path(out).write_bytes(text.replace("\n", "\r\n").encode())
print(f"wrote {out} ({len(text)} bytes, CRLF line endings)")
PY

# The same for the PowerShell bootstrap, which exists because the machine's own
# PowerShell cannot start. Both cmd-side files are served, so the box can fetch
# whichever it needs from the one address it already knows.
BOOTSTRAP="${BOOTSTRAP_OUT:-$SEED/bootstrap-pwsh7.cmd}"
python3 - "$HERE/bootstrap-pwsh7.cmd.tmpl" "$BOOTSTRAP" "http://${HOST_IP}:${PORT:-8000}/" <<'PY'
import pathlib, sys
tmpl, out, seed_url = sys.argv[1:4]
text = pathlib.Path(tmpl).read_text().replace("@@SEED_URL@@", seed_url)
if "@@" in text:
    sys.exit("refusing: a placeholder was left unsubstituted")
pathlib.Path(out).write_bytes(text.replace("\n", "\r\n").encode())
print(f"wrote {out} ({len(text)} bytes, CRLF line endings)")
PY

grep -q 'SEEDURL=http://' "$OUT" || { echo "refusing: the seed URL is not in the generated file" >&2; exit 1; }
grep -q 'SEEDURL=http://' "$BOOTSTRAP" || { echo "refusing: the seed URL is not in the bootstrap" >&2; exit 1; }
echo "checked: seed URL and image URL are baked in"
echo
echo "On the box, one line in an Administrator command prompt, either:"
printf '  curl.exe -o C:\\inst.bat %sinstall-from-windows.bat && C:\\inst.bat\n' "http://${HOST_IP}:${PORT:-8000}/"
printf '  curl.exe -o C:\\boot.cmd %sbootstrap-pwsh7.cmd && C:\\boot.cmd\n' "http://${HOST_IP}:${PORT:-8000}/"
