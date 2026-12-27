# Hermes Cron Timeout: clarify_timeout double duty

## The discovery

`agent.clarify_timeout` controls TWO things:
1. How long the `clarify` tool waits for a user response (its named purpose)
2. How long a cron job agent waits for a model API response before being killed (undocumented)

## Recognizing the failure

When a cron job fails with:
```
TimeoutError: Cron job '...' idle for 937s (limit 600s) — last activity: waiting for non-streaming API response
```

The number after "limit" matches `agent.clarify_timeout`. The script itself ran fine — the agent's model API call to process/summarize results timed out.

## Fix

```bash
hermes config set agent.clarify_timeout 1200
```

This gives slow providers (DeepSeek, etc.) 20 minutes to respond.

## Trade-off

Normal-session clarify prompts also inherit this timeout — the agent will wait 20 min for a user response. Harmless (session just sits idle), but worth knowing.

## Related settings — not the same thing

- `agent.gateway_timeout` — overall session lifespan ceiling, not per-call idle
- `terminal.timeout` — per-terminal-command timeout (default 180s)
- `auxiliary.curator.timeout` — curator background task timeout (600s), unrelated
- The background-systems reference mentions "3-minute hard interrupt per run" for cron — this appears outdated; actual behavior uses `clarify_timeout`

## Verification

```bash
hermes cron run <job_id>
```
Or wait for the next scheduled tick.
