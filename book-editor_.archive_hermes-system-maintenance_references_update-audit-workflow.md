# Hermes Update Audit Workflow

How to assess risk in a fast-moving commit gap before running `hermes update`.

## When to use this

- User asks "check what changed since my last pull" or "should I update?"
- User asks about breaking changes, deprecations, or migration needs before an update
- You need to assess 100+ commits for config/setup impact

## Step 1: Scope the gap

```bash
cd ~/.hermes/hermes-agent
git fetch origin
git log <user-commit>..origin/main --oneline | wc -l           # count
git log <user-commit>..origin/main -1 --format="%h %s %ai"     # target tip
git tag --contains <user-commit>                                # what version is this?
git describe --tags <user-commit>                               # tag-desc
```

## Step 2: Keyword-filter the oneline log

The repo uses `feat|fix|refactor|perf|chore|docs|test|style(scope):` convention. Run a set of targeted greps to surface high-signal commits without reading all 600+:

```bash
# Breaking/deprecation signals
git log X..Y --oneline | grep -iE 'BREAKING|deprecat|retired|remov.*(model|tool|config)|migrat'

# Config/state changes
git log X..Y --oneline | grep -iE 'config|schema|timeout|gateway|memory|provider|model|tool|env|venv'

# Per-topic passes (run as batch)
git log X..Y --oneline | grep -iE 'telegram|discord|fallback|MCP|composio|browser|camofox|cron|delegate'
```

## Step 3: Inspect critical commits

For commits that appear relevant to the user's specific setup, get full message and diff:

```bash
git log <commit> -1 --format="%h %s%n%b"
git show <commit> --stat
```

## Step 4: Check config file diffs directly

The most reliable way to find new/removed/changed config keys:

```bash
git diff X..Y -- hermes_cli/config.py
git diff X..Y -- gateway/config.py
```

Look for:
- Changed default values (e.g. `max_turns` 90→500)
- New config keys added
- Removed config keys (e.g. `delete_orphans` was removed)
- Keys that moved from env vars to config.yaml (e.g. `loop_watchdog`)

## Step 5: Check provider-specific changes

```bash
# Model retirement/deprecation
git diff X..Y -- plugins/model-providers/<provider>/__init__.py

# Memory provider changes
git log X..Y --oneline | grep -iE 'memory|tencent|hindsight|embedding|venv.*rebuild'
```

## Step 6: Cross-reference with web sources

- GitHub Releases page: `https://github.com/NousResearch/hermes-agent/releases`
- Official update docs: `https://hermes-agent.nousresearch.com/docs/getting-started/updating/`
- Search for known community issues

## Step 7: Post-update commands

After pulling, run these to handle config migration:

```bash
hermes config migrate    # adds missing keys, updates deprecated values
hermes config check      # validates config integrity
hermes doctor            # full health check
```

## Key signals by risk level

### High attention — always investigate
- `BREAKING` or `deprecat` in message
- Model/provider retirements (e.g. DeepSeek retired `deepseek-chat`/`deepseek-reasoner` 2026-07-24)
- Config key removals (not just additions)
- `memory` or `venv rebuild` — dependency healing may break custom setups

### Medium attention — verify if relevant
- `cron` workdir/timeout changes
- `MCP` scoping or tool schema changes
- `gateway` timeout or liveness guard additions
- `fallback` chain logic changes
- `approval` system changes

### Low attention — usually safe
- `perf(desktop)` / `perf(web)` — performance improvements
- `fix(desktop)` — UI bugs
- `test(...)` — test updates
- `chore(contributors)` — attribution
- `fmt(js)` / `lint(...)` — formatting
- `i18n` — locale additions
