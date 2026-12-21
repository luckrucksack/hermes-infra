# Composio MCP Setup for Hermes

Composio provides managed OAuth integrations for 1,000+ apps (Google Drive,
Gmail, Notion, etc.) via MCP. Hermes connects as an MCP client — Composio
handles all OAuth complexity (consent screens, token refresh, 403 errors).

## Setup Flow

1. User signs up at https://composio.dev (free tier)
2. User connects apps (Google Drive, etc.) in dashboard — OAuth handled by Composio
3. User generates the correct token type (see below — critical)
4. Config added to Hermes, gateway restarted
5. Tools appear as `mcp_composio_*`

## Hermes Config

```yaml
mcp_servers:
  composio:
    url: "https://connect.composio.dev/mcp"
    headers:
      Authorization: "Bearer <JWT_TOKEN>"
    timeout: 180
```

## API Key Types — CRITICAL: Not Interchangeable

Composio has TWO credential types:

| Type | Prefix | Found at | Works for MCP? |
|---|---|---|---|
| **Project API Key** | `ak_...` | Settings → API Keys | ❌ 401 "not a valid AuthKit JWT" |
| **AuthKit JWT** | Long base64 | Settings → AuthKit (or MCP Connect page) | ✅ Required |

The `https://connect.composio.dev/mcp` endpoint rejects `ak_` keys:
```
HTTP 401: "Bearer token rejected: not a valid AuthKit JWT for this resource"
```

Auth header: `Authorization: Bearer` is required. `x-api-key` is ignored.

## API Key Permissions

When creating a project API key (needed for SDK/CLI operations below), check ALL:
- ✅ Read All
- ✅ Write All (required for creating MCP configs)
- ✅ Tool execution

Without Write All, `c.mcp.create()` fails with `ValidationError`.

## Python SDK — Programmatic MCP Setup

The `composio` Python package (installed via `uv pip install composio --system`)
can create MCP configs and generate JWT tokens programmatically, avoiding the
mobile dashboard entirely.

### Install

```bash
uv pip install composio --system
```

### Create MCP Config

```python
from composio import Composio
c = Composio(api_key='ak_...')  # project API key (ak_ prefix IS correct here)

# Create MCP server config for Google Drive
result = c.mcp.create(
    name='hermes-drive',
    toolkits=['googledrive']  # lowercase app name
)
# Returns: MCPCreateResponse with config_id
```

Available methods on `c.mcp`:
- `create(name, toolkits)` — create MCP server config
- `list()` — list existing MCP configs
- `generate(user_id, mcp_config_id)` — generate AuthKit JWT token
- `get(config_id)` — get specific config
- `delete(config_id)` — remove config
- `update(config_id, ...)` — modify config

### Verify Connected Accounts

```python
accts = c.connected_accounts.list()
# Returns connected OAuth accounts (Google Drive, Gmail, etc.)
```

### List Available Tools

```python
tools = c.tools.list()
# Find Google Drive tools
```

## Dependencies

```bash
uv pip install mcp --system   # Hermes MCP client (HTTP transport)
uv pip install composio --system  # Composio Python SDK (CLI operations)
```

Without `mcp`, HTTP MCP transport is silently disabled.

## When Composio vs Manual OAuth (google-workspace skill)

| Use Composio | Use google-workspace |
|---|---|
| User on mobile, can't navigate GCP | Working GCP project with consent configured |
| OAuth hits 403/consent errors | Only one service needed |
| Multiple integrations planned | User wants zero external deps |
| Manual setup already >30 min and failing | Already working |

**⚠️ Stability caveat (2026-07):** The `backend.composio.dev` endpoint has a
known reconnection bug — initial connections succeed but every reconnection
probe fails with `TaskGroup` errors, parking the server for 300s cycles. If
you see "registered 77 tools" followed by repeated "parking" messages in the
gateway logs, you're in a whack-a-mole loop. For Google services, prefer
`google-workspace` (direct OAuth, no MCP). See
`references/composio-reconnection-bug.md` for the full pattern.
