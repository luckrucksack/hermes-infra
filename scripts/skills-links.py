#!/usr/bin/env python3
"""skills-links.py — one canonical skills tree, symlinked into every profile, repaired on change.

WHY THIS EXISTS
    A cloned profile gets its own copy of every skill, and from then on the copy wins.
    Eight profiles held 496 live copies of 163 skills; 22 of those skills had drifted,
    and nothing marked which differences were deliberate. Procedural memory that forks
    is worse than memory that is missing: it answers confidently and wrongly.

WHAT IT ENFORCES
    ~/.hermes/skills-canonical/<category>/<skill>/   one copy of each shared skill
    <profile>/skills/<category>/<skill> -> canonical  a symlink, one per profile
    profile-local skills stay real directories, declared `local` in the register
    and never touched by this script.

    The register (~/.hermes/skills-register.json) is the declared state: which skills
    are shared, which belong to one profile, which live outside the fleet, and the
    recorded ruling for every skill that once differed.

HOW IT DECIDES (the three-way rule, per shared skill)
    h  = the profile's copy        hc = canonical now      hs = canonical at last reconcile
    h == hc                  -> the profile is a plain duplicate; replace it with a link
    h == hs and hc != hs     -> canonical moved; the profile is stale; relink
    hc == hs and h != hs     -> the profile moved alone; adopt it into canonical, then link
    both moved               -> CONFLICT: change nothing, name both sides, exit 1

    `hermes update` flattens a symlinked skill into a real directory (tools/skills_sync.py
    _replace_skill_dir moves the link aside and copytree()s a fresh copy in). The third
    rule above is what turns that back into a link without losing the upstream update.

EXIT
    0  consistent (or repaired under --fix)
    1  drift found (report mode), or conflicts that --fix refuses to guess at
    2  the tool could not run (no canonical tree, unreadable register)

USAGE
    skills-links            report what is wrong, change nothing
    skills-links --fix      repair, backing up every real directory it replaces
    skills-links --fix --quiet
    skills-links --list     what each profile actually loads, name by name
    skills-links --emit-plist   regenerate the launchd WatchPaths agent

CALLED BY
    com.hermes.skills-links (launchd, WatchPaths — event-driven, no timer)
    ~/.hermes/bin/post-update-check (an update is the one event that flattens links)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

HERMES = Path.home() / ".hermes"
CANONICAL = HERMES / "skills-canonical"
REGISTER = HERMES / "skills-register.json"
STATE = CANONICAL / ".links-state.json"
BACKUPS = HERMES / "cache" / "scratch" / "skills-links-backup"
LOG = HERMES / "logs" / "skills-links.log"
PLIST = Path.home() / "Library" / "LaunchAgents" / "com.hermes.skills-links.plist"

# Mirrors agent/skill_utils.EXCLUDED_SKILL_DIRS in the installed Hermes: the loader never
# indexes these, so a copy inside one is inert and must not count as a second copy.
EXCLUDED = frozenset((
    ".git", ".github", ".hub", ".archive", ".curator_backups", ".locks", ".hermes-dist",
    ".venv", "venv", "node_modules", "site-packages", "__pycache__", ".tox", ".nox",
    ".pytest_cache", ".mypy_cache", ".ruff_cache",
))
JUNK = frozenset((".DS_Store",))


def profile_roots() -> dict:
    """default first: its skills dir is ~/.hermes/skills and it is a profile like any other."""
    roots = {}
    d = HERMES / "skills"
    if d.is_dir():
        roots["default"] = d
    pdir = HERMES / "profiles"
    if pdir.is_dir():
        for p in sorted(pdir.iterdir()):
            if p.name.startswith(".") or not (p / "skills").is_dir():
                continue
            roots[p.name] = p / "skills"
    return roots


def name_paths(root: Path) -> dict:
    """name -> every relative path holding that skill. Two paths to one skill is a finding, not a
    detail: keying by name alone silently dropped the second one, which is how a stale copy
    survives a conversion and then reads as a fork."""
    out = {}
    seen = set()
    for dirpath, dirnames, filenames in os.walk(str(root), followlinks=True):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED)
        if "SKILL.md" in filenames:
            real = os.path.realpath(dirpath)
            if real in seen:
                dirnames[:] = []
                continue
            seen.add(real)
            out.setdefault(Path(dirpath).name, []).append(str(Path(dirpath).relative_to(root)))
            dirnames[:] = []
    return out


def live_skills(root: Path) -> dict:
    """name -> the one relative path the fleet treats as this skill's home.

    Preference: a link into the canonical tree, then the shallowest path, then alphabetical.
    Stable, so the doctor does not flip between two paths on alternate runs."""
    out = {}
    canon = os.path.realpath(str(CANONICAL))
    for name, rels in name_paths(root).items():
        def rank(rel):
            inside = os.path.realpath(str(root / rel)).startswith(canon + os.sep)
            return (not inside, rel.count("/"), rel)
        out[name] = sorted(rels, key=rank)[0]
    return out


def tree_hash(d: Path) -> str:
    """Content hash of a skill package: relative paths + bytes, junk excluded."""
    h = hashlib.sha256()
    files = [p for p in d.rglob("*")
             if (p.is_file() or p.is_symlink())
             and p.name not in JUNK
             and "__pycache__" not in p.parts
             and not p.name.endswith(".pyc")]
    for p in sorted(files, key=lambda x: str(x.relative_to(d))):
        h.update(str(p.relative_to(d)).encode() + b"\0")
        if p.is_symlink():
            h.update(b"LINK:" + os.readlink(p).encode())
            continue
        try:
            h.update(p.read_bytes())
        except OSError:
            h.update(b"<unreadable>")
    return h.hexdigest()[:16]


def load_register() -> dict:
    if not REGISTER.is_file():
        raise SystemExit("skills-links: no register at %s — run with --convert first" % REGISTER)
    try:
        return json.loads(REGISTER.read_text())
    except (OSError, ValueError) as exc:
        raise SystemExit("skills-links: register unreadable: %s" % exc)


def load_state() -> dict:
    if STATE.is_file():
        try:
            return json.loads(STATE.read_text())
        except (OSError, ValueError):
            return {}
    return {}


def save_state(state: dict) -> None:
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, sort_keys=True))
    tmp.replace(STATE)


def backup_dir(profile: str, rel: str) -> Path:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    dest = BACKUPS / stamp / profile / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    return dest


class Plan(object):
    def __init__(self, quiet: bool) -> None:
        self.quiet = quiet
        self.actions = []
        self.conflicts = []

    def add(self, kind: str, profile: str, rel: str, detail: str, skill: str = "") -> None:
        self.actions.append({"kind": kind, "profile": profile, "rel": rel,
                             "detail": detail, "skill": skill or Path(rel).name})
        if kind == "conflict":
            self.conflicts.append(self.actions[-1])

    def say(self, msg: str) -> None:
        if not self.quiet:
            print(msg)


def build_plan(roots: dict, reg: dict, state: dict, plan: Plan) -> None:
    shared = reg.get("shared") or {}
    local = reg.get("local") or {}
    external = reg.get("external") or {}
    live = {name: live_skills(root) for name, root in roots.items()}

    # 1. externals: same real target from every profile, never touched
    for name, target in external.items():
        holders = [p for p, s in live.items() if name in s]
        bad = [p for p in holders if os.path.realpath(roots[p] / live[p][name]) != os.path.realpath(target)]
        if bad:
            plan.add("external-bad", ",".join(bad), name,
                     "resolves elsewhere than %s" % target, skill=name)
        elif not plan.quiet and holders:
            plan.add("external-ok", ",".join(holders), name, "-> %s" % target, skill=name)

    # 2. shared skills
    for name, meta in sorted(shared.items()):
        rel_c = meta["rel"]
        canon = CANONICAL / rel_c
        if not canon.is_dir():
            plan.add("canonical-missing", "-", rel_c, "declared shared, absent from the canonical tree", skill=name)
            continue
        hc = tree_hash(canon)
        hs = (state.get(name) or {}).get("hash")
        holders = [p for p, s in live.items() if name in s]
        # A profile that held this skill at the last reconcile and no longer does lost its link
        # (a delete, a curator archive, a botched update). Restoring it IS the repair. To retire a
        # shared skill from one profile on purpose, declare it `local` for that profile instead.
        for prof in sorted(set((state.get(name) or {}).get("profiles") or []) - set(holders)):
            if prof in roots and name not in (local.get(prof) or []):
                plan.add("link-missing", prof, rel_c,
                         "held at the last reconcile, now gone; should link canonical", skill=name)
        if not holders:
            if not (state.get(name) or {}).get("profiles"):
                plan.add("orphan", "-", rel_c, "in the canonical tree, loaded by no profile", skill=name)
            continue
        for prof in sorted(holders):
            target = roots[prof] / live[prof][name]
            if target.is_symlink():
                dest = os.path.realpath(target)
                if dest == os.path.realpath(canon):
                    continue
                plan.add("link-wrong", prof, live[prof][name], "-> %s" % os.readlink(target), skill=name)
                continue
            h = tree_hash(target)
            if h == hc:
                plan.add("link-duplicate", prof, live[prof][name], "identical copy of canonical", skill=name)
            elif hs is None:
                plan.add("link-converted", prof, live[prof][name],
                         "first reconcile: register declares %s as the canonical copy" % meta.get("from", "?"),
                         skill=name)
            elif h == hs and hc != hs:
                plan.add("link-stale", prof, live[prof][name], "older than canonical", skill=name)
            elif hs is not None and hc == hs and h != hs:
                plan.add("adopt", prof, live[prof][name], "moved alone; canonical takes it", skill=name)
            else:
                plan.add("conflict", prof, live[prof][name],
                         "both sides changed since the last reconcile (copy %s, canonical %s)" % (h, hc),
                         skill=name)

    # 2b. one profile holding the same skill name at two paths: one of them is a stale copy
    for prof, root in roots.items():
        for name, rels in sorted(name_paths(root).items()):
            if len(rels) < 2:
                continue
            keep = live[prof].get(name)
            extra = [r for r in rels if r != keep]
            plan.add("duplicate-path", prof, " + ".join(rels),
                     "loads %s twice; keeping %s" % (name, keep), skill=name)

    # 3. leftovers from an update that flattened a link
    for prof, root in roots.items():
        for s in live[prof]:
            for bak in (root / live[prof][s]).parent.glob(s + ".bak*"):
                if bak.is_symlink() and os.path.realpath(bak) == os.path.realpath(CANONICAL):
                    plan.add("stray-bak", prof, str(bak.relative_to(root)), "left by a flattening update", skill=s)

    # 4. a skill held by two profiles but in neither the shared nor the local declaration
    holders = {}
    for prof, s in live.items():
        for name in s:
            if name in external or name in shared:
                continue
            holders.setdefault(name, []).append(prof)
    for name, profs in sorted(holders.items()):
        if len(profs) < 2:
            continue
        if name in (local.get(profs[0]) or []):
            continue
        hashes = {p: tree_hash(roots[p] / live[p][name]) for p in profs}
        if len(set(hashes.values())) == 1:
            plan.add("unregistered-identical", ",".join(sorted(profs)), live[profs[0]][name],
                     "identical in %d profiles; can be adopted as shared" % len(profs), skill=name)
        else:
            plan.add("unregistered-fork", ",".join(sorted(profs)), live[profs[0]][name],
                     "differs across profiles and is undeclared — a human call, not a guess", skill=name)


def apply_plan(roots: dict, reg: dict, plan: Plan) -> None:
    shared = reg.get("shared") or {}
    state = load_state()
    by_kind = {}
    for a in plan.actions:
        by_kind.setdefault(a["kind"], []).append(a)

    # adopt first: it changes canonical, which every later action reads
    for a in by_kind.get("adopt", []):
        name, rel_c = a["skill"], shared[a["skill"]]["rel"]
        src = roots[a["profile"]] / a["rel"]
        dest = CANONICAL / rel_c
        if dest.exists():
            shutil.rmtree(str(dest))
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(str(src), str(dest), symlinks=True)
        state[name] = {"hash": tree_hash(dest), "from": a["profile"], "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        plan.say("  adopted %s from %s into the canonical tree" % (name, a["profile"]))
        # the adopter's copy is now the canonical content: turn it back into a link in this pass,
        # or the one profile that carried the edit is the one profile left unlinked
        target = roots[a["profile"]] / a["rel"]
        if target.exists() and not target.is_symlink():
            shutil.move(str(target), str(backup_dir(a["profile"], a["rel"])))
        if target.is_symlink():
            target.unlink()
        target.symlink_to(dest)

    for a in by_kind.get("unregistered-identical", []):
        name = a["skill"]
        profs = a["profile"].split(",")
        rel = live_skills(roots[profs[0]])[name]
        dest = CANONICAL / rel
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(str(roots[profs[0]] / rel), str(dest), symlinks=True)
        reg.setdefault("shared", {})[name] = {"rel": rel, "why": "identical in %d profiles; auto-shared" % len(profs)}
        shared[name] = reg["shared"][name]
        state[name] = {"hash": tree_hash(dest), "from": profs[0], "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        plan.say("  registered %s as shared (%d identical copies)" % (name, len(profs)))

    for kind in ("link-missing", "link-wrong", "link-duplicate", "link-stale", "link-converted"):
        for a in by_kind.get(kind, []):
            name = a["skill"]
            canon = CANONICAL / shared[name]["rel"]
            target = roots[a["profile"]] / a["rel"]
            if target.is_symlink() or target.exists():
                if target.is_dir() and not target.is_symlink():
                    b = backup_dir(a["profile"], a["rel"])
                    shutil.move(str(target), str(b))
                    plan.say("  replaced %s/%s (copy kept at %s)" % (a["profile"], a["rel"], b))
                else:
                    target.unlink()
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(canon)
            if kind != "link-missing":
                plan.say("  linked %s/%s -> canonical" % (a["profile"], a["rel"]))

    for a in by_kind.get("duplicate-path", []):
        name = a["skill"]
        keep = live_skills(roots[a["profile"]]).get(name)
        canon = CANONICAL / shared[name]["rel"] if name in shared else None
        for rel in [r for r in a["rel"].split(" + ") if r != keep]:
            extra = roots[a["profile"]] / rel
            if canon is not None and not extra.is_symlink() and extra.is_dir():
                if tree_hash(extra) != tree_hash(canon):
                    plan.say("  KEPT %s/%s: a second copy with different content, not a duplicate"
                             % (a["profile"], rel))
                    continue
                b = backup_dir(a["profile"], rel)
                shutil.move(str(extra), str(b))
                plan.say("  removed duplicate %s/%s (kept at %s)" % (a["profile"], rel, b))
            elif extra.is_symlink() or extra.is_dir():
                b = backup_dir(a["profile"], rel)
                shutil.move(str(extra), str(b))
                plan.say("  removed duplicate %s/%s" % (a["profile"], rel))

    for a in by_kind.get("stray-bak", []):
        p = roots[a["profile"]] / a["rel"]
        if p.is_symlink():
            p.unlink()
            plan.say("  removed leftover %s/%s" % (a["profile"], a["rel"]))

    for a in by_kind.get("orphan", []):
        plan.say("  note: %s is in the canonical tree but no profile loads it" % a["skill"])

    # refresh the baseline for everything the canonical tree now holds, and remember which
    # profiles held each skill, so a link that disappears later reads as a repair, not a silence
    now = {prof: live_skills(root) for prof, root in roots.items()}
    for name, meta in shared.items():
        d = CANONICAL / meta["rel"]
        if d.is_dir():
            entry = state.setdefault(name, {})
            entry["hash"] = tree_hash(d)
            entry["profiles"] = sorted(p for p, s in now.items() if name in s)
    save_state(state)
    REGISTER.write_text(json.dumps(reg, indent=1, sort_keys=True) + "\n")


def emit_plist(roots: dict, reg: dict) -> None:
    """WatchPaths on every directory whose entry list can change: the roots and the categories."""
    watched = [str(CANONICAL)]
    for root in roots.values():
        watched.append(str(root))
        for d in sorted(root.iterdir()):
            if d.is_dir() and not d.is_symlink() and d.name not in EXCLUDED:
                watched.append(str(d))
    seen, paths = set(), []
    for w in watched:
        if w not in seen:
            seen.add(w)
            paths.append(w)
    items = "\n".join("\t\t<string>%s</string>" % p for p in paths)
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_text("""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
\t<key>Label</key>
\t<string>com.hermes.skills-links</string>
\t<key>ProgramArguments</key>
\t<array>
\t\t<string>/usr/bin/env</string>
\t\t<string>python3</string>
\t\t<string>%s</string>
\t\t<string>--fix</string>
\t\t<string>--quiet</string>
\t</array>
\t<key>RunAtLoad</key>
\t<true/>
\t<key>WatchPaths</key>
\t<array>
%s
\t</array>
\t<key>StandardOutPath</key>
\t<string>%s</string>
\t<key>StandardErrorPath</key>
\t<string>%s</string>
\t<key>WorkingDirectory</key>
\t<string>%s</string>
</dict>
</plist>
""" % (Path(__file__).resolve(), items, LOG, LOG, HERMES))
    print("wrote %s with %d watched paths" % (PLIST, len(paths)))


def main() -> int:
    ap = argparse.ArgumentParser(description="one canonical skills tree, symlinked into every profile")
    ap.add_argument("--fix", action="store_true", help="repair instead of reporting")
    ap.add_argument("--quiet", action="store_true", help="print only changes and errors")
    ap.add_argument("--list", action="store_true", help="print what each profile loads, then exit")
    ap.add_argument("--emit-plist", action="store_true", help="regenerate the launchd agent")
    args = ap.parse_args()

    roots = profile_roots()
    if not CANONICAL.is_dir():
        print("skills-links: no canonical tree at %s" % CANONICAL, file=sys.stderr)
        return 2
    reg = load_register()

    if args.list:
        for prof, root in roots.items():
            s = live_skills(root)
            linked = sum(1 for r in s.values() if (root / r).is_symlink())
            print("%-16s %3d skills (%d linked to canonical)" % (prof, len(s), linked))
        return 0
    if args.emit_plist:
        emit_plist(roots, reg)
        return 0

    plan = Plan(args.quiet)
    build_plan(roots, reg, load_state(), plan)

    noisy = {"external-ok"}
    findings = [a for a in plan.actions if a["kind"] not in noisy]
    for a in plan.actions:
        if a["kind"] in noisy:
            plan.say("  %-12s %s" % ("external", a["skill"]))
        else:
            plan.say("  %-20s %-16s %-52s %s" % (a["kind"], a["profile"], a["rel"], a["detail"]))

    if args.fix:
        apply_plan(roots, reg, plan)
        left = [a for a in plan.actions if a["kind"] in ("conflict", "unregistered-fork", "external-bad", "canonical-missing")]
        if left:
            print("skills-links: %d finding(s) need a human decision:" % len(left), file=sys.stderr)
            for a in left:
                print("  %s %s: %s" % (a["kind"], a["skill"], a["detail"]), file=sys.stderr)
            return 1
        print("skills-links: %d action(s) applied; tree consistent" % len([a for a in plan.actions if a["kind"] not in noisy]))
        return 0

    if not findings:
        plan.say("skills-links: consistent — %d shared skills, %d profiles" % (len(reg.get("shared") or {}), len(roots)))
        return 0
    print("skills-links: %d finding(s). Run with --fix." % len(findings))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
