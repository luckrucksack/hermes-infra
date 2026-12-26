#!/usr/bin/env python3
"""One-shot: seed the canonical skills tree from the cluster decisions, then write the register.

Run once. Afterwards ~/.hermes/scripts/skills-links.py owns the tree.
Prints the plan and touches nothing unless --apply is passed.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

HERMES = Path.home() / ".hermes"
CANONICAL = HERMES / "skills-canonical"
REGISTER = HERMES / "skills-register.json"
EXCLUDED = {".git", ".github", ".hub", ".archive", ".curator_backups", ".locks", ".hermes-dist",
            ".venv", "venv", "node_modules", "site-packages", "__pycache__", ".tox", ".nox",
            ".pytest_cache", ".mypy_cache", ".ruff_cache"}

# The cluster table, one line per skill that differed. `winner` names the copy adopted into the
# canonical tree; `why` is the evidence, not an opinion.
RESOLUTIONS = {
    "apple-notes": ("extremophilia2", "newer (2026-11-21): adds `memo -v` and the -s search gotchas"),
    "autonomy-gating": ("music", "newer (2026-12-06): adds the owner-stated risk posture"),
    "broken-first-then-fix": ("default", "newer (2026-12-09): corrects the timeout claim (the shim writes no event file)"),
    "complete-removal": ("default", "newer (2026-11-15); music's cross-link points at macos-cache-cleanup, which does not exist"),
    "foundry-vtt-server": ("default", "superset: adds references/desktop-client-launcher.md and the desktop-client section"),
    "github-code-review": ("default", "newer (2026-11-10) than the extremophilia2/ttrpg copy (2026-08-15)"),
    "github-pr-workflow": ("default", "newer (2026-11-10) than the extremophilia2/ttrpg copy (2026-08-15)"),
    "gui-harness-speed": ("default", "newer (2026-12-12) than the daily-briefing/music copy (2026-11-09)"),
    "hermes-agent": ("machinery", "3.3.0, identical to the bundled install tree; default/daily-briefing/music hold 3.2.0"),
    "hermes-maintenance": ("default", "superset: 30 files, newest (2026-12-12); music has 10"),
    "hermes-memory-config": ("default", "music's copy is truncated (3 references missing); daily-briefing adds 2 stray ttrpg links"),
    "hermes-model-routing": ("music", "newer (2026-12-07): adds the Gemini allowance exception and the ultra-clamp measurement"),
    "hermes-tool-load-audit": ("default", "newer (2026-12-08): adds the measured belt/van baseline"),
    "interactive-troubleshooting": ("default", "newer (2026-12-05): adds the Retry Budget section"),
    "kanban-orchestrator": ("default", "newer (2026-11-20) than music (2026-05-02)"),
    "memory-dream": ("default", "1.1.1 superset: 16 files incl. scripts and eval references; the others are 1.0.0 stubs"),
    "ocr-and-documents": ("default", "machinery/research hold a truncated install (SKILL.md only, no scripts/)"),
    "research-before-building": ("music", "newer SKILL.md (2026-12-09 breadth-first rule) merged with default's web-search-blocked reference"),
    "research-paper-writing": ("default", "superset: 64 files; the other three hold 56"),
    "session-librarian": ("extremophilia2", "newer (2026-10-10) than the default/daily-briefing/music copy (2026-09-25)"),
    "troubleshooting-external-messaging-apps": ("default", "newer (2026-11-20) than music (2026-07-06)"),
    "youtube-content": ("machinery", "newer (2026-12-11): fixes the docs domain to hermes-agent.nousresearch.com"),
}
# Skills whose canonical content is the winner's package plus extra files from another copy.
MERGES = {
    "research-before-building": ("default", ["references/web-search-blocked.md"]),
}
# Skills whose files belong to another owner (the ttrpg repo, via com.hermes.doctrine-links).
# Never linked by skills-links: the repo is their single source of truth.
LOCAL = {
    "ttrpg": ["ttrpg-prep", "ttrpg-ai-gm", "ttrpg-voice",
              "ttrpg-campaign-tools", "ttrpg-npc-dossiers", "ttrpg-world-engine",
              "ttrpg-foundry-bridge", "ttrpg-screen-ops",
              "foundry-vtt-gm-operations", "ttrpg-owner-directives"],
}
EXTERNAL = {"cua-driver": str(Path.home() / ".cua-driver" / "skills" / "cua-driver")}
JUNK = {".DS_Store"}


def roots():
    r = {}
    if (HERMES / "skills").is_dir():
        r["default"] = HERMES / "skills"
    for p in sorted((HERMES / "profiles").iterdir()):
        if not p.name.startswith(".") and (p / "skills").is_dir():
            r[p.name] = p / "skills"
    return r


def live(root):
    out, seen = {}, set()
    for dirpath, dirnames, filenames in os.walk(str(root), followlinks=True):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED]
        if "SKILL.md" in filenames:
            real = os.path.realpath(dirpath)
            if real in seen:
                dirnames[:] = []
                continue
            seen.add(real)
            out[Path(dirpath).name] = str(Path(dirpath).relative_to(root))
            dirnames[:] = []
    return out


def main() -> int:
    apply = "--apply" in sys.argv
    R = roots()
    live_map = {p: live(r) for p, r in R.items()}
    holders = {}
    for prof, s in live_map.items():
        for name in s:
            holders.setdefault(name, []).append(prof)

    shared, skipped_local, problems = {}, {}, []
    for name, profs in sorted(holders.items()):
        if name in EXTERNAL:
            continue
        declared_local = [p for p in profs if name in (LOCAL.get(p) or [])]
        if declared_local:
            skipped_local[name] = declared_local
            continue
        if len(profs) < 2:
            continue
        if name in RESOLUTIONS:
            winner = RESOLUTIONS[name][0]
            why = RESOLUTIONS[name][1]
        else:
            # identical copies: no judgment needed, any holder will do
            hs = {p: (R[p] / live_map[p][name]).is_dir() for p in profs}
            winner = "default" if "default" in profs else profs[0]
            why = "identical in %d profiles" % len(profs)
        if winner not in live_map or name not in live_map[winner]:
            problems.append("%s: declared winner %s does not hold it" % (name, winner))
            continue
        shared[name] = {"rel": live_map[winner][name], "why": why, "from": winner}

    print("shared: %d   local-by-declaration: %d   problems: %d" % (len(shared), len(skipped_local), len(problems)))
    for p in problems:
        print("  PROBLEM", p)
    for name in ("research-before-building", "memory-dream", "hermes-agent"):
        if name in shared:
            print("  %-26s <- %-14s %s" % (name, shared[name]["from"], shared[name]["rel"]))

    if not apply:
        print("\n(dry run; pass --apply to build the canonical tree)")
        return 0

    CANONICAL.mkdir(parents=True, exist_ok=True)
    for name, meta in sorted(shared.items()):
        src = R[meta["from"]] / meta["rel"]
        dest = CANONICAL / meta["rel"]
        if dest.exists():
            shutil.rmtree(str(dest))
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(str(src), str(dest), symlinks=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "*.bak-*"))
        extra = (MERGES.get(name) or (None, []))[1]
        if extra:
            donor = (MERGES[name][0])
            for rel in extra:
                s2 = R[donor] / meta["rel"] / rel
                d2 = dest / rel
                if s2.is_file() and not d2.exists():
                    d2.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(str(s2), str(d2))
                    print("  merged %s/%s into %s" % (donor, rel, name))

    reg = {
        "version": 1,
        "note": ("Declared state for the fleet's skills. `shared` skills have exactly one copy, in "
                 "~/.hermes/skills-canonical, symlinked into every profile that holds them; `local` "
                 "skills belong to named profiles and are never linked or copied; `external` skills "
                 "live outside the fleet and every profile must resolve to the same target. "
                 "Presence is not declared here or in fleet.yaml: fleet-check reads the tree and "
                 "the links and reports any skill on disk that no entry classifies. "
                 "Owner of this file: ~/.hermes/scripts/skills-links.py"),
        "canonical_root": str(CANONICAL),
        "shared": shared,
        "local": LOCAL,
        "external": EXTERNAL,
    }
    REGISTER.write_text(json.dumps(reg, indent=1, sort_keys=True) + "\n")
    print("wrote %s (%d shared)" % (REGISTER, len(shared)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
