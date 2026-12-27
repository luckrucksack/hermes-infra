# Config Audit Checklist for Token Optimization

Run these checks on any Hermes installation to find hidden token burn. Order: highest impact first.

## 1. MCP Tool Bloat
```bash
hermes mcp list
```
Every enabled MCP server's tools get injected into every session's system prompt. 77 Google Drive tools = ~3K-5K wasted tokens. Disable unused servers:
```bash
hermes config set mcp_servers.<name>.enabled false
# Requires /new to take effect
```

## 2. Auxiliary Model Assignments
```bash
grep -A5 'auxiliary:' ~/.hermes/config.yaml | grep 'provider:'
```
All aux tasks should be `auto` (inherit main model) or use cheap models. **Never** point background/timed tasks (bg-review, kanban_decomposer) at premium models. The July 2026 $8 Kimi K3 disaster was caused by exactly this.

## 3. Background Processes
```bash
hermes config show | grep -A10 "kanban:" | grep "auto_decompose\|dispatch_interval"
```
- `auto_decompose: true` → every message triggers an LLM call. Set to `false`.
- `dispatch_interval_seconds: 60` → aggressive. Set to `300` or higher.

## 4. Retry Configuration
```bash
grep "api_max_retries" ~/.hermes/config.yaml
```
- 3 retries × failing API call = triple wasted tokens. Set to `1`.
- Directly contributed to the $8 disaster (bg-review retried on Kimi K3 at $3/M).

## 5. Compression Settings
```bash
hermes config show | grep -A5 "Compression"
```
- `threshold: 0.50` → starts compressing too late. Set to `0.30`.
- `target_ratio: 0.20` → not aggressive enough. Set to `0.10`.

## 6. Reasoning Effort
```bash
grep "reasoning_effort" ~/.hermes/config.yaml
```
- `xhigh` on expensive models ($3/M+) burns tokens fast. On cheap models ($0.44/M DeepSeek), impact is negligible (~$0.006/session). Match to model pricing.

## 7. Prompt Cache TTL
```bash
grep "cache_ttl\|response_cache_ttl" ~/.hermes/config.yaml
```
- `cache_ttl: 5m` → too short. Set to `30m`.
- `response_cache_ttl: 300` → too short. Set to `1800`.

## 8. Cron Jobs
```bash
hermes cron list
```
Every cron job fires the full agent loop on schedule. Verify each one is intentional.

## 9. OpenRouter Spending Limit
Go to openrouter.ai → Settings → set monthly cap. This is the safety net that catches runaway spend. Do this in the dashboard (not config.yaml).

## 10. Forensic Spend Tracing
When investigating a cost spike:
```bash
# API calls by session with token counts and cache ratios
grep "<session_id>" ~/.hermes/logs/agent.log | grep "API call"

# Hidden aux task activity (often the real culprit behind mystery spend)
grep "<session_id>" ~/.hermes/logs/agent.log | grep -E "bg-review|kanban_decomposer"

# Errors and retries (retries = multiplied spend)
grep "<session_id>" ~/.hermes/logs/agent.log | grep -E "failed|Retrying|402|ERROR"
```
Key fields: `model=`, `provider=`, `in=` (input tokens), `out=` (output tokens), `cache=` (hit ratio). Multiply uncached input tokens × model price to reconstruct cost. Most cost spikes are from background tasks, not main conversation turns.
