# Cron Debugging Reference

Detailed error patterns and diagnostic commands for Hermes cron job failures.

## Error Pattern: "idle for Xs (limit Ys)"

```
TimeoutError: Cron job '<name>' idle for 937s (limit 600s) — 
last activity: waiting for non-streaming API response
```

**Meaning:** The cron agent ran the tools successfully (terminal, etc.), then tried to get a model response to summarize/report, and the model API didn't respond within the idle timeout. The script/tools usually executed correctly — it's the agent's final model call that died.

**Root cause:** `agent.clarify_timeout` is set too low for the model provider's response time. The limit value (600s in the example) matches `clarify_timeout`.

**Fix:**
```bash
hermes config set agent.clarify_timeout 1200
```

**Verify:**
```bash
# Trigger cron immediately, don't wait for schedule
cronjob(action='run', job_id='<job_id>')

# Then check output
cat ~/.hermes/cron/output/<job_id>/<latest>.md
```

## Error Pattern: "provider timeout" + empty fallback

```
Cron '<name>' failed: provider timeout. 
Fallback chain was exhausted or unavailable.
```

**Meaning:** The model API timed out AND no fallback provider is configured (`fallback_providers: []`).

**Fix:**
```bash
# Add fallback via OpenRouter
hermes config set fallback_providers '[{"provider":"openrouter","model":"tencent/hy3:free"}]'

# Verify
hermes config get fallback_providers
```

**Verify the fallback works:**
```bash
hermes provider list
```
The fallback provider must have credentials. If `provider list` doesn't show it, the fallback will silently fail.

## Error Pattern: "delivery error"

```
delivery error: Discord send failed: [Errno 54] Connection reset by peer
```

**Meaning:** The cron job ran successfully and produced output, but the delivery to Discord/Telegram/etc. failed. The job itself is fine — it's a platform connectivity issue.

**Fix:** Usually transient. If persistent, check the platform's gateway connection.

## Diagnostic Commands

```bash
# List all cron jobs
cronjob(action='list')

# Read latest cron output
ls -lt ~/.hermes/cron/output/<job_id>/ | head -5
cat ~/.hermes/cron/output/<job_id>/<latest_file>

# Check current timeout values
hermes config get agent.clarify_timeout
hermes config get agent.gateway_timeout

# Check fallback chain
hermes config get fallback_providers

# Run a job manually
cronjob(action='run', job_id='<job_id>')
```

## Common Pitfalls

1. **Assuming the script failed.** The cron output file often shows a successful script run — check it first. The failure is usually in the agent's post-script model call.

2. **Confusing timeouts.** `gateway_timeout` (session kill) ≠ `clarify_timeout` (idle kill) ≠ `terminal.timeout` (command kill). The error message's "limit" value tells you which one fired.

3. **Not verifying.** Changing a timeout without manually triggering the cron means you won't know if the fix worked until the next scheduled run — which could be 24 hours away.

4. **Silent fallback failure.** A fallback provider with no credentials fails silently — neither the primary nor the fallback works. Always verify with `hermes provider list`.
