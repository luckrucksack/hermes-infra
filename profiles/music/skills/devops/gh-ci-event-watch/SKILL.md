---
name: gh-ci-event-watch
description: Use when CI needs watching without polling. Event-driven.
version: 1.0.0
author: music
license: MIT
metadata:
  hermes:
    tags: [github, ci, launchd, event-driven, watcher]
    related_skills: [github-pr-workflow, hermes-maintenance]
---

# Event-driven GitHub CI watching

## When to Use

Use when a red check on one of his branches has to start its own triage, when a
green one should say so once, or when someone asks why GitHub events are not
already wired to something. Also load it before touching the watcher's scripts,
so the pitfalls below are not rediscovered by breaking his repos.

A red check on one of Chris's pull-request branches starts its own triage and
fix; a green one says so once; he is never the sensor. Nothing polls.

Installed 2026-12-13. Operate it with `gh-ci-watch`:

```
gh-ci-watch on | off | status | list | add URL [path] | remove URL
gh-ci-watch discover | handle | log | test
```

## How it is wired

| Piece | Path | Fires |
|---|---|---|
| `com.hermes.gh-ci-watch` | `~/.hermes/scripts/ci/gh-ci-watchd.py` | launchd KeepAlive; one `gh event listen --follow` child per watched PR |
| `com.hermes.gh-ci-handle` | `~/.hermes/scripts/ci/gh-ci-handle.py` | WatchPaths on `~/.hermes/events/github-events.jsonl` |
| `com.hermes.gh-ci-discover` | `~/.hermes/scripts/ci/gh-ci-discover.py` | WatchPaths on each clone's `.git`; registers new PRs, reports a red default branch |
| decision logic | `~/.hermes/scripts/ci/gh_ci_events.py` | pure, unit-tested |
| notification | `~/.hermes/scripts/notify/notify-push.py` | Conduit push, then Discord, then a banner |
| fix runner | `~/.hermes/scripts/ci/gh-ci-fixrun.sh` | detaches a headless `hermes -z` run |

Feed `~/.hermes/events/github-events.jsonl` (CloudEvent + `_watch` block),
state `gh-ci-state.json`, audit `gh-ci-decisions.jsonl`, kill switch
`gh-ci-off`.

## Deciding green: the suite list is the oracle

**Never call a pull request green from the check-runs list.** That list omits
every workflow run sitting at `action_required`: measured on
`nesquena/hermes-webui#9664`, where three runs were blocked and the API returned
`total_count: 1` — one passing third-party check. Reading only that source
reported a blocked PR as "all checks green" to the user, forty-one seconds
before the same handler said the runs were blocked.

`commits/{sha}/check-suites` lists every suite including the ones with no runs.
Green requires all of:

- no suite at `action_required` → that is **blocked**, never green;
- every suite `completed`;
- no suite failed;
- no suite with `latest_check_runs_count == 0` — a suite that ran nothing is
  not a pass, and a check absent from the API is not a check that passed;
- the suites' total run count not exceeding the checks that came back.

Identity is the run id, not the name: a push and a `pull_request` trigger make
two suites with the same workflow name on one commit, and collapsing them by
name made the counts disagree on a green PR.

## The event stream's three traps

**A `wait` must not consume the dedupe key.** The key is (type, repo, number,
sha, conclusion), so the event that says "still running" and the one that says
"finished" share it. Recording the wait dropped the finished event as a
duplicate — a PR that went green after a wait would never be reported at all.

**The last check-suite event lands before the last suite is visible.** Measured:
the final event at 06:59:31, the run completed at 06:59:35, nothing followed.
A "still running" answer is re-read in the same process (3 × 20 s) instead of
waiting for an event that will not come.

**A fire that lands while a run holds the lock is swallowed.** The new lines
stay unread until something else touches the file — one synthetic event sat 376
bytes unread for two minutes. `main()` drains the feed while it is still growing.

## Notifying him

`~/.hermes/scripts/notify/notify-push.py TITLE BODY` pushes through the profile's
Conduit pairing and prints what the relay answered (`{"accepted": true,
"delivered": true}`), then falls back to `hermes -p default send --to discord`
and then to a banner. Log what came back, never "sent": a send that was
attempted is not a notification delivered.

Two measured facts about the fallback: Discord credentials exist only in the
default profile, and its home channel is a **DM** with him — readable back at
`GET /channels/1476404590986661999/messages` with the bot token from
`~/.hermes/.env`, which is how the delivery claim was verified.

## Why `gh event listen` and not `hermes webhook`

`hermes webhook` is an inbound HTTP route: GitHub has to POST to a publicly
reachable URL. This machine has no public ingress (no tailscale funnel/serve,
NAT only), and adding repo webhooks needs admin on repos he does not own.
`gh event listen` is an outbound subscription and works behind NAT. Preview
feature, enabled on his account; subscriptions are per-PR and expire after
24 hours, which is why a KeepAlive daemon re-subscribes rather than a shell
loop.

## Pitfalls, all of them measured

**Never prove a watcher with a deliberately red check on a repo he watches.**
GitHub emails the repo owner on every failed run. A proof branch in
`luckrucksack/dj-set-maker` sent nine failure emails in three minutes for a
project that was fine, and he read it as his work falling over. Prove the live
path with green and head.changed events on a throwaway private repo, and prove
the red path with synthetic facts in unit tests.

**The check-runs API hides `action_required` runs.** A fork PR waiting for
maintainer approval returns `total_count: 1` — only the third-party check —
so a blocked PR reads as green. Measured on `nesquena/hermes-webui#9664`.
Always merge `commits/{sha}/check-runs` with `gh run list --commit {sha}` and
read `check-suites` for the verdict; `gh_ci_events.merge_checks` and
`coverage_verdict` do it and both have tests.

**Python 3.9 cannot parse GitHub's timestamps.** Their fractional part has 9
digits; `datetime.fromisoformat` accepts 3 or 6 and raises otherwise. Treating
the exception as "expires now" made the daemon delete and recreate a live
subscription every tick, killing the listener it had just started. Use
`parse_iso` in the daemon.

**Discord is configured in the default profile only.** `hermes send --to
discord` from a bot profile fails with "Platform 'discord' is not configured".
Notification calls must pin `hermes -p default send`.

**`$HERMES_HOME` points at the profile inside a profile shell.** Control
scripts under `~/.hermes/bin` must hardcode `$HOME/.hermes`, like
`event-notify.sh` does, or they write into `profiles/<bot>/events`.

## What it refuses, by design

- Proof/scratch branches (`w31/`, `proof/`, `ci-proof/`, `scratch/`, `tmp/`,
  `throwaway/`, `test-`) and proof/scratch workflow names: ignored before any
  API call.
- Fork PRs, repos he does not own, and registry entries marked
  `auto_fix: false`: notify only, never pushed to.
- `action_required` runs: never approved or re-run; nothing local can clear them.
- Default branches: notify only, never auto-fixed.
- `PROTECTED_BRANCHES` (`fix/render-entity-decode-once`): notify only, because a
  push resets an approval already given.
- A commit whose subject contains `[ci-fix]`: one attempt, then notify that the
  fix did not work rather than looping.
- Rate limit: 3 fixes per branch per hour, 6 per hour overall.

## Changing it

Edit `gh_ci_events.py` for behaviour (keep `decide` pure), then
`gh-ci-watch test` — the suite runs with no third-party dependency, pytest or
the file's own runner. Restart the daemon with
`launchctl kickstart -k gui/$(id -u)/com.hermes.gh-ci-watch`. The handler needs
no restart; launchd spawns it per fire.

`gh-ci-watch off` is complete: sentinel, all three jobs, live listeners and
every subscription. Nothing re-arms until `gh-ci-watch on`.
