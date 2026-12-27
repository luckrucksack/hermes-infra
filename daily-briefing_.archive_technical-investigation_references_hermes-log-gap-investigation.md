# Hermes Log Gap Investigation

When the user reports they've been using Hermes but agent.log / gateway.log show a gap (missing weeks/days, no recent entries), the logs can be misleading. Here's how to triangulate.

## The Triangulation Sources

| Source | Tells You | Where It Lives |
|---|---|---|
| **agent.log / agent.log.N** | Per-turn agent activity. Log rotation means the *current* log only has recent sessions; `.1` has older. | `~/.hermes/logs/agent.log*` |
| **gateway.log** | Gateway uptime. Starts only when the gateway process (launchd) is running. If the gateway was down but the desktop app was talking to the agent directly, there's no gateway log. | `~/.hermes/logs/gateway.log*` |
| **camofox.log** | Browser process uptime. Covers browser sessions only. If no browser was needed, no camofox activity. | `~/.hermes/logs/camofox.log*` |
| **state.db** (sessions table) | **The authoritative record.** Every session, message count, start/end time, model used. This is NOT rotated or truncated by update runs. | `~/.hermes/state.db` |
| **git reflog** | Update pulses, resets, stash operations. Tells you when `hermes update` ran and what it did. | `~/.hermes/hermes-agent/.git/logs/HEAD` |
| **update.log** | Log of the last `hermes update` run. Shows merge conflicts, backup creation, dependency refreshes. | `~/.hermes/logs/update.log` |
| **gateway-exit-diag.log** | JSON diagnostics on gateway crashes. Non-zero exits are recorded here. | `~/.hermes/logs/gateway-exit-diag.log` |

## The Common Pitfalls

### 1. Update run nuked log rotation
`hermes update` with 1000+ new commits triggers a log rotation. The old `agent.log` becomes `agent.log.1` (or is replaced), and the new agent session starts a fresh log. If the update also broke the gateway, the new log sits empty until you next connect via Discord/desktop.

**Check:** Compare `agent.log.1`'s mtime vs the state.db's most recent session from before the update. If state.db has sessions but agent.log.1 ends before them, the update rotation swallowed the middle.

### 2. Gateway down, desktop/CLI still active
If the gateway process crashed (from the update's merge conflict, a git stash issue, or a dependency refresh that broke something), the gateway.log shows nothing for that period. But the agent can still run via desktop/CLI — those sessions appear in state.db with no corresponding gateway.log entries.

**Check:** Look for "ongoing" sessions in state.db whose timestamps fall in the gateway.log gap. If they exist, the agent was running fine — only the gateway was down.

### 3. Camofox doesn't run unless needed
Camofox only runs when a `browser_*` tool is invoked. If the gap period involved only terminal/file/conversational sessions, camofox.log will have a natural gap that means nothing.

**Check:** Verify the state.db sessions during the gap didn't use browser tools (check tool_call_count, or grep messages for `browser_navigate`).

## The Investigation Sequence

When Chris says "I was using it all week" but the log files suggest otherwise:

```
1. ls -la ~/.hermes/logs/    → see what log files exist and their sizes
2. python3 -c "import sqlite3; conn=sqlite3.connect('~/.hermes/state.db'); c=conn.cursor(); c.execute('...')"
   → session count, timestamps, titles → this is the truth
3. Check update.log for activity during the alleged gap
4. Check git reflog and stash list for `hermes update` or reset events
5. Check gateway-exit-diag.log for crash records
6. Cross-reference the backup at ~/.hermes/backups/ to see what state was archived
```

## Key Principle

**The state.db is the source of truth for session history.** Log files are ephemeral — rotated, truncated, and reset by updates. When the user's claimed usage and the log files disagree, trust the user and check the state.db. The state.db is never rotated (it's an SQLite file with growing WAL), so it reliably records every session.
