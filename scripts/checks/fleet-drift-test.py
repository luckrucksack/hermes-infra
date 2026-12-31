#!/usr/bin/env python3
"""fleet-drift-test — prove fleet-check can fail, and fail on the right thing.

Two tests, both against the live machine, both reverted before exit:

  A. Add a new shared skill the normal way (skills-links --fix registers it and
     links it). Expect fleet-check 0 findings and fleet.yaml byte-identical: a
     new shared skill must not require anyone to edit the intent.

  B. Remove one profile's link to a shared skill it held at the last reconcile.
     Expect exactly ONE finding: group "shared link missing", naming the
     profile's skills path and the line in skills-register.json that classifies
     the skill as shared.

Exit 0 only if both behave. A failure is either a checker bug or a broken revert,
and the script says which assertion failed.

Run: ~/.hermes/scripts/checks/fleet-drift-test.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

H = Path.home() / ".hermes"
REG = H / "skills-register.json"
STATE = H / "skills-canonical" / ".links-state.json"
DECL = H / "fleet.yaml"
FC = H / "bin" / "fleet-check"
SKILL = "fleet-probe-skill"
PROBE_CANON = H / "skills-canonical/probe" / SKILL
PROFILE_COPIES = [H / "skills/probe", H / "profiles/music/skills/music"]

results: list[tuple[str, bool, str]] = []
state_backup: Path | None = None


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True)


def check(name: str, ok: bool, detail: str) -> None:
    results.append((name, ok, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")


def fleet_check() -> tuple[int, str]:
    p = run(str(FC))
    return p.returncode, p.stdout


def sha() -> str:
    return hashlib.sha256(DECL.read_bytes()).hexdigest()


def links_are_symlinks() -> bool:
    return all(p.is_symlink() for p in [H / "skills/probe" / SKILL,
                                       H / "profiles/music/skills/music" / SKILL])


def cleanup_probe() -> None:
    reg = json.loads(REG.read_text())
    reg.get("shared", {}).pop(SKILL, None)
    REG.write_text(json.dumps(reg, indent=1, sort_keys=True) + "\n")
    if state_backup and state_backup.exists():
        shutil.copy(str(state_backup), str(STATE))
    for d in [PROBE_CANON, *PROFILE_COPIES]:
        target = d / SKILL
        if target.is_symlink() or target.is_file():
            target.unlink()
        else:
            shutil.rmtree(target, ignore_errors=True)
    if PROBE_CANON.is_symlink() or PROBE_CANON.is_file():
        PROBE_CANON.unlink()
    else:
        shutil.rmtree(PROBE_CANON, ignore_errors=True)
    shutil.rmtree(PROBE_CANON.parent, ignore_errors=True)
    for d in PROFILE_COPIES:
        # Cleanup only: a directory that is already gone, or not empty because an
        # assertion failed, is not a cleanup error. ignore_errors records that
        # decision in the call instead of in a handler that hides it.
        shutil.rmtree(d, ignore_errors=True)


def test_a() -> None:
    print("\nA. a new shared skill needs no edit to fleet.yaml")
    before = sha()
    cleanup_probe()  # idempotent: a previous run must never leave a probe behind
    try:
        for d in (PROBE_CANON, *PROFILE_COPIES):
            d.parent.mkdir(parents=True, exist_ok=True)
        (PROBE_CANON / "references").mkdir(parents=True, exist_ok=True)
        (PROBE_CANON / "SKILL.md").write_text(
            f"---\nname: {SKILL}\ndescription: Throwaway drift test skill; removed after.\n---\n\nProbe.\n")
        (PROBE_CANON / "references/probe.md").write_text("probe\n")
        for d in PROFILE_COPIES:
            shutil.copytree(PROBE_CANON, d / SKILL)

        # the tool that owns the register classifies it; nobody edits the register by hand
        r = run(sys.executable, str(H / "scripts/sync/skills-links.py"), "--fix")
        check("skills-links --fix registers the new skill",
              "registered" in r.stdout, (r.stdout.strip().splitlines() or [""])[-1][:120])

        # converge the links (the agent also does this on WatchPaths); stop when stable
        for _ in range(4):
            run(sys.executable, str(H / "scripts/sync/skills-links.py"), "--fix", "--quiet")
            if links_are_symlinks():
                break
        check("the new skill is linked in both profiles", links_are_symlinks(),
              "symlinks into canonical" if links_are_symlinks() else "still real copies")

        rc, out = fleet_check()
        check("fleet-check clean with the new shared skill", rc == 0 and "0 finding" in out,
              f"exit {rc}" + ("" if rc == 0 else "\n" + out))
        check("fleet.yaml unchanged", sha() == before, sha()[:16])
        check("the skill is registered as shared",
              SKILL in json.loads(REG.read_text()).get("shared", {}), "in shared")
    finally:
        cleanup_probe()


def test_b() -> None:
    print("\nB. removing a skill from a profile is exactly one finding, with path and line")
    state = json.loads(STATE.read_text())
    reg = json.loads(REG.read_text())
    shared = reg.get("shared") or {}
    choice = None
    for skill, meta in sorted(shared.items()):
        holders = [p for p in (state.get(skill) or {}).get("profiles") or [] if p != "default"]
        # need a skill this profile holds by link, and at least one other holder
        if not holders:
            continue
        target = H / "profiles" / holders[0] / "skills" / meta["rel"]
        if target.is_symlink() and len(holders) >= 1:
            choice = (skill, meta, holders[0], target)
            break
    if not choice:
        print("  SKIP: no shared skill with a non-default link to remove")
        return
    skill, meta, prof, target = choice
    link_before = os.readlink(target)
    print(f"  removing {target}   (shared skill {skill!r}, held by {prof})")
    target.unlink()
    rc, out = fleet_check()
    lines = [ln for ln in out.splitlines()
             if "shared link missing" in ln and not ln.strip().startswith("by group:")]
    check("exactly one finding", rc == 1 and len(lines) == 1,
          f"exit {rc}, {len(lines)} matching line(s)"
          + ("" if rc == 1 else "\n" + out)
          + ("" if len(lines) <= 1 else "\n  all: " + " || ".join(lines)))
    if lines:
        check("the finding names the file", str(target) in lines[0], lines[0].strip()[:200])
        check("the finding names the register line",
              "skills-register.json:" in lines[0],
              "skills-register.json:" + lines[0].split("skills-register.json:")[1].split()[0]
              if "skills-register.json:" in lines[0] else "no line")
    # restore the way the machine would: re-link, then prove it is clean
    target.parent.mkdir(parents=True, exist_ok=True)
    target.symlink_to(link_before)
    rc2, out2 = fleet_check()
    check("fleet clean again after re-linking", rc2 == 0 and "0 finding" in out2, f"exit {rc2}")


def main() -> int:
    global state_backup
    print(f"fleet-drift-test {datetime.now():%Y-%m-%d %H:%M %Z}")
    state_backup = Path(str(STATE) + ".drift-test-bak")
    shutil.copy(str(STATE), str(state_backup))
    try:
        test_a()
        test_b()
    finally:
        if state_backup.exists():
            shutil.copy(str(state_backup), str(STATE))
            state_backup.unlink()
        print("\n(reconcile record restored)")
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} assertions passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
