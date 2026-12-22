#!/usr/bin/env bash
# make-install-stick.sh — stream the Ubuntu Server ISO onto a USB stick, prove the
# bytes landed, and attach the CIDATA seed that makes the install unattended.
#
#   ./make-install-stick.sh --disk /dev/disk4                    # plan, touches nothing
#   sudo ./make-install-stick.sh --disk /dev/disk4 --apply       # write it
#
# The ISO is never stored on this Mac: curl pipes straight into dd, which matters
# because the image is 4.08 GB and the volume only has about 9.7 GiB free. The
# proof is taken off the stick afterwards, not off the stream: the first
# <iso size> bytes are read back and hashed, so what is verified is what landed.
#
# Run it with a stick attached and nothing else external. It refuses anything that
# does not look like a removable disk, and it will not touch an internal one.

set -euo pipefail

RELEASE="${UBUNTU_RELEASE:-24.04}"
BASE_URL="https://releases.ubuntu.com/${RELEASE}"
SUMS_URL="${BASE_URL}/SHA256SUMS"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SEED="$HERE/seed"
DISK=""
APPLY=0
ISO_NAME=""
EXPECT_SHA=""
ISO_SIZE=""

die() { echo "refusing: $*" >&2; exit 2; }
step() { printf '\n== %s\n' "$*"; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --disk) DISK="$2"; shift 2 ;;
    --seed) SEED="$2"; shift 2 ;;
    --apply) APPLY=1; shift ;;
    --dry-run) APPLY=0; shift ;;
    -h|--help) sed -n '2,14p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

# ---- what we are about to write --------------------------------------------
step "release"
SUMS="$(curl -fsSL --max-time 60 "$SUMS_URL")" || die "cannot read $SUMS_URL"
# Newest live-server image in the file. sort -V rather than lexical, so a
# two-digit point release does not sort below a one-digit one.
ISO_NAME="$(printf '%s\n' "$SUMS" | awk '/live-server-amd64\.iso$/ {print $2}' \
            | tr -d '*' | sort -V | tail -1)"
[[ -n "$ISO_NAME" ]] || die "no live-server-amd64.iso listed in $SUMS_URL"
EXPECT_SHA="$(printf '%s\n' "$SUMS" | awk -v n="$ISO_NAME" '$2 == "*" n || $2 == n {print $1}')"
[[ -n "$EXPECT_SHA" ]] || die "no checksum for $ISO_NAME in $SUMS_URL"
ISO_SIZE="$(curl -fsSLI --max-time 60 "$BASE_URL/$ISO_NAME" \
            | tr -d '\r' | awk '/^[Cc]ontent-[Ll]ength:/ {print $2}' | tail -1)"
[[ -n "$ISO_SIZE" ]] || die "cannot read the size of $ISO_NAME"

echo "image:  $ISO_NAME"
echo "sha256: $EXPECT_SHA   (from $SUMS_URL)"
echo "size:   $ISO_SIZE bytes"
echo "url:    $BASE_URL/$ISO_NAME"

# ---- the seed that rides along ---------------------------------------------
step "seed"
[[ -n "$SEED" && -d "$SEED" ]] || die "no seed directory at $SEED"
for f in user-data meta-data; do
  [[ -s "$SEED/$f" || "$f" == "meta-data" ]] || die "seed is missing $f (run render-seed.sh)"
  [[ -f "$SEED/$f" ]] || die "seed is missing $f (run render-seed.sh)"
done
grep -q '^#cloud-config' "$SEED/user-data" || die "seed/user-data has no #cloud-config header"
grep -q '^autoinstall:' "$SEED/user-data" || die "seed/user-data has no top-level autoinstall key"
echo "seed:   $SEED (user-data $(wc -c <"$SEED/user-data" | tr -d ' ') bytes, meta-data present)"

# ---- the target ------------------------------------------------------------
step "target"
[[ -n "$DISK" ]] || die "--disk /dev/diskN is required (see: diskutil list external)"
[[ "$DISK" =~ ^/dev/disk[0-9]+$ ]] || die "target must be a whole disk such as /dev/disk4, not a partition"
[[ -e "$DISK" ]] || die "$DISK does not exist"

INFO="$(diskutil info -plist "$DISK" 2>/dev/null)" || die "diskutil cannot read $DISK"
ext="$(printf '%s' "$INFO" | plutil -extract RemovableMediaOrExternalDevice raw -o - - 2>/dev/null || echo false)"
name="$(printf '%s' "$INFO" | plutil -extract MediaName raw -o - - 2>/dev/null || echo unknown)"
total="$(printf '%s' "$INFO" | plutil -extract TotalSize raw -o - - 2>/dev/null || echo 0)"
[[ "$ext" == "true" ]] || die "$DISK ($name) is not removable or external; refusing to write to it"
[[ "$total" =~ ^[0-9]+$ && "$total" -gt 0 ]] || die "cannot read the size of $DISK"
need=$(( ISO_SIZE + 268435456 ))          # the image, plus 256 MiB for the seed volume
[[ "$total" -ge "$need" ]] || die "$DISK is $total bytes; needs at least $need (image plus seed)"
echo "disk:   $DISK  $name  $total bytes  external/removable"

step "plan"
cat <<PLAN
  1. unmount $DISK
  2. curl $ISO_NAME | dd of=/dev/$(basename "$DISK" | sed 's/^disk/rdisk/') bs=4m
  3. read the first $ISO_SIZE bytes back off the stick and compare with $EXPECT_SHA
  4. add a FAT partition labelled CIDATA in the free space after the image
  5. copy $SEED/user-data and meta-data onto it, then eject
PLAN

if [[ $APPLY -eq 0 ]]; then
  echo
  echo "plan only. re-run with --apply (as root) to write."
  exit 0
fi

[[ "$(id -u)" -eq 0 ]] || die "writing to $DISK needs root: sudo $0 --disk $DISK --apply"

# ---- write -----------------------------------------------------------------
RDISK="/dev/r$(basename "$DISK")"
step "writing (this takes several minutes; dd prints progress below)"
diskutil unmountDisk force "$DISK" >/dev/null 2>&1 || true
curl -fL --retry 3 --retry-delay 5 -o - "$BASE_URL/$ISO_NAME" | dd of="$RDISK" bs=4m
sync

step "verifying the bytes that landed"
blocks=$(( (ISO_SIZE + 1048575) / 1048576 ))
ACTUAL_SHA="$(dd if="$RDISK" bs=1m count="$blocks" 2>/dev/null | head -c "$ISO_SIZE" | shasum -a 256 | awk '{print $1}')"
echo "expected: $EXPECT_SHA"
echo "on stick: $ACTUAL_SHA"
if [[ "$ACTUAL_SHA" != "$EXPECT_SHA" ]]; then
  echo "FAILED: the stick does not match the published checksum. Do not use it." >&2
  exit 1
fi
echo "OK: image verified on the stick"

# ---- attach the seed -------------------------------------------------------
step "seed volume"
diskutil list "$DISK" >/dev/null 2>&1 || true
if ! diskutil addPartition "$DISK" MS-DOS CIDATA 0 >/dev/null 2>&1; then
  cat >&2 <<'FALLBACK'
could not add the CIDATA partition automatically. The image itself is written and
verified, so the stick will still install Ubuntu, but it will stop and ask
questions, and this box has no keyboard.

Two ways forward:
  a) a second, small FAT stick labelled CIDATA holding user-data and meta-data
     from install/seed/ (put both files at its root);
  b) boot with a keyboard and monitor attached and add "autoinstall" to the
     kernel command line at the GRUB prompt, with the same stick inserted.
FALLBACK
  exit 1
fi

CIDATA_DEV="$(diskutil list "$DISK" | awk '/CIDATA/ {print $NF}' | tail -1)"
[[ -n "$CIDATA_DEV" ]] || die "added a partition but cannot find it by label"
diskutil mount "/dev/$CIDATA_DEV" >/dev/null 2>&1 || die "cannot mount /dev/$CIDATA_DEV"
MNT="$(diskutil info "/dev/$CIDATA_DEV" | awk -F': *' '/Mount Point/ {print $2}')"
[[ -n "$MNT" && -d "$MNT" ]] || die "no mount point for /dev/$CIDATA_DEV"

cp "$SEED/user-data" "$SEED/meta-data" "$MNT/"
# Read them back off the stick: the copy is only useful if the installer can read it.
for f in user-data meta-data; do
  cmp -s "$SEED/$f" "$MNT/$f" || die "$f does not read back identical from the stick"
done
echo "seed copied to $CIDATA_DEV ($MNT) and read back identical"
diskutil unmountDisk "$DISK" >/dev/null

step "done"
echo "stick ready: $ISO_NAME, checksum verified, CIDATA seed attached."
echo "Next: plug it into the box, power on, and watch for a DHCP lease to appear."
