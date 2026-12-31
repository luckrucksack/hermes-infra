#!/usr/bin/env python3
"""gen-architecture.py — regenerate ~/.hermes/ARCHITECTURE.md from the live machine.

WHY THIS EXISTS
    A hand-written architecture doc is stale the moment it is written. The previous
    one claimed v0.23.1 / three profiles / 2200-char memory caps while the machine
    was on v0.23.6 with eight profiles and 3000. Every LLM that read it acted on
    wrong facts. So the facts here are PROBED, never typed. The only hand-maintained
    content is ~/.hermes/fleet.yaml — one sentence per bot saying what it is for and
    which machine it belongs to, which are the things a probe cannot discover.

WHAT IT WRITES
    ~/.hermes/ARCHITECTURE.md                  full doc, canonical
    ~/.hermes/profiles/<p>/ARCHITECTURE.md      copy in every profile so any bot finds it
    ~/.hermes/ARCHITECTURE.digest.md           compact version for cheap injection
    ~/.hermes/architecture-state.json          machine-readable, for diffing week to week
    every SOUL.md                               from ~/.hermes/doctrine.md plus that bot's BOT.md,
                                                with the ARCH-POINTER block; hand-editing a SOUL.md
                                                is overwritten (edit doctrine.md or BOT.md instead)
    the ROUTING block in the model-routing skill  rendered from ~/.hermes/config.yaml, so the
                                                declared routing cannot drift from the live config
    fleet-sync was the old owner of the SOUL rule block; it is retired here because one join
    belongs in one generator, and this one already runs on every change.

EXIT: 0 when the doc was written. 1 only when it could not be written. A single
    failed probe degrades that one line to "unavailable" and does not fail the run —
    an architecture doc missing one port is useful; a crashed generator is not.

CALLED BY: two event-driven launchd agents, never a timer —
    com.hermes.arch-watch (WatchPaths on config/plugins/scripts/skills/profiles)
    and com.hermes.update-watch (fires when the checkout's version markers change).
    A weekly timer was tried and quietly stopped firing while the laptop slept.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERMES = Path(os.path.expanduser("~/.hermes"))
PROFILES = HERMES / "profiles"
NOW = datetime.now().astimezone()

# ---------------------------------------------------------------------------
# The one hand-maintained section. Purpose, not state — a probe cannot know this.
# ---------------------------------------------------------------------------
# Purposes and placement moved to ~/.hermes/fleet.yaml, the declaration that ships
# to both homes: a purpose written in two files is a bug, and this one lived in a
# machine-local script that a reader of the shipped declaration never sees.
# BOT_NOTES survives only as a fallback for a profile fleet.yaml does not name.
BOT_NOTES: dict[str, str] = {}


def read_fleet(path: Path | None = None) -> dict[str, dict]:
    """Read `profiles:` out of fleet.yaml: {name: {"machine": ..., "purpose": ...}}.

    Hand-parsed rather than through a YAML import: this module runs from launchd
    with a thin PATH, and the shape it needs is two scalars per profile. A profile
    whose scalars cannot be read comes back empty, and fleet-check — not this
    generator — is where that becomes a finding.
    """
    path = path or (Path.home() / ".hermes" / "fleet.yaml")
    block = section(read_yaml_keys(path), "profiles") or ""
    out: dict[str, dict] = {}
    name: str | None = None
    for line in block.splitlines():
        m = re.match(r"^  ([A-Za-z0-9][\w.-]*):[ \t]*$", line)
        if m:
            name = m.group(1)
            out[name] = {"machine": "", "purpose": ""}
            continue
        if name is None:
            continue
        m = re.match(r"^    (machine|purpose):[ \t]*(.*?)[ \t]*$", line)
        if m:
            out[name][m.group(1)] = m.group(2).strip().strip("'\"")
    return out


SERVICE_HINTS = {
    8642: "gateway (Discord / API / WebUI connectivity)",
    8787: "webui — Hermex, reachable from the iPhone over Tailscale",
    9119: "dashboard — xterm PTY chat served from `hermes_cli/web_dist` (the "
          "Webapp bundle is NOT served here) — Chris's daily chat surface",
    8430: "LLM router — 3-deep chain for memory extraction",
    9377: "camofox stealth browser",
    8080: "searxng self-hosted search",
    30000: "Foundry VTT (ttrpg)",
}

# The per-profile memory gateways are deliberately NOT in SERVICE_HINTS. Their ports
# are assigned per profile and recorded by the plugin beside each store, so they are
# read (probe_memory_stores) rather than listed. Three literals sat here for months and
# went wrong the moment every profile got its own store: the doc printed three
# gateways for eleven profiles, and a reader would have taken three for the whole
# memory layer.
MEMORY_ROOT = Path(os.path.expanduser(
    os.environ.get("MEMORY_TENCENTDB_ROOT") or "~/.memory-tencentdb"))
MEMORY_PORT_RECORD = ".gateway-port"


def run(cmd: list[str] | str, timeout: int = 15) -> str | None:
    """Run a command, return stripped stdout or None. Never raises."""
    try:
        r = subprocess.run(
            cmd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=timeout
        )
        return (r.stdout or "").strip() or None
    except (subprocess.SubprocessError, OSError):
        return None


_PROBE_HOSTS: list[str] | None = None


def probe_hosts() -> list[str]:
    """Addresses a service may be bound to, from the one place that owns the rule.

    The gateway binds `API_SERVER_HOST`, a Tailscale address, and answers nothing on
    127.0.0.1, so a loopback-only probe wrote a healthy service into this doc as
    `down`. Four files each carried their own copy of that wrong assumption
    (2026-12-23, found by sweeping for it); it now lives in `scripts/checks/port-up`, and this
    asks that script rather than reading `.env` a fifth time.

    A helper that cannot be read must not read as ten dead services and must not stop
    the doc being written at all, so the port list falls back to loopback alone and the
    degradation is named in the doc's own "Probes that could not read" section.
    """
    global _PROBE_HOSTS
    if _PROBE_HOSTS is not None:
        return _PROBE_HOSTS
    hosts: list[str] = []
    try:
        r = subprocess.run([str(HERMES / "scripts" / "checks" / "port-up"), "--hosts"],
                           capture_output=True, text=True, timeout=15)
        if r.returncode == 0:
            hosts = r.stdout.split()
    except (OSError, subprocess.SubprocessError):
        hosts = []
    if not hosts:
        UNREAD.append("service ports — scripts/checks/port-up could not be read, so every port "
                      "below was probed on loopback alone: a service bound elsewhere reads "
                      "`down` here while it is healthy")
        hosts = ["127.0.0.1"]
    _PROBE_HOSTS = hosts
    return hosts


def port_up(port: int) -> bool:
    for host in probe_hosts():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.6)
            try:
                if s.connect_ex((host, port)) == 0:
                    return True
            except OSError as exc:
                # A socket error on one address says nothing about the next, so
                # try it; record the failure for the doc's unread report rather
                # than dropping it.
                unread(f"port probe {host}:{port}", exc)
                continue
    return False


# Lookups that could not be read. The doc renders these instead of leaving a value
# quietly `unknown`: absence has to read as absence, and a probe that never got to
# look is not a probe that found nothing. The doc is the channel because arch-watch
# runs this generator with 2>&1, so a line written to stderr is merged into the
# summary it greps and then dropped — stderr here is no record at all.
UNREAD: list[str] = []

# A launchd exit status belongs to the PREVIOUS instance of a job, so a running job can
# carry a nonzero one beside a live pid. Two of those values are deliberate restarts, and
# a reader who does not know reads a healthy service as a fault: -15 is stack-update's
# staleness restart (a SIGTERM by design) and 75 is the gateway's own restart request
# (GATEWAY_SERVICE_RESTART_EXIT_CODE, EX_TEMPFAIL, in hermes_cli/gateway.py).
EXIT_NOTES = {
    "-15": " (SIGTERM by design: a staleness restart, not a fault)",
    "75": " (EX_TEMPFAIL by design: the gateway's own restart request, not a fault)",
}


def unread(what: str, exc: BaseException) -> None:
    """Record a lookup that failed, for the doc's own report."""
    UNREAD.append(f"{what} — {type(exc).__name__}: {exc}")


def read_yaml_keys(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def section(text: str, key: str) -> str | None:
    """Grab a top-level YAML block's text. Horizontal whitespace only — a bare \\s
    in these patterns eats newlines and captures the next key as a value."""
    # `\Z` as well as `^\S`: the last top-level block in a file has no following
    # key to stop at, and a lookahead that can never match fails the whole search.
    m = re.search(rf"^{re.escape(key)}:[ \t]*\n(.*?)(?=^\S|\Z)", text, re.M | re.S)
    return m.group(1) if m else None


def scalar(text: str, key: str) -> str | None:
    m = re.search(rf"^[ \t]*{re.escape(key)}:[ \t]*(\S+)[ \t]*$", text, re.M)
    return m.group(1).strip("'\"") if m else None


# Read once, below the parsers it uses: fleet-check imports this module too, and a
# call above `section` would fail there before anything else ran.
FLEET_PROFILES = read_fleet()


def env_keys(path: Path) -> set[str]:
    keys = set()
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                keys.add(line.split("=", 1)[0].strip().replace("export ", ""))
    except OSError as exc:
        unread(f"env keys in {path}", exc)
    return keys


def skill_names(root: Path) -> set[str]:
    """Skill names under `root`, following symlinks.

    Most skills are symlinks into ~/.hermes/skills-canonical (a linker pass rewrites them),
    and pathlib's rglob() does NOT descend a linked directory — so a plain glob silently
    undercounts every canonicalised profile and reports the relink as skills disappearing.
    """
    out: set[str] = set()
    if not root.is_dir():
        return out
    seen: set[str] = set()
    stack: list[tuple[Path, int]] = [(root, 0)]
    while stack:
        d, depth = stack.pop()
        if depth > 4:
            continue
        try:
            key = os.path.realpath(d)
        except OSError as exc:
            unread(f"realpath of {d}", exc)
            continue
        if key in seen:
            continue
        seen.add(key)
        try:
            entries = list(os.scandir(d))
        except OSError as exc:
            unread(f"listing {d}", exc)
            continue
        for e in entries:
            if e.name.startswith("."):
                continue
            if e.is_dir(follow_symlinks=True):
                stack.append((Path(e.path), depth + 1))
            elif e.name == "SKILL.md":
                rel = Path(e.path).relative_to(root)
                out.add(str(rel.parent) if len(rel.parts) > 1 else rel.stem)
    return out


def du(path: Path) -> str:
    out = run(["du", "-sh", str(path)])
    return out.split()[0] if out else "?"


def probe_system() -> dict:
    ver = run(["hermes", "--version"], timeout=25) or ""
    vm = re.search(r"Hermes Agent (v[\d.]+ \([^)]+\)) · (\w+) · local (\w+)", ver)
    version, channel, commit = (vm.group(1), vm.group(2), vm.group(3)) if vm else (None, None, None)
    if not version:
        # A launchd context has a thin PATH and may not see the CLI shim. The checkout
        # itself always knows what is installed — read it rather than print "unavailable".
        root = Path.home() / ".hermes" / "hermes-agent"
        tag = (run(["git", "-C", str(root), "describe", "--tags", "--abbrev=0"], timeout=20) or "").strip()
        sha = (run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], timeout=20) or "").strip()
        if tag:
            version, channel, commit = tag, "git", sha or "?"
    sw = run(["sw_vers", "-productVersion"]) or "?"
    return {
        "hermes_version": version or "unavailable",
        "hermes_channel": channel or "?",
        "hermes_commit": commit or "?",
        "macos": sw,
        "arch": (run(["uname", "-m"]) or "?"),
        "hostname": socket.gethostname().split(".")[0],
    }


def probe_profile(name: str, root: Path) -> dict:
    cfg = read_yaml_keys(root / "config.yaml")
    plugins_block = section(cfg, "plugins") or ""
    enabled = re.findall(r"^\s*-\s*([\w/.-]+)\s*$", plugins_block.split("disabled:")[0], re.M)
    disabled = re.findall(r"^\s*-\s*([\w/.-]+)\s*$",
                          plugins_block.split("disabled:")[-1] if "disabled:" in plugins_block else "", re.M)
    model_block = section(cfg, "model") or ""
    # The fallback list is its own top-level block; scanning the whole config also
    # scooped in the auxiliary section's provider/model pairs (measured 2026-12-17:
    # 22 matches in default's config, 2 of them the real chain).
    fb_block = section(cfg, "fallback_providers") or ""
    fallbacks = []
    for fm in re.finditer(r"-\s*provider:[ \t]*(\S+)\s*\n\s*model:[ \t]*(\S+)", fb_block):
        fallbacks.append(f"{fm.group(2)} via {fm.group(1)}")
    db = root / "state.db"
    return {
        "name": name,
        "model": scalar(model_block, "default") or "inherited",
        "provider": scalar(model_block, "provider") or scalar(cfg, "provider") or "inherited",
        "fallbacks": fallbacks,
        "memory_limit": scalar(cfg, "memory_char_limit") or "?",
        "user_limit": scalar(cfg, "user_char_limit") or "?",
        "plugins_enabled": sorted(set(enabled)),
        "plugins_disabled": sorted(set(disabled)),
        "env_keys": len(env_keys(root / ".env")),
        "skills": len(skill_names(root / "skills")),
        "soul": (root / "SOUL.md").is_file(),
        "db_size": du(db) if db.is_file() else None,
        "machine": (FLEET_PROFILES.get(name) or {}).get("machine", ""),
        "purpose": (FLEET_PROFILES.get(name) or {}).get("purpose") or BOT_NOTES.get(name, ""),
    }


def probe_cron(profile: str, root: Path) -> list[dict]:
    try:
        data = json.loads((root / "cron" / "jobs.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    jobs = data if isinstance(data, list) else data.get("jobs", [])
    out = []
    for j in jobs:
        sched = j.get("schedule") or {}
        out.append({
            "profile": profile,
            "name": j.get("name", "?"),
            "expr": sched.get("expr") or sched.get("display") or "?",
            "enabled": bool(j.get("enabled")),
            "script": j.get("script"),
            "no_agent": bool(j.get("no_agent")),
            "deliver": j.get("deliver"),
            "last_run": (j.get("last_run_at") or "")[:16],
            "last_status": j.get("last_status"),
        })
    return out


def probe_cron_all() -> list[dict]:
    """Every profile's roster. A doc that lists only the root profile's cron jobs is
    the reason nobody noticed the morning briefing lived somewhere else."""
    out = probe_cron("default", HERMES)
    if PROFILES.is_dir():
        for d in sorted(PROFILES.iterdir()):
            if d.is_dir() and not d.name.startswith("."):
                out += probe_cron(d.name, d)
    return out


def probe_software() -> list[dict]:
    """What is installed, probed. 'Latest' is NOT probed here: the generator runs on
    every config save, and a registry call in that path would make an edit hang.
    The last stack-update run carries the latest-known versions instead."""
    def git_short(p: Path) -> str | None:
        return run(["git", "-C", str(p), "rev-parse", "--short", "HEAD"], timeout=10)

    mem_pkg = (Path.home() / ".memory-tencentdb" / "node_modules" /
               "@tencentdb-agent-memory" / "memory-tencentdb" / "package.json")
    mem_ver = None
    try:
        mem_ver = json.loads(mem_pkg.read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError) as exc:
        unread(f"memory package version from {mem_pkg}", exc)
    md_ver = None
    m = re.search(r"^markitdown v([\d.]+)", run(["uv", "tool", "list"], timeout=25) or "", re.M)
    if m:
        md_ver = m.group(1)
    camo_tag = run(["git", "-C", str(HERMES / "camofox-browser"), "describe", "--tags",
                    "--abbrev=0"], timeout=10)
    brew_out = [x for x in (run(["brew", "outdated", "--quiet"], timeout=90) or "").splitlines() if x.strip()]
    pinned = [x for x in (run(["brew", "list", "--pinned"], timeout=90) or "").splitlines() if x.strip()]
    brew_unpinned = [x for x in brew_out if x not in pinned]
    if not brew_out:
        brew_state = "all current"
    elif brew_unpinned:
        brew_state = f"{len(brew_unpinned)} outdated"
    else:
        brew_state = f"all current ({len(pinned)} pinned behind)"
    foundry_ver = None
    try:
        foundry_ver = json.loads((Path("/Applications/FoundryVTT.app/Contents/Resources/app/"
                                        "package.json")).read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError) as exc:
        unread("FoundryVTT version", exc)

    return [
        {"name": "Hermes core", "key": "hermes",
         "installed": probe_system()["hermes_version"],
         "source": "git checkout `~/.hermes/hermes-agent`, stable channel",
         "updater": "`hermes update` (landing owned by post-update-land)"},
        {"name": "Plugins", "key": "plugins",
         "installed": f"{len(probe_plugins())} installed",
         "source": "`~/.hermes/plugins`, catalog/git provenance where recorded",
         "updater": "`hermes plugins update` (native 24h auto-apply is off: one updater, and it verifies)"},
        {"name": "Memory gateway", "key": "memory",
         "installed": mem_ver or "unavailable",
         "source": "npm `@tencentdb-agent-memory/memory-tencentdb` in `~/.memory-tencentdb`",
         "updater": "`npm update` + gateway restart + rollback"},
        {"name": "MarkItDown", "key": "markitdown",
         "installed": md_ver or "unavailable",
         "source": "uv tool (`~/.local/bin/markitdown`)",
         "updater": "`uv tool upgrade markitdown`"},
        {"name": "SearXNG", "key": "searxng",
         "installed": git_short(HERMES / "searxng-src") or "unavailable",
         "source": "git `~/.hermes/searxng-src`, tracks origin/master",
         "updater": "`scripts/services/searxng-update.sh` (pull + reinstall + health check)"},
        {"name": "camofox browser", "key": "camofox",
         "installed": f"{camo_tag or '?'} ({git_short(HERMES / 'camofox-browser') or '?'})",
         "source": "git `~/.hermes/camofox-browser` + npm, hand-tuned config",
         "updater": "fast-forward + npm install + restart; rollback on unhealthy"},
        {"name": "Hermex webui", "key": "webui",
         "installed": git_short(Path.home() / "hermes-webui") or "unavailable",
         "source": "git `~/hermes-webui`, fork of nesquena/hermes-webui",
         "updater": "fast-forward only; a merge with local commits is a human decision"},
        {"name": "Homebrew formulae", "key": "brew",
         "installed": brew_state,
         "source": "Homebrew (formulae only — casks can prompt)" +
                   (f"; pinned by hand: {', '.join(pinned)}" if pinned else ""),
         "updater": "`brew upgrade`"},
        {"name": "Foundry VTT", "key": "foundry",
         "installed": foundry_ver or "not installed",
         "source": "`/Applications/FoundryVTT.app`, run by `com.hermes.foundryvtt` on :30000",
         "updater": "its own in-app updater",
         "note": "a GUI app with a GUI updater — the one thing here no script can apply"},
    ]


def probe_updates() -> dict:
    """The last stack-update verdict, read from disk. Absence is encoded as absence:
    an empty dict renders 'never run', not a fake all-clear."""
    try:
        return json.loads((HERMES / "run" / "stack-update" / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _reading(s: str) -> tuple[str, str] | None:
    """A comparable token from a probed version string, with its kind.

    'v1.0.4 (2026.9.24)' -> ('version', '1.0.4'); '31376c2' -> ('hash', '31376c2').
    None when the string carries neither — a summary like '7 outdated' or '8 installed'
    is not a version and must never be compared as if it were one. The kind matters:
    camofox probes as 'v1.2.3 (31376c2)' while its verdict records '31376c2', and a
    version compared against a hash would read as drift when nothing moved.
    """
    s = (s or "").strip()
    m = re.search(r"\bv?(\d+(?:\.\d+)+)", s)
    if m:
        return ("version", m.group(1))
    m = re.fullmatch(r"[0-9a-f]{7,40}", s)
    if m:
        return ("hash", s)
    return None


def probe_plugins() -> list[str]:
    d = HERMES / "plugins"
    if not d.is_dir():
        return []
    return sorted(p.name for p in d.iterdir() if p.is_dir() and not p.name.startswith("."))


CLIENT_HINTS = {
    "Conduit.app": "Conduit for desktop — the notifier client on this Mac; the iPhone app pairs to the same relay",
}


def probe_clients() -> list[dict]:
    """Third-party desktop clients we deliberately run. They carry their own version
    and update path, so nothing else in this file would ever notice them appearing,
    being replaced, or going missing."""
    out = []
    for app in sorted((Path("/Applications")).glob("*.app")):
        hint = CLIENT_HINTS.get(app.name)
        if not hint:
            continue
        plist = app / "Contents" / "Info.plist"
        version = bundle_id = None
        try:
            import plistlib
            d = plistlib.loads(plist.read_bytes())
            version = d.get("CFBundleShortVersionString") or d.get("CFBundleVersion")
            bundle_id = d.get("CFBundleIdentifier")
        except Exception as exc:  # noqa: BLE001
            unread(f"{app.name} Info.plist", exc)
        out.append({"name": app.stem, "path": str(app), "version": version,
                    "bundle_id": bundle_id, "role": hint})
    return out


def probe_plugin_installs() -> list[dict]:
    """What each plugin's install records about itself: source, revision, and whether
    the install still matches the catalog pin it came from. Currency against the LIVE
    catalog is `hermes plugins check`, a network call, and is deliberately not probed
    here — this generator runs on every config save and must not wait on a registry."""
    f = HERMES / "plugins" / ".install-metadata.json"
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    for name, meta in sorted(data.items()):
        pin = (meta.get("catalog") or {}).get("pin") or ""
        rev = meta.get("revision") or ""
        out.append({
            "name": name,
            "source": (meta.get("source") or "").split("#")[0],
            "revision": rev,
            "pin": pin,
            "matches_pin": bool(pin) and pin == rev,
        })
    return out


def probe_plugin_check_receipt() -> dict | None:
    """The last RECORDED `hermes plugins check` verdict. The update pipeline writes one
    receipt per check; running the command by hand does not, so this is dated on purpose:
    a plugin check is only true as of the moment it ran, and stack-update's software line
    can be a run old (which is how 'conduit_push update-available' outlived the update
    that landed it)."""
    d = HERMES / "logs" / "update_receipts"
    if not d.is_dir():
        return None
    best = None
    for f in d.glob("pm_*-plugin-check-*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            unread(f"plugin-check receipt {f.name}", exc)
            continue
        ts = data.get("started_at") or ""
        if not ts or (best and ts <= best["at"]):
            continue
        checks = data.get("plugin_checks") or []
        best = {
            "at": ts,
            "file": f.name,
            "outcome": data.get("outcome"),
            "pending": sorted(c["name"] for c in checks if c.get("update_available")),
            "total": len(checks),
        }
    return best


def _memory_store_profile(dirname: str) -> str | None:
    """The profile a store directory belongs to, by the plugin's own naming rule:
    `memory-tdai` for the root profile, `<profile>-memory` for every other. Any other
    directory is not a store and is skipped."""
    if dirname == "memory-tdai":
        return "default"
    if dirname.endswith("-memory"):
        return dirname[: -len("-memory")]
    return None


def probe_memory_stores() -> list[dict]:
    """One entry per profile's memory gateway, read from the store directories and each
    store's own port record.

    The plugin writes `<store>/.gateway-port` beside the store it names and treats that
    file as the profile's own fact, ahead of any configured port. Reading it is what
    keeps this section right when a profile is added or a port moves: the launchd
    labels name only the gateways that happen to be running, which is the mistake this
    replaces. A store with no record yet is a profile whose gateway has never started,
    reported as port None rather than omitted.
    """
    if not MEMORY_ROOT.is_dir():
        unread("memory store root", FileNotFoundError(f"{MEMORY_ROOT} is not a directory"))
        return []
    out = []
    for d in sorted(MEMORY_ROOT.iterdir()):
        if not d.is_dir() or d.name.startswith("."):
            continue
        profile = _memory_store_profile(d.name)
        if profile is None:
            continue
        port = None
        try:
            port = int((d / MEMORY_PORT_RECORD).read_text(encoding="utf-8").strip())
            if not 1 <= port <= 65535:
                port = None
        except (OSError, ValueError):
            port = None
        out.append({"profile": profile, "store": d.name, "path": str(d),
                    "port": port, "up": bool(port) and port_up(port)})
    return sorted(out, key=lambda m: (m["profile"] != "default", m["profile"]))


def probe_services() -> list[dict]:
    out = []
    for port, hint in sorted(SERVICE_HINTS.items()):
        out.append({"port": port, "up": port_up(port), "role": hint})
    return out


def probe_launchd() -> list[dict]:
    txt = run("launchctl list") or ""
    out = []
    for ln in txt.splitlines():
        parts = ln.split("\t")
        if len(parts) != 3:
            continue
        pid, status, label = parts
        if not re.search(r"(hermes|camofox|tencentdb|llm-router|searxng|foundry)", label, re.I):
            continue
        out.append({"label": label,
                    "pid": pid.strip() if pid.strip() not in ("-", "") else None,
                    "status": status.strip()})
    return sorted(out, key=lambda j: j["label"])


def probe_launchd_files() -> list[dict]:
    """Plist files on disk vs labels launchd actually knows about. A plist that is
    installed but not loaded is invisible to `launchctl list` — and that is exactly
    the state a job sits in between being written and the next login."""
    d = Path.home() / "Library" / "LaunchAgents"
    if not d.is_dir():
        return []
    txt = run("launchctl list") or ""
    loaded = {ln.split("\t")[-1].strip() for ln in txt.splitlines() if "\t" in ln}
    out = []
    for p in sorted(d.glob("*.plist")):
        if not re.search(r"(hermes|camofox|tencentdb|llm-router|searxng|foundry)", p.stem, re.I):
            continue
        out.append({"label": p.stem, "loaded": p.stem in loaded})
    return out


def render_fallbacks(items: list[str]) -> str:
    """Collapse runs of the same entry to `x` ×N. The raw list is what the config says,
    but a chain that names the same model eight times in a row is a fact about the
    config, not eight facts about the fleet — and printing it raw hides it."""
    out, i = [], 0
    while i < len(items):
        j = i
        while j + 1 < len(items) and items[j + 1] == items[i]:
            j += 1
        n = j - i + 1
        out.append(f"`{items[i]}`" + (f" ×{n}" if n > 1 else ""))
        i = j + 1
    return " → ".join(out)


def probe_disk() -> str:
    """Free space on the Data volume, stamped with the moment it was read.

    Purgeable space moves without anything being deleted: the same volume read 2.31 GiB
    available earlier in a session and 4.1 GiB an hour later, with no deletion in between. So a
    quoted figure without a read time is a number nobody can act on, and 'freed N GiB' needs a
    df pair around the removal, never a single df line.
    """
    out = run(["df", "-h", "/System/Volumes/Data"])
    if not out:
        return "unavailable"
    parts = out.splitlines()[-1].split()
    return (f"{parts[2]} used of {parts[1]}, {parts[3]} available ({parts[4]}) — read "
            f"{NOW.strftime('%H:%M %Z')}; free space moves on its own (purgeable), so this is a "
            f"reading, not a budget")


# The peer host. This Mac is one of two machines, and a CMDB that lists one of
# them is half a CMDB. One SSH round trip with a short timeout; a peer that does
# not answer is recorded as unavailable with the reason rather than omitted,
# because absence has to read as absence.
PEER_HOST = "192.168.86.181"
PEER_USER = "chriscoon"


def probe_peer() -> dict:
    """What the peer host is, seen from here. Never raises: an unreachable peer
    is a recorded fact, not an omission."""
    key = str(Path.home() / ".ssh" / "hermes_b100_ed25519")
    remote = """
echo "host=$(hostname)"
echo "kernel=$(uname -sr)"
echo "uptime=$(uptime -p 2>/dev/null || uptime)"
echo "disk=$(df -h / | tail -1 | awk '{print $3" of "$2", "$4" free ("$5" used)"}')"
echo "hermes=$(~/.local/bin/hermes --version 2>/dev/null | head -1)"
echo "gateway=$(ss -tln | grep -q ':8642 ' && echo up || echo down)"
echo "dns=$(ss -tln | grep -q ':53 ' && echo up || echo down)"
echo "tailscale=$(tailscale status 2>&1 | head -1)"
"""
    out = run(
        ["ssh", "-i", key, "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no",
         "-o", "ConnectTimeout=6", f"{PEER_USER}@{PEER_HOST}", remote],
        timeout=20,
    )
    if out is None:
        return {"address": PEER_HOST, "reachable": False, "reason": "no answer within 20s"}
    facts = {k: v for k, v in (ln.split("=", 1) for ln in out.splitlines() if "=" in ln)}
    if "host" not in facts:
        first = (out.strip().splitlines() or ["no output"])[0][:160]
        return {"address": PEER_HOST, "reachable": False, "reason": first}
    return {"address": PEER_HOST, "reachable": True, **facts}


def probe_bespoke() -> dict:
    """The hand-built layer: the things an update can break without touching config.

    Everything here is probed, never typed. The :8420 embedding-key failover is the
    sharpest case — its NODE_OPTIONS preload lives in a start script, not the launchd
    plist, and it proves itself by writing a pid-keyed marker at import. A healthy
    gateway with no marker for its pid means the preload silently did not load.
    """
    scripts, bindir = HERMES / "scripts", HERMES / "bin"

    def describe(p: Path) -> str:
        """The line the author wrote for the next reader: a # comment or a docstring."""
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()[:30]
        except OSError:
            return ""
        marks = ('"""', "'''")
        for i, line in enumerate(lines):
            s = line.strip()
            if not s or s.startswith("#!"):
                continue
            if s.startswith("#"):
                body = s[1:].strip()
                # "#import os" is commented-out code, not a description of the file
                if body and not body.startswith(("import ", "from ", "def ", "class ")):
                    # "arch-watch.sh — keep the doc true" reads as a duplicate of the
                    # name the list already prints; keep only the sentence after it.
                    for sep in (" — ", " – ", " - ", ": "):
                        head = body.split(sep, 1)
                        if len(head) == 2 and head[0].strip().lower() in (p.name.lower(), p.stem.lower()):
                            body = head[1].strip()
                            break
                    return body[:110]
                continue
            if s.startswith("//"):
                return s[2:].strip()[:110]
            if s.startswith(marks):
                body = s[3:].strip()
                if body:
                    return body.replace(marks[0], "").replace(marks[1], "").strip()[:110]
                for nxt in lines[i + 1:]:
                    t = nxt.strip()
                    if t and not t.startswith(marks):
                        return t[:110]
                return ""
            return ""
        return ""

    def inventory(d: Path, recurse_skip: set[str] | None = None) -> list[dict]:
        if not d.is_dir():
            return []
        if recurse_skip is None:
            return [{"name": p.name, "what": describe(p)}
                    for p in sorted(d.iterdir())
                    if not p.name.startswith(".") and p.name != "__pycache__"
                    and p.is_file() and ".bak" not in p.name]
        items = []
        for p in sorted(d.iterdir()):
            if p.name.startswith(".") or p.name in recurse_skip or ".bak" in p.name:
                continue
            if p.is_file():
                items.append({"name": p.name, "what": describe(p)})
            elif p.is_dir():
                for c in sorted(p.iterdir()):
                    if not c.name.startswith(".") and c.is_file() and ".bak" not in c.name:
                        items.append({"name": f"{p.name}/{c.name}", "what": describe(c)})
        return sorted(items, key=lambda x: x["name"])

    failover_mod = scripts / "models" / "tencentdb-embed-failover.mjs"
    start_script = scripts / "models" / "start-tencentdb-gateway.sh"
    declared = None
    if start_script.exists():
        try:
            if "NODE_OPTIONS" in start_script.read_text(encoding="utf-8", errors="replace"):
                declared = start_script.name
        except OSError as exc:
            unread(f"{start_script.name}", exc)
    marker_dir = HERMES / "run" / "embed-failover"
    marker_pids = {m.stem for m in marker_dir.glob("*.json")} if marker_dir.is_dir() else set()
    gw_pids = {ln.strip() for ln in (run("pgrep -f 'tsx src/gateway/server.ts'") or "").splitlines()
               if ln.strip()}

    # Aux rail: what provider/model the default profile's auxiliary slots actually run on, and
    # whether a google provider plugin is present. aux_rail stays None when the config could not be
    # read: a swallowed exception once left it empty and the doc printed a measurement of zero for
    # a config that had ten slots. Absence must read as absence.
    aux_rail: dict | None = None
    probe_error: str | None = None
    cfg = HERMES / "config.yaml"
    if cfg.exists():
        try:
            try:
                import hermes_yaml as yaml  # the loader the CLI itself uses
            except ImportError:
                import yaml  # type: ignore[no-redef]
            conf = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
            pairs: dict[str, list[str]] = {}
            for slot, spec in (conf.get("auxiliary") or {}).items():
                if not isinstance(spec, dict):
                    continue
                key = f"{spec.get('provider') or 'auto'}/{spec.get('model') or '-'}"
                pairs.setdefault(key, []).append(slot)
            aux_rail = {"slots": sum(len(v) for v in pairs.values()), "by_pair": pairs}
            dash = (conf.get("dashboard") or {}).get("sessions")
            plugins_on = list((conf.get("plugins") or {}).get("enabled") or [])
            plugins_off = list((conf.get("plugins") or {}).get("disabled") or [])
        except Exception as exc:  # noqa: BLE001
            probe_error = f"{type(exc).__name__}: {exc}"
            aux_rail = None
            dash, plugins_on, plugins_off = None, [], []
    else:
        dash, plugins_on, plugins_off = None, [], []

    google_plugin = None
    for cand in (HERMES / "plugins" / "google", HERMES / "hermes-agent" / "plugins" / "model-providers" / "google"):
        if cand.exists():
            google_plugin = str(cand)
            break

    # Local patch series: the layer an update drops. Each patch carries a
    # `Hermes-Patch-Marker: <path>:<needle>` trailer and apply-local-patches.sh
    # hard-fails without it, so the marker is also the cheapest applied-check —
    # the needle is present in the tree iff the patch is in. The 1.0.4 update
    # parked the series in a stash and left the tree clean, and nothing in this
    # doc said so; hence this probe.
    patches: list[dict] = []
    pdir = HERMES / "patches"
    if pdir.is_dir():
        for p in sorted(pdir.glob("*.patch")):
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                unread(f"patch {p.name}", exc)
                continue
            marker = next((ln.split(":", 1)[1].strip() for ln in text.splitlines()
                           if ln.startswith("Hermes-Patch-Marker:")), None)
            target = needle = None
            applied = None
            if marker and ":" in marker:
                target, needle = (x.strip() for x in marker.split(":", 1))
                try:
                    applied = needle in (HERMES / "hermes-agent" / target).read_text(
                        encoding="utf-8", errors="replace")
                except OSError:
                    applied = False
            patches.append({
                "name": p.name,
                "files": len(re.findall(r"^diff --git ", text, re.M)),
                "marker_path": target,
                "needle": needle,
                "applied": applied,
            })

    return {
        "embed_failover": {
            "module": str(failover_mod) if failover_mod.exists() else None,
            "declared_in": declared,
            "gateway_up": port_up(8420),
            "marker_pids": sorted(marker_pids),
            "gateway_pids": sorted(gw_pids),
            "loaded": bool(gw_pids & marker_pids),
        },
        "aux_rail": aux_rail,
        "probe_error": probe_error,
        "google_plugin": google_plugin,
        "dashboard_sessions": dash,
        "plugins_on": plugins_on,
        "plugins_off": plugins_off,
        "patches": patches,
        "scripts": inventory(scripts, recurse_skip={"__pycache__", "tests", "runbooks"}),
        "bin": inventory(bindir),
    }


def render(state: dict) -> str:
    s, bots = state["system"], state["profiles"]
    L: list[str] = []
    a = L.append

    a("# Hermes Architecture — Chris's Setup")
    a("")
    a("> **GENERATED FILE — do not hand-edit.** Rebuilt from live probes by")
    a("> `~/.hermes/scripts/arch/gen-architecture.py` the moment anything it describes changes")
    a("> (`com.hermes.arch-watch`), and after every update (`com.hermes.update-watch`).")
    a(">")
    a("> What this is, in the trade's words: a **CMDB** — a configuration management")
    a("> database. Not the design of the system (an architecture document) and not the")
    a("> record of why a choice was made (an ADR, architecture decision record): the live")
    a("> inventory of what exists, where it runs, what version it is, and who updates it.")
    a(f"> Generated {state['generated_at']} on {s['hostname']}.")
    a("> Every fact below was read from the running machine, not from memory.")
    a("> Hand-maintained content is limited to what a probe cannot know: each bot's")
    a("> purpose and the machine it belongs to (both declared in `fleet.yaml`), and")
    a("> each component's source/updater line.")
    a("")
    a("## System")
    a("")
    a(f"- macOS {s['macos']} on {s['arch']}, host `{s['hostname']}`, user `chriscoon`")
    a(f"- Hermes Agent **{s['hermes_version']}** · {s['hermes_channel']} · local `{s['hermes_commit']}`")
    a(f"- Install: `{HERMES}/hermes-agent` (git)")
    a(f"- Disk: {state['disk']}")
    a(f"- **{len(bots)} bot profiles** (see the roster below)")
    a("")

    peer = state.get("peer") or {}
    a("## Peer host")
    a("")
    a("The fleet is two machines with fixed names: **Hermes** is the Mac, Chris's client")
    a("and the TTRPG table; **Hermina** is the box, the always-on primary, whose")
    a("hostname reads `hermina`. This document is generated on one of the two, and the")
    a("section below describes the other; the peer's own live inventory is the")
    a("`ARCHITECTURE.md` in its own `~/.hermes`.")
    a("")
    if not peer.get("reachable"):
        a(f"- `{peer.get('address', '?')}` — **unavailable**: {peer.get('reason', 'no answer')}")
    else:
        a(f"- `{peer['address']}` — {peer.get('host', '?')}, {peer.get('kernel', '?')}, {peer.get('uptime', '?')}")
        a(f"- Disk: {peer.get('disk', '?')}")
        a(f"- Hermes: {peer.get('hermes', '?')}")
        a(f"- Gateway `:8642` **{peer.get('gateway', '?')}** · DNS `:53` **{peer.get('dns', '?')}** · {peer.get('tailscale', '?')}")
    a("")
    a("The fleet shares these provider keys, so the LLM router's free-first chain")
    a("works from either machine: OpenRouter, Groq, NVIDIA and Nous. Each home keeps")
    a("its own copy in `~/.hermes/.env`; the value never leaves the machine.")
    a("")

    a("## Bot roster")
    a("")
    a("Each row is a profile directory. `Machine` is where that bot belongs, declared in")
    a("`~/.hermes/fleet.yaml` (`mac`, `box` or `both`); `model` is what it actually resolves")
    a("to in its own `config.yaml`, and `inherited` means it uses the root profile's model.")
    a("")
    for b in bots:
        a(f"### `{b['name']}`")
        if b["purpose"]:
            a(b["purpose"])
        a("")
        a(f"- Machine: `{b.get('machine') or '?'}`")
        a(f"- Model: `{b['model']}` via `{b['provider']}`")
        if b.get("fallbacks"):
            a(f"- Fallbacks: {render_fallbacks(b['fallbacks'])}")
        a(f"- Memory caps: MEMORY {b['memory_limit']} / USER {b['user_limit']} chars")
        a(f"- Skills: {b['skills']} · .env keys: {b['env_keys']} · SOUL.md: {'yes' if b['soul'] else 'no'}")
        if b["db_size"]:
            a(f"- Session store: {b['db_size']}")
        if b["plugins_enabled"]:
            a(f"- Plugins on: {', '.join('`'+p+'`' for p in b['plugins_enabled'])}")
        if b["plugins_disabled"]:
            a(f"- Plugins off: {', '.join('`'+p+'`' for p in b['plugins_disabled'])}")
        a("")

    a("## Services")
    a("")
    a("Probed live at generation time. `down` is not automatically a fault: several are")
    a("spawned on demand. The per-profile memory gateways have their own section below.")
    a("")
    for svc in state["services"]:
        a(f"- **:{svc['port']}** — {'UP' if svc['up'] else 'down'} — {svc['role']}")
    a("")
    stores = state.get("memory_stores") or []
    if stores:
        n_up = sum(1 for m in stores if m["up"])
        a(f"### Memory stores — {len(stores)} profiles, one gateway and one store each")
        a("")
        a("Read from the store directories under `~/.memory-tencentdb` and each store's own")
        a("`.gateway-port` record: the file the memory plugin writes beside the store it")
        a("names and treats as that profile's own fact, ahead of any configured port. A new")
        a("profile or a moved port shows up here with no edit, which is why the ports are")
        a("not listed above.")
        a("")
        a(f"{n_up} of {len(stores)} up right now.")
        a("")
        for m in stores:
            if m["port"]:
                a(f"- `{m['profile']}` — `{m['store']}` — **:{m['port']}** "
                  f"{'UP' if m['up'] else 'down'}")
            else:
                a(f"- `{m['profile']}` — `{m['store']}` — no port recorded yet: this "
                  f"profile's gateway has never started")
        a("")
    if state["launchd"]:
        a("Launchd jobs matching the stack (running pid, or last exit status):")
        a("")
        for j in state["launchd"]:
            status = (j.get("status") or "").strip()
            note = EXIT_NOTES.get(status, "")
            if j.get("pid"):
                # A running job carries its previous instance's exit status. Print it only
                # when it needs explaining, so a deliberate restart is not read as a fault.
                tail = f" · last exit {status}{note}" if note or status not in ("", "0") else ""
                a(f"- `{j['label']}` — running (pid {j['pid']}){tail}")
            else:
                a(f"- `{j['label']}` — loaded, last exit {status or '?'}{note}")
        unloaded = [f["label"] for f in state.get("launchd_files") or [] if not f["loaded"]]
        if unloaded:
            a(f"- **installed but not loaded:** {', '.join('`'+u+'`' for u in unloaded)}"
              f" — launchd picks them up at the next login")
        a("")

    # --- Software inventory + the update pipeline that keeps it current ---------
    upd = state.get("updates") or {}
    by_key = {c["name"]: c for c in upd.get("components") or []}

    # A plugin install or update after the last check invalidates that check's verdict:
    # it named pins, and one of them has since moved. Say what moved rather than repeat
    # a line the machine already knows is out of date — a CMDB that reports a superseded
    # answer as today's is worse than one that admits the answer is old.
    moved_plugins = []
    _pupd = by_key.get("plugins") or {}
    if _pupd.get("status") == "update-available" and _pupd.get("at"):
        try:
            _checked = time.mktime(time.strptime(_pupd["at"][:16], "%Y-%m-%d %H:%M"))
        except ValueError:
            _checked = None
        if _checked:
            # The reflog is the signal, not the file mtimes: a fetch rewrites FETCH_HEAD
            # without moving anything, while an update writes a reflog entry because the
            # ref actually moved. HEAD's own mtime never changes on a branch checkout.
            for _pd in sorted((HERMES / "plugins").iterdir()):
                _logs = _pd / ".git" / "logs"
                if not _logs.is_dir():
                    continue
                _newest = max((f.stat().st_mtime for f in _logs.rglob("*") if f.is_file()), default=0)
                if _newest > _checked:
                    moved_plugins.append(_pd.name)
    a("## Software inventory — every moving part, and who updates it")
    a("")
    if upd:
        a(f"Installed versions are probed live. The verdict under each is that")
        a(f"component's own last check; the newest check was **{upd.get('last_run') or '?'}** ({upd.get('mode') or '?'} mode).")
    else:
        a("Installed versions are probed live. `stack-update` has **never run** on this")
        a("machine, so no latest-known version is recorded — that is an absence, not an all-clear.")
    a("")
    for s in state.get("software") or []:
        u = by_key.get(s["key"]) or {}
        latest = u.get("latest") or ""
        status = u.get("status")
        verdict_current = u.get("current")
        # A stored verdict is a claim about the machine as it was when it ran, and two things
        # stop it describing this one: the update it named has since landed, or the live probe
        # reads a version the verdict never saw. Neither may print bare — a reader asking "do I
        # need to update anything" must never find "update available" against the version he is
        # already on, which is a claim nobody made. Compare like with like (see _reading).
        r_live, r_verdict, r_latest = _reading(s["installed"]), _reading(verdict_current), _reading(latest)
        same_kind = bool(r_live and r_verdict and r_live[0] == r_verdict[0])
        caught_up = bool(r_live and r_latest and r_live[0] == r_latest[0] and r_live[1] == r_latest[1])
        drifted = bool(same_kind and r_live[1] != r_verdict[1])
        # Summaries disagree too, and that matters just as much: brew read '7 outdated' when the
        # check ran and reads '6 outdated' now. Only compare summaries with summaries (never a
        # summary against a version), and never against the words that mean "nothing here" —
        # plugins' verdict records 'current', and comparing that to '11 installed' is noise.
        _neutral = {"", "current", "newer", "ok", "pinned", "all fresh", "all up", "all current"}
        if (not same_kind and r_live is None and r_verdict is None
                and (s["installed"] or "").strip().lower() not in _neutral
                and (verdict_current or "").strip().lower() not in _neutral
                and (s["installed"] or "").strip() != (verdict_current or "").strip()):
            drifted = True
        recheck = None
        if status == "update-available" and caught_up:
            recheck = (f"the verdict predates the install: taken {u.get('at') or 'earlier'}, it read "
                       f"`{verdict_current}` installed; the live probe now reads `{s['installed']}`, "
                       f"equal to the latest it named")
            status = None
        elif drifted:
            recheck = (f"the verdict was measured on `{verdict_current}`; the live probe reads "
                       f"`{s['installed']}` — re-check before acting on the stored verdict")
            if status in ("ok", "updated"):
                status = None
        line = f"- **{s['name']}** — installed `{s['installed']}`"
        if caught_up:
            line += f" · latest `{latest}`"
        elif (status in ("update-available", "manual") and latest
              and latest not in ("-", "newer", "current", "pinned") and latest != s["installed"]):
            line += f" · latest `{latest}`"
        if status:
            mark = {"ok": "current", "updated": "updated", "update-available": "update available",
                    "manual": "needs a human", "failed": "FAILED", "skipped": "not checked",
                    "reconnected": "reconnected"}.get(status, status)
            line += f" · **{mark}**"
            if u.get("detail") and u["detail"] != mark:
                line += f" — {u['detail']}"
        elif s.get("note"):
            line += f" · **manual** — {s['note']}"
        if recheck:
            line += f" · **re-check needed** — {recheck}"
        if s.get("key") == "plugins" and moved_plugins and u.get("status") == "update-available":
            line += (f" · **re-check needed** — {', '.join(sorted(set(moved_plugins)))} changed "
                     f"after that check, so that list is one run old")
        a(line)
        a(f"  - source: {s['source']} · updater: {s['updater']}")
    if state.get("clients"):
        a("")
        a("Installed desktop clients (third-party, own update path — probed from `/Applications`):")
        a("")
        for c in state["clients"]:
            v = c.get("version") or "version not readable"
            bid = f" · `{c['bundle_id']}`" if c.get("bundle_id") else ""
            a(f"- **{c['name']}** — installed `{v}`{bid} · `{c['path']}`")
            a(f"  - {c['role']}")
    if state.get("plugin_installs"):
        a("")
        a("Plugin installs (`~/.hermes/plugins/.install-metadata.json`). Currency against the LIVE")
        a("catalog is `hermes plugins check`, a network call this generator does not make, so what is")
        a("recorded here is the install's own revision and whether it still matches its install pin.")
        a("An `update available` line in the software inventory above is the last stack-update run's")
        a("claim and can be one run old; treat `hermes plugins check` as the authority:")
        a("")
        for p in state["plugin_installs"]:
            if p["matches_pin"]:
                verdict = f"matches its install pin `{p['pin'][:12]}`"
            elif p["pin"]:
                verdict = f"**off its pin** — installed `{p['revision'][:12]}`, pin `{p['pin'][:12]}`"
            else:
                verdict = "unpinned install (no catalog pin recorded)"
            src = p["source"] or "source not recorded"
            a(f"- `{p['name']}` — {src} · `{p['revision'][:12]}` — {verdict}")
        if state.get("plugin_check"):
            pc = state["plugin_check"]
            pend = ", ".join(f"`{n}`" for n in pc["pending"]) or "none"
            a("")
            a(f"- last recorded `hermes plugins check` (`{pc['file']}`) ran {pc['at']} "
              f"({pc['total']} plugins, outcome `{pc['outcome']}`); updates available at that "
              f"moment: {pend}")
            a("  - the check pipeline writes this receipt; running the command by hand does not, "
              "so an update landed since that timestamp will not show here.")
    a("")

    a("## Update pipeline — `~/.hermes/bin/stack-update`")
    a("")
    a("- Scheduled by `com.hermes.stack-update`: **Sundays 04:00**, launchd (not cron).")
    a("  Default mode is check-only; the job runs `--apply`.")
    a("- One pass per component: read the real source (registry, git remote, live process),")
    a("  apply, then PROVE the service answers. A service that does not answer is rolled")
    a("  back to the version it came from, not left broken.")
    a("- Reconnect sweep: any dead port in the Services list is kickstarted once and")
    a("  re-probed. `:8642` is delegated to `scripts/update/post-update-land.sh`, launched")
    a("  detached so it outlives the gateway it replaces; it waits for the fleet to be")
    a("  idle before restarting — one owner for that restart, and it never cuts a turn.")
    a("- Stale-process sweep: a port that answers can still be running old code — a")
    a("  long-lived Python process keeps the modules it imported at start, so an update")
    a("  that lands new files leaves it broken on the next turn that touches a moved")
    a("  symbol. Any process that started before the code it loads landed is restarted")
    a("  and re-probed. `:8642` is excluded by design: the lifecycle guard forbids")
    a("  restarting the gateway from inside it, and the update path already owns that.")
    a("- Fast-forward only for git checkouts. A fork that is both ahead and behind")
    a("  (the webui today) is reported as **needs a human**; merging upstream into local")
    a("  commits is a decision, not a timer.")
    if upd:
        need_human = sum(1 for c in upd.get("components") or [] if c.get("status") == "manual")
        a(f"- Last run: {upd.get('changed', 0)} changed · {upd.get('failed', 0)} failed · {need_human} needing a human.")
    a("")

    bx = state.get("bespoke") or {}
    fo = bx.get("embed_failover") or {}
    a("## Bespoke add-ons (hand-built — an update can break these silently)")
    a("")
    a("Not part of Hermes core: nothing here is restored by an update, so each line is probed.")
    a("")
    loaded = "LOADED" if fo.get("loaded") else "**NOT LOADED**"
    a(f"- **:8420 embedding-key failover** — {loaded}")
    a(f"  - module: `{fo.get('module') or 'MISSING'}` · NODE_OPTIONS declared in: `{fo.get('declared_in') or 'NOT FOUND'}`")
    a(f"  - proof: marker `~/.hermes/run/embed-failover/<pid>.json` for a live gateway pid "
      f"(gateway pids {', '.join(fo.get('gateway_pids') or []) or 'none'}; markers {', '.join(fo.get('marker_pids') or []) or 'none'})")
    rail = bx.get("aux_rail")
    if rail is None:
        a(f"- **Auxiliary rail** — PROBE UNAVAILABLE ({bx.get('probe_error') or 'config unreadable'}); "
          "not a measurement — do not read this as zero")
    else:
        pairs = ", ".join(f"{k} ({len(v)})" for k, v in sorted((rail.get("by_pair") or {}).items()))
        a(f"- **Auxiliary rail** — {rail.get('slots')} aux slots in the default profile on {pairs or 'none'}; "
          f"google provider plugin: `{bx.get('google_plugin') or 'MISSING'}`. "
          "The declared rail and any profile that differs: `fleet-check --only rail`")
    a(f"- **Dashboard chat routing** — `dashboard.sessions: {bx.get('dashboard_sessions') or 'unset (1.0.0 runs these chats in the profile gateway)'}`")
    if bx.get("plugins_on") or bx.get("plugins_off"):
        a(f"- **Plugins on:** {', '.join('`'+p+'`' for p in bx.get('plugins_on') or []) or 'none'}")
        a(f"- **Plugins off:** {', '.join('`'+p+'`' for p in bx.get('plugins_off') or []) or 'none'}")
    if bx.get("patches"):
        a("")
        a("Local patch series (`~/.hermes/patches`, re-applied after an update by "
          "`apply-local-patches.sh` — a patch with no `Hermes-Patch-Marker` is a hard failure there):")
        a("")
        for p in bx["patches"]:
            if p["applied"] is True:
                verdict = "**applied**"
            elif p["applied"] is False:
                verdict = "**NOT IN THE TREE — this fix is missing**"
            else:
                verdict = "no `Hermes-Patch-Marker` trailer — the applier will refuse it"
            a(f"- `{p['name']}` — {p['files']} file(s) — {verdict}")
            if p.get("marker_path"):
                a(f"  - marker: `{p['marker_path']}` ← `{p['needle']}`")
    if bx.get("scripts"):
        a("")
        a("Scripts in `~/.hermes/scripts`:")
        a("")
        for s in bx["scripts"]:
            a(f"- `{s['name']}` — {s['what'] or 'no description line'}")
    if bx.get("bin"):
        a("")
        a("Helpers in `~/.hermes/bin`:")
        a("")
        for s in bx["bin"]:
            a(f"- `{s['name']}` — {s['what'] or 'no description line'}")
    a("")

    a("## Cron roster — every profile")
    a("")
    if state["cron"]:
        current = None
        for j in state["cron"]:
            if j.get("profile") != current:
                if current is not None:
                    a("")
                current = j.get("profile")
                a(f"### `{current}`")
                a("")
            flags = []
            if not j["enabled"]:
                flags.append("DISABLED")
            if j["no_agent"]:
                flags.append("script only, no LLM")
            suffix = f" ({'; '.join(flags)})" if flags else ""
            a(f"- **{j['name']}** — `{j['expr']}`{suffix}")
            a(f"  - script: `{j['script'] or '—'}` · delivers to `{j['deliver']}`")
            a(f"  - last run {j['last_run'] or 'never'} → {j['last_status'] or '?'}")
    else:
        a("- no jobs.json readable in any profile")
    a("")

    a("## Skills and plugins")
    a("")
    a(f"- Root skills: {state['skill_counts']['root']}")
    for name, n in state["skill_counts"]["profiles"].items():
        a(f"- `{name}`: {n}")
    a(f"- Plugin directories: {', '.join('`'+p+'`' for p in state['plugins']) or 'none'}")
    if state.get("clients"):
        a("- Desktop clients: " + ", ".join(
            f"{c['name']} {c.get('version') or '?'}" for c in state["clients"]))
    if state.get("plugin_check"):
        pc = state["plugin_check"]
        pend = ", ".join(f"`{n}`" for n in pc["pending"]) or "none"
        a(f"- Last recorded `hermes plugins check` ({pc['at']}): {pc['total']} plugin(s) checked, "
          f"updates available then: {pend}")
    a("")

    a("## How this file stays true")
    a("")
    a("- It is **generated**, never edited. Editing it by hand is a bug, not a shortcut.")
    a("- `com.hermes.arch-watch` fires on WatchPaths (config.yaml, .env, cron rosters,")
    a("  plugin/script/skill/profile directories) and regenerates it once the inputs go")
    a("  quiet; `com.hermes.update-watch` regenerates it after every install change. No")
    a("  timer: the weekly cron version was tried and stopped firing while the laptop slept.")
    a("- `com.hermes.stack-update` (Sundays 04:00) keeps the versions current and writes")
    a("  `~/.hermes/run/stack-update/state.json`, which this file reads for latest-known.")
    a("- Every profile carries a copy, and each `SOUL.md` carries a pointer to it, so any")
    a("  bot can find it without being told.")
    a("- The memory layer is read from the plugin's own records, not from launchd: the store")
    a("  directories under `~/.memory-tencentdb` and each store's `.gateway-port` file. A")
    a("  twelfth profile appears in that section with no edit here, and a port that moves")
    a("  follows its record.")
    a("- If a probe fails, that line reads `unavailable` and the run still succeeds — the")
    a("  gap stays visible instead of silently freezing old values in place.")
    a("")
    if UNREAD:
        a("## Probes that could not read")
        a("")
        a("A value below reads `unknown`, or is missing, for the reason given here — which is")
        a("not the same as the thing being absent. A probe that could not look has not found")
        a("nothing.")
        a("")
        for note in UNREAD:
            a(f"- {note}")
        a("")
    return "\n".join(L)


def render_digest(state: dict) -> str:
    s = state["system"]
    up = [f":{x['port']}" for x in state["services"] if x["up"]]
    down = [f":{x['port']}" for x in state["services"] if not x["up"]]
    names = ", ".join(b["name"] for b in state["profiles"])
    extra = []
    mem = state.get("memory_stores") or []
    if mem:
        mem_up = [m for m in mem if m["up"]]
        extra.append(f"Memory gateways: {len(mem_up)} of {len(mem)} up"
                     + (f" ({' '.join(':' + str(m['port']) for m in mem_up)})" if mem_up else ""))
    if state.get("clients"):
        extra.append("- Desktop clients: " + ", ".join(
            f"{c['name']} {c.get('version') or '?'}" for c in state["clients"]))
    if state.get("plugin_check"):
        pc = state["plugin_check"]
        extra.append(f"- Last recorded `hermes plugins check` ({pc['at']}): updates available "
                     f"then: {', '.join(pc['pending']) or 'none'}")
    return "\n".join([
        "# Fleet digest (generated — do not edit)",
        "",
        f"Generated {state['generated_at']}.",
        f"Hermes {s['hermes_version']} · macOS {s['macos']} · {s['arch']} · {state['disk']}",
        f"Bots ({len(state['profiles'])}): {names}",
        f"Services up: {' '.join(up) or 'none'}",
        f"Services down: {' '.join(down) or 'none'}",
        *extra,
        "",
        "Full detail: ~/.hermes/ARCHITECTURE.md",
        "",
    ])


POINTER = """<!-- ARCH-POINTER:START -->
Fleet facts: `~/.hermes/ARCHITECTURE.md` (generated {when}). Read it for services, ports, bots, models, cron, plugins.
<!-- ARCH-POINTER:END -->"""

SOUL_HEADER = ("<!-- generated by gen-architecture.py from ~/.hermes/doctrine.md and "
               "each bot's BOT.md; do not edit -->")
DOCC = HERMES / "doctrine.md"
SECTION = re.compile(r"^## +(.+?)\s*$", re.M)
CHECK = re.compile(r"^check:[ \t]*(\S+)(.*)$", re.M)
PROSE = re.compile(r"^prose:[ \t]*(\S.*)$", re.M)

ROUTING_SKILL = HERMES / "skills-canonical" / "mlops" / "hermes-model-routing" / "SKILL.md"
ROUTING_START = ("<!-- ROUTING:START (generated from ~/.hermes/config.yaml by "
                 "gen-architecture.py; do not edit) -->")
ROUTING_END = "<!-- ROUTING:END -->"


def doctrine_problems(text: str) -> list[str]:
    """Every `##` rule must carry exactly one `check:` or `prose:` line.

    This was fleet-sync's gate; it lives here now because gen-architecture owns the
    join that writes doctrine into SOUL.md. A section with neither is a rule nothing
    decides; one with both has not chosen between a gate and a judgement call.
    """
    heads = [(m.start(), m.group(1)) for m in SECTION.finditer(text)]
    if not heads:
        return ["doctrine.md has no ## section"]
    out: list[str] = []
    for i, (start, name) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(text)
        body = text[start:end]
        c, p = CHECK.search(body), PROSE.search(body)
        if c and p:
            out.append(f"{name}: carries BOTH check: and prose:")
        elif not c and not p:
            out.append(f"{name}: neither check: nor prose:")
        elif c:
            target = os.path.expanduser(c.group(1))
            if "/" in target:
                if not os.path.exists(target):
                    out.append(f"{name}: check points at {target}, which does not exist")
                elif not os.access(target, os.X_OK):
                    out.append(f"{name}: check {target} is not executable")
            elif not shutil.which(c.group(1)):
                out.append(f"{name}: check command `{c.group(1)}` is not on PATH")
    return out


def soul_targets() -> list[tuple[Path, Path]]:
    """(BOT.md source, SOUL.md output) for the root profile and every named profile."""
    out = [(HERMES / "BOT.md", HERMES / "SOUL.md")]
    if PROFILES.is_dir():
        for d in sorted(PROFILES.iterdir()):
            if d.is_dir() and not d.name.startswith("."):
                out.append((d / "BOT.md", d / "SOUL.md"))
    return out


def compose_souls(doctrine: str, when: str) -> tuple[list[str], list[str]]:
    """Write every SOUL.md from its two sources: this bot's BOT.md and doctrine.md."""
    written: list[str] = []
    errors: list[str] = []
    body = f"{doctrine.strip()}\n\n{POINTER.format(when=when)}\n"
    for bot_file, soul in soul_targets():
        bot = ""
        if bot_file.is_file():
            try:
                bot = bot_file.read_text(encoding="utf-8").strip()
            except OSError as exc:
                errors.append(f"{bot_file}: {exc}")
                continue
        want = SOUL_HEADER + "\n\n" + (f"{bot}\n\n" if bot else "") + body
        try:
            cur = soul.read_text(encoding="utf-8") if soul.is_file() else ""
            if cur != want:
                soul.write_text(want, encoding="utf-8")
                written.append(str(soul))
        except OSError as exc:
            errors.append(f"{soul}: {exc}")
    return written, errors


def _load_conf(path: Path) -> dict:
    try:
        import hermes_yaml as yaml  # the loader the CLI itself uses
    except ImportError:
        import yaml  # type: ignore[no-redef]
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def render_routing(conf: dict, digest: str) -> str:
    """The routing rail as the config actually has it, never as someone typed it."""
    model = conf.get("model") or {}
    main_provider = model.get("provider") or conf.get("provider") or "inherited"
    aliases = model.get("aliases") or {}
    lines = [
        "## The rail, as built",
        "",
        f"Generated from `~/.hermes/config.yaml` (sha256 `{digest[:12]}`) by "
        "`gen-architecture.py`; a rebuild rewrites this block, so do not edit inside it.",
        "",
        f"- Main: `{main_provider}` / `{model.get('default') or 'unset'}`",
        f"- Aliases: {', '.join(f'`{k}` -> `{v}`' for k, v in sorted(aliases.items())) or 'none'}",
    ]
    legs = []
    for leg in conf.get("fallback_providers") or []:
        if isinstance(leg, dict):
            legs.append(f"`{leg.get('provider')}` / `{leg.get('model')}`")
    lines.append(f"- Main fallback chain ({len(legs)} legs): " + " -> ".join(legs) if legs
                 else "- Main fallback chain: none")

    aux = conf.get("auxiliary") or {}
    groups: dict[tuple[str, str], list[str]] = {}
    chains: dict[str, list[str]] = {}
    for slot, spec in sorted(aux.items()):
        if not isinstance(spec, dict):
            continue
        key = (str(spec.get("provider") or "auto"), str(spec.get("model") or "-"))
        groups.setdefault(key, []).append(slot)
        chain = tuple(
            f"`{l.get('provider')}` / `{l.get('model')}`"
            for l in (spec.get("fallback_chain") or []) if isinstance(l, dict)
        )
        chains.setdefault(" -> ".join(chain) or "none", []).append(slot)
    lines.append(f"- Auxiliary slots: {sum(len(v) for v in groups.values())}")
    for (prov, mod), slots in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        lines.append(f"  - `{prov}` / `{mod}` ({len(slots)}): {', '.join(slots)}")
    if len(chains) == 1:
        only = next(iter(chains))
        lines.append(f"- Auxiliary fallback chain (every slot, {len(only.split(' -> '))} legs): {only}")
    else:
        lines.append("- Auxiliary fallback chains differ by slot:")
        for chain, slots in sorted(chains.items()):
            lines.append(f"  - {', '.join(slots)}: {chain}")

    # Profile configs: report only where they deviate from the root rail.
    notes = []
    root_aux = set(aux)
    if PROFILES.is_dir():
        for d in sorted(PROFILES.iterdir()):
            cfg = d / "config.yaml"
            if not d.is_dir() or d.name.startswith(".") or not cfg.is_file():
                continue
            try:
                pc = _load_conf(cfg)
            except Exception as exc:  # noqa: BLE001
                notes.append(f"{d.name} config unreadable ({type(exc).__name__})")
                continue
            pm = pc.get("model") or {}
            if pm and (pm.get("provider"), pm.get("default")) != (
                    main_provider, model.get("default")):
                notes.append(f"{d.name} main is `{pm.get('provider')}` / `{pm.get('default')}`")
            if pc.get("fallback_providers") not in (None, conf.get("fallback_providers")):
                notes.append(f"{d.name} has its own main fallback chain")
            paux = pc.get("auxiliary") or {}
            if paux:
                missing = sorted(root_aux - set(paux))
                if missing:
                    notes.append(f"{d.name} leaves {len(missing)} aux slot(s) unset: {', '.join(missing)}")
                diffs = [s for s in sorted(set(paux) & root_aux)
                         if (paux[s].get("provider"), paux[s].get("model"))
                         != (aux[s].get("provider"), aux[s].get("model"))]
                if diffs:
                    notes.append(f"{d.name} differs on aux slot(s): {', '.join(diffs)}")
    lines.append("- Profile differences: " + ("; ".join(notes) if notes else "none"))
    return ROUTING_START + "\n" + "\n".join(lines) + "\n" + ROUTING_END


def write_routing_skill() -> tuple[str | None, list[str]]:
    """Replace the ROUTING block in the model-routing skill from live config.yaml."""
    errors: list[str] = []
    if not ROUTING_SKILL.is_file():
        return None, [f"routing skill missing at {ROUTING_SKILL}"]
    cfg = HERMES / "config.yaml"
    try:
        raw = cfg.read_bytes()
    except OSError as exc:
        return None, [f"config.yaml unreadable: {exc}"]
    digest = hashlib.sha256(raw).hexdigest()
    try:
        conf = _load_conf(cfg)
    except Exception as exc:  # noqa: BLE001
        return None, [f"config.yaml unparseable: {type(exc).__name__}: {exc}"]
    block = render_routing(conf, digest)
    cur = ROUTING_SKILL.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(ROUTING_START) + r".*?" + re.escape(ROUTING_END), re.S)
    if pattern.search(cur):
        new = pattern.sub(lambda _: block, cur)
    else:
        new = cur.rstrip() + "\n\n" + block + "\n"
    if new != cur:
        try:
            ROUTING_SKILL.write_text(new, encoding="utf-8")
        except OSError as exc:
            return None, [f"{ROUTING_SKILL}: {exc}"]
        return str(ROUTING_SKILL), errors
    return None, errors


def diff_state(new: dict, path: Path) -> list[str]:
    """Human-readable changes since the previous run."""
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    if old.get("system") != new["system"]:
        for k in new["system"]:
            if old.get("system", {}).get(k) != new["system"][k]:
                out.append(f"{k}: {old.get('system', {}).get(k)} -> {new['system'][k]}")
    old_bots = {b["name"] for b in old.get("profiles", [])}
    new_bots = {b["name"] for b in new["profiles"]}
    if new_bots - old_bots:
        out.append(f"bots added: {', '.join(sorted(new_bots - old_bots))}")
    if old_bots - new_bots:
        out.append(f"bots removed: {', '.join(sorted(old_bots - new_bots))}")
    for ob, nb in zip(old.get("profiles", []), new["profiles"]):
        if ob.get("name") != nb.get("name"):
            continue
        for k in ("model", "provider", "skills", "env_keys", "plugins_enabled"):
            if ob.get(k) != nb.get(k):
                out.append(f"{nb['name']}.{k}: {ob.get(k)} -> {nb.get(k)}")
    old_svc = {x["port"]: x["up"] for x in old.get("services", [])}
    for x in new["services"]:
        if x["port"] in old_svc and old_svc[x["port"]] != x["up"]:
            out.append(f"port {x['port']}: {'up' if old_svc[x['port']] else 'down'} -> {'up' if x['up'] else 'down'}")
    old_mem = {m["profile"]: (m["store"], m["port"]) for m in (old.get("memory_stores") or [])}
    new_mem = {m["profile"]: (m["store"], m["port"]) for m in new["memory_stores"]}
    for prof in sorted(set(old_mem) | set(new_mem)):
        if old_mem.get(prof) != new_mem.get(prof):
            o, n = old_mem.get(prof), new_mem.get(prof)
            out.append(f"memory store {prof}: "
                       f"{f'{o[0]} :{o[1]}' if o else 'absent'} -> "
                       f"{f'{n[0]} :{n[1]}' if n else 'absent'}")
    old_fo = ((old.get("bespoke") or {}).get("embed_failover") or {}).get("loaded")
    new_fo = ((new.get("bespoke") or {}).get("embed_failover") or {}).get("loaded")
    if old_fo is not None and old_fo != new_fo:
        out.append(f"embed-key failover preload: {'loaded' if old_fo else 'missing'} -> {'loaded' if new_fo else 'missing'}")
    old_patches = {p["name"]: p.get("applied") for p in ((old.get("bespoke") or {}).get("patches") or [])}
    new_patches = {p["name"]: p.get("applied") for p in ((new.get("bespoke") or {}).get("patches") or [])}
    for name in sorted(set(old_patches) | set(new_patches)):
        if old_patches.get(name) != new_patches.get(name):
            out.append(f"patch {name}: applied={old_patches.get(name)} -> applied={new_patches.get(name)}")
    old_clients = {c["name"]: c.get("version") for c in (old.get("clients") or [])}
    new_clients = {c["name"]: c.get("version") for c in (new.get("clients") or [])}
    for name in sorted(set(old_clients) | set(new_clients)):
        if old_clients.get(name) != new_clients.get(name):
            out.append(f"desktop client {name}: {old_clients.get(name) or 'absent'} -> {new_clients.get(name) or 'absent'}")
    old_pins = {p["name"]: p.get("matches_pin") for p in (old.get("plugin_installs") or [])}
    new_pins = {p["name"]: p.get("matches_pin") for p in (new.get("plugin_installs") or [])}
    for name in sorted(set(old_pins) | set(new_pins)):
        if old_pins.get(name) != new_pins.get(name):
            out.append(f"plugin {name} pin match: {old_pins.get(name)} -> {new_pins.get(name)}")
    old_items = {x["name"] for x in ((old.get("bespoke") or {}).get("scripts") or [])}
    new_items = {x["name"] for x in ((new.get("bespoke") or {}).get("scripts") or [])}
    for added in sorted(new_items - old_items):
        out.append(f"new script in ~/.hermes/scripts: {added}")
    for gone in sorted(old_items - new_items):
        out.append(f"script removed from ~/.hermes/scripts: {gone}")
    old_cron = {j["name"]: j["enabled"] for j in old.get("cron", [])}
    new_cron = {j["name"]: j["enabled"] for j in new["cron"]}
    if old_cron != new_cron:
        for n in set(old_cron) | set(new_cron):
            if old_cron.get(n) != new_cron.get(n):
                out.append(f"cron '{n}': {old_cron.get(n)} -> {new_cron.get(n)}")
    return out


def main() -> int:
    # Doctrine is a live input: refuse before writing anything if a rule is undecided,
    # so a broken doctrine can never blank the SOUL.md every bot loads.
    try:
        doctrine = DOCC.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"FAILED to read doctrine: {exc}", file=sys.stderr)
        return 1
    problems = doctrine_problems(doctrine)
    if problems:
        print("gen-architecture: REFUSING to assemble SOUL.md — doctrine.md has undecided rule(s):",
              file=sys.stderr)
        for prob in problems:
            print(f"  {prob}", file=sys.stderr)
        return 1

    profiles = []
    if PROFILES.is_dir():
        for d in sorted(PROFILES.iterdir()):
            if d.is_dir() and not d.name.startswith("."):
                profiles.append(probe_profile(d.name, d))
    # The root profile is a bot too — it just lives at HERMES itself.
    root = probe_profile("default", HERMES)
    root["purpose"] = (FLEET_PROFILES.get("default") or {}).get("purpose") or BOT_NOTES.get("default", "")
    bots = [root] + profiles

    state = {
        "generated_at": NOW.strftime("%Y-%m-%d %H:%M %Z"),
        "system": probe_system(),
        "profiles": bots,
        "services": probe_services(),
        "memory_stores": probe_memory_stores(),
        "launchd": probe_launchd(),
        "launchd_files": probe_launchd_files(),
        "cron": probe_cron_all(),
        "disk": probe_disk(),
        "peer": probe_peer(),
        "software": probe_software(),
        "clients": probe_clients(),
        "plugin_installs": probe_plugin_installs(),
        "plugin_check": probe_plugin_check_receipt(),
        "updates": probe_updates(),
        "bespoke": probe_bespoke(),
        "plugins": sorted(p.name for p in (HERMES / "plugins").iterdir()
                          if p.is_dir() and not p.name.startswith(".")) if (HERMES / "plugins").is_dir() else [],
        "skill_counts": {
            "root": len(skill_names(HERMES / "skills")),
            "profiles": {b["name"]: b["skills"] for b in profiles},
        },
    }

    state_path = HERMES / "architecture-state.json"
    changes = diff_state(state, state_path)

    doc = render(state)
    digest = render_digest(state)

    written = []
    try:
        (HERMES / "ARCHITECTURE.md").write_text(doc, encoding="utf-8")
        written.append(str(HERMES / "ARCHITECTURE.md"))
        (HERMES / "ARCHITECTURE.digest.md").write_text(digest, encoding="utf-8")
        written.append(str(HERMES / "ARCHITECTURE.digest.md"))
        for d in PROFILES.iterdir() if PROFILES.is_dir() else []:
            if d.is_dir() and not d.name.startswith("."):
                (d / "ARCHITECTURE.md").write_text(doc, encoding="utf-8")
                written.append(str(d / "ARCHITECTURE.md"))
        state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    except OSError as e:
        print(f"FAILED to write: {e}", file=sys.stderr)
        return 1

    souls, soul_errors = compose_souls(doctrine, state["generated_at"])
    routing, routing_errors = write_routing_skill()
    for err in soul_errors + routing_errors:
        print(f"  WARNING: {err}", file=sys.stderr)

    print(f"gen-architecture — {state['generated_at']}")
    print(f"  {len(bots)} bots · {sum(1 for s in state['services'] if s['up'])}/{len(state['services'])} services up"
          f" · {len(state['cron'])} cron jobs · {state['disk']}")
    print(f"  wrote {len(written)} doc file(s); SOUL.md composed from doctrine+BOT in {len(souls)}"
          f"; routing skill {'rewritten' if routing else 'already current'}")
    if changes:
        print("  CHANGED since last run:")
        for c in changes:
            print(f"    - {c}")
    else:
        print("  no change since last run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
