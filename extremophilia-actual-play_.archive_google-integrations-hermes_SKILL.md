---
name: google-integrations-hermes
description: "Connect Google services (Drive, Gmail, etc.) to Hermes via Composio MCP. Covers setup, troubleshooting, nuke-and-restart patterns, and known pitfalls."
---

# Google Integrations with Hermes

Google services are connected to Hermes through the Composio MCP gateway.
This skill covers the full setup and troubleshooting workflow.

## Composio MCP: Google Drive Setup (Fresh Start)

### Hermes MCP Config

Write the config directly — do NOT use `hermes mcp add` (it has URL
transformation bugs and uses wrong auth headers):

```yaml
mcp_servers:
  composio:
    url: https://backend.composio.dev/v3.1/mcp/{uuid}?user_id={composio_user_id}
    headers:
      x-api-key: ak_...
    timeout: 180
    enabled: true
```

Use Python yaml.dump to write it — see `references/composio-setup-details.md`
for the exact script and current credentials.

**Critical rules:**
- Header MUST be `x-api-key`, never `Authorization: Bearer`
- `user_id` query param MUST match actual Composio user ID (find under Users
  in dashboard), NOT the literal string "default"
- API key must have **Full access** — partial scopes don't work for MCP

### Composio Dashboard

1. **API Keys** → Create with Full access → copy immediately → save to `.env`
2. **Toolkits** → Google Drive → "+ Add to Project"
   - OAuth 2.0, Composio Managed, scopes: `drive` + `userinfo.email`
   - Create Auth Config → Connect Account → authorize Google account
3. **Clean up** old auth configs and connected accounts — only ONE of each
4. Restart gateway: `hermes gateway restart`
5. Start fresh Hermes session: `/reset`

### Nuke-and-Restart Pattern

When stuck in API key/auth config loops, scorched earth beats incremental fixes:

**Hermes side:** Remove MCP server, clean `.env`, remove from `config.yaml`.
**Composio side:** Delete ALL API keys, ALL auth configs, ALL connected accounts.
Then start fresh. This resolves ~100% of issues faster than chasing errors.

See `references/composio-setup-details.md` for current credentials and the
exact config-writing script.

### Composio Drive Bridge (Fallback for MCP Issues)

When the MCP connection keeps dropping or reconnecting (a known Composio
issue), use the composio-drive-bridge script instead. It bypasses MCP
entirely — makes direct HTTP calls to Composio's SSE endpoint for Google
Drive operations.

**Location:** `~/.hermes/scripts/composio_drive.py`

**When to use the bridge (non-MCP mode):**
- MCP shows "connected" but tools return stale/empty results
- MCP reconnection cycles flood the logs
- You can see 77 Drive tools registered but they return errors at call time

**When to use MCP:**
- Fresh session with clean MCP connection
- No reconnection issues visible in `~/.hermes/logs/gateway.log`
- User explicitly asks for the MCP-based integration
