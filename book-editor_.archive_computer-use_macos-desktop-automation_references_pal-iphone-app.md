# PAL iPhone App — Hermes API Server Configuration

PAL is an iPhone chat app that can connect to OpenAI-compatible backends
including the Hermes API server.

## Provider Configuration

| Field | Value |
|-------|-------|
| Provider Name | `hermes-agent` |
| API Key | `API_SERVER_KEY` from `~/.hermes/.env` |
| Connection Mode | **Host** (not Endpoint) |
| Host URL | `http://<mac-lan-ip>:8642` |
| Model Name | `hermes-agent` |

### Mode: Host vs Endpoint

- **Host mode** — put `http://<lan-ip>:8642` in the Host field. The model
  name (hermes-agent) is used by the server to pick the agent.
- **Endpoint mode** — requires the full path
  `http://<lan-ip>:8642/v1/chat/completions`. This mode is for Azure-like
  deployments. Host mode is recommended for Hermes.

## Activation Loop

Once the custom provider is saved, the user must also **select it** as the
active model in the model picker. Steps:

1. Open model picker (tap the model name in the chat header)
2. Tap "Custom Provider" → goes to management screen
3. Tap the hermes-agent entry → goes to provider config
4. Hit Save → back to model picker
5. Look for **hermes-agent** as its own selectable entry in the model list
6. Tap it to select it

If DeepSeek (or another model) still shows after saving, the provider was
configured but not selected as the active model.

## Common Issues

| Symptom | Likely Cause |
|---------|-------------|
| "server not found" | AP/client isolation on WiFi router |
| Still shows DeepSeek | Provider saved but not selected as active model |
| PAL says "Thinking..." then errors | Connection config OK but model not responding |
| PAL URL field shows `192.168.86.82:8642` without `http://` | Missing protocol prefix — PAL needs `http://` |

## Network Workarounds

When the iPhone cannot reach the Mac's LAN IP (most common: Wi-Fi AP/client
isolation), use a tunnel to expose the Hermes API server publicly:

```bash
# Option A: Cloudflare Tunnel (free, no account needed)
brew install cloudflared
cloudflared tunnel --url http://localhost:8642
# -> https://<random>.trycloudflare.com

# Option B: ngrok (requires free account)
brew install ngrok
ngrok http 8642
# -> https://<random>.ngrok-free.app
```

Then update PAL's Host field to the tunnel URL (include `https://`).
Everything else (API key, model name, Host mode) stays the same.
