---
name: hermes-webui-ci
description: "Use when hermes-webui CI fails: reproduce it locally."
version: 1.0.0
author: music
license: MIT
metadata:
  hermes:
    tags: [ci, github-actions, webui, playwright]
    related_skills: [github-pr-workflow, interactive-troubleshooting]
---

# hermes-webui CI failures

## When to Use

The owner says a GitHub Actions run on `hermes-webui` is failing, or a PR on
`nesquena/hermes-webui` shows red checks, and the cause has to be found and
fixed rather than guessed at.

Repo: `~/hermes-webui` (fork `luckrucksack/hermes-webui`, upstream
`nesquena/hermes-webui`). Workflows: `.github/workflows/tests.yml` (5 pytest
shards × Python 3.11/3.12/3.13) and `browser-smoke.yml` (Chromium gates, e.g.
`tests/browser_share_hidden_text.py`).

## Reading the failure

```
gh pr checks <n> -R nesquena/hermes-webui
gh run view --job <job-id> -R nesquena/hermes-webui --log-failed | grep -E 'FAILED|short test summary'
```

The same test failing on all three Pythons is deterministic — a code or test
defect, not an interpreter difference. One shard failing alone means the
defect is in that shard's files.

## Reproduce locally (the exact tree, before pushing)

pytest shard: `cd ~/hermes-webui && .venv/bin/python -m pytest tests/<file> -q`.

Browser gate: `python tests/browser_share_hidden_text.py` runs the real
`server.py` and real Chromium. On this Mac it needs three things CI does not:

```
cd ~/hermes-webui
env -u HERMES_WEBUI_PASSWORD \
  HOME=$SCRATCH/fakehome \
  PLAYWRIGHT_BROWSERS_PATH=$HOME/Library/Caches/ms-playwright \
  $SCRATCH/pwenv/bin/python tests/browser_share_hidden_text.py
```

1. `env -u HERMES_WEBUI_PASSWORD` — a password in the bot's environment makes
every `/api` call return 401 and the gate dies at `session/import`.
2. `HOME=<fake home>` — otherwise the Hermes import shim relaunches `server.py`
inside `~/.hermes/hermes-agent`, whose Python lacks pyyaml/ruamel, and the
server never gets healthy.
3. A venv **outside** the repo holding playwright + `requirements.txt`
(`uv venv`, `uv pip install playwright`, `uv pip install -r requirements.txt`,
`playwright install chromium`). The repo `.venv` lacks both.

A first run in a cold state dir can take longer than the gate's 40s health
wait; run the module's `main()` with `_wait_for_health` patched to 300s rather
than editing the gate.

## Two lessons from real failures

**The string in a failure line is often the fixture, not the output.**
`hiding shown formatted: 'before &amp;lt;!-- zqmark --&amp;gt; after'` was the
input list entry, not what the page rendered. Dump the renderer's actual
output (`git show <base>:static/ui.js` vs the branch, driven through node —
see `tests/test_renderer_js_behaviour.py`'s driver) before deciding which side
is wrong.

**A fixture that only passes because the bug is present is part of the bug.**
The share gate required a doubly-encoded comment to be shown as plain text,
which only happened while `renderMd` decoded entities twice. Once decoding
happened once, the comment stayed visible text and the case belonged with the
ordinary messages. When moving such a case, keep it failing in the other
direction: a regression then shows up as "ordinary shown as plain text".

**Source-grep tests must not pin a signature.** A test doing
`content.find('function renderMd(raw){')` broke when the function gained an
optional argument. Match `function\\s+name\\s*\\([^)]*\\)\\s*\\{` instead.

## Pushing and reading results back

- Push to `fork` (`git push fork HEAD:<branch>`); the upstream PR updates.
- Never push to `nesquena/hermes-webui`; luckrucksack has read-only access.
- Upstream workflow runs on a fork PR sit at `action_required` until an
  upstream maintainer approves them; nobody on this machine can approve. The
  fork cannot substitute: Actions is disabled on `luckrucksack/hermes-webui`
  (`HTTP 422: Actions has been disabled for this repository`).
- Report the run ids and their real state, never "fixed" on local evidence
alone.
