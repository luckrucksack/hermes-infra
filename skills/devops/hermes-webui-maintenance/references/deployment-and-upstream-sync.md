# Deploying and updating the WebUI (and upstream sync)

Detail behind "Key paths & services" and the launchd pitfalls in SKILL.md.

## Updating the deployed webui

The RUNNING webui executes this repo's working tree via `start.sh`. Update sequence:

1. `git fetch origin`
2. Verify `git branch --show-current` is `master` BEFORE merging — the repo can be sitting on a feature branch, and merging upstream into one pollutes the PR branch. If the feature is already merged upstream, `git checkout master && git reset --hard origin/master` is the clean path.
3. `git merge origin/master --no-edit`
4. Kickstart the webui.

Verify freshness: the webui PID start time must be AFTER the agent HEAD commit time (this satisfies the stale guard).

## Updating with UNCOMMITTED local WIP in the working tree

1. First check whether the feature reached upstream — `git grep <symbol> origin/master -- api/`.
2. If absent, `git stash push` BEFORE the merge.
3. Merge.
4. `git stash pop`, then syntax-check the popped files.
5. Re-run that WIP's tests (`./scripts/test.sh tests/<wip-test>.py`) plus a sanity slice before kickstart.

Merging 3,000+ commits with dirty WIP conflates your patch with upstream changes; an unpushed local feature is exactly what the "local patches die on the next git pull" pitfall warns about — stash is the stopgap until it gets upstreamed.

## Launchd bootstrap failure: "cannot import both WebUI dependencies and Hermes Agent"

Under launchd the job's PATH is minimal and the repo `.venv` python shim cannot import `yaml` there. Fix (the error message's own remedy):

```bash
~/.hermes/tools/python-*+*/bin/python3 -m pip install -r ~/hermes-webui/requirements.txt
```

then pin it in `~/hermes-webui/.env`: `HERMES_WEBUI_PYTHON=<that python>` (`start.sh` sources this file with `set -a`; keep it mode 600). Bootstrap validates `import yaml; from run_agent import AIAgent` (PYTHONPATH=agent dir) — reproduce the launchd case with `env -i PATH=/usr/bin:/bin HOME=$HOME <python> -c "..."` before declaring it fixed.

## Repo hygiene after a weird shutdown

After any weird shutdown, `git status --short` the repo: a crash-loop can coincide with deleted tracked files (`D api/config.py` — routes import `api.config`, so the next start dies). Restore with `git checkout -- <paths>`.

## Why local patches are not fixes

Local patches die on the next `git pull` — that is a stopgap, not a fix. "Fixed once and for all" = upstream PR with proven red/green. Never submit unproven changes ("vibe coding slop"); if you can't prove it, file a precise issue upstream.

## Contribution style

Webui `AGENTS.md` governs contribution style: fix the class not the instance, tests via `test.sh`, no speculative changes.

## Upstream PR mechanics

Branch from `origin/master` (not the drifted local master), commit only fix + test, then the `gh` CLI (install via brew; `gh auth login --web` device flow — the user enters the one-time code; send URL and code in separate bubbles, his rule).
