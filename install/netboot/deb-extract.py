#!/usr/bin/env python3
"""Pull one file out of a Debian package, without dpkg.

The netboot bootloader is the *signed* shim and grub from Ubuntu's own packages:
firmware with Secure Boot on will refuse an unsigned one. Those live inside .deb
files, and macOS has no dpkg, so this walks the container by hand. A .deb is a
Unix `ar` archive holding `control.tar.*` and `data.tar.*`; both are plain tar,
and Python's tarfile reads them (including zstd, which Ubuntu uses for data).

    ./deb-extract.py --deb URL --member ./usr/lib/shim/shimx64.efi.signed.latest --out bootx64.efi
    ./deb-extract.py --deb URL --list
"""
from __future__ import annotations

import argparse
import io
import pathlib
import subprocess
import sys
import tarfile

AR_MAGIC = b"!<arch>\n"


def fetch(url_or_path: str) -> bytes:
    """A local path, or a URL fetched with curl. Packages are a few MB."""
    if url_or_path.startswith(("http://", "https://")):
        r = subprocess.run(["curl", "-fsSL", "--retry", "3", "--retry-delay", "3",
                            "--max-time", "300", url_or_path], capture_output=True)
        if r.returncode != 0:
            raise RuntimeError(f"curl failed ({r.returncode}) for {url_or_path}")
        return r.stdout
    return pathlib.Path(url_or_path).read_bytes()


def ar_members(blob: bytes) -> dict[str, bytes]:
    """Split an ar archive into {name: bytes}."""
    if not blob.startswith(AR_MAGIC):
        raise RuntimeError("not an ar archive (a .deb should start with !<arch>)")
    out: dict[str, bytes] = {}
    off = len(AR_MAGIC)
    while off + 60 <= len(blob):
        header = blob[off:off + 60]
        if header[58:60] != b"`\n":
            break
        name = header[0:16].decode("ascii", "replace").strip().rstrip("/")
        try:
            size = int(header[48:58].decode("ascii").strip())
        except ValueError as e:
            # A malformed header means the whole archive is suspect, so stop here
            # and say what was in it rather than silently reading a partial list.
            raise RuntimeError(f"malformed ar header at offset {off}: {header!r}") from e
        start = off + 60
        out[name] = blob[start:start + size]
        off = start + size + (size % 2)          # members are padded to even offsets
    return out


def data_tar(members: dict[str, bytes]) -> tarfile.TarFile:
    """The data member, whatever compression the package used."""
    name = next((n for n in members if n.startswith("data.tar")), None)
    if name is None:
        raise RuntimeError(f"no data.tar member; found {sorted(members)}")
    try:
        return tarfile.open(fileobj=io.BytesIO(members[name]), mode="r:*")
    except Exception as e:  # noqa: BLE001 - the message is the point
        raise RuntimeError(f"cannot read {name} ({e}); it may use a compression this "
                           f"Python lacks (zstd needs Python 3.14+)") from e


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--deb", required=True, help="URL or local path to the .deb")
    ap.add_argument("--member", help="path inside the package, e.g. ./usr/share/grub/unicode.pf2")
    ap.add_argument("--out", help="where to write it")
    ap.add_argument("--list", action="store_true", help="list the package's files")
    args = ap.parse_args()

    blob = fetch(args.deb)
    print(f"{len(blob):,} bytes from {args.deb}", file=sys.stderr)
    tar = data_tar(ar_members(blob))

    if args.list:
        for m in tar.getmembers():
            if m.isfile():
                print(f"{m.size:>12,}  {m.name}")
        return 0

    if not args.member or not args.out:
        ap.error("--member and --out are required unless --list is used")

    wanted = args.member.lstrip("./")
    for m in tar.getmembers():
        if m.name.lstrip("./") == wanted and m.isfile():
            src = tar.extractfile(m)
            assert src is not None
            dest = pathlib.Path(args.out)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(src.read())
            print(f"wrote {dest} ({m.size:,} bytes)", file=sys.stderr)
            return 0
    print(f"refusing: {args.member} is not in the package", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
