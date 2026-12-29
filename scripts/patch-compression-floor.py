#!/usr/bin/env python3
"""Cut Hermes's compression timeout floor, in place, idempotently.

Why this exists: `agent/auxiliary_client.py` floors the compression timeout at
`_COMPRESSION_TIMEOUT_FLOOR_SECONDS` (300s), so a compression that stalls waits
five minutes even though `auxiliary.compression.timeout` says 120. The floor was
added for reasoning models that legitimately take longer; the measured compression
model here finishes far inside 120s, so 300 is dead slack. Chris's rule: any
timeout carries its reason and is as short as the work allows.

Re-run after every `hermes update`: the edit lives in the program tree, so an
update reverts it. Idempotent.

Measured 2026-12-28 (W21), real compressions through this path:
  100,000 chars -> 22.6s     250,000 chars -> 5.4s     600,000 chars -> see report
All inside 120s, so the floor is set to 120. If a future model needs longer, raise
`auxiliary.compression.timeout` instead: the floor is a minimum, so a higher
config value is kept.
"""
import os
import sys

PATH = os.path.expanduser("~/.hermes/hermes-agent/agent/auxiliary_client.py")
OLD = "_COMPRESSION_TIMEOUT_FLOOR_SECONDS = 300.0"
NEW = "_COMPRESSION_TIMEOUT_FLOOR_SECONDS = 120.0"


def main() -> int:
    text = open(PATH, encoding="utf-8").read()
    if NEW in text:
        print("ok   already at 120.0")
        return 0
    if text.count(OLD) != 1:
        print(f"SKIP expected one occurrence of {OLD!r}, found {text.count(OLD)}", file=sys.stderr)
        return 3
    open(PATH, "w", encoding="utf-8").write(text.replace(OLD, NEW))
    print(f"set  {OLD} -> {NEW}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
