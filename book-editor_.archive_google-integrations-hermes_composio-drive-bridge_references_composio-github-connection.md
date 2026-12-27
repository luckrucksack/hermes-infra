# Composio GitHub Connection via REST API

Connecting additional Composio toolkits (GitHub, etc.) to an existing project.

## Quick Connect (GitHub)

If an auth config already exists (check via `GET /api/v3/auth_configs` with `x-api-key` header), just link a user:

```python
import json, urllib.request, ssl

API_KEY = "ak_..."
USER_ID = "pg-test-..."
AUTH_CONFIG_ID = "ac_..."  # from listing auth configs

# POST /api/v3/connected_accounts/link
body = json.dumps({
    "auth_config_id": AUTH_CONFIG_ID,
    "user_id": USER_ID
}).encode()

req = urllib.request.Request(
    "https://backend.composio.dev/api/v3/connected_accounts/link",
    data=body,
    headers={"x-api-key": API_KEY, "Content-Type": "application/json"},
    method="POST"
)

with urllib.request.urlopen(req, context=ssl.create_default_context()) as resp:
    result = json.loads(resp.read())
    # result["redirect_url"] → open in browser for OAuth
```

## Auth Config Already Exists?

Check first before creating:
```
GET https://backend.composio.dev/api/v3/auth_configs
  Header: x-api-key: ak_...
```

GitHub scopes typically: `repo`, `user`, `gist`, `notifications`, `project`, `workflow`, `codespace`.

## SDK Alternative (Often Broken)

```python
from composio import Composio
c = Composio(api_key="ak_...")
c.toolkits.authorize(user_id="pg-test-...", toolkit="github")
# → May return "this endpoint is retired" (v1 → v3 migration)
# → Fall back to direct REST API above
```

## Verifying Connection

After OAuth completes, the same MCP endpoint (`backend.composio.dev/v3/mcp/.../mcp`) will start returning GITHUB_* tools alongside GOOGLEDRIVE_*. Check with `tools/list`.
