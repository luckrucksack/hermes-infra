#!/usr/bin/env python3
"""Check that relative markdown links in a docs tree resolve.

Usage:
    python3 check-doc-links.py [docs_dir_or_file ...]

Defaults to ./docs when no argument is given. Only relative links ending in
.md or .markdown are checked (external URLs, anchors, and images are ignored).
Exits 1 if any target is missing, 0 otherwise - safe to use as a gate before
declaring a docs edit done.
"""

import re
import sys
from pathlib import Path

LINK_RE = re.compile(r"\]\(([^)\s#?]+\.(?:md|markdown))(?::\d+)?\)")


def targets(root: Path):
    if root.is_dir():
        return sorted(root.rglob("*.md"))
    return [root]


def broken(files):
    bad = []
    for f in files:
        if not f.exists():
            bad.append(f"{f}: (file itself missing)")
            continue
        for match in LINK_RE.finditer(f.read_text(encoding="utf-8", errors="ignore")):
            link = match.group(1)
            if link.startswith(("http://", "https://", "mailto:")):
                continue
            if not (f.parent / link).resolve().exists():
                bad.append(f"{f}: {link}")
    return bad


def main(argv):
    roots = [Path(a) for a in argv[1:]] or [Path("docs")]
    files = [f for r in roots for f in targets(r)]
    if not files:
        print(f"no markdown files found under: {', '.join(str(r) for r in roots)}")
        return 0
    bad = broken(files)
    print(f"checked {len(files)} file(s)")
    print("broken:", bad if bad else "none")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
