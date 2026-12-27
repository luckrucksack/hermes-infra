# System State (Chris Coon — chriscoon)

Captured: 2026-07-09. Update when environment changes.

## Antigravity

### Desktop App
- **Location**: `~/.gemini/antigravity/`
- **Subdirs**: conversations, brain, scratch, knowledge, mcp_config.json, user_settings.pb
- **App data**: `~/.antigravity/` (argv.json, extensions)
- **Auth**: OAuth (desktop login, not API key)

### Python SDK
- **Status**: NOT installed
- **Verify**: `pip3 show google-antigravity || uv pip show google-antigravity`

### API Key
- **Status**: NOT set
- **File**: `~/.hermes/.env` has `GEMINI_API_KEY` and `GOOGLE_API_KEY` commented out

## TencentDB Memory Gateway

- **Status**: Running
- **Process**: `node` running `tsx src/gateway/server.ts` (PID varies)
- **Port**: 8420 (TCP LISTEN)
- **Health**: `curl -s http://127.0.0.1:8420/health` → `{"status":"ok","version":"0.1.0"}`
- **Services**: vectorStore: true, embeddingService: false, stateBackend: connected
- **Config**: `memory.provider: memory_tencentdb`
- **Tools**: `memory_tencentdb_memory_search`, `memory_tencentdb_conversation_search` — both functional

## Hermes Config

- **Approvals**: `mode: false` (off), `cron_mode: allow`, `subagent_auto_approve: true`
- **Model**: `deepseek-v4-pro` via DeepSeek provider
- **Permissions**: Fully maximized — no approval prompts needed

## How to Verify Everything

```bash
# Antigravity desktop
ls ~/.gemini/antigravity/conversations/

# Python SDK
pip3 show google-antigravity 2>/dev/null || echo "NOT INSTALLED"

# API key
grep -v '^#' ~/.hermes/.env | grep -i 'GEMINI\|GOOGLE_API' || echo "NOT SET"

# TencentDB
ps aux | grep tencent | grep -v grep
curl -s http://127.0.0.1:8420/health | python3 -m json.tool

# Hermes permissions
grep -A2 'approvals:' ~/.hermes/config.yaml
```
