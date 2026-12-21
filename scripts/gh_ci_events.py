"""Pure decision logic for the event-driven GitHub CI watcher.

Nothing in here talks to the network or the filesystem. The handler reads the
live state of a pull request, hands the facts to ``decide``, and acts on what
comes back. That split exists so the failure paths can be tested with synthetic
event objects instead of by breaking a real repo — a deliberate red check on a
repo the owner watches sends him a failure email, which costs him more than the
proof is worth.

Vocabulary
    facts   — the live state of the PR, read from the API after the event,
              never the event body (events are thin, not replayed, and can
              arrive twice).
    event   — one CloudEvent from ``gh event listen``, enriched by the daemon
              with the ``_watch`` block naming the repo, PR and branch.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

OWNER = "luckrucksack"

# ── what the watcher refuses to treat as real ───────────────────────────────
# A proof or scratch branch exists to be broken. Acting on it would automate
# the noise that proved the point, and the first thing a fresh watcher would
# do is chase its own deliberate failures.
IGNORE_BRANCH_PREFIXES = (
    "w31/", "proof/", "ci-proof/", "scratch/", "tmp/", "throwaway/", "test-",
)
IGNORE_WORKFLOW_RE = re.compile(r"(?i)(proof|scratch|throwaway|deliberate|dummy)")
IGNORE_REPO_RE = re.compile(r"(?i)(proof|scratch|throwaway|sandbox)")

# Branches where a push has a cost outside this machine: an approval already
# given, or a maintainer waiting. Notify, never push.
PROTECTED_BRANCHES = frozenset({"fix/render-entity-decode-once"})

# A fix run's own commit carries this marker. A check that fails on one of our
# commits is a fix that did not work — say so, do not try again in a loop.
FIX_MARKER = "[ci-fix]"

# Rate limits: a flapping branch must not spawn a triage run per push.
FIXES_PER_BRANCH_PER_HOUR = 3
FIXES_PER_HOUR = 6

# Conclusions that mean "this will never pass without a human on the other end".
BLOCKED_CONCLUSIONS = frozenset({"action_required"})
FAIL_CONCLUSIONS = frozenset(
    {"failure", "timed_out", "cancelled", "startup_failure", "stale", "action_required"}
)
PENDING_STATES = frozenset({"queued", "in_progress", "pending", "requested", "waiting"})


@dataclass
class Decision:
    """What the handler should do about one event."""

    action: str            # ignore | wait | notify | fix | unregister
    reason: str            # one line, goes into the decision log
    title: str = ""
    body: str = ""
    prompt: str = ""
    branch: str = ""
    repo: str = ""
    number: int | None = None
    extra: dict = field(default_factory=dict)


# ── ignore rules ───────────────────────────────────────────────────────────
def ignored_branch(branch: str | None) -> str | None:
    """Return the reason a branch is ignored, or None."""
    if not branch:
        return None
    low = branch.lower()
    for prefix in IGNORE_BRANCH_PREFIXES:
        if low.startswith(prefix):
            return "branch prefix %r is a proof or scratch branch" % prefix
    return None


def ignored_repo(repo: str | None) -> str | None:
    if repo and IGNORE_REPO_RE.search(repo.split("/")[-1]):
        return "repo name marks it as a sandbox"
    return None


def ignored_workflow(workflow: str | None) -> bool:
    return bool(workflow and IGNORE_WORKFLOW_RE.search(workflow))


def ignored_event(event: dict) -> str | None:
    """Cheap pre-filter, before any API call is spent."""
    watch = event.get("_watch") or {}
    return (
        ignored_branch(watch.get("branch"))
        or ignored_repo(watch.get("repo"))
    )


# ── reading the checks ─────────────────────────────────────────────────────
def merge_checks(check_runs: list[dict], workflow_runs: list[dict]) -> list[dict]:
    """Merge the two places GitHub reports checks, because one lies by omission.

    The check-runs API never reports a workflow run sitting at
    ``action_required`` — a fork pull request waiting for maintainer approval
    looks there like a pull request with no failing checks. Reading only that
    source reported #9664 as green while three of its runs were blocked. The
    workflow-run list has them, so both are read and deduplicated by name.
    """
    merged: list[dict] = []
    seen: set[str] = set()
    for c in check_runs or []:
        name = (c.get("name") or "").strip()
        # Identity is the run, not the name. A push and a pull_request trigger
        # produce two suites with the same workflow name on one commit, and
        # collapsing them by name made the suite count disagree with the check
        # count — which read as "the two lists disagree" on a perfectly green
        # pull request.
        key = "check:%s" % (c.get("id") or name.lower())
        if key in seen:
            continue
        seen.add(key)
        merged.append({
            "name": name,
            "workflow": (c.get("app") or {}).get("name") or name,
            "state": c.get("status"),
            "conclusion": c.get("conclusion") or "",
        })
    # A workflow run that already appears as a check run is the same run. Only
    # the ones the check list never mentioned are added — which is exactly the
    # action_required case this merge exists for.
    names = {(c.get("name") or "").strip().lower() for c in (check_runs or [])}
    for r in workflow_runs or []:
        name = (r.get("workflowName") or "").strip()
        if name.lower() in names:
            continue
        key = "run:%s" % (r.get("databaseId") or "%s|%s" % (name.lower(), r.get("status")))
        if key in seen:
            continue
        seen.add(key)
        merged.append({
            "name": name,
            "workflow": name,
            "state": r.get("status"),
            "conclusion": r.get("conclusion") or "",
        })
    return merged


def coverage_verdict(facts: dict, checks: list[dict]) -> tuple[str, str]:
    """Say whether the evidence is enough to call a pull request green.

    Returns ("green" | "red" | "blocked" | "wait", one line of reason).

    The check-runs API is not a complete record. A workflow run waiting for a
    maintainer's approval never appears there at all — measured on
    nesquena/hermes-webui#9664, where three runs sat at action_required and the
    API returned one passing third-party check and nothing else. Reading only
    that list reported a blocked pull request as green, and a green report is
    worse than none because he acts on it.

    So the check-suite list is the oracle: every suite GitHub knows about is
    there, including the ones with no runs. Green requires that every suite is
    finished, passing, and actually ran something.
    """
    suites = facts.get("suites") or []
    if suites:
        blocked = [s for s in suites if (s.get("conclusion") or "") in BLOCKED_CONCLUSIONS]
        if blocked:
            names = ", ".join(sorted({
                str((s.get("app") or {}).get("slug") if isinstance(s.get("app"), dict)
                    else s.get("app") or "a suite")
                for s in blocked}))
            return ("blocked",
                    "%d of %d check suites are action_required (%s) — the check list "
                    "alone would have called this green" % (len(blocked), len(suites), names))

        unfinished = [s for s in suites
                      if (s.get("status") or "").lower() not in ("", "completed")]
        if unfinished:
            return "wait", "%d check suite(s) still running" % len(unfinished)

        failed = [s for s in suites if (s.get("conclusion") or "") in FAIL_CONCLUSIONS]
        if failed:
            return "red", "%d check suite(s) failed" % len(failed)

        empty = [s for s in suites if int(s.get("latest_check_runs_count") or 0) == 0]
        if empty:
            return ("wait",
                    "%d check suite(s) report no checks at all — a check that is "
                    "absent is not a check that passed" % len(empty))

        # Every suite that says it ran checks must be represented in the check
        # list. If the suites account for more runs than came back, part of the
        # picture is missing and green would be a guess.
        accounted = sum(int(s.get("latest_check_runs_count") or 0) for s in suites)
        if accounted > len(checks):
            return ("wait",
                    "the suites account for %d checks but only %d came back — the two "
                    "lists disagree, so this cannot be called green"
                    % (accounted, len(checks)))
        return "green", "every check suite finished and passed"

    # No suite list (an older caller, or the API answered nothing): the check
    # list is all there is, and an empty list is never a pass.
    if not checks:
        return "wait", "no checks reported yet"
    if any((c.get("state") or "").lower() in PENDING_STATES for c in checks):
        return "wait", "checks still running"
    if any((c.get("conclusion") or "") in FAIL_CONCLUSIONS for c in checks):
        return "red", "a check failed"
    return "green", "every check passed"


# ── identity of an event ───────────────────────────────────────────────────
def dedupe_key(event: dict, facts: dict | None = None) -> str:
    """Idempotency key. The same event can be delivered more than once.

    The key is built from what the event *means*, not from its delivery id, so
    a redelivery and a genuine repeat collapse into one action. The head SHA is
    part of it, so the next push gets its own action.
    """
    watch = event.get("_watch") or {}
    etype = (event.get("type") or "").replace("com.github.pull_request.", "")
    head = (facts or {}).get("head_sha") or watch.get("head_sha") or ""
    conclusion = (facts or {}).get("conclusion") or ""
    return "|".join(
        [
            etype,
            watch.get("repo", ""),
            str(watch.get("number") or watch.get("branch") or ""),
            head[:12],
            conclusion,
        ]
    )


# ── the decision ───────────────────────────────────────────────────────────
def decide(event: dict, facts: dict | None, state: dict, now: float) -> Decision:
    """Decide what one event means.

    ``facts`` is None for event types that need no live read.
    ``state`` carries the rate-limit ledger: {"fixes": [[ts, key], ...]}.
    """
    watch = event.get("_watch") or {}
    etype = event.get("type") or ""
    repo = watch.get("repo") or ""
    branch = watch.get("branch") or ""
    number = watch.get("number")

    why = ignored_event(event)
    if why:
        return Decision("ignore", "ignored: " + why, repo=repo, branch=branch, number=number)

    # A registry entry can be marked notify-only (an upstream repo, a branch
    # somebody else owns). The handler must not upgrade that on its own.
    notify_only = watch.get("auto_fix") is False

    # A push. Nothing to decide — the check suite that follows carries the news.
    if etype.endswith("head.changed.v1"):
        return Decision(
            "wait", "head moved; waiting for the check suite that follows",
            repo=repo, branch=branch, number=number,
        )

    if etype.endswith("review.submitted.v1"):
        return Decision(
            "notify",
            "a review was submitted",
            title="Review on %s#%s" % (repo, number),
            body="%s has a new review. Open it: %s" % (branch, watch.get("url", "")),
            repo=repo, branch=branch, number=number,
        )

    if etype.endswith("state.changed.v1"):
        if facts and (facts.get("merged") or facts.get("state") == "closed"):
            what = "merged" if facts.get("merged") else "closed"
            return Decision(
                "unregister",
                "PR %s; stop watching it" % what,
                title="%s#%s %s" % (repo, number, what),
                body="%s is %s. The watcher has stopped watching it." % (branch, what),
                repo=repo, branch=branch, number=number,
            )
        return Decision(
            "notify", "PR state changed to %s" % (facts or {}).get("state", "?"),
            title="%s#%s changed state" % (repo, number),
            body="%s is now %s." % (branch, (facts or {}).get("state", "?")),
            repo=repo, branch=branch, number=number,
        )

    if etype.endswith("main.failure.v1"):
        # A push to the default branch failed. Never auto-push to main.
        return Decision(
            "notify",
            "default-branch run failed",
            title="%s: main is red" % repo,
            body="%s\n\nNot auto-fixing: the watcher never pushes to a default branch."
            % (facts or {}).get("summary", "A run on main failed."),
            repo=repo, branch=branch, number=number,
        )

    if etype.endswith("check_suite.status.changed.v1"):
        return _decide_check_suite(facts or {}, repo, branch, number, watch, state, now,
                                   notify_only)

    return Decision("ignore", "unhandled event type %r" % etype, repo=repo, branch=branch, number=number)


def _decide_check_suite(facts, repo, branch, number, watch, state, now,
                        notify_only=False) -> Decision:
    checks = facts.get("checks") or []
    if not checks:
        # A fresh push can report no checks yet. That is not "ignored", and it
        # is certainly not green: wait for the suites to appear.
        return Decision(
            "wait", "no checks reported yet",
            repo=repo, branch=branch, number=number,
        )
    real = [c for c in checks if not ignored_workflow(c.get("workflow") or c.get("name"))]
    if not real:
        return Decision(
            "ignore", "every check on this suite is a proof or scratch workflow",
            repo=repo, branch=branch, number=number,
        )

    verdict, why = coverage_verdict(facts, real)

    if verdict == "blocked":
        return Decision(
            "notify", why,
            title="%s#%s needs someone else" % (repo, number),
            body=("%s on %s is waiting for approval, which this machine cannot give. "
                  "A workflow on a fork pull request has to be approved upstream, so "
                  "this stays blocked until the maintainer acts." % (branch, repo)),
            repo=repo, branch=branch, number=number,
        )

    if verdict == "wait":
        return Decision("wait", why, repo=repo, branch=branch, number=number)

    pending = [c for c in real if (c.get("state") or "").lower() in PENDING_STATES]
    if pending or not facts.get("all_complete", True):
        return Decision(
            "wait", "%d check(s) still running" % max(len(pending), 1),
            repo=repo, branch=branch, number=number,
        )

    failed = [c for c in real if (c.get("conclusion") or "") in FAIL_CONCLUSIONS]
    if verdict == "green" and not failed:
        names = ", ".join(sorted({c.get("workflow") or c.get("name") or "?" for c in real}))
        return Decision(
            "notify", "all checks green: " + why,
            title="%s#%s is green" % (repo, number),
            body="%s passed on %s. Nothing to do." % (names or "CI", branch),
            repo=repo, branch=branch, number=number,
        )

    if verdict == "red" and not failed:
        # The suites say red but no individual check does. Something is wrong
        # with the evidence; say that rather than inventing a failing job name.
        return Decision(
            "notify", "check suites report a failure the check list does not show",
            title="%s#%s is red" % (repo, number),
            body="%s has a failing check suite, but no individual check reports a "
                 "failure. Read it by hand: https://github.com/%s/pull/%s"
                 % (branch, repo, number),
            repo=repo, branch=branch, number=number,
        )

    failing = ", ".join(sorted({c.get("name") or "?" for c in failed}))
    blocked = [c for c in failed if (c.get("conclusion") or "") in BLOCKED_CONCLUSIONS]
    if len(blocked) == len(failed):
        return Decision(
            "notify",
            "every failing check is action_required — nothing here can clear it",
            title="%s#%s needs someone else" % (repo, number),
            body=(
                "%s on %s is waiting for approval, which this machine cannot give. "
                "A workflow on a fork pull request has to be approved upstream, so this "
                "stays blocked until the maintainer acts." % (failing, branch)
            ),
            repo=repo, branch=branch, number=number,
        )

    if facts.get("cross_repo") or (facts.get("head_owner") and facts.get("head_owner") != OWNER):
        return Decision(
            "notify", "pull request comes from a fork; not touching it",
            title="%s#%s is red" % (repo, number),
            body="%s failed: %s. The branch lives in another repository, so the watcher "
                 "will not push to it." % (branch, failing),
            repo=repo, branch=branch, number=number,
        )

    if notify_only:
        return Decision(
            "notify", "registered as notify-only",
            title="%s#%s is red" % (repo, number),
            body="%s failed: %s. This pull request is watched for information only."
                 % (branch, failing),
            repo=repo, branch=branch, number=number,
        )

    if repo.split("/")[0] != OWNER:
        return Decision(
            "notify", "repo is not owned by %s" % OWNER,
            title="%s#%s is red" % (repo, number),
            body="%s failed: %s. Not this machine's repo to fix." % (branch, failing),
            repo=repo, branch=branch, number=number,
        )

    if branch in PROTECTED_BRANCHES:
        return Decision(
            "notify", "branch %s is protected (an approval is pending)" % branch,
            title="%s#%s is red, left alone" % (repo, number),
            body="%s failed: %s. The branch is on the protected list because a push "
                 "would reset an approval that is already waiting." % (branch, failing),
            repo=repo, branch=branch, number=number,
        )

    subject = facts.get("head_subject") or ""
    if FIX_MARKER in subject:
        return Decision(
            "notify", "a fix commit of ours failed; stopping rather than looping",
            title="%s#%s: the fix did not work" % (repo, number),
            body="%s is still red after an automatic fix (%s). Needs a human read."
                 % (branch, failing),
            repo=repo, branch=branch, number=number,
        )

    why = rate_limited(state, repo, branch, now)
    if why:
        return Decision(
            "notify", why,
            title="%s#%s is red (rate limited)" % (repo, number),
            body="%s failed: %s. %s" % (branch, failing, why),
            repo=repo, branch=branch, number=number,
        )

    return Decision(
        "fix", "starting a triage and fix run",
        title="%s#%s is red — triage started" % (repo, number),
        body="%s failed: %s. A fix run is starting now; you will get one line when it ends."
             % (branch, failing),
        prompt=fix_prompt(repo, number, branch, failing, watch.get("url", ""), facts),
        repo=repo, branch=branch, number=number,
    )


def rate_limited(state: dict, repo: str, branch: str, now: float) -> str | None:
    fixes = [f for f in state.get("fixes", []) if now - float(f[0]) < 3600]
    same = [f for f in fixes if f[1] == "%s:%s" % (repo, branch)]
    if len(same) >= FIXES_PER_BRANCH_PER_HOUR:
        return "%d fix runs on this branch in the last hour, so no more are starting." % len(same)
    if len(fixes) >= FIXES_PER_HOUR:
        return "%d fix runs across all branches in the last hour, so no more are starting." % len(fixes)
    return None


def fix_prompt(repo, number, branch, failing, url, facts) -> str:
    """The prompt handed to the headless fix run.

    Written as instructions with hard limits, because the run has tools and the
    wrong one (push to main, force-push, touching another workstream's files)
    would cost more than the red check did.
    """
    sha = (facts.get("head_sha") or "")[:12]
    return (
        "A check on your own pull request is failing and this run exists to fix it.\n\n"
        "Repository: {repo}\nPull request: #{number} {url}\nBranch: {branch}\nHead commit: {sha}\n"
        "Failing checks: {failing}\n\n"
        "Do this, in order:\n"
        "1. Read the failed log: `gh run list -R {repo} --branch {branch} --limit 5` then "
        "`gh run view <id> -R {repo} --log-failed`. `gh-ci-triage {repo} <run-id>` extracts "
        "the error signature if the log is long.\n"
        "2. Find the real cause in the working tree and fix it. Run the project's own test "
        "command before you believe the fix.\n"
        "3. Commit with a message ending in `{marker}` and push only to the branch "
        "{branch} of {repo}. Nothing else.\n\n"
        "Hard limits: never push to main or any default branch; never force-push; never "
        "open, close or merge a pull request; stage explicit paths only and never `git add -A`; "
        "leave files that belong to other workstreams untouched; never post a comment on "
        "another repository. If the cause cannot be fixed from here (a permission, a missing "
        "secret, a maintainer's approval), change nothing and say so in one line.\n"
        "Finish with two sentences: what was wrong, and what you changed."
    ).format(repo=repo, number=number, url=url, branch=branch, sha=sha,
             failing=failing, marker=FIX_MARKER)
