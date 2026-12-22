#!/usr/bin/env bash
# render-seed.sh — build the CIDATA seed (user-data + meta-data) for the B100 install.
#
#   ./render-seed.sh                       # defaults: hermina / chriscoon
#   ./render-seed.sh --hostname b100 --username chris
#   ./render-seed.sh --password 'chosen one' --force
#
# Writes into install/seed/, which is gitignored: it holds a password hash and the
# public key, and a hash of a live password does not belong in a public repository.
# The plaintext password is printed once, here, and nowhere else. Put it in the
# password manager before closing the terminal.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOSTNAME_="hermina"          # Chris named the box Hermina on 2026-12-21
USERNAME_="chriscoon"
KEY="$HOME/.ssh/hermes_b100_ed25519"
OUT="$HERE/seed"
PASSWORD=""
FORCE=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --hostname) HOSTNAME_="$2"; shift 2 ;;
    --username) USERNAME_="$2"; shift 2 ;;
    --key)      KEY="$2"; shift 2 ;;
    --out)      OUT="$2"; shift 2 ;;
    --password) PASSWORD="$2"; shift 2 ;;
    --force)    FORCE=1; shift ;;
    -h|--help)  sed -n '2,12p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

if [[ -e "$OUT/user-data" && $FORCE -eq 0 ]]; then
  echo "refusing: $OUT/user-data exists." >&2
  echo "Re-rendering would replace a password hash whose plaintext was printed once." >&2
  echo "Pass --force only if you are sure the old one is not needed." >&2
  exit 2
fi

# The key is what gets us in. Generate it here rather than asking, and never
# overwrite an existing one: its public half is about to be baked into an installer.
if [[ ! -f "$KEY" ]]; then
  echo "no key at $KEY — generating an ed25519 pair for the box"
  mkdir -p "$(dirname "$KEY")"
  ssh-keygen -q -t ed25519 -N '' -C "hermes-b100-$(date +%Y%m%d)" -f "$KEY"
fi
PUBKEY="$(cat "$KEY.pub")"

if [[ -z "$PASSWORD" ]]; then
  PASSWORD="$(python3 "$HERE/password-hash.py" --generate)"
fi
HASH="$(python3 "$HERE/password-hash.py" "$PASSWORD")"

mkdir -p "$OUT"
python3 - "$HERE" "$OUT" "$HOSTNAME_" "$USERNAME_" "$HASH" "$PUBKEY" <<'PY'
import sys, pathlib
here, out, host, user, pw_hash, pubkey = sys.argv[1:7]
for name in ("user-data", "meta-data"):
    src = pathlib.Path(here, f"{name}.tmpl").read_text()
    for token, value in (("@@HOSTNAME@@", host), ("@@USERNAME@@", user),
                         ("@@PASSWORD_HASH@@", pw_hash), ("@@SSH_PUBKEY@@", pubkey)):
        src = src.replace(token, value)
    if "@@" in src:
        sys.exit(f"error: unsubstituted placeholder left in {name}")
    pathlib.Path(out, name).write_text(src)
PY
touch "$OUT/meta-data"   # must exist even when empty; NoCloud checks for it

# Validate before it goes anywhere near a stick: a seed with a typo is an
# installation that stops and waits on a machine with no keyboard.
python3 - "$OUT/user-data" <<'PY'
import sys, yaml
doc = yaml.safe_load(open(sys.argv[1]))
ai = doc.get("autoinstall")
assert isinstance(ai, dict), "no top-level autoinstall mapping"
assert ai.get("version") == 1, "version must be 1"
ident = ai.get("identity", {})
for key in ("hostname", "username", "password"):
    assert ident.get(key), f"identity.{key} missing"
assert ident["password"].startswith("$6$"), "password is not a SHA-512 crypt hash"
ssh = ai.get("ssh", {})
assert ssh.get("install-server") is True, "ssh.install-server must be true"
assert ssh.get("allow-pw") is False, "ssh.allow-pw should be false: key-only access"
assert ssh.get("authorized-keys"), "ssh.authorized-keys is empty: nothing could log in"
assert "openssh-server" in ai.get("packages", []), "openssh-server not in packages"

# The wipe is the part a silent edit would break, and the failure would be
# invisible until someone looked at the old disk. Check it here instead.
st = ai.get("storage") or {}
assert "layout" not in st, (
    "storage.layout is set: layouts take no wipe setting, so the disk would only "
    "be repartitioned and the old file contents would survive in the gaps")
cfg = st.get("config") or []
disks = [a for a in cfg if a.get("type") == "disk"]
assert len(disks) == 1, f"expected exactly one disk action, found {len(disks)}"
d = disks[0]
assert d.get("wipe") == "zero", (
    f"disk wipe is {d.get('wipe')!r}; only 'zero' overwrites every sector, "
    "and superblock wipes leave file contents recoverable")
assert d.get("preserve") is not True, "preserve is set: the disk would be reused"
m = d.get("match") or {}
assert m.get("size") == "largest", "disk match does not pin the largest disk"
assert m.get("ssd") is True, "disk match does not exclude rotating media"

# Subiquity refuses an install whose config has no bootloader partition, and its check
# wants this key on a partition, not flag: boot. Measured on the B100 2026-12-22: the
# install stopped at subiquity/Filesystem/apply_autoinstall_config with an ESP that was
# fat32, flagged boot and mounted at /boot/efi, because grub_device was missing.
parts = [a for a in cfg if a.get("type") == "partition"]
grub_parts = [a for a in parts if a.get("grub_device") is True]
assert len(grub_parts) == 1, (
    f"expected exactly one partition with grub_device: true, found {len(grub_parts)}. "
    "Without it subiquity fails with 'autoinstall config did not create needed "
    "bootloader partition' before it touches the disk")
gid = grub_parts[0].get("id")
gfmts = [a for a in cfg if a.get("type") == "format" and a.get("volume") == gid]
assert gfmts and gfmts[0].get("fstype") == "fat32", f"{gid} has no fat32 format"
gmnts = [a for a in cfg if a.get("type") == "mount" and a.get("device") == gfmts[0].get("id")]
assert any(a.get("path") == "/boot/efi" for a in gmnts), f"{gid} is not mounted at /boot/efi"
print("seed validated: bootloader partition (grub_device: true, fat32, mounted /boot/efi)")
mounts = {a.get("path") for a in cfg if a.get("type") == "mount"}
assert {"/", "/boot/efi"} <= mounts, f"missing mounts: {sorted(mounts)}"

print("seed validated: version, identity, key-only ssh, openssh-server")
print("seed validated: whole-disk wipe (wipe: zero on the largest SSD, no layout)")
PY

# The bare form, for the routes that put the answer file at the root of the
# installation medium, which the disk route does. Subiquity reads it there without
# the cloud-config header, and shipping both means the install does not depend on
# cloud-init's NoCloud data source behaving. It is served over HTTP beside the
# other two, so a Windows box fetches a ready file rather than converting one.
grep -v '^#' "$OUT/user-data" > "$OUT/autoinstall.yaml"
grep -q '^autoinstall:' "$OUT/autoinstall.yaml" || {
  echo "refusing: autoinstall.yaml did not come out with a top-level autoinstall key" >&2
  exit 1
}

echo
echo "seed written to $OUT"
echo "  hostname: $HOSTNAME_   user: $USERNAME_   key: $KEY"
echo
echo "  PASSWORD (printed once, not stored anywhere): $PASSWORD"
echo
echo "Write it down before you close this terminal. It is the console login and"
echo "the sudo password; ssh is key-only by design."
