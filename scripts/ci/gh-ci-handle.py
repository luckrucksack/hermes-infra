#!/usr/bin/env python3
"""gh-ci-handle — decide what a new GitHub event means, and act.

Woken by launchd WatchPaths on ~/.hermes/events/github-events.jsonl, the same
shape as event-notify.sh: an atomic mkdir lock so a burst only reads once, a
debounce that waits for the file to go quiet rather than a fixed sleep, and a
byte offset so each event is read once. Nothing here is polled.

Rules this file lives by, all of them learned the expensive way:

* The event body is never trusted. Events are thin, are not replayed, and can
  arrive twice, so every decision reads the pull request live and every action
  carries an idempotency key.
* A failure on a proof or scratch branch is not a failure. It is ignored before
  any API call is spent (see gh_ci_events.ignored_event).
* The handler never pushes to a default branch, never touches a fork's branch,
  never clears an action_required run, and never starts a second fix for a
  commit it already tried to fix.
"""

from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gh_ci_events as ev  # noqa: E402

HOME = os.path.expanduser("~")
EVENTS_DIR = os.path.join(HOME, ".hermes", "events")
FEED = os.path.join(EVENTS_DIR, "github-events.jsonl")
STATE = os.path.join(EVENTS_DIR, "gh-ci-state.json")
DECISIONS = os.path.join(EVENTS_DIR, "gh-ci-decisions.jsonl")
REGISTRY = os.path.join(EVENTS_DIR, "github-watch.json")
LOCK = os.path.join(EVENTS_DIR, ".gh-ci-handle.lock")
LOG = os.path.join(HOME, ".hermes", "logs", "gh-ci-handle.log")
OFF_SENTINEL = os.path.join(EVENTS_DIR, "gh-ci-off")
FIXRUN = os.path.join(HOME, ".hermes", "scripts", "ci", "gh-ci-fixrun.sh")
PROFILE = os.environ.get("GH_CI_FIX_PROFILE", "music")
HANDLED_TTL = 7 * 86400


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(msg: str) -> None:
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write("%s %s\n" % (now_iso(), msg))
    except OSError as exc:
        sys.stderr.write("gh-ci-handle: cannot write %s: %s\n" % (LOG, exc))


def gh(args, timeout=60):
    try:
        p = subprocess.run(["gh"] + args, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
        return 124, "", str(exc)


def gh_json(args, timeout=60, default=None):
    rc, out, err = gh(args, timeout=timeout)
    if rc != 0 or not out.strip():
        return default
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return default


def load_state() -> dict:
    try:
        with open(STATE, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        data = {}
    data.setdefault("offset", 0)
    data.setdefault("handled", {})
    data.setdefault("fixes", [])
    return data


def save_state(state: dict, now: float) -> None:
    state["fixes"] = [f for f in state.get("fixes", []) if now - float(f[0]) < 3600]
    handled = state.get("handled", {})
    if len(handled) > 2000:
        keep = sorted(handled.items(), key=lambda kv: kv[1])[-1500:]
        state["handled"] = dict(keep)
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, sort_keys=True)
    os.replace(tmp, STATE)


def record(decision: ev.Decision, key: str, outcome: str) -> None:
    line = {
        "ts": now_iso(),
        "key": key,
        "action": decision.action,
        "reason": decision.reason,
        "repo": decision.repo,
        "branch": decision.branch,
        "number": decision.number,
        "outcome": outcome,
    }
    try:
        with open(DECISIONS, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, sort_keys=True) + "\n")
    except OSError as exc:
        log("could not append to %s: %s — the decision is not on record" % (DECISIONS, exc))


# ── notifications ──────────────────────────────────────────────────────────
def notify(title: str, body: str) -> str:
    """One short line to the surface he actually reads, and say which one took it.

    Conduit first: it is the app on his phone, this profile is paired with it,
    and the relay answers whether the push was accepted. Discord is the second
    path because that is where the rest of the machine's alerts land, and a
    macOS banner is the last resort.

    What this returns is the path that reported delivery, never "sent". A
    return of "failed" is the honest answer when nothing confirmed, and the
    decision log records that instead of claiming a notification went out.
    """
    try:
        p = subprocess.run(
            [os.path.join(HOME, ".hermes", "scripts", "notify", "notify-push.py"), title, body],
            capture_output=True, text=True, timeout=180,
        )
        if p.returncode == 0:
            try:
                result = json.loads(p.stdout.strip().splitlines()[-1])
                delivered = (result.get("delivered") or {})
                if delivered.get("ok"):
                    return str(delivered.get("via") or "unknown")
            except (json.JSONDecodeError, IndexError, AttributeError) as exc:
                log("notify reply was not readable (%s): %r" % (type(exc).__name__, p.stdout[-200:]))
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as exc:
        log("notify did not run (%s): %s" % (type(exc).__name__, exc))
    return "failed"


# ── live facts ─────────────────────────────────────────────────────────────
def read_facts(watch: dict) -> dict | None:
    """Read the pull request as it is now. The event body is not evidence."""
    repo = watch.get("repo")
    number = watch.get("number")
    if not repo or not number:
        return None
    pr = gh_json(
        ["pr", "view", str(number), "-R", repo, "--json",
         "number,headRefName,headRefOid,headRepositoryOwner,isCrossRepository,state,mergedAt,isDraft,url,headRepository"]
    )
    if not pr:
        return None
    sha = pr.get("headRefOid") or ""
    # Two sources, because one of them lies by omission. The check-runs API
    # never reports a workflow run that is sitting at action_required — a fork
    # pull request waiting for maintainer approval looks, from there, like a
    # pull request with no failing checks. Reading only that source called a
    # blocked PR green. Workflow runs are read separately and merged.
    check_runs = gh_json(["api", "repos/%s/commits/%s/check-runs" % (repo, sha),
                          "--jq", ".check_runs"]) or []
    wf_runs = gh_json(["run", "list", "-R", repo, "--commit", sha, "--limit", "50",
                       "--json", "databaseId,workflowName,status,conclusion"]) or []
    suites = gh_json(["api", "repos/%s/commits/%s/check-suites" % (repo, sha),
                      "--jq", ".check_suites"]) or []
    runs = ev.merge_checks(check_runs, wf_runs)
    subject = ""
    commit = gh_json(["api", "repos/%s/commits/%s" % (repo, sha), "--jq", ".commit.message"])
    if isinstance(commit, str):
        subject = commit.splitlines()[0] if commit else ""
    head_owner = ((pr.get("headRepositoryOwner") or {}).get("login")
                  or ((pr.get("headRepository") or {}).get("owner") or {}).get("login") or "")
    facts = {
        "repo": repo,
        "number": number,
        "branch": pr.get("headRefName") or watch.get("branch") or "",
        "head_sha": sha,
        "head_subject": subject,
        "head_owner": head_owner,
        "cross_repo": bool(pr.get("isCrossRepository")),
        "state": (pr.get("state") or "").lower(),
        "merged": bool(pr.get("mergedAt")),
        "draft": bool(pr.get("isDraft")),
        "checks": runs,
        "suites": suites,
        "all_complete": all((c.get("state") or "") == "completed" for c in runs),
        "url": pr.get("url") or watch.get("url", ""),
        "conclusion": "failure" if any((c.get("conclusion") or "") in ev.FAIL_CONCLUSIONS for c in runs) else "",
        "summary": "%s#%s (%s)" % (repo, number, pr.get("headRefName") or ""),
    }
    return facts


def read_main_facts(repo: str, branch: str) -> dict:
    """For a default-branch failure: the latest failed run, nothing else."""
    runs = gh_json(["run", "list", "-R", repo, "--branch", branch, "--limit", "5",
                    "--json", "databaseId,conclusion,displayTitle,createdAt,workflowName"]) or []
    bad = next((r for r in runs if r.get("conclusion") in ev.FAIL_CONCLUSIONS), None)
    if not bad:
        return {}
    return {
        "summary": "%s failed on %s: %s (%s)" % (
            bad.get("workflowName"), branch, bad.get("displayTitle"), bad.get("createdAt")),
        "head_sha": str(bad.get("databaseId")),
        "conclusion": "failure",
    }


# ── actions ────────────────────────────────────────────────────────────────
def start_fix(decision: ev.Decision, repo_path: str | None) -> str:
    os.makedirs(os.path.join(HOME, ".hermes", "logs"), exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    prompt_path = os.path.join(EVENTS_DIR, "gh-ci-fix-%s-%s.prompt" % (
        (decision.number or 0), stamp))
    with open(prompt_path, "w", encoding="utf-8") as fh:
        fh.write(decision.prompt)
    log_path = os.path.join(HOME, ".hermes", "logs", "gh-ci-fix-%s-%s-%s.log" % (
        (decision.repo or "repo").replace("/", "_"), decision.number or 0, stamp))
    env = dict(os.environ)
    env["GH_CI_FIX_PROFILE"] = PROFILE
    subprocess.Popen(
        ["/bin/bash", FIXRUN, decision.repo or "", str(decision.number or ""),
         decision.branch or "", prompt_path, log_path],
        cwd=repo_path or HOME,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True, env=env,
    )
    return log_path


def unregister(url: str) -> None:
    try:
        with open(REGISTRY, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return
    if url in data.get("prs", {}):
        del data["prs"][url]
        tmp = REGISTRY + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, REGISTRY)


def repo_path_for(repo: str) -> str | None:
    try:
        with open(REGISTRY, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None
    for meta in data.get("prs", {}).values():
        if meta.get("repo") == repo and meta.get("path") and os.path.isdir(meta["path"]):
            return meta["path"]
    return None


# ── the loop ───────────────────────────────────────────────────────────────
def wait_for_quiet(path: str, tries: int = 4, pause: float = 2.0) -> None:
    """Wait for the burst to land. Bounded, and only ever runs on a fire."""
    for _ in range(tries):
        try:
            before = os.stat(path).st_mtime_ns
        except OSError:
            return
        time.sleep(pause)
        try:
            after = os.stat(path).st_mtime_ns
        except OSError:
            return
        if before == after:
            return


def run_once() -> int:
    if os.path.exists(OFF_SENTINEL):
        log("off sentinel present, doing nothing")
        return 0
    if not os.path.exists(FEED):
        return 0

    os.makedirs(EVENTS_DIR, exist_ok=True)
    lock_fh = open(LOCK, "w")
    try:
        fcntl.flock(lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return 2          # another run holds it; its own drain will pick this up

    wait_for_quiet(FEED)

    state = load_state()
    size = os.path.getsize(FEED)
    offset = int(state.get("offset") or 0)
    if size < offset:          # rotated or truncated
        offset = 0
    if size == offset:
        return 0

    with open(FEED, "rb") as fh:
        fh.seek(offset)
        blob = fh.read(size - offset)
    # Only consume complete lines; a partial tail stays for the next fire.
    cut = blob.rfind(b"\n")
    if cut < 0:
        return 0
    chunk = blob[: cut + 1]
    state["offset"] = offset + len(chunk)

    now = time.time()
    unparsed = 0
    for raw in chunk.decode("utf-8", "replace").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            event = json.loads(raw)
        except json.JSONDecodeError:
            unparsed += 1
            continue
        watch = event.get("_watch") or {}

        # Ignore before spending an API call: a proof branch is not a failure.
        why = ev.ignored_event(event)
        if why:
            d = ev.Decision("ignore", "ignored: " + why, repo=watch.get("repo", ""),
                            branch=watch.get("branch", ""), number=watch.get("number"))
            record(d, ev.dedupe_key(event), "ignored")
            continue

        etype = event.get("type") or ""
        facts = None
        if etype.endswith("check_suite.status.changed.v1") or etype.endswith("state.changed.v1"):
            facts = read_facts(watch)
            if facts is None:
                record(ev.Decision("ignore", "could not read the pull request"), ev.dedupe_key(event), "no-facts")
                continue
        elif etype.endswith("main.failure.v1"):
            facts = read_main_facts(watch.get("repo", ""), watch.get("branch", ""))
            if not facts:
                continue

        key = ev.dedupe_key(event, facts)
        if key in state.get("handled", {}):
            record(ev.Decision("ignore", "already handled", repo=watch.get("repo", ""),
                               branch=watch.get("branch", ""), number=watch.get("number")),
                   key, "duplicate")
            continue

        decision = ev.decide(event, facts, state, now)

        # A check-suite event can land a few seconds before the suite it names
        # is visible as finished, and it is the last event of the batch: nothing
        # else will fire. Measured on the proof repo, where the run completed
        # four seconds after the final event and the green was never reported.
        # So a "still running" answer is re-read a few times in this same
        # process rather than waiting for an event that will not come.
        for attempt in range(3):
            if decision.action != "wait" or "running" not in decision.reason:
                break
            time.sleep(20)
            again = read_facts(watch)
            if again is None:
                break
            facts = again
            decision = ev.decide(event, facts, state, time.time())
            if decision.action == "wait" and "running" in decision.reason and attempt == 2:
                record(ev.Decision("wait", decision.reason + " (gave up re-reading after 60s)",
                                   repo=watch.get("repo", ""), branch=watch.get("branch", ""),
                                   number=watch.get("number")),
                       ev.dedupe_key(event, facts), "wait")

        if decision.action == "notify":
            via = notify(decision.title, decision.body)
            record(decision, key, "notified:" + via)
        elif decision.action == "fix":
            path = repo_path_for(decision.repo)
            log_path = start_fix(decision, path)
            state.setdefault("fixes", []).append(
                [now, "%s:%s" % (decision.repo, decision.branch)])
            via = notify(decision.title, decision.body)
            record(decision, key, "fix-started:%s:%s" % (via, log_path))
            log("fix run started for %s#%s log=%s" % (decision.repo, decision.number, log_path))
        elif decision.action == "unregister":
            via = notify(decision.title, decision.body)
            unregister(watch.get("url", ""))
            record(decision, key, "unregistered:" + via)
        else:
            record(decision, key, decision.action)

        # A "wait" decides nothing yet, so it must not consume the key. Recording
        # it meant the check suite that finished a minute later arrived under the
        # same key and was dropped as a duplicate — a pull request that went green
        # after a wait would never have been reported at all.
        if decision.action != "wait":
            state.setdefault("handled", {})[key] = now

    if unparsed:
        log("skipped %d feed line(s) that were not JSON" % unparsed)
    save_state(state, now)
    return 0


def main() -> int:
    """Drain the feed, and keep draining while it is still growing.

    launchd fires this on a change to the feed, but a fire that lands while a
    run holds the lock is swallowed: the new lines stay unread until something
    else touches the file. Measured — a synthetic event sat 376 bytes unread
    for two minutes for exactly that reason. So a run that finishes with data
    behind its offset reads again before exiting.
    """
    for _ in range(3):
        rc = run_once()
        if rc != 0:
            return rc
        try:
            offset = int(load_state().get("offset") or 0)
            if os.path.getsize(FEED) <= offset:
                return 0
        except OSError:
            return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
