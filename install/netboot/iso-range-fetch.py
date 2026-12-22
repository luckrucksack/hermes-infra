#!/usr/bin/env python3
"""Fetch named files out of a remote ISO by HTTP range requests.

Why: network booting the Ubuntu server installer needs two files from inside the
live-server ISO, `casper/vmlinuz` and `casper/initrd`, about 100 MB together. The
ISO is 4.08 GB, and this Mac has ~10 GiB free, so downloading it to copy two files
out of it costs 40 times the payload and puts the disk guard's panic line within
reach. An ISO9660 filesystem is a directory tree of byte ranges, so the files can
be pulled directly.

Integrity: Ubuntu's ISOs ship a `md5sum.txt` at their root listing the checksum of
every file. It is fetched first and each extracted file is verified against it, so
the result is checked against the image's own record rather than against a
successful download.

    ./iso-range-fetch.py --iso-url URL --out DIR casper/vmlinuz casper/initrd
    ./iso-range-fetch.py --iso-url URL --list          # print the file table
"""
from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import subprocess
import sys

SECTOR = 2048
PVD_OFFSET = 16 * SECTOR


def fetch(url: str, start: int | None = None, end: int | None = None,
          timeout: int = 120) -> bytes:
    """One HTTP range request. Small pieces only, so the whole reply fits in memory."""
    cmd = ["curl", "-fsSL", "--retry", "4", "--retry-delay", "3",
           "--max-time", str(timeout)]
    if start is not None:
        cmd += ["-r", f"{start}-{end if end is not None else ''}"]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"curl failed ({r.returncode}) for {url} range={start}-{end}: "
                           f"{r.stderr.decode(errors='replace').strip()[:200]}")
    return r.stdout


def stream_to(url: str, start: int, length: int, out_path: pathlib.Path) -> str:
    """Stream a byte range to a file, returning its md5 without holding it in memory."""
    cmd = ["curl", "-fsSL", "--retry", "4", "--retry-delay", "3", "--max-time", "1800",
           "-r", f"{start}-{start + length - 1}", url]
    md5 = hashlib.md5()
    with out_path.open("wb") as fh:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert p.stdout is not None
        got = 0
        while True:
            chunk = p.stdout.read(1 << 20)
            if not chunk:
                break
            got += len(chunk)
            md5.update(chunk)
            fh.write(chunk)
        err = p.stderr.read().decode(errors="replace") if p.stderr else ""
        rc = p.wait()
    if rc != 0:
        raise RuntimeError(f"curl failed ({rc}) streaming {out_path.name}: {err.strip()[:200]}")
    if got != length:
        raise RuntimeError(f"{out_path.name}: got {got} bytes, expected {length}")
    return md5.hexdigest()


def parse_record(buf: bytes, off: int) -> dict | None:
    """One ISO9660 directory record, or None at the end of the directory."""
    length = buf[off]
    if length == 0:
        return None
    rec = buf[off:off + length]
    name_len = rec[32]
    raw_name = rec[33:33 + name_len]
    # Rock Ridge names arrive as the plain name; ISO names carry a ";1" version.
    name = raw_name.decode("ascii", "replace")
    multi = bool(rec[25] & 0x80)
    # ISO9660 names are uppercase with a ";1" version; the paths people type are
    # lowercase. Normalise here so the caller can ask for "casper/vmlinuz".
    name = re.sub(r";\d+$", "", name).rstrip(".").lower()
    return {
        "name": name,
        "lba": int.from_bytes(rec[2:6], "little"),
        "size": int.from_bytes(rec[10:14], "little"),
        "is_dir": bool(rec[25] & 0x02),
        "multi_extent": multi,
    }


def read_dir(url: str, lba: int, size: int) -> list[dict]:
    """Read one directory extent and return its entries."""
    data = fetch(url, lba * SECTOR, lba * SECTOR + size - 1)
    out, off = [], 0
    while off < len(data):
        rec = parse_record(data, off)
        if rec is None:
            off += 1                      # records never straddle a sector boundary
            continue
        off += data[off]
        if rec["name"] not in (".", "..") and rec["name"]:
            out.append(rec)
    return out


def walk(url: str, want: list[str]) -> dict[str, dict]:
    """Resolve each wanted path to its extent, descending only into the directories
    that prefix a wanted path. The whole ISO is not walked: a few directory reads
    are enough, and each is one small range request."""
    root = parse_record(fetch(url, PVD_OFFSET, PVD_OFFSET + SECTOR - 1), 156)
    assert root and root["is_dir"], "no root directory record in the primary volume descriptor"

    targets = {w.lstrip("./") for w in want}
    found: dict[str, dict] = {}
    queue: list[tuple[str, int, int]] = [("", root["lba"], root["size"])]
    while queue:
        prefix, lba, size = queue.pop(0)
        for entry in read_dir(url, lba, size):
            path = f"{prefix}{entry['name']}"
            if entry["is_dir"]:
                if any(t.startswith(path + "/") for t in targets):
                    queue.append((path + "/", entry["lba"], entry["size"]))
            elif path in targets:
                found[path] = entry
    return found


def parse_md5sum(text: str) -> dict[str, str]:
    table = {}
    for line in text.splitlines():
        m = re.match(r"^([0-9a-f]{32})\s+\*?(.+)$", line.strip())
        if m:
            table[m.group(2).strip()] = m.group(1)
    return table


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--iso-url", required=True)
    ap.add_argument("--out", default=".")
    ap.add_argument("--list", action="store_true", help="print the file table and exit")
    ap.add_argument("paths", nargs="*", help="paths inside the ISO, e.g. casper/vmlinuz")
    args = ap.parse_args()

    if args.list:
        root = parse_record(fetch(args.iso_url, PVD_OFFSET, PVD_OFFSET + SECTOR - 1), 156)
        assert root
        for entry in read_dir(args.iso_url, root["lba"], root["size"]):
            print(f"{'dir ' if entry['is_dir'] else 'file'} {entry['name']:<40} "
                  f"{entry['size']:>12} bytes")
        return 0

    if not args.paths:
        ap.error("name at least one path, or use --list")

    print(f"reading the directory tree of {args.iso_url}")
    # md5sum.txt is fetched alongside them: it is the ISO's own record of every
    # file it contains, so the extracted bytes get checked against the image
    # rather than against a download that merely finished.
    entries = walk(args.iso_url, args.paths + ["md5sum.txt"])
    missing = [p for p in args.paths if p.lstrip("./") not in entries]
    if missing:
        print(f"refusing: not found in the ISO: {missing}", file=sys.stderr)
        return 2

    sums: dict[str, str] = {}
    md5_entry = entries.get("md5sum.txt")
    if md5_entry:
        blob = fetch(args.iso_url, md5_entry["lba"] * SECTOR,
                     md5_entry["lba"] * SECTOR + md5_entry["size"] - 1)
        sums = parse_md5sum(blob.decode(errors="replace"))
    print(f"  {len(sums)} checksums available in md5sum.txt")

    out_dir = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    failures = 0
    for path in args.paths:
        key = path.lstrip("./")
        entry = entries[key]
        dest = out_dir / pathlib.Path(key).name
        print(f"fetching {key} ({entry['size']:,} bytes) -> {dest}")
        md5 = stream_to(args.iso_url, entry["lba"] * SECTOR, entry["size"], dest)
        want = sums.get(f"./{key}") or sums.get(key)
        if want is None:
            print(f"  no checksum for {key} in md5sum.txt; size checked only")
        elif want == md5:
            print(f"  md5 {md5} matches the ISO's own md5sum.txt")
        else:
            print(f"  MISMATCH: got {md5}, md5sum.txt says {want}", file=sys.stderr)
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
