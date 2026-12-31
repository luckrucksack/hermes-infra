#!/usr/bin/env python3
"""fleet-check — the fleet's intent, diffed against the live machine.

WHY THIS EXISTS
    fleet.yaml used to be a copy of the machine: every profile's skill list, env
    keys, model chain and plugin list were typed into it, and every copy was a
    place for the two to disagree. fleet-check read that copy and could only
    report drift where the copying drifted — a skill that was on disk and absent
    from the copy was a finding, but a skill that was on disk and absent from the
    REGISTER was invisible, because the register was never the thing compared.

    This version reads each fact from its own authority and applies rules to it.
    fleet.yaml holds only what no file can answer: which jobs must be running and
    on which port, which profiles exist on purpose, and the exceptions.

WHAT IT READS, EACH FACT FROM ITS OWN AUTHORITY
    <profile>/skills/ + skills-canonical   the skills tree and the shared links
    skills-register.json                   shared/local/external classification
    skills-canonical/.links-state.json     holders recorded at the last reconcile
    <profile>/.env                        the env keys (observed, not declared)
    <profile>/config.yaml                  model chain and plugins (observed)
    launchctl list                         the running jobs
    fleet.yaml                             the intent

RULES (apply, never equality)
    profiles   a declared profile with no directory, or a directory with no block,
               or a directory under profiles/ that is not a profile at all
               a declared profile with no `machine:` or no `purpose:` — placement
               and purpose are the two facts a name cannot supply, and a missing
               one is how a bot ends up on the wrong machine
               a profile declared for the other machine is not missing here: it is
               elsewhere on purpose
    skills     a skill on disk that no register entry classifies
               a shared skill with no copy in canonical/, or not linked as a
               symlink into the profiles that hold it
               a profile that held a shared skill at the last reconcile and no
               longer does, naming the path and the register line
               a skill loaded twice under one name in one profile
    services   a declared job not running, a retired job running, a running
               com.hermes/ai.hermes job that is neither in the intent nor retired
               a host with no launchctl (the box) reports the service group as
               cannot-check and still runs the other groups
    rail       each aux slot against aux-rail-policy.json (as before)

    Nothing here compares the machine to a snapshot of the machine. The only
    snapshot is the register and the reconcile record, both of which are
    declarations, not observations; a tool that repairs them (skills-links --fix)
    writes them from the tree, and it is the only thing that may.

EXIT
    0  clean
    1  findings
    2  the tool itself could not run (no YAML loader, missing probe, bad file).
       A checker that cannot read the declaration reports nothing, not zero.

USAGE
    fleet-check                  check, print findings, exit 0/1
    fleet-check --quiet          summary line only
    fleet-check --only skill     one group only (profile, skill, service, rail)
    fleet-check --propose        print the service diff and the counts; writes nothing
    fleet-check --decl PATH      read a different declaration (audit/tooling)

CALLED BY
    ~/.hermes/scripts/arch/arch-watch.sh — event-driven from launchd WatchPaths, no timer.
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path(os.path.expanduser("~"))
HERMES = HOME / ".hermes"
DECL = HERMES / "fleet.yaml"
PROBE = HERMES / "scripts" / "arch" / "gen-architecture.py"
RAIL_POLICY = HERMES / "aux-rail-policy.json"
REGISTER = HERMES / "skills-register.json"
RECONCILE = HERMES / "skills-canonical" / ".links-state.json"
SKILL_UTILS = HERMES / "hermes-agent" / "agent" / "skill_utils.py"
CANONICAL = HERMES / "skills-canonical"

GROUPS = ("profile", "skill", "service", "rail")


def die(msg: str) -> "NoReturn":  # type: ignore[valid-type]
    print(f"fleet-check: {msg}", file=sys.stderr)
    print("fleet-check: exiting 2 — this is a tool failure, not a clean fleet.", file=sys.stderr)
    raise SystemExit(2)


# Which machine this run is looking at. The declaration ships to both homes, so the
# check has to know which half of it applies here: a profile declared for the other
# machine is not missing, it is elsewhere on purpose. `sys.platform` rather than the
# hostname, because a hostname is a label someone can change and the kernel is not.
MACHINE = "mac" if sys.platform == "darwin" else "box"


def load_yaml():
    first = None
    try:
        import hermes_yaml as y  # the loader the CLI itself uses
        return y
    except ImportError as exc:
        first = exc
    try:
        import yaml as y  # noqa: PLC0415
        return y
    except ImportError:
        die(f"no YAML loader on this interpreter (hermes_yaml: {first}; yaml: ImportError). "
            "Run it through ~/.hermes/bin/fleet-check, which picks one that has it.")


def load_probe():
    if not PROBE.is_file():
        die(f"probe source missing: {PROBE}")
    spec = importlib.util.spec_from_file_location("gen_architecture", PROBE)
    if spec is None or spec.loader is None:
        die(f"cannot load probe module: {PROBE}")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as exc:  # noqa: BLE001 — a broken probe is a tool failure
        die(f"probe module failed to import: {type(exc).__name__}: {exc}")
    return mod


# ---------------------------------------------------------------- observation

def excluded_skill_dirs() -> frozenset[str]:
    """Directory names the skill loader never descends into, read from the loader itself.

    A second hard-coded copy is how a checker drifts from the thing it checks. If the
    constant cannot be read, that is a tool failure (exit 2), not a reason to fall back
    quietly — a silent stale exclusion set is the same lie as a check that passes while
    broken. `.archive/` and `.hub/` hold real SKILL.md trees, so walking them invented
    phantom forks before.
    """
    try:
        src = SKILL_UTILS.read_text(encoding="utf-8")
    except OSError:
        return frozenset({".git", ".github", ".hub", ".archive", ".curator_backups", ".locks",
                          ".hermes-dist", ".venv", "venv", "node_modules", "site-packages",
                          "__pycache__", ".tox", ".nox", ".pytest_cache", ".mypy_cache",
                          ".ruff_cache"})
    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        die(f"cannot parse {SKILL_UTILS}: {exc}")
    env: dict[str, object] = {}
    unresolved: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                env[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError) as exc:
                unresolved[node.targets[0].id] = f"{type(exc).__name__}: {exc}"
                continue
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(getattr(t, "id", None) == "EXCLUDED_SKILL_DIRS" for t in node.targets):
            continue
        val = node.value
        if isinstance(val, ast.Call) and val.args:  # frozenset((...)) / set([...])
            val = val.args[0]
        elts = getattr(val, "elts", None)
        if elts is None:
            die(f"EXCLUDED_SKILL_DIRS in {SKILL_UTILS} is not a collection literal")
        out: set[str] = set()
        for e in elts:
            if isinstance(e, ast.Name):
                if e.id not in env:
                    why = unresolved.get(e.id)
                    die(f"EXCLUDED_SKILL_DIRS in {SKILL_UTILS} names {e.id}, which is "
                        + (f"a module-level name this checker could not resolve ({why})" if why
                           else "not a module-level literal this checker can resolve"))
                out.add(str(env[e.id]))
                continue
            try:
                out.add(str(ast.literal_eval(e)))
            except (ValueError, TypeError):
                die(f"EXCLUDED_SKILL_DIRS in {SKILL_UTILS} has an entry that is not a literal")
        return frozenset(out)
    die(f"EXCLUDED_SKILL_DIRS not found in {SKILL_UTILS} — the loader moved it, "
        "and a checker guessing at the exclusion set is worse than one that stops")


EXCLUDED_SKILL_DIRS = excluded_skill_dirs()


def profile_roots() -> dict[str, Path]:
    """Every directory that is actually a profile, plus the root profile.

    A profile is a directory carrying a config.yaml or a SOUL.md. A directory under
    profiles/ that carries neither is junk on disk, reported as a stray, never adopted.
    """
    out: dict[str, Path] = {}
    if (HERMES / "config.yaml").is_file():
        out["default"] = HERMES
    pdir = HERMES / "profiles"
    if pdir.is_dir():
        for d in sorted(pdir.iterdir()):
            if d.is_dir() and ((d / "config.yaml").is_file() or (d / "SOUL.md").is_file()):
                out[d.name] = d
    return out


def stray_dirs() -> list[Path]:
    """Directories under profiles/ that are not profiles.

    Dot-directories are excluded: `.deleted` is Hermes's own tombstone store for removed
    profiles, so it is expected state, not drift. A check that reports a known-owned
    directory every run trains you to ignore its output.
    """
    pdir = HERMES / "profiles"
    if not pdir.is_dir():
        return []
    return [d for d in sorted(pdir.iterdir())
            if d.is_dir() and not d.name.startswith(".")
            and not ((d / "config.yaml").is_file() or (d / "SOUL.md").is_file())]


def skill_index(root: Path) -> dict[str, list[Path]]:
    """skill name -> every path the loader would index for it, deduped by real path.

    Two paths to one real directory are one skill (a symlink and its target). Two
    different directories with the same name are a duplicate and stay two paths.
    """
    out: dict[str, list[Path]] = {}
    seen_real: set[str] = set()
    sroot = root / "skills"
    if not sroot.is_dir():
        return out
    for dirpath, dirnames, filenames in os.walk(sroot, followlinks=True):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_SKILL_DIRS]
        if "SKILL.md" in filenames:
            d = Path(dirpath)
            real = os.path.realpath(d)
            if real in seen_real:
                dirnames[:] = []
                continue
            seen_real.add(real)
            out.setdefault(d.name, []).append(d)
            dirnames[:] = []  # a skill is not a category
    return out


def read_config(root: Path, yaml):
    cfg = root / "config.yaml"
    if not cfg.is_file():
        return None
    try:
        return yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
    except Exception as exc:  # noqa: BLE001
        die(f"cannot parse {cfg}: {type(exc).__name__}: {exc}")


def observe(root: Path, yaml, probe) -> dict:
    cfg = read_config(root, yaml) or {}
    aux = cfg.get("auxiliary") or {}
    chain = []
    for f in cfg.get("fallback_providers") or []:
        if isinstance(f, dict):
            chain.append(f"{f.get('provider')}/{f.get('model')}")
    model = cfg.get("model") or {}
    plugins = cfg.get("plugins") or {}
    return {
        "skills": skill_index(root),
        "env": set(probe.env_keys(root / ".env")),
        "model_main": str(model.get("default") or ""),
        "model_chain": chain,
        "plugins_on": sorted(plugins.get("enabled") or []),
        "plugins_off": sorted(plugins.get("disabled") or []),
        "aux": {k: {"provider": str(v.get("provider") or ""), "model": str(v.get("model") or ""),
                    "chain": [str(l.get("provider") or "") for l in (v.get("fallback_chain") or [])
                              if isinstance(l, dict)]}
                for k, v in aux.items() if isinstance(v, dict)},
    }


def launchd_labels() -> set[str] | None:
    """The loaded ``com.hermes``/``ai.hermes`` labels, or None where this host has no launchctl.

    None is "cannot look", never "nothing is loaded": on a Linux host (the box) there is no
    launchd, and answering with an empty set would read every declared job as down. A
    launchctl that exists and fails is still a die — that is a broken probe, not an absent one.
    """
    if shutil.which("launchctl") is None:
        return None
    try:
        out = subprocess.run(["launchctl", "list"], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError) as exc:
        die(f"launchctl list failed: {exc}")
    labels = set()
    for line in out.stdout.splitlines()[1:]:
        parts = line.split("\t")
        if len(parts) >= 3 and (parts[2].startswith("com.hermes.") or parts[2].startswith("ai.hermes.")):
            labels.add(parts[2])
    return labels


def skill_path(prof: str, rel: str) -> Path:
    """Where a shared skill's copy lives in a profile: the profile's skills tree + the canonical rel."""
    root = (HERMES / "skills") if prof == "default" else (HERMES / "profiles" / prof / "skills")
    return root / rel


def register_line(skill: str) -> str:
    """The line in skills-register.json that classifies a skill, for a finding that says where to look."""
    try:
        text = REGISTER.read_text(encoding="utf-8")
    except OSError:
        return "skills-register.json"
    for i, line in enumerate(text.splitlines(), 1):
        if re.match(r'^\s*"%s"\s*:' % re.escape(skill), line):
            return f"skills-register.json:{i}"
    return "skills-register.json"


def load_register() -> dict:
    if not REGISTER.is_file():
        die(f"no skills register at {REGISTER} — run skills-links.py --convert once")
    try:
        return json.loads(REGISTER.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        die(f"skills register unreadable: {type(exc).__name__}: {exc}")


def load_reconcile() -> dict:
    """The holders recorded at the last reconcile. A declaration, not an observation:
    skills-links.py writes it, and only its --fix path writes it from the tree."""
    if not RECONCILE.is_file():
        return {}
    try:
        return json.loads(RECONCILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# --------------------------------------------------------------------- checks

class Finding:
    __slots__ = ("group", "profile", "subject", "detail")

    def __init__(self, group: str, profile: str, subject: str, detail: str = ""):
        self.group, self.profile, self.subject, self.detail = group, profile, subject, detail

    def line(self) -> str:
        head = f"  {self.group:<16} {self.profile:<16} {self.subject}"
        return f"{head}  {self.detail}".rstrip()


def check(decl: dict, obs: dict[str, dict], roots: dict[str, Path], labels: set[str] | None,
          probe, yaml, reg: dict, state: dict) -> list[Finding]:
    f: list[Finding] = []
    dprof = decl.get("profiles") or {}

    # ---- profiles: the intent names the profiles that should exist, where each
    # belongs, and what it is for. Placement and purpose have no other owner, so a
    # missing one is a finding rather than a silence.
    for name, raw in sorted(dprof.items()):
        raw = raw or {}
        machine = str(raw.get("machine") or "").strip()
        if machine not in ("mac", "box", "both"):
            f.append(Finding("profile no machine", name, machine or "-",
                             "fleet.yaml declares no machine: (mac, box or both)"))
        if not str(raw.get("purpose") or "").strip():
            f.append(Finding("profile no purpose", name, "-", "fleet.yaml declares no purpose:"))
        if name in roots:
            continue
        if machine in ("mac", "box") and machine != MACHINE:
            continue  # declared for the other machine: elsewhere on purpose
        f.append(Finding("profile missing", name, "directory", "declared, not on disk"))
    for name in roots:
        if name not in dprof:
            f.append(Finding("profile undeclared", name, str(roots[name]), "not in fleet.yaml"))
    for d in stray_dirs():
        f.append(Finding("stray dir", "-", str(d), "under profiles/, is not a profile (no config.yaml or SOUL.md)"))

    # ---- skills: every skill on disk must be classified somewhere
    shared = reg.get("shared") or {}
    external = reg.get("external") or {}
    local = reg.get("local") or {}
    for name, prof in sorted(obs.items()):
        if name not in dprof:
            continue
        for skill, paths in sorted(prof["skills"].items()):
            if len(paths) > 1:
                f.append(Finding("skill duplicate", name, skill,
                                 "loaded twice: " + " + ".join(str(p) for p in paths)))
            if skill in shared or skill in external or skill in set(local.get(name) or []):
                continue
            f.append(Finding("skill unclassified", name, skill,
                             f"on disk at {paths[0]}, not in skills-register.json as shared, "
                             f"local[{name}] or external"))

    # ---- shared: one canonical copy, and a symlink in every profile that holds it
    for skill, meta in sorted(shared.items()):
        rel = meta.get("rel") or ""
        canon = CANONICAL / rel
        where = register_line(skill)
        if not canon.is_dir():
            f.append(Finding("shared missing canonical", "-", rel,
                             f"declared shared at {where}, absent from the canonical tree"))
            continue
        for prof in sorted(obs):
            if prof not in dprof:
                continue
            paths = obs[prof]["skills"].get(skill)
            if not paths:
                continue
            for p in paths:
                if not p.is_symlink():
                    f.append(Finding("shared not linked", prof, str(skill_path(prof, rel)),
                                     f"declared shared at {where}, but a real copy; "
                                     f"replace it with a symlink to {canon}"))
                elif os.path.realpath(p) != os.path.realpath(canon):
                    f.append(Finding("shared link wrong", prof, str(skill_path(prof, rel)),
                                     f"declared shared at {where}, resolves to {os.path.realpath(p)}"))
        for prof in sorted((state.get(skill) or {}).get("profiles") or []):
            if prof in obs and skill not in obs[prof]["skills"]:
                f.append(Finding("shared link missing", prof, str(skill_path(prof, rel)),
                                 f"held at the last reconcile, not on disk; declared shared at {where}; "
                                 f"re-link with `skills-links --fix`, or reclassify the skill "
                                 f"local to {prof} if the removal was the decision"))

    # ---- external: every holder must resolve to the one declared target
    for skill, target in sorted(external.items()):
        for prof in sorted(obs):
            if prof not in dprof:
                continue
            for p in obs[prof]["skills"].get(skill) or []:
                if os.path.realpath(p) != os.path.realpath(target):
                    f.append(Finding("external bad", prof, skill,
                                     f"resolves to {os.path.realpath(p)}, declared {target}"))

    # ---- services: the intent is the list of jobs that may be loaded
    dsvc: dict[str, dict] = {}
    for name, raw in sorted(dprof.items()):
        prof = raw or {}
        for entry in prof.get("services") or []:
            if isinstance(entry, dict) and entry.get("label"):
                dsvc[entry["label"]] = {**entry, "_profile": name}
            elif isinstance(entry, str):
                dsvc[entry] = {"label": entry, "_profile": name}
    retired = {(e.get("label") if isinstance(e, dict) else e)
               for e in ((decl.get("retired") or {}).get("services") or []) if e}
    retired = {l for l in retired if l}
    # A host without launchctl (the box) cannot look at services: skip the label comparisons
    # rather than reading every declared job as down. main() prints the cannot-check line.
    if labels is not None:
        for label, spec in sorted(dsvc.items()):
            want = (spec.get("expect") or "loaded").lower()
            is_loaded = label in labels
            if want == "loaded" and not is_loaded:
                f.append(Finding("service down", spec["_profile"], label, "declared loaded, not in launchctl"))
            if want == "unloaded" and is_loaded:
                f.append(Finding("service unexpected", spec["_profile"], label, "declared unloaded, is loaded"))
            port = spec.get("port")
            if port and want == "loaded" and is_loaded and not probe.port_up(int(port)):
                f.append(Finding("service down", spec["_profile"], f"{label}:{port}",
                                 "loaded but the port does not answer"))
        for label in sorted(retired):
            if label in labels:
                f.append(Finding("service retired", "-", label, "retired in fleet.yaml, but loaded"))
        for label in sorted(labels - set(dsvc) - retired):
            f.append(Finding("service undeclared", "-", label, "loaded, not in fleet.yaml and not retired"))

    # ---- Auxiliary rail: one declaration for the whole fleet, diffed against every live profile.
    # The policy names the rail each auxiliary.<slot> must match; a slot may differ only by being
    # listed in `exceptions` with its own provider/model. Drift is reported in both directions.
    rail_decl = decl.get("aux_rail") or {}
    pol_path = Path(os.path.expanduser(str(rail_decl.get("policy") or RAIL_POLICY)))
    rail, exceptions = {}, {}
    pol: dict = {}
    if pol_path.is_file():
        try:
            pol = json.loads(pol_path.read_text(encoding="utf-8"))
            rail = pol.get("rail") or {}
            exceptions = pol.get("exceptions") or {}
        except (OSError, ValueError) as exc:
            f.append(Finding("rail unreadable", "-", str(pol_path), f"{type(exc).__name__}: {exc}"))
    else:
        f.append(Finding("rail unreadable", "-", str(pol_path), "policy file missing"))

    want = (str(rail.get("provider") or ""), str(rail.get("model") or ""))
    if want != ("", ""):
        seen_slots: set[str] = set()
        for name, prof in sorted(obs.items()):
            if name not in dprof:
                continue
            for slot, spec in sorted(prof["aux"].items()):
                seen_slots.add(slot)
                got = (str(spec.get("provider") or "auto"), str(spec.get("model") or ""))
                exc = exceptions.get(slot)
                if exc:
                    ew = (str(exc.get("provider") or ""), str(exc.get("model") or ""))
                    if got != ew:
                        f.append(Finding("rail drift", name, slot,
                                         f"live {got[0]}/{got[1]}, exception declares {ew[0]}/{ew[1]}"))
                elif got != want:
                    f.append(Finding("rail drift", name, slot,
                                     f"live {got[0]}/{got[1]}, declared rail {want[0]}/{want[1]}"))
        for slot in sorted(set(exceptions) - seen_slots):
            f.append(Finding("rail drift", "-", slot,
                             "exception declared but no profile has that aux slot"))

    legs = {str(x) for x in (pol.get("fallback_legs") or [])}
    if legs:
        for name, prof in sorted(obs.items()):
            if name not in dprof:
                continue
            for slot, spec in sorted(prof["aux"].items()):
                chain = [str(x) for x in (spec.get("chain") or []) if x]
                for prov in chain:
                    if prov not in legs:
                        f.append(Finding("rail drift", name, slot,
                                         f"fallback leg '{prov}' is not a sanctioned leg "
                                         f"({', '.join(sorted(legs))})"))
                for prov in sorted({p for p in chain if chain.count(p) > 1}):
                    f.append(Finding("rail drift", name, slot,
                                     f"fallback chain names '{prov}' {chain.count(prov)} times; "
                                     f"at most one leg per provider"))
    return f


# ---------------------------------------------------------------------- propose

def propose(decl: dict, labels: set[str], probe) -> int:
    """Print what a human would have to decide about services. Writes nothing."""
    dsvc: dict[str, dict] = {}
    for name, raw in sorted((decl.get("profiles") or {}).items()):
        prof = raw or {}
        for entry in prof.get("services") or []:
            if isinstance(entry, dict) and entry.get("label"):
                dsvc[entry["label"]] = {**entry, "_profile": name}
            elif isinstance(entry, str):
                dsvc[entry] = {"label": entry, "_profile": name}
    retired = {(e.get("label") if isinstance(e, dict) else e)
               for e in ((decl.get("retired") or {}).get("services") or []) if e}
    retired.discard(None)
    missing = sorted(l for l in dsvc if l not in labels)
    extra = sorted(l for l in labels - set(dsvc) - retired)
    print(f"fleet-check --propose: {len(dsvc)} declared, {len(labels)} loaded")
    for label in missing:
        print(f"  declared, not running: {label}  (declared by {dsvc[label]['_profile']})")
    for label in extra:
        print(f"  loaded, not in the intent: {label}")
        print("    decide: add it to the profile's services, or move it to retired: services with a why")
    return 0


# ----------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(prog="fleet-check", description=__doc__.splitlines()[0])
    ap.add_argument("--quiet", action="store_true", help="summary line only")
    ap.add_argument("--only", choices=GROUPS + tuple(g + "s" for g in GROUPS),
                    help="one group only")
    ap.add_argument("--propose", action="store_true",
                    help="print the service diff and counts; writes nothing")
    ap.add_argument("--adopt", action="store_true",
                    help="removed on purpose: it rewrote the declaration from the machine, "
                         "which is the drift this checker exists to catch")
    ap.add_argument("--decl", default=str(DECL),
                    help=f"read a different declaration (default: {DECL})")
    args = ap.parse_args()

    if args.adopt:
        print("fleet-check: --adopt is gone, deliberately.", file=sys.stderr)
        print("  It regenerated the declaration from the live machine, so a checker run "
              "after an adopt could not find the drift the adopt blessed.", file=sys.stderr)
        print("  Use --propose to see what a human would have to decide, then write that "
              "decision into fleet.yaml or skills-register.json.", file=sys.stderr)
        raise SystemExit(2)

    decl_path = Path(os.path.expanduser(args.decl))
    yaml = load_yaml()
    probe = load_probe()
    roots = profile_roots()
    obs = {name: observe(root, yaml, probe) for name, root in roots.items()}
    reg = load_register()
    state = load_reconcile()

    if args.propose:
        if not decl_path.is_file():
            die(f"no declaration at {decl_path}")
        decl = yaml.safe_load(decl_path.read_text(encoding="utf-8")) or {}
        labels = launchd_labels()
        if labels is None:
            die("no launchctl on this host, so there is no service diff to propose")
        return propose(decl, labels, probe)

    if not decl_path.is_file():
        die(f"no declaration at {decl_path}. fleet.yaml is the intent: list the services the "
            "default profile expects running, the profiles that should exist, and any retired labels.")
    try:
        decl = yaml.safe_load(decl_path.read_text(encoding="utf-8")) or {}
    except Exception as exc:  # noqa: BLE001
        die(f"cannot parse {decl_path}: {type(exc).__name__}: {exc}")

    labels = launchd_labels()
    findings = check(decl, obs, roots, labels, probe, yaml, reg, state)
    if args.only:
        want = args.only[:-1] if args.only.endswith("s") and args.only[:-1] in GROUPS else args.only
        findings = [x for x in findings if x.group == want]

    stamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    dprof = len(decl.get("profiles") or {})
    dsvc = sum(len((p or {}).get("services") or []) for p in (decl.get("profiles") or {}).values())
    agents = len(labels) if labels is not None else 0
    head = (f"fleet-check {stamp} on {MACHINE} — {len(findings)} finding(s); "
            f"declared {dprof} profiles / {dsvc} services "
            f"({sum(1 for p in (decl.get('profiles') or {}).values() if str((p or {}).get('machine') or '').strip() in (MACHINE, 'both'))} belong here); "
            f"observed {len(roots)} profiles / {agents} agents")
    print(head)
    if labels is None:
        print("  service group: cannot check — no launchctl on this host (Linux); the profile, "
              "skill and rail groups still ran")
    if str(decl_path) != str(DECL):
        print(f"  (reading {decl_path})")
    if findings and not args.quiet:
        print("")
        for x in findings:
            print(x.line())
        by: dict[str, int] = {}
        for x in findings:
            by[x.group] = by.get(x.group, 0) + 1
        print("")
        print("  by group: " + " · ".join(f"{k} {v}" for k, v in sorted(by.items(), key=lambda kv: -kv[1])))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
