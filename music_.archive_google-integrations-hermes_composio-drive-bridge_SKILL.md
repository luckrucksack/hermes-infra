---
name: composio-drive-bridge
description: Direct Composio MCP Google Drive access via bridge script — bypasses MCP reconnection issues.
version: 1.0.0
author: Hermes Agent
---

# Composio Google Drive Bridge

When the Hermes MCP client's composio server is in a "parked" (failed reconnection) state and tools aren't available in the session, use the bridge script at `~/.hermes/scripts/composio_drive.py` to call Google Drive tools directly via HTTP SSE.

## When to Use

- Agent doesn't have `mcp__composio__GOOGLEDRIVE_*` tools in its tool list
- MCP composio server keeps failing with "TaskGroup" reconnection errors
- `/reset` isn't feasible or the user is stuck in a loop
- Need ad-hoc Google Drive access without waiting for gateway/mcp registration

## Usage

```bash
python3 ~/.hermes/scripts/composio_drive.py <TOOL_NAME> [json_args]
```

### Examples

```bash
# Account info
python3 ~/.hermes/scripts/composio_drive.py GOOGLEDRIVE_GET_ABOUT

# Search files
python3 ~/.hermes/scripts/composio_drive.py GOOGLEDRIVE_FIND_FILE '{"query": "name contains \"report\"", "maxResults": 10}'

# Find folders
python3 ~/.hermes/scripts/composio_drive.py GOOGLEDRIVE_FIND_FOLDER '{"folderName": "DnD"}'

# Get file metadata
python3 ~/.hermes/scripts/composio_drive.py GOOGLEDRIVE_GET_FILE_METADATA '{"fileId": "XXXX"}'

# Create folder
python3 ~/.hermes/scripts/composio_drive.py GOOGLEDRIVE_CREATE_FOLDER '{"name": "new-folder"}'

# Download file
python3 ~/.hermes/scripts/composio_drive.py GOOGLEDRIVE_DOWNLOAD_FILE '{"fileId": "XXXX"}'

# Upload file
python3 ~/.hermes/scripts/composio_drive.py GOOGLEDRIVE_UPLOAD_FILE '{"name": "test.txt", "content": "hello"}'

# List shared drives
python3 ~/.hermes/scripts/composio_drive.py GOOGLEDRIVE_LIST_SHARED_DRIVES
```

## How It Works

The script bypasses Hermes' MCP client entirely and calls the Composio MCP endpoint directly:
1. Sends JSON-RPC `tools/call` over HTTP POST to Composio's SSE endpoint
2. Parses the SSE stream response
3. Extracts and pretty-prints the tool result

The protocol is MCP Streamable HTTP (protocol version 2025-11-25).

## Session Notes

The Composio MCP server entry was removed from `config.yaml` entirely (2026-08-24). The bridge script works independently — it calls Composio's HTTP SSE endpoint directly, bypassing Hermes' MCP client entirely. No MCP server config needed.

## Credentials

Hardcoded in the script:
- Endpoint: `backend.composio.dev/v3/mcp/...`
- API key: `ak_339Kz0oppRz1uW10PLzs`
- User ID: `pg-test-3d041a62-3bbf-4825-82ea-bc8dfd5769f9`
- Account: `luckyrucksack@gmail.com`

## Pitfalls

- **`enabled: false` in config.yaml**: Hermes may auto-disable `mcp_servers.composio.enabled` after repeated reconnection failures. Before restarting the gateway, check `grep -A1 composio ~/.hermes/config.yaml | grep enabled` — if false, set it back to true.
- **TaskGroup reconnection errors are a known Composio issue**: initial connection succeeds (77 tools register) but subsequent keepalive/reconnect attempts fail with "unhandled errors in a TaskGroup". Restarting the gateway forces a fresh connection, but the bridge script sidesteps this entirely.
- The composio endpoint has a 307 redirect from `/v3.1/mcp/...` to `/v3/mcp/.../mcp` — the script uses the final URL directly
- SSE responses may contain multiple `data:` lines — the script returns the last one
- Each call is stateless (no MCP session management needed for single calls)
- Tool names use GOOGLEDRIVE_ prefix (not mcp__composio__GOOGLEDRIVE_)
- See `references/composio-oauth-consent-fix.md` for fixing Google OAuth consent screen issues (org_internal, unverified app, test users)
- See `references/composio-github-connection.md` for connecting additional Composio toolkits (GitHub, etc.) via REST API
- **Composio SDK vs REST API**: The Python SDK (`from composio import Composio`) is often outdated — legacy v1 endpoints return 410 Gone, and method signatures shift. Prefer direct REST API calls to `backend.composio.dev/api/v3/` with `x-api-key` header when doing account management (linking accounts, listing auth configs).

## When NOT to Use

- When the Hermes MCP composio server is healthy and tools ARE in the session — use the native mcp tools instead
- For bulk operations (many calls) — the script makes one HTTP request per call, which is slower than native MCP
