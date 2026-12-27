# Hermex Troubleshooting Reference

Hermex is a native SwiftUI iPhone app that connects to a self-hosted Hermes WebUI server. It turns the phone into a control plane for Hermes sessions, streaming, and tool calls.

**App Store:** https://apps.apple.com/us/app/hermex/id6767006319  
**GitHub:** https://github.com/uzairansaruzi/hermex  
**Website:** https://hermexapp.com/

## Connection Flow

Hermex → HTTP(S) → Hermes WebUI (port 8787) → Hermes Gateway (port 8642) → Model Provider API (e.g., DeepSeek)

All the Hermex app does is proxy through the web UI's API routes — it does NOT talk to the gateway or model provider directly.

## Common Errors

### "HTTP 400: Invalid 'messages[N].tool_calls': empty array"

This error comes from the **model provider** (usually DeepSeek), not from Hermes. It means somewhere in the conversation history, an assistant message has `"tool_calls": []` (an empty array) instead of no `tool_calls` key at all.

**Root cause:** DeepSeek's API strictly rejects empty `tool_calls` arrays. This happens when session resume or message replay produces a message with `"tool_calls": []` stored in the database.

**Fix path:**
1. Check if the sanitizer is present: `git log --oneline --all -- agent/agent_runtime_helpers.py | grep "empty tool_calls\|58755"`
2. The fix is in commit `a7932d86c` — `fix(agent): drop empty tool_calls arrays in pre-API sanitizer (#58755)`, included in v2026.7.7+
3. If the user is behind on updates, run `hermes update` to get the latest fixes
4. The sanitizer (`sanitize_api_messages` in `agent/agent_runtime_helpers.py`) runs in both the main conversation loop and the summary path, checking for `role == "assistant"` messages with `"tool_calls"` key present but falsy, and strips the key
5. After updating, restart the gateway process

### "Connection OK, password required"

Hermes WebUI is reachable but auth is required. User needs to set a password and enter it in Hermex.

### "Could not connect to the server"

Connectivity issue. See the main skill's Tailscale troubleshooting (iPhone Low Power Mode kills VPN, etc.)

## Diagnosis Steps

When a user reports an error in Hermex:

1. **Run `hermes doctor` first** — catches most config/version/auth issues in one command
2. **Check Hermes version** — `hermes --version` — if far behind (>100 commits), `hermes update` is the pragmatic first fix. Do NOT deep-investigate code before trying this
3. **Check Tailscale connectivity** — `tailscale status` — verify both devices show as connected
4. **Check server processes** — `ps aux | grep hermes` — web UI should be running, gateway should be running
5. **Check listening ports** — `lsof -iTCP -sTCP:LISTEN -P | grep -E "8787|8642"` — should show `*:8787` (not just `127.0.0.1`) for remote access
6. **Check health** — `curl http://localhost:8787/health` — should return `{"status":"ok"}`
7. **Check auth** — `curl -s -X POST http://localhost:8787/api/auth/login -H "Content-Type: application/json" -d '{"password":"<pw>"}'` — should return `{"ok": true}`
8. **Read the error** — the user's screenshot/description tells you which layer the error comes from:
   - A "connection" or "server not found" error = networking/Tailscale
   - An "HTTP 4xx" with model API body = model provider issue
   - An auth error = password mismatch

### Update-and-restart sequence

When you've updated Hermes and need to make sure Hermex stays connected:

1. Run `hermes update` — this pulls the latest code
2. **Kill both processes** — the gateway (`kill <gateway_pid>`) and the web UI (`kill <webui_pid>`)
3. **Restart the gateway first** — `hermes gateway run --replace &` — the `--replace` flag is important; without it, the old socket may linger
4. **The web UI restarts itself** — the process has launchd KeepAlive or auto-restarts within seconds. Verify with `ps aux | grep server.py`
5. **Verify connectivity** — curl the health endpoint and auth endpoint before telling the user to try again
6. **Tell the user the gateway restarted** — they'll get a restored session automatically when they send the next message

**Pitfall:** If the web UI doesn't auto-restart (it was started manually without KeepAlive), start it explicitly: `cd ~/hermes-webui && python3 bootstrap.py 8787 --no-browser --foreground --host 0.0.0.0 &`.

## Key URLs for Hermex

- Server URL format for Tailscale: `http://100.x.x.x:8787` (raw IP, not MagicDNS)
- Password is sent as JSON `{"password":"..."}` to `/api/auth/login`
- `/health` endpoint: returns `{"status":"ok"}` when running
