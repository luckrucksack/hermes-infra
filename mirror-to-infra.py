#!/usr/bin/env python3
"""Refresh this repo from the live Hermes home.

Run it from the repo root. It copies the surface that is *ours* — the config,
the instruction corpus, our own bin/ and scripts/, and the skills we authored —
and leaves everything the updater owns where it is.

What is deliberately not copied, and why:

  * skills named in ~/.hermes/skills/.bundled_manifest — the updater replaces
    those, so a copy here would be a fork that silently rots.
  * skills listed in ~/.hermes/skills/.hub/lock.json — hub-installed, same
    reason.
  * node_modules, __pycache__, .venv, dist, build, and files over 1 MB — build
    output and vendored dependency trees, not authored source.
  * vendored documentation dumps (llms-txt.md and friends) — third-party text
    with no provenance, and they trip the secret scanner.

Two values are redacted on the way in: the dashboard password hash and session
secret in config.yaml, and the Foundry license header in the VTT reference note.
They are live credentials; the repo is a copy, not the source of truth.

    python3 mirror-to-infra.py            # copy
    python3 mirror-to-infra.py --dry-run  # list what would change
"""

from __future__ import annotations

import argparse
import filecmp
import json
import os
import pathlib
import re
import shutil
import sys

HOME = pathlib.Path.home()
SRC = HOME / ".hermes"
DST = pathlib.Path(__file__).resolve().parent

# (source path relative to ~/.hermes, destination path in this repo).
FLAT = [
    ("SOUL.md", "SOUL.md"),
    ("fleet-rules.md", "fleet-rules.md"),
    ("ARCHITECTURE.md", "ARCHITECTURE.md"),
    ("fleet.yaml", "fleet.yaml"),
    ("aux-rail-policy.json", "aux-rail-policy.json"),
    ("config.yaml", "config/config.yaml"),
]

# Copied as trees.
TREES = ["bin", "scripts"]

SKIP_DIRS = {
    "node_modules", "__pycache__", ".venv", "venv", ".git", ".mypy_cache",
    "dist", "build", ".pytest_cache", ".tox", "target", ".hub",
}
SKIP_SUFFIX = (".pyc", ".pyo")
SKIP_NAMES = {"llms-txt.md", ".links-state.json"}
SKIP_MARKERS = (".bak-", ".bak.", "~")
MAX_BYTES = 1_000_000

# path -> [(pattern, replacement), ...] applied to the copy only.
REDACT = {
    "config/config.yaml": [
        (r"(\n    password_hash: )\S+", r"\1REDACTED-in-mirror"),
        (r"(\n    secret: )\S+", r"\1REDACTED-in-mirror"),
    ],
    "skills/gaming/foundry-vtt-server/references/license-and-hostname-binding.md": [
        (r"(-H 'Authorization: )APIKey \S+", r"\1APIKey $FOUNDRY_LICENSE"),
    ],
}


def update_managed() -> set[str]:
    """Skill directory names the updater owns, so we do not fork them."""
    names: set[str] = set()
    manifest = SRC / "skills" / ".bundled_manifest"
    if manifest.exists():
        for line in manifest.read_text().splitlines():
            if ":" in line:
                names.add(line.split(":", 1)[0].strip())
    lock = SRC / "skills" / ".hub" / "lock.json"
    if lock.exists():
        try:
            names |= set(json.loads(lock.read_text()).get("installed", {}))
        except ValueError:
            print(f"mirror: {lock} is not valid JSON, hub skills not excluded", file=sys.stderr)
    return names


def want(rel: pathlib.Path, blocked: set[str]) -> bool:
    parts = rel.parts
    if any(p in SKIP_DIRS or p in blocked for p in parts):
        return False
    if rel.name in SKIP_NAMES or rel.name.endswith(SKIP_SUFFIX):
        return False
    if any(mark in rel.name for mark in SKIP_MARKERS):
        return False
    return True


def redact(rel: str, text: str) -> str:
    for pat, rep in REDACT.get(rel, []):
        text = re.sub(pat, rep, text)
    return text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    blocked = update_managed()
    copied = changed = skipped = 0
    plan: list[str] = []

    def place(rel: str, data: bytes | str) -> None:
        nonlocal copied, changed
        target = DST / rel
        if target.exists():
            cur = target.read_bytes()
            new = data if isinstance(data, bytes) else data.encode()
            if cur == new:
                copied += 1
                return
            changed += 1
            plan.append(f"  update  {rel}")
        else:
            copied += 1
            changed += 1
            plan.append(f"  add     {rel}")
        if not args.dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(data, bytes):
                target.write_bytes(data)
            else:
                target.write_text(data)

    for src_rel, dest_rel in FLAT:
        src = SRC / src_rel
        if not src.exists():
            print(f"mirror: missing {src}", file=sys.stderr)
            continue
        text = src.read_text(encoding="utf-8", errors="replace")
        place(dest_rel, redact(dest_rel, text))

    for tree in TREES + ["skills-canonical"]:
        root = SRC / tree
        if not root.is_dir():
            continue
        prefix = "" if tree == "skills-canonical" else tree + "/"
        if tree == "skills-canonical":
            prefix = "skills/"
        for dirpath, dirnames, filenames in os.walk(root):
            rel_dir = pathlib.Path(dirpath).relative_to(root)
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and d not in blocked]
            for name in filenames:
                rel = rel_dir / name
                if not want(rel, blocked):
                    skipped += 1
                    continue
                src = pathlib.Path(dirpath) / name
                try:
                    if src.stat().st_size > MAX_BYTES:
                        skipped += 1
                        continue
                    data = src.read_bytes()
                except OSError as e:
                    print(f"mirror: unreadable {src}: {e}", file=sys.stderr)
                    skipped += 1
                    continue
                dest_rel = prefix + str(rel)
                if dest_rel in REDACT:
                    data = redact(dest_rel, data.decode("utf-8", "replace"))
                place(dest_rel, data)

    if plan:
        print("\n".join(plan[:60]))
        if len(plan) > 60:
            print(f"  ... and {len(plan) - 60} more")
    verb = "would change" if args.dry_run else "changed"
    print(f"mirror: {copied} files in sync, {changed} {verb}, {skipped} skipped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
