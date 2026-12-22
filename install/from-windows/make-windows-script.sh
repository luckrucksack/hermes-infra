#!/usr/bin/env bash
# make-windows-script.sh — produce the paste-once PowerShell script.
#
#   ./make-windows-script.sh
#
# The template holds the whole procedure; the two answer-file pieces are injected
# from the rendered seed, so the script that gets pasted carries the password hash
# and the public key and needs nothing from this Mac at run time. That is also why
# the output lands in install/seed/ next to the seed: it holds a credential, and
# that directory is gitignored.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SEED="$HERE/../seed"
OUT="${1:-$SEED/install-from-windows.ps1}"

[[ -s "$SEED/user-data" ]] || { echo "refusing: $SEED/user-data is missing; run ../render-seed.sh first" >&2; exit 2; }
[[ -f "$SEED/meta-data" ]] || { echo "refusing: $SEED/meta-data is missing; run ../render-seed.sh first" >&2; exit 2; }
grep -q '^autoinstall:' "$SEED/user-data" || { echo "refusing: the seed has no autoinstall key" >&2; exit 2; }

mkdir -p "$(dirname "$OUT")"
python3 - "$HERE/install-from-windows.ps1.tmpl" "$OUT" "$SEED/user-data" "$SEED/meta-data" <<'PY'
import pathlib, sys

tmpl, out, ud_path, md_path = sys.argv[1:5]
text = pathlib.Path(tmpl).read_text()
parts = {"user-data": pathlib.Path(ud_path).read_text().rstrip("\n"),
         "meta-data": pathlib.Path(md_path).read_text().rstrip("\n")}

for name, body in parts.items():
    # A single-quoted here-string ends at the first line that starts with '@, and
    # PowerShell would then treat the rest as code. Refuse rather than emit that.
    for line in body.splitlines():
        if line.startswith("'@"):
            sys.exit(f"refusing: {name} has a line starting with '@ which would end the here-string early")

text = text.replace("@@SEED_USER_DATA@@", parts["user-data"])
text = text.replace("@@SEED_META_DATA@@", parts["meta-data"])
if "@@" in text:
    sys.exit("refusing: a placeholder was left unsubstituted")
pathlib.Path(out).write_text(text)
print(f"wrote {out} ({len(text)} bytes)")
PY

# The script is worthless if the seed did not actually make it in, so check the
# two things that matter rather than trusting the substitution.
# shellcheck disable=SC2016  # single quotes on purpose: \$6\$ is a literal to match
grep -q 'password: "\$6\$' "$OUT" || { echo "refusing: the password hash is not in the generated script" >&2; exit 1; }
grep -q 'ssh-ed25519 ' "$OUT" || { echo "refusing: the public key is not in the generated script" >&2; exit 1; }
grep -q '^autoinstall:' "$OUT" || { echo "refusing: no autoinstall key in the generated script" >&2; exit 1; }
echo "checked: hash, public key and autoinstall key are all present"
echo
echo "Paste the whole file into an Administrator PowerShell window on the box:"
echo "  $(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")"
