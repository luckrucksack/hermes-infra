#!/usr/bin/env python3
"""Memory-store health: the Gemini key the embeddings need, and L1 vector coverage.

Two checks, both about the memory store rather than any model rail:

  1. CREDENTIALS — the embedding calls are Gemini calls (`gemini-embedding-001`), so the shared
     `~/.hermes/.env` must carry a non-empty GEMINI_API_KEY. The memory gateway reads it from
     there; a profile that has none inherits it.
  2. COVERAGE — L1 vectors must be present for at least 90% of L1 records. The number comes from
     the memory-dream probe (local DB read: no API call, no quota spent).

The auxiliary-rail conformance check that used to live here moved to `fleet-check --only rail`,
which diffs every profile's live aux slots against the declared rail in
`~/.hermes/aux-rail-policy.json`. One question, one checker.

Silence (exit 0, no output) is the healthy case, so the cron job that runs this has nothing to say
until something is actually wrong. Any problem: one line per problem, exit 1.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HERMES = os.path.expanduser("~/.hermes")


def env_has_embedding_key():
    """True when the shared .env holds a non-empty Gemini key (the embedding calls need it)."""
    env_path = os.path.join(HERMES, ".env")
    if not os.path.isfile(env_path):
        return False
    with open(env_path, errors="ignore") as fh:
        for line in fh:
            s = line.strip()
            if s.startswith(("GEMINI_API_KEY=", "GOOGLE_API_KEY=")):
                if s.split("=", 1)[1].strip().strip('"').strip("'"):
                    return True
    return False


def check_embeddings():
    probe = os.path.join(HERMES, "skills", "memory-dream", "scripts", "embedding_probe.py")
    if not os.path.isfile(probe):
        return ["embeddings: memory-dream probe missing (~/.hermes/skills/memory-dream/scripts/embedding_probe.py)"]
    try:
        r = subprocess.run([sys.executable, probe, "--json"], capture_output=True, text=True, timeout=180)
        d = json.loads(r.stdout)
    except (subprocess.SubprocessError, json.JSONDecodeError, OSError) as e:
        return [f"embeddings: probe failed ({type(e).__name__}) — semantic recall is unverified"]
    l1, l1r = d.get("l1_vec", 0), d.get("l1_records", 0)
    if l1r and l1 == 0:
        return [f"embeddings: L1 vectors 0/{l1r} — memory recall is running without vectors"]
    if l1r and l1 < l1r * 0.90:
        return [f"embeddings: L1 vectors {l1}/{l1r} ({100 * l1 // l1r}%) — coverage below 90%"]
    return []


def main():
    problems = []
    if not env_has_embedding_key():
        problems.append("embeddings: GEMINI_API_KEY is not in ~/.hermes/.env — the memory store "
                        "cannot embed new records")
    problems += check_embeddings()
    if not problems:
        return 0
    print(f"MEMORY STORE — {len(problems)} problem(s), {__import__('datetime').date.today():%Y-%m-%d}")
    for p in problems:
        print("  \u2022 " + p)
    return 1


if __name__ == "__main__":
    sys.exit(main())
