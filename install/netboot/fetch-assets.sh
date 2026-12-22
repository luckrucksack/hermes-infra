#!/usr/bin/env bash
# fetch-assets.sh — everything the network boot needs, on this Mac, with no stick.
#
#   ./fetch-assets.sh
#
# Five small files come from Ubuntu's own packages, so they are the *signed* shim
# and grub: a box with Secure Boot on refuses an unsigned bootloader. Two more,
# the kernel and its RAM disk, are pulled out of the live-server ISO by HTTP range
# request rather than by downloading all 4.08 GB of it. See iso-range-fetch.py.
#
# The ISO itself is not fetched at all: the kernel command line points the box at
# Canonical's copy, which is the documented arrangement and costs this Mac 4 GB of
# disk it does not have.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ASSETS="$HERE/assets"
ISO_URL="${ISO_URL:-https://releases.ubuntu.com/24.04/ubuntu-24.04.5-live-server-amd64.iso}"
POOL=http://archive.ubuntu.com/ubuntu/pool/main

SHIM="$POOL/s/shim-signed/shim-signed_1.58+15.8-0ubuntu1_amd64.deb"
GRUB_EFI="$POOL/g/grub2-signed/grub-efi-amd64-signed_1.202+2.12-1ubuntu7_amd64.deb"
GRUB_COMMON="$POOL/g/grub2/grub-common_2.12-1ubuntu7_amd64.deb"
SYSLINUX="$POOL/s/syslinux/syslinux-common_6.04~git20190206.bf6db5b4+dfsg1-3ubuntu3_all.deb"
PXELINUX="$POOL/s/syslinux/pxelinux_6.04~git20190206.bf6db5b4+dfsg1-3ubuntu3_all.deb"

step() { printf '\n== %s\n' "$*"; }
# Re-running must be free: a present asset is left alone, and the checks at the
# end are what decide whether it is usable. Without this a second run would pull
# the 90 MB kernel and RAM disk again for nothing.
want() { [[ -s "$ASSETS/$1" ]] || return 0; echo "  have $1, skipping fetch"; return 1; }

mkdir -p "$ASSETS/grub" "$ASSETS/pxelinux.cfg"

step "signed UEFI bootloader (shim, then grub)"
want bootx64.efi || python3 "$HERE/deb-extract.py" --deb "$SHIM" \
  --member ./usr/lib/shim/shimx64.efi.signed.latest --out "$ASSETS/bootx64.efi"
want grubx64.efi || python3 "$HERE/deb-extract.py" --deb "$GRUB_EFI" \
  --member ./usr/lib/grub/x86_64-efi-signed/grubnetx64.efi.signed --out "$ASSETS/grubx64.efi"
want unicode.pf2 || python3 "$HERE/deb-extract.py" --deb "$GRUB_COMMON" \
  --member ./usr/share/grub/unicode.pf2 --out "$ASSETS/unicode.pf2"

step "legacy BIOS bootloader (only used if the firmware is in CSM mode)"
# pxelinux.0 and its module come from two different packages; the module is in
# syslinux-common, the loader itself in pxelinux.
want pxelinux.0 || python3 "$HERE/deb-extract.py" --deb "$PXELINUX" \
  --member ./usr/lib/PXELINUX/pxelinux.0 --out "$ASSETS/pxelinux.0"
want ldlinux.c32 || python3 "$HERE/deb-extract.py" --deb "$SYSLINUX" \
  --member ./usr/lib/syslinux/modules/bios/ldlinux.c32 --out "$ASSETS/ldlinux.c32"

step "kernel and RAM disk, out of the ISO by range request"
if want vmlinuz && want initrd; then
  python3 "$HERE/iso-range-fetch.py" --iso-url "$ISO_URL" --out "$ASSETS" casper/vmlinuz casper/initrd
fi

step "checking the pieces are the right kind of file"
fail=0
check() {  # check <file> <python expression over the first bytes> <description>
  python3 - "$ASSETS/$1" "$2" "$3" <<'PY' || fail=1
import pathlib, sys
path, expr, what = sys.argv[1], sys.argv[2], sys.argv[3]
b = pathlib.Path(path).read_bytes()[:8192]
ok = eval(expr, {"b": b})
print(f"  {'ok  ' if ok else 'FAIL'} {pathlib.Path(path).name}: {what}")
sys.exit(0 if ok else 1)
PY
}
check bootx64.efi   "b[:2] == b'MZ'"                    "PE executable (shim)"
check grubx64.efi   "b[:2] == b'MZ'"                    "PE executable (grub)"
check unicode.pf2   "b[:4] == b'FILE'"                  "grub font container"
check vmlinuz       "b[0x202:0x206] == b'HdrS'"         "Linux bzImage"
# The initrd for this installer is an uncompressed cpio archive ("070701"), not a
# compressed one; its md5 already matched the ISO's own md5sum.txt, which is the
# real check. The magic here only catches a wrong file or a truncated fetch.
check initrd        "b[:6] == b'070701' or b[:2] in (b'\x1f\x8b', b'\x28\xb5') or b[:6] == b'\xfd7zXZ\x00'" "cpio RAM disk"
check pxelinux.0    "len(b) > 0"                        "pxelinux"
check ldlinux.c32   "len(b) > 0"                        "syslinux module"

step "what is on disk now"
python3 - "$ASSETS" <<'PY'
import pathlib, sys
for f in sorted(pathlib.Path(sys.argv[1]).iterdir()):
    if f.is_file():
        print(f"  {f.name:<16} {f.stat().st_size / 1048576:6.1f} MB")
PY
echo
echo "assets: $ASSETS"
if [ "$fail" -ne 0 ]; then
  echo "at least one asset failed its check; do not serve this" >&2
  exit 1
fi
echo "next: ./serve.sh   (then power-cycle the box and watch the log)"
