#!/usr/bin/env python3
"""fleet-check — the fleet's declared shape, diffed against the live machine.

WHY THIS EXISTS
    ~/.hermes/ARCHITECTURE.md records what IS. Nothing recorded what SHOULD BE, so
    every drift question ("does this bot still have the skills it needs?", "is this
    profile still on the documented model chain?", "did a plugin quietly turn itself
    on?") cost a reading pass and a judgment call. A one-person fleet cannot scale
    remembering. This makes the answer a diff.

WHAT IT READS
    ~/.hermes/fleet.yaml        the declaration (hand-editable, machine-writable)
    gen-architecture.py probes  the same skill/env/port primitives the CMDB uses
    hermes config / config.yaml the effective per-profile configuration
    launchctl list              which declared agents are loaded

RULES
    - A declared object that differs from the live one is drift.
    - A live object that is not declared at all is ALSO drift (never a skip):
      an unclassified profile, skill, env key, plugin or service is a finding.
    - A skill whose name exists in two profiles with different content is drift
      unless the profile declares it `tailored:` with a reason.
    - A check that cannot run is exit 2, never a zero. An instrument that cannot
      measure must not report a measurement.

EXIT
    0  no findings
    1  findings (the count is in the summary line)
    2  the tool itself could not run (no YAML loader, probes missing, bad file)

USAGE
    fleet-check              check, print findings, exit 0/1
    fleet-check --quiet      summary line only
    fleet-check --adopt      rewrite fleet.yaml from the live machine, print the delta
    fleet-check --only rail  one group only (rail, skills, env, model, plugins, services)

CALLED BY
    ~/.hermes/scripts/arch-watch.sh — event-driven from launchd WatchPaths, no timer.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

HOME = Path(os.path.expanduser("~"))
HERMES = HOME / ".hermes"
DECL = HERMES / "fleet.yaml"
PROBE = HERMES / "scripts" / "gen-architecture.py"
RAIL_POLICY = HERMES / "aux-rail-policy.json"
SKILL_UTILS = HERMES / "hermes-agent" / "agent" / "skill_utils.py"

# Only used when the checkout is not on this machine. The loader's own set wins.
_FALLBACK_EXCLUDED = frozenset({
    ".git", ".github", ".hub", ".archive", ".curator_backups", ".locks", ".hermes-dist",
    ".venv", "venv", "node_modules", "site-packages", "__pycache__",
    ".tox", ".nox", ".pytest_cache", ".mypy_cache", ".ruff_cache",
})


def excluded_skill_dirs() -> frozenset[str]:
    """Directory names the skill loader never descends into, read from the loader itself.

    A second hard-coded copy is how a checker drifts from the thing it checks: the loader
    starts pruning a directory, the checker keeps counting what is inside it, and the count
    becomes drift nobody can act on. `.archive/` and `.hub/` hold real SKILL.md trees — a
    copy of every skill that was ever replaced — so walking them invented 25 phantom forks
    and 330 phantom copies on 2026-12-12.

    Parsed rather than imported: importing agent.skill_utils would pull the agent package
    into a script that has to run on a bare interpreter. If the constant is there but cannot
    be read, that is a tool failure (exit 2), not a reason to fall back quietly — a silent
    stale exclusion set is the same lie as a check that passes while broken.
    """
    try:
        src = SKILL_UTILS.read_text(encoding="utf-8")
    except OSError:
        return _FALLBACK_EXCLUDED
    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        die(f"cannot parse {SKILL_UTILS}: {exc}")
    # Module-level literals, so a member like DIST_SWAP_DIR can be resolved instead of
    # failing the read. Only plain string/tuple constants are collected; anything else is
    # left out and caught below if the set actually needs it.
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
                        + (f"a module-level name this checker could not resolve ({why})"
                           if why else
                           "not a module-level literal this checker can resolve"))
                out.add(str(env[e.id]))
                continue
            try:
                out.add(str(ast.literal_eval(e)))
            except (ValueError, TypeError):
                die(f"EXCLUDED_SKILL_DIRS in {SKILL_UTILS} has an entry that is not a literal")
        return frozenset(out)
    die(f"EXCLUDED_SKILL_DIRS not found in {SKILL_UTILS} — the loader moved it, "
        "and a checker guessing at the exclusion set is worse than one that stops")

GROUPS = ("rail", "skills", "env", "model", "plugins", "services")


def die(msg: str) -> "NoReturn":  # type: ignore[valid-type]
    print(f"fleet-check: {msg}", file=sys.stderr)
    print("fleet-check: exiting 2 — this is a tool failure, not a clean fleet.", file=sys.stderr)
    raise SystemExit(2)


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

def profile_roots() -> dict[str, Path]:
    """Every directory that is actually a profile, plus the root profile.

    A profile is a directory that carries a config.yaml or a SOUL.md. A directory
    under profiles/ that carries neither is junk on disk, not a bot — it is
    reported as a stray, never adopted into the declaration.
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

    Dot-directories are excluded: `.deleted` is Hermes's own tombstone store for
    profiles that were removed, so it is expected state, not drift. A check that
    reports a known-owned directory on every run trains you to ignore its output,
    which is how a real finding gets missed.
    """
    pdir = HERMES / "profiles"
    if not pdir.is_dir():
        return []
    return [d for d in sorted(pdir.iterdir())
            if d.is_dir() and not d.name.startswith(".")
            and not ((d / "config.yaml").is_file() or (d / "SOUL.md").is_file())]


def tree_hash(root: Path) -> str:
    h = hashlib.sha256()
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        for fn in sorted(filenames):
            p = Path(dirpath) / fn
            rel = p.relative_to(root).as_posix()
            h.update(rel.encode())
            h.update(b"\0")
            try:
                if p.stat().st_size <= 4 * 1024 * 1024:
                    h.update(p.read_bytes())
                else:
                    h.update(str(p.stat().st_size).encode())
            except OSError:
                h.update(b"<unreadable>")
            h.update(b"\0")
    return h.hexdigest()[:12]


# The Hermes loader never indexes these (agent/skill_utils.EXCLUDED_SKILL_DIRS). A copy inside one
# is inert: counting it as a second copy invented forks between .archive/ and the live tree.
# Read from the loader rather than restated: a literal here drifts the moment the loader gains a
# directory, and that drift is silent — the count just stops describing the thing it names.
EXCLUDED_SKILL_DIRS = excluded_skill_dirs()


def skill_index(root: Path) -> dict[str, str]:
    """name -> content hash, for every skill the loader would actually index.

    followlinks=True because a shared skill is a symlink into ~/.hermes/skills-canonical
    (skills-links.py); realpath-deduped because two paths to one skill are one skill.
    """
    out: dict[str, str] = {}
    sroot = root / "skills"
    if not sroot.is_dir():
        return out
    seen_real: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(sroot, followlinks=True):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_SKILL_DIRS]
        if "SKILL.md" in filenames:
            d = Path(dirpath)
            real = os.path.realpath(d)
            if real in seen_real:  # duplicate name inside one profile
                out[d.name] = "DUP:" + out.get(d.name, real)
                dirnames[:] = []
                continue
            seen_real.add(real)
            name = d.name
            if name in out:  # duplicate name inside one profile
                out[name] = "DUP:" + out[name]
                dirnames[:] = []
                continue
            out[name] = tree_hash(d)
            dirnames[:] = []  # do not descend into a skill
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


def launchd_labels() -> set[str]:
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


# --------------------------------------------------------------------- checks

class Finding:
    __slots__ = ("group", "profile", "subject", "detail")

    def __init__(self, group: str, profile: str, subject: str, detail: str = ""):
        self.group, self.profile, self.subject, self.detail = group, profile, subject, detail

    def line(self) -> str:
        head = f"  {self.group:<16} {self.profile:<16} {self.subject}"
        return f"{head}  {self.detail}".rstrip()


def check(decl: dict, obs: dict[str, dict], roots: dict[str, Path], labels: set[str],
          probe, yaml) -> list[Finding]:
    f: list[Finding] = []
    dprof = decl.get("profiles") or {}

    # profiles: declared must exist, observed must be declared, stray dirs are junk
    for name in dprof:
        if name not in roots:
            f.append(Finding("profile missing", name, "directory", "declared but not on disk"))
    for name in roots:
        if name not in dprof:
            f.append(Finding("profile undeclared", name, str(roots[name]), "not in fleet.yaml"))
    for d in stray_dirs():
        f.append(Finding("stray dir", "-", str(d), "under profiles/, is not a profile (no config.yaml or SOUL.md)"))

    # skills: presence, undeclared, forks
    for name, prof in sorted(obs.items()):
        if name not in dprof:
            continue
        declared = set(dprof[name].get("skills") or [])
        live = prof["skills"]
        for s in sorted(declared - set(live)):
            f.append(Finding("skill missing", name, s, "declared, not on disk"))
        for s in sorted(set(live) - declared):
            f.append(Finding("skill undeclared", name, s, "on disk, not declared"))
        for s, h in live.items():
            if h.startswith("DUP:"):
                f.append(Finding("skill duplicate", name, s, "two directories with the same skill name"))

    # forks: one name, more than one content hash across profiles
    holders: dict[str, list[str]] = {}
    for name in sorted(obs):
        if name not in dprof:
            continue
        for s in obs[name]["skills"]:
            holders.setdefault(s, []).append(name)
    for s, profs in sorted(holders.items()):
        if len(profs) < 2:
            continue
        hashes = {p: obs[p]["skills"][s] for p in profs}
        counts = Counter(hashes.values())
        if len(counts) < 2:
            continue
        canon, n_canon = counts.most_common(1)[0]
        tie = n_canon == 1  # no copy agrees with any other
        for p, h in hashes.items():
            if h == canon and not tie:
                continue
            if s in ((dprof.get(p) or {}).get("tailored") or {}):
                continue
            detail = ("no copy agrees with any other" if tie
                      else f"differs from the {n_canon}-profile majority copy ({canon[:8]})")
            f.append(Finding("skill forked", p, s, detail))

    # env
    for name, prof in sorted(obs.items()):
        if name not in dprof:
            continue
        declared = set(dprof[name].get("env") or [])
        live = prof["env"]
        for k in sorted(declared - live):
            f.append(Finding("env missing", name, k, "declared, not in the profile .env"))
        for k in sorted(live - declared):
            f.append(Finding("env undeclared", name, k, "in .env, not declared"))

    # model
    for name, prof in sorted(obs.items()):
        if name not in dprof:
            continue
        want = dprof[name].get("model") or {}
        if want.get("main") and want["main"] != prof["model_main"]:
            f.append(Finding("model drift", name, "main",
                             f"live {prof['model_main'] or '(none)'} · declared {want['main']}"))
        wchain = list(want.get("chain") or [])
        if wchain and wchain != prof["model_chain"]:
            f.append(Finding("model drift", name, "fallback chain",
                             f"live {' > '.join(prof['model_chain']) or '(none)'} · declared {' > '.join(wchain)}"))

    # plugins
    for name, prof in sorted(obs.items()):
        if name not in dprof:
            continue
        want = dprof[name].get("plugins") or {}
        for key, live_key, label in (("enabled", "plugins_on", "on"), ("disabled", "plugins_off", "off")):
            w = sorted(want.get(key) or [])
            if not w and not prof[live_key]:
                continue
            if w != prof[live_key]:
                only_decl = sorted(set(w) - set(prof[live_key]))
                only_live = sorted(set(prof[live_key]) - set(w))
                bits = []
                if only_decl:
                    bits.append("declared not live: " + ", ".join(only_decl))
                if only_live:
                    bits.append("live not declared: " + ", ".join(only_live))
                f.append(Finding("plugin drift", name, f"{label}",
                                 " · ".join(bits) or "order differs"))

    # services
    dsvc: dict[str, dict] = {}
    for name, prof in sorted(dprof.items()):
        for entry in prof.get("services") or []:
            if isinstance(entry, dict) and entry.get("label"):
                dsvc[entry["label"]] = {**entry, "_profile": name}
            elif isinstance(entry, str):
                dsvc[entry] = {"label": entry, "_profile": name}
    for label, spec in sorted(dsvc.items()):
        want = (spec.get("expect") or "loaded").lower()
        is_loaded = label in labels
        if want == "loaded" and not is_loaded:
            f.append(Finding("service down", spec["_profile"], label, "declared loaded, not in launchctl"))
        if want == "unloaded" and is_loaded:
            f.append(Finding("service unexpected", spec["_profile"], label, "declared unloaded, is loaded"))
        port = spec.get("port")
        if port and want == "loaded" and is_loaded:
            if not probe.port_up(int(port)):
                f.append(Finding("service down", spec["_profile"], f"{label}:{port}", "loaded but the port does not answer"))
    for label in sorted(labels - set(dsvc)):
        f.append(Finding("service undeclared", "-", label, "loaded, not in fleet.yaml"))

    # Auxiliary rail — one declaration for the whole fleet, diffed against every live profile.
    # The policy names the rail each auxiliary.<slot> must match; a slot may differ only by being
    # listed in `exceptions` with its own provider/model. Drift is reported in both directions: a
    # slot that moved off the rail, and an exception declared for a slot no profile has (a stale
    # declaration is a claim nobody can act on).
    rail_decl = decl.get("aux_rail") or {}
    pol_path = Path(os.path.expanduser(str(rail_decl.get("policy") or RAIL_POLICY)))
    rail, exceptions = {}, {}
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

    # Fallback legs are a second surface of the same rail: a slot may only fall back to a provider
    # the policy sanctions. A leg outside the set is traffic leaving the one pipe the constitution
    # names, and it is invisible in the provider/model pair the check above reads.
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
                # the owner's chain rule: at most one leg per provider. A provider standing behind
                # itself is one outage counted twice, and a repeated leg is invisible to the
                # membership test above because every copy of it is sanctioned.
                for prov in sorted({p for p in chain if chain.count(p) > 1}):
                    f.append(Finding("rail drift", name, slot,
                                     f"fallback chain names '{prov}' {chain.count(prov)} times; "
                                     f"at most one leg per provider"))
    return f


# ---------------------------------------------------------------------- adopt

def render(decl: dict) -> str:
    L: list[str] = []
    a = L.append
    a("# fleet.yaml — the fleet's declared shape.")
    a("#")
    a("# fleet-check diffs this against the live machine. A declared object that differs")
    a("# is drift. A live object that is not declared here is ALSO drift: an unclassified")
    a("# profile, skill, env key, plugin or service is a finding, never a skip.")
    a("#")
    a("# To accept a change on purpose: fleet-check --adopt, then read the diff.")
    a("# Adoption preserves `tailored:`, `aux_rail:` and `services:` — those are intent,")
    a("# not snapshot. Never add a skill by hand to silence a finding you have not read.")
    a("")
    a(f'version: {decl.get("version", 1)}')
    a(f'declared_at: "{decl.get("declared_at", "")}"')
    a("")
    rail = decl.get("aux_rail") or {}
    if rail:
        a("aux_rail:")
        a("  # The declared rail lives in the policy file: one provider/model every aux slot must")
        a("  # match, plus named exceptions. fleet-check diffs each profile's live slots against it.")
        a(f"  policy: {rail.get('policy')}")
        a("")
    a("profiles:")
    for name, p in sorted((decl.get("profiles") or {}).items()):
        a(f"  {name}:")
        if p.get("root"):
            a(f"    root: {p['root']}")
        model = p.get("model") or {}
        if model:
            a("    model:")
            a(f"      main: {model.get('main') or 'null'}")
            chain = model.get("chain") or []
            if chain:
                a("      chain:")
                for c in chain:
                    a(f"        - {c}")
            else:
                a("      chain: []")
        plugins = p.get("plugins") or {}
        if plugins:
            a("    plugins:")
            for key in ("enabled", "disabled"):
                vals = plugins.get(key) or []
                if vals:
                    a(f"      {key}:")
                    for x in vals:
                        a(f"        - {x}")
                else:
                    a(f"      {key}: []")
        if p.get("services"):
            a("    services:")
            for s in p["services"]:
                if isinstance(s, str):
                    a(f"      - label: {s}")
                else:
                    a(f"      - label: {s.get('label')}")
                    if s.get("port"):
                        a(f"        port: {s['port']}")
                    if s.get("expect") and s["expect"] != "loaded":
                        a(f"        expect: {s['expect']}")
                        if s.get("why"):
                            a(f"        why: {s['why']}")
        for key in ("env", "skills"):
            vals = sorted(p.get(key) or [])
            if vals:
                a(f"    {key}:")
                for v in vals:
                    a(f"      - {v}")
            else:
                a(f"    {key}: []")
        tailored = p.get("tailored") or {}
        if tailored:
            a("    tailored:")
            for k, v in sorted(tailored.items()):
                a(f'      {k}: "{v}"')
        else:
            a("    tailored: {}")
        a("")
    return "\n".join(L).rstrip() + "\n"


def adopt(decl_path: Path, roots: dict[str, Path], obs: dict[str, dict], yaml) -> dict:
    old = {}
    if decl_path.is_file():
        try:
            old = yaml.safe_load(decl_path.read_text(encoding="utf-8")) or {}
        except Exception as exc:  # noqa: BLE001
            die(f"cannot parse the existing {decl_path}: {type(exc).__name__}: {exc}")
    old_profiles = old.get("profiles") or {}
    new_profiles = {}
    for name, prof in sorted(obs.items()):
        prev = old_profiles.get(name) or {}
        new_profiles[name] = {
            "root": str(roots[name]) if name == "default" else None,
            "model": {"main": prof["model_main"], "chain": prof["model_chain"]},
            "plugins": {"enabled": prof["plugins_on"], "disabled": prof["plugins_off"]},
            "services": prev.get("services") or [],
            "env": sorted(prof["env"]),
            "skills": sorted(prof["skills"]),
            "tailored": prev.get("tailored") or {},
        }
    out = {
        "version": old.get("version", 1),
        "declared_at": datetime.now().astimezone().strftime("%Y-%m-%d"),
        "aux_rail": old.get("aux_rail") or {},
        "profiles": new_profiles,
    }
    return out


def delta(old: dict, new: dict) -> list[str]:
    out = []
    op = old.get("profiles") or {}
    np_ = new.get("profiles") or {}
    for name in sorted(set(np_) - set(op)):
        out.append(f"  + profile {name} ({len(np_[name].get('skills') or [])} skills)")
    for name in sorted(set(op) - set(np_)):
        out.append(f"  - profile {name}")
    for name in sorted(set(op) & set(np_)):
        for key in ("skills", "env"):
            a, b = set(op[name].get(key) or []), set(np_[name].get(key) or [])
            for x in sorted(b - a):
                out.append(f"  + {name} {key}: {x}")
            for x in sorted(a - b):
                out.append(f"  - {name} {key}: {x}")
        if (op[name].get("model") or {}) != (np_[name].get("model") or {}):
            out.append(f"  ~ {name} model chain")
        if (op[name].get("plugins") or {}) != (np_[name].get("plugins") or {}):
            out.append(f"  ~ {name} plugins")
    return out


# ----------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(prog="fleet-check", description=__doc__.splitlines()[0])
    ap.add_argument("--adopt", action="store_true", help="rewrite fleet.yaml from the live machine")
    ap.add_argument("--quiet", action="store_true", help="summary line only")
    ap.add_argument("--only", choices=GROUPS, help="one group only")
    args = ap.parse_args()

    yaml = load_yaml()
    probe = load_probe()
    roots = profile_roots()
    obs = {name: observe(root, yaml, probe) for name, root in roots.items()}

    if args.adopt:
        # A declaration recorded from a machine that is mid-repair blesses the breakage as
        # the intended shape. Ask the skills doctor first; a tree that fails its own
        # consistency check is not a baseline.
        doc = HERMES / "scripts" / "skills-links.py"
        if doc.is_file():
            rc = subprocess.run([sys.executable, str(doc), "--quiet"],
                                capture_output=True, text=True).returncode
            if rc == 1:
                die("skills tree is inconsistent (skills-links.py reports findings). "
                    "Run `skills-links.py --fix` and settle any conflicts before --adopt.")
        old = {}
        if DECL.is_file():
            try:
                old = yaml.safe_load(DECL.read_text(encoding="utf-8")) or {}
            except Exception as exc:  # noqa: BLE001
                die(f"cannot parse the existing {DECL}: {type(exc).__name__}: {exc}")
        new = adopt(DECL, roots, obs, yaml)
        changes = delta(old, new)
        DECL.write_text(render(new), encoding="utf-8")
        print(f"fleet-check --adopt: wrote {DECL}")
        if changes:
            print(f"  {len(changes)} change(s) from the previous declaration:")
            for c in changes:
                print(c)
        else:
            print("  no change from the previous declaration")
        return 0

    if not DECL.is_file():
        die(f"no declaration at {DECL}. Run `fleet-check --adopt` once to record the current shape.")
    try:
        decl = yaml.safe_load(DECL.read_text(encoding="utf-8")) or {}
    except Exception as exc:  # noqa: BLE001
        die(f"cannot parse {DECL}: {type(exc).__name__}: {exc}")

    labels = launchd_labels()
    findings = check(decl, obs, roots, labels, probe, yaml)
    if args.only:
        findings = [x for x in findings if x.group.split()[0] == args.only.rstrip("s")]

    stamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    dprof = len(decl.get("profiles") or {})
    dsvc = sum(len(p.get("services") or []) for p in (decl.get("profiles") or {}).values())
    head = (f"fleet-check {stamp} — {len(findings)} finding(s); "
            f"declared {dprof} profiles / {dsvc} services; observed {len(roots)} profiles / {len(labels)} agents")
    print(head)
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
