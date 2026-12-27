# Composio MCP Diagnostics Reference

## Successful connection pattern

When fully connected, `GOOGLEDRIVE_GET_ABOUT` returns:

```json
{
  "successfull": true,
  "data": {
    "user": {
      "displayName": "Luther von Ruckerson",
      "emailAddress": "luckyrucksack@gmail.com",
      "me": true
    },
    "storageQuota": {"limit": "16106127360", "usage": "9403151805"},
    "appInstalled": true
  },
  "auth_refresh_required": false
}
```

## Error catalog

### HTTP 307 → redirect to `/v3/mcp/.../mcp`
The MCP endpoint issues a redirect. In curl, use `-L` to follow. In the Hermes MCP client, this is handled automatically. The redirect itself is NOT an error — it's normal Composio routing. Following the redirect with the correct `x-api-key` header succeeds.

### HTTP 401 Unauthorized
- API key is wrong, expired, or was deleted
- Auth header format is wrong (must be `x-api-key`, NOT `Authorization: Bearer`)
- The API key doesn't have access to the connected account

### HTTP 406 Not Acceptable
"Client must accept both application/json and text/event-stream"
This means AUTH PASSED — the endpoint is rejecting the incomplete MCP protocol headers, not the credentials. The curl command needs `Accept: application/json, text/event-stream`.

### "No connected account found for user ID default"
The MCP URL has `user_id=default` but the Google Drive account is connected under a different user ID (like `pg-test-3d041a62-3bbf-4825-82ea-bc8dfd5769f9`). Fix: use the correct user ID in the URL.

### "No connected account found for user ID pg-test-..."
The user ID IS correct but there's a mismatch between the API key and the connected account. This happens when multiple auth configs/API keys were created and the key doesn't own the connection. Nuclear option: delete everything on Composio side, create one fresh key, one auth config, one connection.

### Tools show in `hermes mcp test` but not in session
Gateway restart happened but the session was started before the restart. `/reset` to start a fresh session — MCP tools are loaded at session start.

## Quick health check (copy-paste template)

```bash
# 1. Check config
grep -A10 'composio:' ~/.hermes/config.yaml

# 2. Check env
grep COMPOSIO ~/.hermes/.env

# 3. Test MCP connectivity
hermes mcp test composio

# 4. Test Google Drive connectivity directly
curl -sL \
  -H "x-api-key: $(grep COMPOSIO_API_KEY ~/.hermes/.env | cut -d= -f2)" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"GOOGLEDRIVE_GET_ABOUT","arguments":{}}}' \
  "$(grep -A10 'composio:' ~/.hermes/config.yaml | grep 'url:' | head -1 | sed 's/.*url: //')" \
  | grep -o '"emailAddress":"[^"]*"'
```

If step 4 prints your email, the connection is healthy. If it prints nothing, check the error from the un-filtered curl output.
