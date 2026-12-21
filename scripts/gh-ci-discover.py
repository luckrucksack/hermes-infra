#!/usr/bin/env python3
"""gh-ci-discover — find the pull requests worth watching, when a local ref moves.

The event stream can only watch a resource it was told about, so something has
to notice a new pull request. Nothing here is a timer: launchd fires this job
when a local git ref changes under one of the owner's clones, which is exactly when
a pull request can appear or a branch can move.

Two jobs per run:

1. Register every open pull request on a repo he owns that is not registered.
   The daemon picks the registry up within a tick and opens a subscription.
2. Catch a red default branch. ``gh event`` only listens to pull requests, so a
   push straight to main is invisible to it. A push is the only way a new run
   appears there, so the local ref change is the event: if the latest run on the
   default branch failed and has not been reported, append a synthetic event.
   The handler notifies for those and never auto-fixes a default branch.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
EVENTS_DIR = os.path.join(HOME, ".hermes", "events")
REGISTRY = os.path.join(EVENTS_DIR, "github-watch.json")
FEED = os.path.join(EVENTS_DIR, "github-events.jsonl")
SEEN = os.path.join(EVENTS_DIR, "gh-ci-main-seen.json")
STAMP = os.path.join(EVENTS_DIR, ".gh-ci-discover.stamp")
OFF_SENTINEL = os.path.join(EVENTS_DIR, "gh-ci-off")
LOG = os.path.join(HOME, ".hermes", "logs", "gh-ci-discover.log")
OWNER = "luckrucksack"
MIN_GAP = 90  # seconds; launchd can fire this several times for one burst

CLONE_GLOBS = [
    os.path.join(HOME, "workspace"),
    os.path.join(HOME, "Coding"),
    HOME,
]


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str) -> None:
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write("%s %s\n" % (now_iso(), msg))
    except OSError as exc:
        sys.stderr.write("gh-ci-discover: cannot write %s: %s\n" % (LOG, exc))


def gh(args, timeout=60):
    try:
        p = subprocess.run(["gh"] + args, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
        return 124, "", str(exc)


def gh_json(args, timeout=60, default=None):
    rc, out, _ = gh(args, timeout=timeout)
    if rc != 0 or not out.strip():
        return default
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return default


def local_repos() -> dict[str, str]:
    """owner/repo -> absolute path, for every clone whose origin is his."""
    found: dict[str, str] = {}
    for base in CLONE_GLOBS:
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            path = os.path.join(base, name)
            gitdir = os.path.join(path, ".git")
            if not os.path.exists(gitdir):
                continue
            try:
                p = subprocess.run(["git", "-C", path, "remote", "-v"],
                                   capture_output=True, text=True, timeout=20)
            except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
                log("git remote failed for %s: %s" % (path, exc))
                continue
            if p.returncode != 0:
                continue
            # Every remote, not just origin: a fork remote is where a pull
            # request to somebody else's project actually gets pushed from.
            for line in p.stdout.splitlines():
                bits = line.split()
                if len(bits) < 2 or not bits[1].endswith("(fetch)"):
                    continue
                slug = bits[1].rstrip("/").removesuffix(".git")
                if ":" in slug and "//" not in slug:  # git@github.com:owner/repo
                    slug = slug.split(":", 1)[1]
                parts = slug.split("/")
                if len(parts) < 2:
                    continue
                owner, repo = parts[-2], parts[-1]
                if not owner or not repo:
                    continue
                found.setdefault("%s/%s" % (owner, repo), path)
    return found


def load_json(path: str, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return default


def write_json(path: str, data) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, path)


def append_event(payload: dict) -> None:
    os.makedirs(EVENTS_DIR, exist_ok=True)
    with open(FEED, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def main() -> int:
    if os.path.exists(OFF_SENTINEL):
        return 0
    now = time.time()
    try:
        last = os.path.getmtime(STAMP)
    except OSError:
        last = 0.0  # the stamp does not exist yet, so there is no gap to keep
    if now - last < MIN_GAP:
        return 0
    with open(STAMP, "w", encoding="utf-8") as fh:
        fh.write(now_iso())

    reg = load_json(REGISTRY, {"prs": {}})
    reg.setdefault("prs", {})
    seen = load_json(SEEN, {})
    repos = local_repos()
    added = 0

    for repo, path in repos.items():
        owned = repo.split("/")[0] == OWNER
        args = ["pr", "list", "-R", repo, "--state", "open", "--limit", "50",
                "--json", "url,number,headRefName,isCrossRepository,headRepositoryOwner"]
        if not owned:
            # An upstream repo he has a clone of: only his own pull requests are
            # his business, and those are watched to notify, never to fix.
            args += ["--author", "@me"]
        prs = gh_json(args) or []
        for pr in prs:
            url = pr.get("url") or ""
            if not url or url in reg["prs"]:
                continue
            reg["prs"][url] = {
                "repo": repo,
                "number": pr.get("number"),
                "branch": pr.get("headRefName") or "",
                "path": path,
                "enabled": True,
                "auto_fix": owned,
                "added": now_iso(),
            }
            added += 1
            log("registered %s#%s (%s)%s" % (repo, pr.get("number"), pr.get("headRefName"),
                                             "" if owned else " notify-only"))

        default = gh_json(["repo", "view", repo, "--json", "defaultBranchRef",
                           "--jq", ".defaultBranchRef.name"])
        branch = default if isinstance(default, str) and default else "main"
        runs = gh_json(["run", "list", "-R", repo, "--branch", branch, "--limit", "3",
                        "--json", "databaseId,conclusion,status,workflowName,displayTitle,createdAt"]) or []
        bad = next((r for r in runs
                    if r.get("status") == "completed"
                    and r.get("conclusion") in {"failure", "timed_out", "startup_failure"}), None)
        if bad:
            key = "%s:%s" % (repo, bad.get("databaseId"))
            if key not in seen:
                seen[key] = now_iso()
                append_event({
                    "specversion": "1.0",
                    "id": "discover-%s" % bad.get("databaseId"),
                    "type": "com.github.hermes.main.failure.v1",
                    "time": now_iso(),
                    "source": "gh-ci-discover",
                    "_watch": {"repo": repo, "branch": branch, "number": None,
                               "url": "https://github.com/%s" % repo},
                })
                log("main is red on %s: %s (%s)" % (repo, bad.get("workflowName"), bad.get("databaseId")))

    if added:
        write_json(REGISTRY, reg)
    write_json(SEEN, seen)
    return 0


if __name__ == "__main__":
    sys.exit(main())
