#!/usr/bin/env python3
"""Refresh this repo from the live Hermes home.

Run it from the repo root. It copies the surface that is *ours* — the config,
the instruction corpus, our own bin/ and scripts/, and the skills we authored —
and leaves everything the updater owns where it is. Alongside the flat files it
copies each profile's BOT.md and cron declarations, which are the hand-written
half of a bot: the generated SOUL.md is built from doctrine.md plus that BOT.md,
so the repo ships the source rather than the composition.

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
import subprocess
import sys

HOME = pathlib.Path.home()
SRC = HOME / ".hermes"
DST = pathlib.Path(__file__).resolve().parent

# (source path relative to ~/.hermes, destination path in this repo).
FLAT = [
    ("SOUL.md", "SOUL.md"),
    ("doctrine.md", "doctrine.md"),
    ("fleet-rules.md", "fleet-rules.md"),
    # ARCHITECTURE.md is generated PER MACHINE (it describes that machine's
    # fleet), so it is never mirrored: the repo copy went stale within the hour
    # and contradicted sync-defining.sh's own rule. Each home regenerates its own.
    # The retirement ledger. Its repo copy under docs/ had been a stale Dec 27
    # snapshot while the live file grew; it has a live source, so mirror it.
    ("RETIRED.md", "docs/RETIRED.md"),
    ("fleet.yaml", "fleet.yaml"),
    ("aux-rail-policy.json", "aux-rail-policy.json"),
    ("config.yaml", "config/config.yaml"),
]

# Copied as trees. runbooks/ joined 2026-12-21: the provisioning and recovery
# runbooks are the instructions a fresh machine is rebuilt from, so a clone that
# lacked them would lack the procedure it was cloned for.
TREES = ["bin", "scripts", "runbooks"]

# Per-profile declarations, copied from ~/.hermes/profiles/<name>/. Named files
# rather than a walk of the profile directory: a walk would start picking up
# memories/, auth.json, state.db and caches the moment one of them appeared, and
# the point of naming them is that this list cannot grow a leak by accident.
#
# SOUL.md and ARCHITECTURE.md are deliberately absent. Both are generated, the
# first from doctrine.md plus the profile's BOT.md and the second fleet-wide, so
# copying them would publish a build artifact, eight times over.
PROFILE_DEFS = ("BOT.md",)
PROFILE_CRON = "cron/jobs.json"
# Authored content that lives only in a profile. A profile-local skill is not in
# skills-canonical (djset-tutor and the ttrpg references are examples), so
# without these two trees the repo would be missing them and --prune would delete
# the only copy outside the live home. Skills that are symlinks into
# skills-canonical are not walked: os.walk does not follow directory symlinks, so
# each canonical skill is recorded once, at its canonical path.
PROFILE_TREES = ("skills", "scripts")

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
    # Google's OAuth client, the one the gemini CLI ships with. Not a personal
    # credential, but republishing it opens a secret alert on the public repo and
    # reads to a stranger as a leaked key. The local copy keeps working.
    "bin/ask": [
        (r'(GEMINI_CLIENT_ID = ")[^"]+', r"\1REDACTED-in-mirror"),
        (r'(GEMINI_CLIENT_SECRET = ")[^"]+', r"\1REDACTED-in-mirror"),
    ],
}


# What the mirror writes down about what it wrote. Pruning reads this, so the set
# of orphans is derived from the last real run rather than from a list somebody
# has to remember to extend.
MANIFEST = ".mirror-manifest"

# Hand written, so the mirror must not prune them. Anything else tracked but
# missing from the manifest is a leftover from an older copy strategy.
KEEP = {
    ".gitignore",
    ".gitleaks.toml",
    "README.md",
    "mirror-to-infra.py",
    MANIFEST,
    # Documents the env vars an install needs. Hand maintained, no live source.
    "config/.env.template",
    # The clone entry point: written by hand, run on a fresh box, never produced
    # by a mirror run. Without this line `--prune` deletes it.
    "provision.sh",
    # Which paths belong to one host only; read by provision.sh and
    # sync-defining.sh --pull. Hand maintained, no live counterpart.
    "host-files.txt",
    # The inventory of third-party skills and where each came from. Written by
    # hand from reading them; no live source to copy.
    "THIRD-PARTY-SKILLS.md",
    # Hand maintained, no live counterpart: the register of skills this fleet
    # declares, and the paths recovery skips.
    "config/skills-register.json",
    "config/recovery-excludes.txt",
    # A worked example of the job format, written by hand for the README. The
    # live declarations sit beside it as cron/jobs.json.
    "cron/jobs.example.json",
}
# Directories written by hand that a mirror run never produces, because here the
# repo is the source rather than a copy of one. A tracked file missing from the
# manifest is normally an orphan from an older copy strategy, which is what
# --prune is for; these are not orphans and must survive it.
#
# profiles/ and cron/ are deliberately not in this list: both have a producer
# above, so anything tracked under them that the mirror did not write is a
# leftover from the hand-dump era and should be pruned.
KEEP_PREFIX = (
    "docs/", "install/", "conduit/", "tv/", "patches/", "plugins/",
)

# Text is normalised on the way in: trailing whitespace stripped, line endings
# unified to LF, exactly one final newline. Without this the repo slowly fills
# with no-op diffs that bury the real change in `git log -p`.
BINARY_SUFFIX = {
    ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".icns", ".zip", ".gz",
    ".woff", ".woff2", ".ttf", ".otf", ".so", ".dylib", ".dmg", ".mp3", ".mp4",
}


def normalize(rel: str, raw: bytes) -> bytes:
    """Strip trailing whitespace and settle the line ending. Binary passes through."""
    if pathlib.Path(rel).suffix.lower() in BINARY_SUFFIX:
        return raw
    if b"\x00" in raw[:8192]:
        return raw
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw
    return ("\n".join(line.rstrip() for line in text.split("\n")).rstrip("\n") + "\n").encode()


def prune_empty_dirs(start: pathlib.Path) -> None:
    """Walk up from a removed file, deleting directories that pruning emptied."""
    parent = start.parent
    while parent != DST and DST in parent.parents:
        try:
            parent.rmdir()
        except OSError:
            return
        parent = parent.parent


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
    # Upstream's optional skills, shipped inside the checkout. Enabling one copies
    # it into the live tree, and mirroring that copy would fork upstream's file:
    # it rots the same way a bundled one does, and it drags upstream's own defects
    # into this repo's commit gate (measured 2026-12-25: google-workspace's
    # _secure_storage.py has a bare `except OSError: pass`, and code-guard blocked
    # the mirror commit for a file nobody here wrote). Upstream owns these, so the
    # directory name is enough to skip them.
    optional = SRC / "hermes-agent" / "optional-skills"
    if optional.is_dir():
        names |= {p.parent.name for p in optional.rglob("SKILL.md")}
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
    ap.add_argument(
        "--prune",
        action="store_true",
        help="delete tracked files the mirror did not produce (run twice: dry-run first)",
    )
    args = ap.parse_args()

    blocked = update_managed()
    copied = changed = skipped = 0
    produced: set[str] = set()
    plan: list[str] = []

    def place(rel: str, data: bytes | str) -> None:
        nonlocal copied, changed
        target = DST / rel
        produced.add(rel)
        new = normalize(rel, data if isinstance(data, bytes) else data.encode())
        if target.exists():
            if target.read_bytes() == new:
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
            target.write_bytes(new)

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
                # A compiled binary is a build artifact of the machine, not part of
                # the readable setup, and it bloats a public snapshot. Magic number
                # rather than a name list so nothing has to be remembered.
                if data[:4] in (b"\x7fELF", b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"):
                    skipped += 1
                    continue
                dest_rel = prefix + str(rel)
                if dest_rel in REDACT:
                    data = redact(dest_rel, data.decode("utf-8", "replace"))
                place(dest_rel, data)

    def copy_tree(root: pathlib.Path, dest_prefix: str) -> None:
        """Copy an authored tree, with the same skips the top-level trees get."""
        nonlocal skipped
        for dirpath, dirnames, filenames in os.walk(root):
            rel_dir = pathlib.Path(dirpath).relative_to(root)
            # Dot entries are the updater's and the curator's bookkeeping that
            # lives inside a skills directory: .archive/, .locks/, .curator_*,
            # .usage.json, .bundled_manifest. hermes-agent/ is a per-profile copy
            # of the updater-owned package, and DESCRIPTION.md is upstream's
            # category blurb. None of it is authored here and none of it belongs
            # in a public snapshot.
            dirnames[:] = [
                d for d in dirnames
                if d not in SKIP_DIRS and d not in blocked
                and not d.startswith(".") and d != "hermes-agent"
            ]
            for name in filenames:
                if name.startswith(".") or name == "DESCRIPTION.md":
                    skipped += 1
                    continue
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
                if data[:4] in (b"\x7fELF", b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"):
                    skipped += 1
                    continue
                dest_rel = f"{dest_prefix}{rel}"
                if dest_rel in REDACT:
                    data = redact(dest_rel, data.decode("utf-8", "replace"))
                place(dest_rel, data)

    # .gitignore has to name every profile that may be published, because gitignore
    # cannot re-include a file whose parent directory is excluded. An unnamed
    # profile is therefore silently unpublishable rather than an error, which is
    # how ssdi went missing from the repo. Check the two lists against each other
    # here, where the publish policy lives, so the next one is not silent.
    live_profiles = sorted(
        p.name for p in (SRC / "profiles").glob("*")
        if p.is_dir() and not p.name.startswith(".")
    )
    gitignore = (pathlib.Path(__file__).resolve().parent / ".gitignore").read_text(
        encoding="utf-8", errors="replace"
    )
    named = set(re.findall(r"^!profiles/([^/*]+)/$", gitignore, re.M))
    for name in live_profiles:
        if name not in named:
            print(
                f"mirror: WARNING profile {name!r} is not named in .gitignore, so "
                f"nothing under it can be committed. Add '!profiles/{name}/' to the "
                f"profiles block.",
                file=sys.stderr,
            )
    for name in sorted(named - set(live_profiles)):
        print(
            f"mirror: WARNING .gitignore names profile {name!r}, which does not exist "
            f"under {SRC / 'profiles'}. Remove the line.",
            file=sys.stderr,
        )

    for profile in sorted((SRC / "profiles").glob("*")):
        if not profile.is_dir() or profile.name.startswith("."):
            continue
        for name in PROFILE_DEFS:
            src = profile / name
            if src.is_file():
                rel = f"profiles/{profile.name}/{name}"
                place(rel, redact(rel, src.read_text(encoding="utf-8", errors="replace")))
        cron = profile / PROFILE_CRON
        if cron.is_file():
            rel = f"profiles/{profile.name}/{PROFILE_CRON}"
            place(rel, redact(rel, cron.read_text(encoding="utf-8", errors="replace")))
        for tree in PROFILE_TREES:
            root = profile / tree
            if root.is_dir():
                copy_tree(root, f"profiles/{profile.name}/{tree}/")

    fleet_cron = SRC / "cron" / "jobs.json"
    if fleet_cron.is_file():
        place(
            "cron/jobs.json",
            redact("cron/jobs.json", fleet_cron.read_text(encoding="utf-8", errors="replace")),
        )

    if args.prune:
        tracked = subprocess.run(
            ["git", "ls-files"], cwd=DST, capture_output=True, text=True, check=False
        ).stdout.split()
        # profiles/ and systemd/ hold the other host's content too (box-only
        # profiles and units); this Mac-side mirror never produces them, so
        # pruning them here would delete what the box owns.
        orphans = [
            rel
            for rel in tracked
            if rel not in produced
            and rel not in KEEP
            and not rel.startswith(KEEP_PREFIX)
            and not rel.startswith(("profiles/", "systemd/"))
        ]
        for rel in orphans:
            changed += 1
            plan.append(f"  prune   {rel}")
            if not args.dry_run:
                target = DST / rel
                target.unlink(missing_ok=True)
                prune_empty_dirs(target)

    if not args.dry_run:
        listing = "\n".join(sorted(produced)) + "\n"
        manifest = DST / MANIFEST
        if not manifest.exists() or manifest.read_text() != listing:
            manifest.write_text(listing)

    if plan:
        print("\n".join(plan[:400]))
        if len(plan) > 400:
            print(f"  ... and {len(plan) - 400} more")
    verb = "would change" if args.dry_run else "changed"
    print(f"mirror: {copied} files in sync, {changed} {verb}, {skipped} skipped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
