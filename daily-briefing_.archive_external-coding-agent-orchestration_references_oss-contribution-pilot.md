# Pilot / OSS-Contribution Workflow (validated 2026-08-05)

Recipe used to run an external coding agent (OpenCode) on a real upstream issue (hermes-webui #6753) in an isolated workdir — for judging output quality before trusting it with real work.

## 1. Pick a real task (triage)

- List upstream open issues: `gh api "repos/<owner>/<repo>/issues?state=open&per_page=40"`; prefer bug/help-wanted/size:S–M with a clear title.
- **CRITICAL: the issues endpoint returns PRs too.** Check `has("pull_request")` before treating an item as an open task. On 2026-08-05, "issue" #6763 turned out to be an open PR with the fix already written — skipped.
- **Resolve the real upstream via the fork:** `gh api repos/<fork> --jq '.parent.full_name'`. Do not guess the org (hermes-webui's parent is `nesquena`, not NousResearch).

## 2. Prep the isolated workdir

```
gh repo clone <fork> /tmp/oc-pilot-<repo> -- --depth 1
cd /tmp/oc-pilot-<repo>
git remote add upstream https://github.com/<parent>.git
git fetch upstream master --depth 1
git checkout -b pilot/<slug> upstream/master   # diff against current upstream; fork untouched
```

## 3. Write a self-contained BRIEF.md in the workdir

The agent has zero conversation context — the brief IS the spec. Include:
- Bug chain with exact file:line pointers (verified by reading the code yourself first).
- Fix requirements + constraints (what must NOT change, e.g. "panel path untouched").
- Regression-test requirement mirroring the repo's existing test patterns.
- Environment notes (supported Python versions, test runner invocation, "do NOT run the full suite").
- A Deliverable/report section (files changed, route chosen + why, test output, lint status, risks). Tell it NOT to commit.

## 4. Run

```
export DEEPSEEK_API_KEY=$(grep -E '^DEEPSEEK_API_KEY=' ~/.hermes/.env | head -1 | cut -d= -f2- | tr -d '"' | tr -d "'")
opencode run "Implement the fix described in BRIEF.md. ..." -f BRIEF.md   # prompt FIRST, -f after
```

- Run background=true + notify_on_complete=true; monitor with process poll/log.
- Expect a recon phase first (reading AGENTS.md, tests, conventions) — correct behavior, not stalling.
- Cost on deepseek-v4-flash for a meaty task: well under $1.

## 5. Verify INDEPENDENTLY — never trust the agent's self-report

- `git diff` and read the changed files yourself.
- Re-run the targeted tests yourself if the env allows.
- Then present the diff to the user; commit/PR only on explicit go-ahead.
