#!/usr/bin/env python3
"""Cut the memory package's long task timeouts, in place, idempotently.

Why this exists: the TencentDB memory package (npm-installed under
~/.memory-tencentdb/node_modules) hardcodes 3-5 minute ceilings on its LLM
tasks. Chris's rule (2026-12-28): any timeout is for a reason and as short as
possible without endangering anything. A hung extraction must give up in
seconds, not minutes. The router in front of it already caps each provider leg
at 15s and the whole chain at 45s; these ceilings are the second line.

Re-run after every `npm install` / package update: the edit lives in
node_modules, so a reinstall reverts it. Idempotent: running it twice is a
no-op.

Measured before/after (2026-12-28, W21):
  l1-extractor.ts    timeoutMs 180_000 -> 30_000  (L1 memory extraction call)
  l1-dedup.ts        timeoutMs 180_000 -> 30_000  (conflict-detection call)
  persona-generator.ts timeoutMs 180_000 -> 30_000 (persona synthesis call)
  scene-extractor.ts timeoutMs 300_000 -> 60_000  (scene extraction, was "5 min")
"""
import os
import re
import sys

PKG = os.path.expanduser(
    "~/.memory-tencentdb/node_modules/@tencentdb-agent-memory/memory-tencentdb/src"
)

# (relative path, old literal, new literal, expected occurrences)
EDITS = [
    ("core/record/l1-extractor.ts", "timeoutMs: 180_000,", "timeoutMs: 30_000,", 2),
    ("core/record/l1-dedup.ts", "timeoutMs: 180_000,", "timeoutMs: 30_000,", 2),
    ("core/persona/persona-generator.ts", "timeoutMs: 180_000,", "timeoutMs: 30_000,", 1),
    ("core/scene/scene-extractor.ts", "opts.timeoutMs ?? 300_000;", "opts.timeoutMs ?? 60_000;", 1),
]


def main() -> int:
    changed = 0
    for rel, old, new, want in EDITS:
        path = os.path.join(PKG, rel)
        if not os.path.isfile(path):
            print(f"MISSING {rel}", file=sys.stderr)
            return 2
        text = open(path, encoding="utf-8").read()
        n_old = text.count(old)
        n_new = text.count(new)
        if n_new >= want:
            print(f"ok   {rel}: already at {new!r}")
            continue
        if n_old != want:
            print(f"SKIP {rel}: expected {want}x {old!r}, found {n_old}", file=sys.stderr)
            return 3
        open(path, "w", encoding="utf-8").write(text.replace(old, new))
        print(f"set  {rel}: {want}x {old!r} -> {new!r}")
        changed += want
    print(f"done, {changed} replacement(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
