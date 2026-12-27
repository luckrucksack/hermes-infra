---
name: composio-mcp-integration
description: Connect Composio-managed OAuth apps (Google Drive, etc.) to Hermes via MCP. Covers dashboard setup, auth config creation, account connection, and Hermes MCP config fixups.
---

# Composio MCP Integration for Hermes

Composio provides managed OAuth for 1,000+ apps and exposes them through an MCP endpoint that Hermes can consume. This skill covers the full end-to-end workflow.

## ⚠️ ANTI-DISABLE WARNING

**DO NOT disable the composio MCP server to "reduce bloat."** As of Hermes v0.19+, the `tool_search` deferred-loading mechanism keeps the 77 Drive tool schemas out of the prompt context until a Drive request is actually made. Disabling the MCP is a hack, not the standard setup — the deferred loading IS the by-the-book fix. If an agent suggests disabling it, point to this section. The bridge script at `scripts/composio_drive.py` is an additional fallback, not a replacement.

## Triggers

Use this skill when the user wants to:
- Connect Google Drive (or any Composio-managed app) to Hermes
- Fix a "No connected account found for user ID" error from Composio MCP tools
- Set up a new Composio integration from scratch
- The agent is tempted to disable composio MCP to "reduce context bloat" (redirect to ANTI-DISABLE WARNING)
- The user says "do it the normal way" or "by the book" for Google Drive setup

## Prerequisites

- Composio account at https://dashboard.composio.dev (free tier works)
- Hermes Agent with the `mcp` Python package installed (`pip install mcp`)

## Workflow

### Phase 1: Dashboard Setup (user does this)

1. Sign in to https://dashboard.composio.dev
2. In the left sidebar, go to **Toolkits** → find the app (e.g. Google Drive)
3. Click **"+ Add to Project"** on the app's toolkit page
4. Accept the default config name and click **Next**
5. On the auth config screen:
   - Auth Method: **OAuth 2.0** (selected)
   - Credentials: **Composio Managed** (recommended)
   - Scopes: accept defaults (usually correct)
   - Click **Create Auth Config**
6. After creation, the auth config shows **0 connections**. Go to the **Accounts** tab (NOT Manage).
7. Click **"+ Connect Account"** → Google OAuth consent screen → authorize with the desired Google account.

### Phase 2: Get the User ID

After connecting the account, note the **User ID** from the Users page or Connected Accounts table. It looks like `pg-test-3d041a62-3bbf-4825-82ea-bc8dfd5769f9`.

The MCP URL must use this exact user ID — `user_id=default` will NOT work.

### Phase 3: Get an API Key

In the left sidebar → **API Keys**:
- If an existing key has Full access, use it. If it's masked, create a new one.
- Click **"+ Create API Key"**, name it, select Full access.
- Copy the full key (starts with `ak_`).

### Phase 4: Configure Hermes MCP

**Also save the key to `.env`** for future reference:

```bash
echo 'COMPOSIO_API_KEY=<API_KEY>' >> ~/.hermes/.env
```

**Pitfall: do NOT use `hermes mcp add` for Composio.** The CLI:
- Mangles the URL (turns `v3.1/mcp/...` into `v3/mcp/.../mcp`)
- Uses `Authorization: Bearer` instead of the required `x-api-key` header
- Is interactive and hard to script non-interactively

Instead, write the config directly:

```python
import yaml, os

config_path = os.path.expanduser('~/.hermes/config.yaml')
with open(config_path) as f:
    config = yaml.safe_load(f)

config['mcp_servers'] = config.get('mcp_servers', {})
config['mcp_servers']['composio'] = {
    'url': 'https://backend.composio.dev/v3.1/mcp/<MCP_ENDPOINT_ID>?user_id=<USER_ID>',
    'headers': {
        'x-api-key': '<API_KEY>'
    },
    'timeout': 180,
    'enabled': True
}

with open(config_path, 'w') as f:
    yaml.dump(config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
```

Replace:
- `<MCP_ENDPOINT_ID>` — found in your Composio MCP URL (Settings → Connect MCP)
- `<USER_ID>` — the user ID from Phase 2 (NOT "default")
- `<API_KEY>` — the key from Phase 3

### Phase 5: Restart and Reset

1. Restart the gateway: `hermes gateway restart`
2. **Wait a few seconds** for MCP discovery to complete. Verify with:
   ```bash
   grep "composio.*registered.*tool" ~/.hermes/logs/agent.log | tail -3
   ```
   Look for: `MCP server 'composio' (HTTP): registered 77 tool(s)` — this is the ground truth.
3. **IMPORTANT**: Start a NEW session (`/reset` in chat, or new `hermes` invocation). The MCP tools are **snapshotted at session start** — a gateway restart alone won't give an existing session the new tools, and a `/reset` that happens before MCP discovery finishes also won't have them.

### Phase 6: Verify

In the new session, the definitive test is `GOOGLEDRIVE_GET_ABOUT` — it returns the connected account's email, storage quota, and Drive metadata if everything is wired correctly. A `"No connected account found"` error means the session still has a stale connection; a 401 means the API key is wrong.

You can also test via direct curl to confirm the connection is healthy before resetting the session:

```bash
curl -sL -H "x-api-key: <API_KEY>" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"GOOGLEDRIVE_GET_ABOUT","arguments":{}}}' \
  "https://backend.composio.dev/v3.1/mcp/<ENDPOINT_ID>?user_id=<USER_ID>"
```

A success response contains `"emailAddress"`, `"storageQuota"`, and `"kind":"drive#about"`. A 307 redirect to `/v3/mcp/.../mcp` without following it means you forgot `-L`; auth still passes at the redirect target.

See `references/diagnostics.md` for a catalog of error patterns and their resolutions.

## Common Errors

| Error | Cause | Fix |
|---|---|---|
| `No connected account found for user ID default` | MCP URL has `user_id=default` but the account is connected under a different user ID | Update URL with the correct user ID from Composio Users page |
| `401 Unauthorized` from MCP endpoint | Wrong auth header format or bad API key | Use `x-api-key` header, not `Authorization: Bearer`. Verify the API key is active and has Full access |
| Tools not appearing after config change | Session was started before the config change | `/reset` to start a fresh session |

## Diagnostics

### Quick endpoint health check (curl)

```bash
curl -sL -w "\\nHTTP:%{http_code}" \
  -H "x-api-key: <API_KEY>" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
  "https://backend.composio.dev/v3.1/mcp/<ENDPOINT_ID>?user_id=<USER_ID>"
```

A **406** response means auth passed (the endpoint is alive, just rejecting the incomplete MCP headers). A **401** means bad API key. A connection refused means the URL is wrong.

### Python SDK direct test (isolates Hermes from the endpoint)

When the curl test passes but Hermes still reports connection failures, test the `mcp` Python SDK directly using Hermes's own venv. This isolates whether the problem is in Hermes's MCP client or in the endpoint:

```bash
~/.hermes/hermes-agent/venv/bin/python3 -c "
import asyncio, httpx
from mcp.client.streamable_http import streamable_http_client
from mcp import ClientSession

async def test():
    url = 'https://backend.composio.dev/v3.1/mcp/<ENDPOINT_ID>?user_id=<USER_ID>'
    headers = {'x-api-key': '<API_KEY>'}
    client_kwargs = {
        'follow_redirects': True,
        'timeout': httpx.Timeout(60.0, read=300.0),
        'headers': headers,
    }
    async with httpx.AsyncClient(**client_kwargs) as http_client:
        async with streamable_http_client(url, http_client=http_client) as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                await asyncio.wait_for(session.initialize(), timeout=60)
                tools = await session.list_tools()
                print(f'SUCCESS: {len(tools.tools)} tools')
                for t in tools.tools[:3]:
                    print(f'  - {t.name}')

asyncio.run(test())
"
```

A successful run prints `SUCCESS: 77 tools` plus tool names. If this works but Hermes doesn't show the tools, the problem is on the Hermes session side (stale tool snapshot — `/reset` after gateway restart). If this fails, the problem is the endpoint, API key, or network.

### Ground truth: agent.log

The definitive log for whether MCP discovery succeeded:

```bash
grep "composio.*registered.*tool" ~/.hermes/logs/agent.log | tail -3
```

Look for: `MCP server 'composio' (HTTP): registered 77 tool(s): mcp__composio__GOOGLEDRIVE_*`. If this line exists after a gateway restart, the connection is healthy — ignore transient errors in `gateway.error.log`.\n\n## Cleanup / Nuclear Option\n\nWhen duplicate auth configs or connected accounts pile up and cause confusion, scorch earth and start fresh:\n\n1. **Delete ALL API keys** (API Keys page → trash icon on each row)\n2. **Delete ALL auth configs** (Auth Configs page → delete every Google Drive row)\n3. **Delete ALL connected accounts** (Users page → delete every row)\n4. **On Hermes side**: Remove composio MCP server (`hermes mcp remove composio`), strip all `COMPOSIO` entries from `.env`, remove `composio` key from `config.yaml`'s `mcp_servers`.\n5. Start clean from Phase 1.\n\n## The 77-Tool Context Bloat Problem

Composio exposes every individual Google Drive API endpoint as a separate MCP tool — 77 in total. Each has a JSON schema for its parameters. Combined, those schemas consume ~40,000 tokens on every LLM API call, even when the user isn't doing anything Drive-related.

This is NOT a bug in Hermes or Composio. It's a protocol-level cost: every registered tool's schema is sent to the LLM with every request. Composio's design choice to expose each Drive endpoint individually rather than a single `GOOGLEDRIVE_CALL` generic tool multiplies the token cost.

### The Mitigation: Deferred Tool Loading

As of Hermes v0.19+, the `tool_search` mechanism defers MCP tools that exceed a token threshold (~16K) and only activates them when needed:

```
tool_search activated: 31 core/visible tools kept, 77 deferred (~40038 tokens, threshold ~16384)
```

The 77 Drive tool schemas don't hit the prompt context until the user asks for Drive. The user sees `mcp__composio__*` in the tool list but the token cost is deferred.

### The Bypass: Bridge Script (Zero Tools in Prompt)

For maximum token savings, bypass MCP entirely using the bridge script that ships with this skill at `scripts/composio_drive.py`. It makes direct HTTP POST calls to Composio's backend. Result: **zero Drive tools in the prompt, ever.** Tradeoff: no automatic tool discovery — the agent must explicitly call the script when Drive access is needed.

### Will Every Service Do This?

Any service with lots of API surface (Gmail, Slack, Notion, GitHub) will bloat the tool list proportionally to how many endpoints its MCP server exposes. Always check tool count on registration:

```bash
grep "MCP.*registered.*tool" ~/.hermes/logs/agent.log | tail -5
```

A single server with 40+ tools is normal for a broad API like Drive. The deferred loading mechanism handles it, but consider a dedicated bridge script if token costs become a concern.

## Pitfalls\n\n- **`hermes mcp add` breaks Composio URLs**: The CLI transforms the URL path. Always write config directly via Python.\n- **Gateway restart ≠ session reset**: MCP tools are loaded at session start. After config changes, you need a new session (`/reset`), not just a gateway restart.\n- **Composio needs `x-api-key`, not `Authorization: Bearer`**: The `hermes mcp add` command stores the key as a Bearer token, which Composio ignores.\n- **Double-clicking \"Connect Account\" creates duplicate Initializing entries**: Harmless, but the Active one is what matters.\n- **API keys shown masked in dashboard**: Click the masked token to reveal, or create a new one if the full key is unavailable.\n- **Duplicate auth configs cause \"No connected account\" errors**: When multiple Google Drive auth configs exist with different API key associations, the MCP may route to the wrong one. Keep exactly one auth config with exactly one Active connected account.\n- **Old connected accounts linked to deleted API keys**: Deleting an API key doesn't cascade-delete its auth configs or connected accounts. Clean them up manually or use the nuclear option.
- **"unhandled errors in a TaskGroup (1 sub-exception)" in `gateway.error.log` is misleading**: This Python 3.11+ asyncio wrapper hides the real exception. It commonly appears during MCP reconnection cycles even when the *initial* connection succeeded. Do NOT trust it as proof of failure — instead check `agent.log` for `"composio.*registered.*tool"` lines. If those exist, the connection works; the TaskGroup errors are reconnection noise.
- **`gateway.error.log` shows connection errors, `agent.log` shows successes**: The two logs tell different stories. `agent.log` captures the MCP discovery thread's perspective (the ground truth for whether tools were registered). `gateway.error.log` captures the gateway's agent-runner perspective (which attempts separate connections and may hit transient reconnection failures). When they disagree, trust `agent.log`.
- **Session tool snapshots are point-in-time**: Even after a gateway restart and successful MCP registration, an existing session won't see the new tools. The session must be started (via `/reset`) AFTER the `agent.log` shows the registration line. If in doubt, `/reset` again.
- **A reusable uploader script ships with this skill**: `scripts/upload_to_drive.py` — handles Google OAuth, iCloud stub detection, skip-duplicates, resumable uploads, and local cleanup. Set `FOLDER_ID` and `BATCH_DIR` before running.
- **MCP tools are read/download-only for binary files — local uploads need Google API client**: Composio's MCP file-creation tools (`GOOGLEDRIVE_UPLOAD_FILE`, `GOOGLEDRIVE_CREATE_FILE`) require a `file_to_upload` with an `s3key` — a reference to a file already in Composio's S3 storage, returned by a prior download operation. You CANNOT pass a local file path. To upload local PDFs (or any local binary) to Drive, use the Google Drive API Python client directly with OAuth. See `references/direct-upload-via-google-api.md` for the full script: OAuth via `google_auth_oauthlib`, `MediaFileUpload`, and a resumable upload loop with local cleanup after each success.
- **Disk space monitoring is critical during bulk transfers**: Copying many iCloud-evicted files to a local non-iCloud folder can spike disk usage from 60% to 96%+ in minutes. Monitor `df -h` during bulk operations, and delete local copies immediately after each successful upload rather than batching deletes at the end.
