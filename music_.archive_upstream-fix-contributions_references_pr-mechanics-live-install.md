# PR mechanics on a live-install repo (2026-08, brave pricing-docs PR)

Session-derived notes for contributing from a repo that is ALSO the running install.

## Worktree, always

`~/.hermes/hermes-agent` is the git checkout the live gateway runs from.
Never check out a branch in-place. Use a worktree:

```bash
git -C ~/.hermes/hermes-agent fetch origin   # remote naming differs per setup!
git -C ~/.hermes/hermes-agent worktree add ~/workspace/hermes-brave-fix \
  -b fix/brave-pricing-docs origin/main
```

The worktree leaves the running checkout untouched; untracked local files
(custom plugins like `plugins/web/trafilatura/`) stay in the main checkout.

## Remote names are not standard

`git remote -v` here: `origin` = NousResearch/hermes-agent (the UPSTREAM),
`fork` = luckrucksack/hermes-agent. There is NO `upstream` remote.
Always inspect remotes before fetching — don't assume.

## Vendor claims: manifest → vendor's page → write docs

The bundled `plugins/web/brave_free/plugin.yaml` claimed a "free tier,
2k queries/month" that no longer exists. Verified against Brave's live
pricing page: paid API ($5/1k requests), credit-card-required trial.
The stale text was the bug class — it appeared in plugin.yaml, provider.py
docstrings, display_name, get_setup_schema badge/tag/prompt, and the test
module docstring. Fix the whole class, keep the provider id (`brave-free`)
for backward compatibility.

## Test noise vs real failures

`pytest tests/tools/test_web_tools_config.py` showed 2 failures from
`plugins/web/parallel/provider.py: ImportError` — a missing SDK in an
unrelated provider, pre-existing. Report real results separately; don't
chase environment noise.

## Workflow-scope push wall (also in SKILL.md)

Pushing a branch based on fresh upstream to a stale fork main refuses when
the token lacks `workflow` scope (workflow-file delta). Remedy: user runs
`gh auth refresh -s workflow` once. Branch can be fully prepared locally
(commit, tests, PR body) while waiting.
