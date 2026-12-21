# Gateway Lifecycle, Registration, and Operational Pitfalls

## Gateway lifecycle: launchd-managed (verified 2026-08)

The gateways run under launchd — `~/Library/LaunchAgents/com.hermes.tencentdb-gateway.plist`
(KeepAlive restarts on crash) → wrapper `~/.hermes/scripts/start-tencentdb-gateway.sh`,
which sources `~/.hermes/.env` (or the profile's `.env`) and execs
`npx tsx src/gateway/server.ts` from the plugin dir. Env comes from `.env`, NOT the
plist — edit `.env` and `launchctl kickstart -k gui/$(id -u)/com.hermes.tencentdb-gateway`
to apply. Gotcha: `TDAI_GATEWAY_CONFIG` in `.env` may contain a literal unexpanded
`$HOME` — expand it when reading the config path. A manually started gateway bypasses
launchd: after a manual kill/restart the new process is standalone and won't survive
reboot.

## Startup warning "Memory provider 'memory_tencentdb' is configured but not installed"

This is NOT a gateway outage. It is agent-init finding `find_provider_dir('memory_tencentdb')`
empty — the per-home registration symlink at `$HERMES_HOME/plugins/memory_tencentdb` is missing.
The gateway itself stays healthy (`curl :8420/health` still `ok`; launchd runs it independently
of agent-side registration). Diagnose by resolving the provider, and fix by re-linking the symlink
for EVERY active home (default + each profile: `ln -sfn <pkg>/hermes-plugin/memory/memory_tencentdb
$HERMES_HOME/plugins/memory_tencentdb`, creating `plugins/` first). Never re-place it inside the
hermes-agent checkout — that is the bug.

## Config nesting

The gateway config parser reads `memory.embedding`, NOT top-level `embedding`.
A top-level `embedding:` block is silently ignored. Always verify with the health
endpoint after restart.

## Check existing config before diagnosing

The gateway may already have a `tdai-gateway.yaml` with valid embedding configuration
from a prior session. Check both the config file AND the runtime health before
recommending a full reconfiguration:

```bash
cat ~/.memory-tencentdb/memory-tdai/tdai-gateway.yaml  # may already be correct
curl -s http://127.0.0.1:8420/health | python3 -c "import json,sys; d=json.load(sys.stdin); print('embedding:', d['stores']['embeddingService'])"  # runtime truth
```

## Port conflicts on restart

The gateway does all initialization BEFORE binding to the port. If a prior
instance still holds the port, the new instance will fully initialize then crash
with `EADDRINUSE`. Always `kill -9` the old process first.

## OpenRouter key masking

Hermes masks API keys in terminal output. If you need to pass a key to a config
file, use `${ENV_VAR}` expansion — the gateway inherits the parent process's
environment, which includes the key.
