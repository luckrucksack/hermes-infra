# Composio Google Drive MCP Setup

## Full Connection Workflow

1. Go to dashboard.composio.dev → **Toolkits** → find "Google Drive"
2. Click **"+ Add to Project"** → opens setup modal
3. Click **Next** → select **OAuth 2.0** → **Composio Managed** credentials → keep default scopes (drive + userinfo.email)
4. Click **"Create Auth Config"** → creates config with OAuth details
5. Go to the config → **"Accounts"** tab → click **"+ Connect Account"**
6. This triggers the Google OAuth consent screen — authorize with your Google account
7. Account appears as "Active" in Connected Accounts table

## Critical Pitfall: user_id Mismatch

After connecting, Hermes MCP calls fail with:
```
No connected account found for user ID default for toolkit googledrive
```

**Root cause:** The MCP URL in Hermes config uses `user_id=default`, but Composio assigns a different user ID (e.g., `pg-test-3d041a62-3bbf-4825-82ea-bc8dfd5769f9`).

**Fix:**
1. Go to Composio → **Users** → click on your user → copy the full user ID
2. Update Hermes MCP URL from `user_id=default` to the actual user ID

## Critical Pitfall: MCP Config Format (x-api-key vs Bearer)

**`hermes mcp add` writes the wrong header format.** The interactive CLI defaults to `Authorization: Bearer` but Composio requires the `x-api-key` header. The CLI result will be a disabled server with a 401 error.

**DO NOT use `hermes mcp add` for Composio.** Write the config directly:

```python
import yaml
config_path = os.path.expanduser('~/.hermes/config.yaml')
with open(config_path) as f:
    config = yaml.safe_load(f)

config['mcp_servers'] = config.get('mcp_servers', {})
config['mcp_servers']['composio'] = {
    'url': 'https://backend.composio.dev/v3.1/mcp/YOUR_MCP_ENDPOINT?user_id=YOUR_ACTUAL_USER_ID',
    'headers': {
        'x-api-key': 'ak_YOUR_API_KEY'    # <-- x-api-key, NOT Authorization
    },
    'timeout': 180,
    'enabled': True
}
with open(config_path, 'w') as f:
    yaml.dump(config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
```

The old working format had `Authorization: ''` (empty) with `x-api-key: <key>`. Never use `Authorization: Bearer` for Composio.

## Critical Pitfall: API Key Scope

The API key MUST have **"Full access"** scope. Keys with partial scopes (e.g., "9 Scopes") will fail silently. When creating a key in Composio → **API Keys** → **+ Create API Key**, choose Full access.

Also: the API key is shown **ONLY ONCE** at creation time. If you don't copy it immediately from the "API key created" modal, you must delete it and create a new one.

## Critical Pitfall: MCP URL Transformation

The `hermes mcp test` command may mangle the URL (turning `/v3.1/mcp/...` into `/v3/mcp/.../mcp`). This is a test-only artifact — the actual runtime uses the URL as written in config. Ignore test failures if the config is correct and the endpoint responds to a direct `curl` with 406 (Not Acceptable) rather than 401 (Unauthorized).

## Verifying Connection
```bash
hermes mcp list  # should show composio → enabled
```
Then from any Hermes session:
```
GOOGLEDRIVE_GET_ABOUT  # should return storageQuota, not an error
```

## Nuclear Reset (When Everything Is Tangled)

When API keys, auth configs, and connected accounts get into a broken state with mismatched user_ids, wrong keys, or stale connections — nuke EVERYTHING and rebuild:

### Hermes side:
```bash
# Remove MCP server
printf 'y\n' | hermes mcp remove composio

# Clean .env
sed -i '' '/COMPOSIO/d; /MCP_COMPOSIO/d' ~/.hermes/.env

# Remove from config.yaml
python3 -c "
import yaml
with open('$HOME/.hermes/config.yaml') as f:
    c = yaml.safe_load(f)
if 'mcp_servers' in c and 'composio' in c['mcp_servers']:
    del c['mcp_servers']['composio']
with open('$HOME/.hermes/config.yaml', 'w') as f:
    yaml.dump(c, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
"
```

### Composio side (user must do):
1. **API Keys** → delete ALL rows
2. **Auth Configs** → delete the googledrive config
3. **Users** → delete ALL connected accounts

### Rebuild from scratch:
1. Create ONE new API key with Full access — copy immediately
2. Reconnect Google Drive via Toolkits → "+ Add to Project"
3. Write Hermes MCP config via Python/yaml (see config format pitfall above)
4. `hermes gateway restart`
