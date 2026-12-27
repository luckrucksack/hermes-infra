# Composio Setup Details (Current)

## Credentials

- **Google account**: luckyrucksack@gmail.com
- **Composio user ID**: pg-test-3d041a62-3bbf-4825-82ea-bc8dfd5769f9
- **Composio workspace**: luckyrucksack_workspace
- **MCP URL**: https://backend.composio.dev/v3.1/mcp/aa5b4502-b7ae-4c1e-95da-bffef560ce4b?user_id=pg-test-3d041a62-3bbf-4825-82ea-bc8dfd5769f9
- **Latest working API key** (as of 2026-07-14): ak_339Kz0oppRz1uW10PLzs

## Writing Hermes MCP Config (Python Script)

Do NOT use `hermes mcp add` for Composio. It transforms URLs and uses wrong
auth headers. Use this Python script instead:

```python
import yaml, os

config_path = os.path.expanduser('~/.hermes/config.yaml')
with open(config_path) as f:
    config = yaml.safe_load(f)

config['mcp_servers'] = config.get('mcp_servers', {})
config['mcp_servers']['composio'] = {
    'url': 'https://backend.composio.dev/v3.1/mcp/aa5b4502-b7ae-4c1e-95da-bffef560ce4b?user_id=pg-test-3d041a62-3bbf-4825-82ea-bc8dfd5769f9',
    'headers': {
        'x-api-key': 'ak_339Kz0oppRz1uW10PLzs'
    },
    'timeout': 180,
    'enabled': True
}

with open(config_path, 'w') as f:
    yaml.dump(config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
```

Also save the key to `.env`:
```bash
echo 'COMPOSIO_API_KEY=ak_339Kz0oppRz1uW10PLzs' >> ~/.hermes/.env
```

## Composio Dashboard Steps

1. **API Keys** → "+ Create API Key" → Full access
2. **Toolkits** → Google Drive → "+ Add to Project"
3. OAuth 2.0, Composio Managed, scopes: `drive` + `userinfo.email`
4. Create Auth Config, then Connect Account → authorize luckyrucksack@gmail.com
5. Delete any old/duplicate auth configs and connected accounts

## Nuke Script (Hermes Side)

```bash
# Remove MCP server
printf 'y\n' | hermes mcp remove composio

# Clean .env
sed -i '' '/COMPOSIO/d; /MCP_COMPOSIO/d' ~/.hermes/.env

# Clean config.yaml
python3 -c "
import yaml, os
with open(os.path.expanduser('~/.hermes/config.yaml')) as f:
    c = yaml.safe_load(f)
if 'mcp_servers' in c and 'composio' in c['mcp_servers']:
    del c['mcp_servers']['composio']
with open(os.path.expanduser('~/.hermes/config.yaml'), 'w') as f:
    yaml.dump(c, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
"
```
