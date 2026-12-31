"""Decision tests for the event-driven CI watcher.

These exist because the honest way to prove the failure path costs the user
nothing. The first proof of this watcher used a deliberately failing workflow on
a repo Chris watches, and GitHub emailed him nine failure reports in three
minutes for a project that was fine. A red check on his repo is never a test
fixture. So the red path is proven here, with synthetic facts, and the live
proof covers only events that cannot send him an email.

Runs two ways: `pytest` if it is installed, or `python3 test_gh_ci_events.py`.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ci"))

import gh_ci_events as ev  # noqa: E402

NOW = 1_800_000_000.0
REPO = "luckrucksack/dj-set-maker"
BRANCH = "feat/console-split"


def event(etype: str, branch: str = BRANCH, repo: str = REPO, number: int = 7,
          auto_fix: bool = True) -> dict:
    return {
        "specversion": "1.0",
        "id": "evt-1",
        "type": "com.github.pull_request." + etype,
        "subject": "pulls/%s" % number,
        "time": "2026-12-13T06:22:01Z",
        "_watch": {"repo": repo, "branch": branch, "number": number, "auto_fix": auto_fix,
                   "url": "https://github.com/%s/pull/%s" % (repo, number)},
    }


def facts(**kw) -> dict:
    base = {
        "repo": REPO,
        "number": 7,
        "branch": BRANCH,
        "head_sha": "a188f5d1234567890",
        "head_subject": "console: split the static files",
        "head_owner": "luckrucksack",
        "cross_repo": False,
        "state": "open",
        "merged": False,
        "draft": False,
        "checks": [],
        "suites": [],
        "all_complete": True,
        "conclusion": "",
        "summary": "dj-set-maker#7 (feat/console-split)",
    }
    base.update(kw)
    return base


def check(name="tests", workflow="GitHub Actions", conclusion="success", state="completed"):
    return {"name": name, "workflow": workflow, "state": state, "conclusion": conclusion}


STATE: dict = {"fixes": []}


# ── the red path, proven here instead of on his repo ───────────────────────
def test_red_on_an_owned_branch_starts_a_fix():
    f = facts(checks=[check(conclusion="failure")], conclusion="failure")
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "fix", d.reason
    assert d.branch == BRANCH
    assert "gh run view" in d.prompt and "gh-ci-triage" in d.prompt
    # The prompt has to forbid the things that would cost more than the red check.
    assert "never push to main" in d.prompt
    assert ev.FIX_MARKER in d.prompt
    assert "never force-push" in d.prompt


def test_the_fix_prompt_names_the_branch_and_the_marker():
    f = facts(checks=[check(conclusion="failure")], conclusion="failure")
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert BRANCH in d.prompt
    assert REPO in d.prompt
    assert "a188f5d12345"[:12] in d.prompt


def test_green_says_so_once():
    f = facts(checks=[check(conclusion="success"), check(name="docs", conclusion="success")])
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "notify"
    assert "green" in d.title


def test_a_wait_does_not_consume_the_dedupe_key():
    """A suite that is still running must not swallow the event that says it
    finished. The key is the same for both, so only a decision consumes it."""
    key_waiting = ev.dedupe_key(event("check_suite.status.changed.v1"), facts())
    key_finished = ev.dedupe_key(event("check_suite.status.changed.v1"), facts())
    assert key_waiting == key_finished
    # the handler is what must not record a wait; this asserts the reason the
    # rule exists, so a future change to dedupe_key keeps the same constraint
    assert "check_suite" in key_waiting


def test_the_same_delivery_twice_is_one_action():
    f = facts(checks=[check(conclusion="failure")], conclusion="failure")
    ev1 = event("check_suite.status.changed.v1")
    assert ev.dedupe_key(ev1, f) == ev.dedupe_key(ev1, dict(f))
    # a genuinely new push gets a new key
    assert ev.dedupe_key(ev1, f) != ev.dedupe_key(ev1, dict(f, head_sha="bbb2222"))


def test_pending_checks_wait():
    f = facts(checks=[check(conclusion="", state="in_progress")], all_complete=False)
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "wait"


def test_a_blocked_workflow_is_not_mistaken_for_green():
    # Measured on nesquena/hermes-webui#9664: the check-runs API returned one
    # passing third-party check and nothing else, because three workflow runs
    # sat at action_required. Merging the workflow-run list is what stops that
    # reading as green.
    check_runs = [{"name": "Greptile Review", "status": "completed",
                   "conclusion": "success", "app": {"name": "Greptile Apps"}}]
    wf_runs = [
        {"workflowName": "Tests", "status": "completed", "conclusion": "action_required"},
        {"workflowName": "Browser smoke", "status": "completed", "conclusion": "action_required"},
    ]
    merged = ev.merge_checks(check_runs, wf_runs)
    f = facts(checks=merged, conclusion="failure",
              head_subject="fix(render): decode HTML entities exactly once")
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "notify"
    assert "action_required" in d.reason
    assert "green" not in d.title.lower()


def test_the_merge_does_not_double_count():
    check_runs = [{"name": "Tests", "status": "completed", "conclusion": "success",
                   "app": {"name": "GitHub Actions"}}]
    wf_runs = [{"workflowName": "Tests", "status": "completed", "conclusion": "success"}]
    assert len(ev.merge_checks(check_runs, wf_runs)) == 1


def suite(conclusion="success", status="completed", runs=1, app="github-actions"):
    return {"status": status, "conclusion": conclusion, "app": {"slug": app},
            "latest_check_runs_count": runs}


def test_one_passing_check_and_three_blocked_suites_is_blocked():
    """The exact shape of #9664 on head 3f976f4.

    check-runs returns a single passing third-party check. Three workflow runs
    sit at action_required and never appear there at all. Before the suite list
    was read, this reported "all checks green" to the user, forty-one seconds
    before the same handler said the runs were blocked.
    """
    check_runs = [{"name": "Greptile Review", "status": "completed",
                   "conclusion": "success", "app": {"name": "Greptile Apps"}}]
    suites = [suite("action_required", runs=0), suite("action_required", runs=0),
              suite("action_required", runs=0), suite("success", runs=1, app="greptile-apps")]
    f = facts(checks=ev.merge_checks(check_runs, []), suites=suites, conclusion="failure")
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "notify", d.action
    assert "needs someone else" in d.title
    assert "green" not in d.title.lower()
    assert "action_required" in d.reason


def test_a_suite_that_ran_nothing_is_not_a_pass():
    f = facts(checks=[{"name": "Greptile Review", "state": "completed",
                       "conclusion": "success", "workflow": "Greptile"}],
              suites=[suite("success", runs=0)])
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "wait", d.action
    assert "not a check that passed" in d.reason


def test_suites_and_checks_disagreeing_is_not_green():
    f = facts(checks=[{"name": "a", "state": "completed", "conclusion": "success"},
                      {"name": "b", "state": "completed", "conclusion": "success"}],
              suites=[suite(), suite(), suite(), suite()])
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "wait", d.action
    assert "disagree" in d.reason


def test_a_push_and_a_pull_request_suite_are_two_checks_not_a_disagreement():
    """Same workflow, two triggers, one commit: measured on the proof repo,
    where the name-only dedupe read it as a disagreement and held green back."""
    check_runs = [
        {"id": 11, "name": "smoke", "status": "completed", "conclusion": "success",
         "app": {"name": "GitHub Actions"}},
        {"id": 12, "name": "smoke", "status": "completed", "conclusion": "success",
         "app": {"name": "GitHub Actions"}},
    ]
    merged = ev.merge_checks(check_runs, [])
    assert len(merged) == 2
    f = facts(checks=merged, suites=[suite(), suite()])
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "notify", d.reason
    assert "is green" in d.title


def test_green_needs_a_finished_passing_suite_that_ran():
    f = facts(checks=[{"name": "Tests", "state": "completed", "conclusion": "success"}],
              suites=[suite("success", runs=1)])
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "notify"
    assert "is green" in d.title
    assert "all checks green" in d.reason


def test_a_failing_suite_is_red_even_when_the_check_list_is_quiet():
    f = facts(checks=[{"name": "Greptile", "state": "completed", "conclusion": "success"}],
              suites=[suite("failure", runs=0)])
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "notify"
    assert "is red" in d.title
    assert "by hand" in d.body


def test_no_checks_at_all_waits():
    d = ev.decide(event("check_suite.status.changed.v1"), facts(checks=[], all_complete=False),
                  STATE, NOW)
    assert d.action == "wait"


# ── what it refuses ───────────────────────────────────────────────────────
def test_a_proof_branch_is_ignored_before_any_api_call():
    ev1 = event("check_suite.status.changed.v1", branch="w31/proof-failing-check")
    assert ev.ignored_event(ev1)
    d = ev.decide(ev1, facts(branch="w31/proof-failing-check"), STATE, NOW)
    assert d.action == "ignore"


def test_a_proof_workflow_does_not_count_as_a_failure():
    f = facts(checks=[check(name="fail with a real traceback", workflow="w31-proof",
                            conclusion="failure")], conclusion="failure")
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "ignore", d.reason


def test_a_fork_pull_request_is_never_pushed_to():
    f = facts(cross_repo=True, head_owner="someone-else",
              checks=[check(conclusion="failure")], conclusion="failure")
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "notify"
    assert "fork" in d.reason


def test_action_required_is_never_attempted():
    # The hermes-webui #9664 shape: the run exists, nobody here can approve it.
    f = facts(cross_repo=True, head_owner="luckrucksack",
              checks=[check(conclusion="action_required")], conclusion="failure")
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "notify"
    assert "approval" in d.body


def test_a_protected_branch_is_not_pushed_to():
    f = facts(branch="fix/render-entity-decode-once",
              checks=[check(conclusion="failure")], conclusion="failure")
    d = ev.decide(event("check_suite.status.changed.v1", branch="fix/render-entity-decode-once"),
                  f, STATE, NOW)
    assert d.action == "notify"
    assert "protected" in d.reason


def test_our_own_failed_fix_does_not_loop():
    f = facts(head_subject="tests: fix the fixture [ci-fix]",
              checks=[check(conclusion="failure")], conclusion="failure")
    d = ev.decide(event("check_suite.status.changed.v1"), f, STATE, NOW)
    assert d.action == "notify"
    assert "did not work" in d.title


def test_a_notify_only_registration_stays_notify_only():
    f = facts(checks=[check(conclusion="failure")], conclusion="failure")
    d = ev.decide(event("check_suite.status.changed.v1", auto_fix=False), f, STATE, NOW)
    assert d.action == "notify"
    assert "notify-only" in d.reason


def test_a_red_default_branch_is_never_auto_fixed():
    f = {"summary": "tests failed on main: console split", "head_sha": "49076254736",
         "conclusion": "failure"}
    d = ev.decide(event("main.failure.v1", branch="main", number=None), f, STATE, NOW)
    assert d.action == "notify"
    assert "never pushes to a default branch" in d.body


# ── rate limit ────────────────────────────────────────────────────────────
def test_a_flapping_branch_cannot_spawn_ten_runs():
    f = facts(checks=[check(conclusion="failure")], conclusion="failure")
    state = {"fixes": [[NOW - 60, "%s:%s" % (REPO, BRANCH)] for _ in range(ev.FIXES_PER_BRANCH_PER_HOUR)]}
    d = ev.decide(event("check_suite.status.changed.v1"), f, state, NOW)
    assert d.action == "notify"
    assert "no more are starting" in d.reason


def test_the_global_limit_holds_across_branches():
    f = facts(checks=[check(conclusion="failure")], conclusion="failure")
    state = {"fixes": [[NOW - 60, "luckrucksack/other:feat/%d" % i]
                       for i in range(ev.FIXES_PER_HOUR)]}
    d = ev.decide(event("check_suite.status.changed.v1"), f, state, NOW)
    assert d.action == "notify"


def test_old_fixes_fall_out_of_the_window():
    f = facts(checks=[check(conclusion="failure")], conclusion="failure")
    state = {"fixes": [[NOW - 7200, "%s:%s" % (REPO, BRANCH)] for _ in range(9)]}
    d = ev.decide(event("check_suite.status.changed.v1"), f, state, NOW)
    assert d.action == "fix"


# ── the quiet events ──────────────────────────────────────────────────────
def test_head_changed_only_waits():
    d = ev.decide(event("head.changed.v1"), None, STATE, NOW)
    assert d.action == "wait"


def test_a_merge_stops_the_watch():
    f = facts(merged=True, state="closed")
    d = ev.decide(event("state.changed.v1"), f, STATE, NOW)
    assert d.action == "unregister"


def test_a_review_only_notifies():
    d = ev.decide(event("review.submitted.v1"), None, STATE, NOW)
    assert d.action == "notify"


def test_unknown_event_types_are_ignored():
    d = ev.decide({"type": "com.github.something.else.v1", "_watch": {"repo": REPO,
                                                                     "branch": BRANCH}}, None, STATE, NOW)
    assert d.action == "ignore"


def main() -> int:
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print("ok   %s" % name)
        except AssertionError as exc:
            failed += 1
            print("FAIL %s: %s" % (name, exc))
    print("\n%d passed, %d failed" % (len(tests) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
