# Hermes Update Recovery (Cross-Session Reference)

## When Hermes Update Breaks

`hermes update` pulls 1000+ commits from main. Known fragility:

- **Merge conflicts** when local plugin registrations (like `memory_tencentdb` dir, `plugins/memory/memory_tencentdb`) collide with upstream
- **Stash conflicts** where `apps/desktop/electron/main.ts` has auto-merge failures
- **Gateway crash on restart** after botched update — `gateway-exit-diag.log` shows `gateway.exit_nonzero`
- **Log rotation chain breaks** — `agent.log` starts from scratch, old log rolled to `.1`, and the gap gets reported as "Hermes was deleted" by the user
- **Camofox browser restarts fresh** with log starting from scratch
- **Sessions in state.db persist** — conversations are NOT lost even though logs are rotated

## Quick Recovery

```bash
cd ~/.hermes/hermes-agent
git status                        # Check for unmerged paths
git stash list                    # Find stashed local changes (stash@{0} is the update autostash)
git stash apply stash@{0}         # Apply them back, or `git stash drop stash@{0}` to discard
hermes gateway restart            # Restart the gateway
```

Verify with: `grep "registered.*tool" ~/.hermes/logs/agent.log | tail -3`

## Nuclear Option

The pre-update backup: `hermes import ~/.hermes/backups/pre-update-YYYY-MM-DD-hhmmss.zip`

## Upstream Issues

- https://github.com/NousResearch/hermes-agent/issues/46791 — fragile stash/local-changes handling
- https://github.com/NousResearch/hermes-agent/issues/26804 — .env silently stripped during update

## Key Insight for Users

If they notice "Hermes disappeared for a few days", check the update.log date first. The log rotation gap is the tell — sessions in state.db prove the gateway was running.
