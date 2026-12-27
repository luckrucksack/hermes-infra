# Hermes Timeout Reference

All timeout settings in `~/.hermes/config.yaml` with their defaults and typical values.

## Agent Timeouts

| Key | Default | Typical | Controls |
|---|---|---|---|
| `agent.gateway_timeout` | 600 | 600–1800 | Overall session lifespan. Sessions killed after this many seconds. |
| `agent.clarify_timeout` | 600 | 300–1200 | **Dual purpose**: (a) how long the clarify tool waits for a user response, (b) cron agent idle timeout — how long a cron job waits for a model API response before being killed. |
| `agent.gateway_timeout_warning` | ~half of gateway_timeout | 300–900 | Warning threshold before session kill. |
| `agent.restart_drain_timeout` | 180 | 180 | Grace period before restart. |
| `agent.gateway_notify_interval` | 180 | 180 | Interval between progress notifications. |

## Terminal / Execution

| Key | Default | Typical | Controls |
|---|---|---|---|
| `terminal.timeout` | 180 | 180–600 | Max seconds for a terminal command. |
| `terminal.lifetime_seconds` | 300 | 300 | Terminal session lifetime. |
| `code_execution.timeout` | 300 | 300 | Max seconds for execute_code scripts. |

## Browser

| Key | Default | Typical | Controls |
|---|---|---|---|
| `browser.inactivity_timeout` | 120 | 120 | Browser session inactivity kill. |
| `browser.command_timeout` | 30 | 30 | Individual browser command timeout. |
| `browser.dialog_timeout_s` | 300 | 300 | Dialog response wait. |

## Delegation

| Key | Default | Typical | Controls |
|---|---|---|---|
| `delegation.child_timeout_seconds` | 0 | 0 (unlimited) | Subagent lifespan. 0 = no limit. |

## Auxiliary Models

| Key | Default | Typical |
|---|---|---|
| `auxiliary.vision.timeout` | 120 | 120 |
| `auxiliary.web_extract.timeout` | 360 | 360 |
| `auxiliary.curator.timeout` | 600 | 600 |
| `auxiliary.compression.timeout` | 120 | 120 |

## MCP Servers

| Key | Default | Typical |
|---|---|---|
| `mcp_servers.<name>.timeout` | 180 | 180–300 |
| `mcp_discovery_timeout` | 1.5 | 1.5 |

## Other

| Key | Default | Typical |
|---|---|---|
| `approvals.timeout` | 60 | 60 |
| `security.tirith_timeout` | 5 | 5 |
| `session_reset.idle_minutes` | 1440 | 1440 (24h) |

## The clarify_timeout Trick

`agent.clarify_timeout` is the single most important timeout for cron reliability. Despite its name ("clarify"), it controls how long a cron agent waits for ANY model API response — not just clarify questions. When a cron job fails with:

```
TimeoutError: Cron job idle for 937s (limit 600s)
```

The fix is increasing `clarify_timeout` — NOT `gateway_timeout`, not `terminal.timeout`. The limit in the error message matches the current `clarify_timeout` value, confirming the root cause.
