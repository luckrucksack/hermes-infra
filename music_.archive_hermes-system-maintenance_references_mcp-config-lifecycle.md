# MCP Config Lifecycle: `enabled: false` and Gateway Restarts

## The Critical Gap

Setting `enabled: false` on an MCP server in `config.yaml` **does NOT terminate an already-connected session.** It only prevents the server from reconnecting after a disconnect. This is the single most common source of "I thought we fixed it" frustration.

## How It Works

```yaml
mcp_servers:
  composio:
    url: https://...
    enabled: false   # ← only takes effect on NEXT gateway startup
```

The MCP connection lifecycle:
1. Gateway starts → reads config → connects enabled servers
2. `enabled: true` → connects immediately
3. Connection drops → keepalive detects → reconnects (if still enabled)
4. `enabled` toggled mid-life → existing connection is **not** killed
5. Gateway restarts → reads fresh config → only connects still-enabled servers

## How To Verify

Check whether the gateway process predates the config change:

```bash
# Find the gateway PID
pgrep -f "hermes.*gateway" | head -1

# Check its start time
ps -p <PID> -o lstart,etime

# Compare against when you changed enabled: false
```

If `lstart` or `etime` is before the config change, the gateway never picked it up.

## The Fix

```bash
hermes gateway restart
```

Or, for a running gateway without disruption:
```bash
# From the gateway platform (Discord, Telegram):
/restart
```

## Verification After Restart

Check the logs for the absence of the MCP server:

```bash
# After restart, there should be NO keepalive or reconnect attempts
grep "<server_name>" ~/.hermes/logs/agent.log | tail -5
```

If the server was fully disabled, expect zero references (beyond the initial registration skip).

## The Bridge Script Exception

Standalone bridge scripts (like `~/.hermes/scripts/composio_drive.py`) that call MCP endpoints directly via HTTP do NOT use the gateway's MCP client. They work regardless of `enabled: false` and need no gateway restart. This is correct behavior: the bridge is a different code path.