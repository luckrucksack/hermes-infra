# Gateway Env Propagation: Profile Spawns and Split-Billing Verification

## Profile stores: the spawn env is the parent's, not the profile's (verified 2026-09-25)

Only the DEFAULT store is launchd-supervised. A profile store (every named profile has
one: `<root>/<profile>-memory`, with its port in that store's `.gateway-port` record,
the default's being `<root>/memory-tdai` on 8420) is spawned ON DEMAND by the plugin's
`GatewaySupervisor`, which does
`env = os.environ.copy()` it passes the *Hermes process's* environment and adds only
port/host. It does NOT read the profile `.env`.

Consequence, and it fails **silently**: if the parent lacks `OPENROUTER_API_KEY`, the
config's `apiKey: ***` resolves empty, the store starts with
`stores.embeddingService: false`, and **every memory write lands as a zero vector**,
L1/L0 rows exist, recall is keyword-only, `/health` still reports `status: ok`. A store
can run this way for weeks without anyone noticing.

Diagnose with the store tool (read-only), never trust health alone:

```bash
MEMORY_STORE_DB=~/.memory-tencentdb/<profile>-memory/vectors.db \
  ~/.memory-tencentdb/node_modules/.bin/tsx ~/.hermes/scripts/memory/memory-store-tool.ts coverage
# L1: records=23 vectors=0   → embedding never worked in this store
```

Fix, the spawn command must be self-sufficient (all three parts):

1. Per-store config at `<store>/tdai-gateway.yaml` the config lookup falls back to the
   *default* data dir, so a missing file silently borrows the default store's config.
2. Absolute `TDAI_GATEWAY_CONFIG` in the profile `.env` (never a literal `$HOME`).
3. `MEMORY_TENCENTDB_GATEWAY_CMD` must be **quote-free**: the supervisor spawns it via
   `shlex.split()`, so a nested `sh -c '…'` form dies with `Failed to start … No closing quotation`
   the moment any env parser nibbles the trailing quote (observed 2026-09-29: one eaten quote kept
   a store dead through a full day of troubleshooting, and the error is easy to misread as a
   shell bug). Use a launcher script instead, the value is `<script> <profile>`, no quotes at all:
   `MEMORY_TENCENTDB_GATEWAY_CMD=/Users/<u>/.hermes/scripts/memory/memory-gateway-launch.sh <profile>`
   (script does `set -a; . $HOME/.hermes/profiles/$1/.env; set +a; export PATH="$HOME/.hermes/node/bin:$PATH"; cd <pkg>; exec npx tsx src/gateway/server.ts`).
   `set -a` is load-bearing, without it the sourced vars aren't exported and the store still starts blind.
   Verify the value parses: `python3 -c "import shlex; print(shlex.split('<value>'))"` must return clean tokens.

Prove the env path from a stripped environment (no secrets in the calling shell):

```bash
env -i HOME="$HOME" PATH=/usr/bin:/bin sh -c 'set -a; . <profile>/.env; set +a; echo ${#OPENROUTER_API_KEY}'
```

Then restart the store and re-embed: `memory-store-tool reindex` (expect `L1: n/n`), and
confirm live search reports `strategy: hybrid` not `fts`.

## Never trust the files: verify the RUNNING process env

Long-lived parents (launchd jobs, WebUI, desktop app) cache the env they started with;
a freshly edited `.env` does not flow into an already-running process or its children.
After editing all four files:

```bash
# Prove the live gateway actually has the new provider
ps eww <gwpid> | tr ' ' '\n' | grep -E '^TDAI_LLM_(BASE_URL|MODEL)='
# Sweep every process for stragglers on the old provider
for pid in $(ps aux | grep -v grep | awk '{print $2}'); do
  ps eww $pid 2>/dev/null | tr ' ' '\n' | grep -q '^TDAI_LLM_BASE_URL=.*<old-provider>' && echo "STALE: $pid $(ps -o command= -p $pid | cut -c1-60)"
done
```

Expected acceptable stragglers: processes that carry the var but never consume it
(searxng, browsers, cua-driver inheriting the env at launch), they are inert, leave
them. Processes that SPAWN children with it (launchd gateway, WebUI backend, Hermes
Desktop) must be restarted: `launchctl kickstart -k gui/$(id -u)/com.hermes.tencentdb-gateway`,
kill the WebUI backend via its launchd label, relaunch the desktop app **from a shell with
the stale vars unset** (`unset TDAI_LLM_*` first: `open` launders the caller's exported env
into the relaunched app).

Verify what actually runs:

```bash
grep -E '^(TDAI_LLM_|MEMORY_TENCENTDB_LLM_)' ~/.hermes/.env
curl -s http://127.0.0.1:8420/health | python3 -c "import json,sys;d=json.load(sys.stdin);print('embedding:',d['stores']['embeddingService'])"
# Gateway logs prove the extraction model: grep 'run() start.*model=' in the store's stdout log
tail -5 ~/.hermes/logs/memory_tencentdb/gateway.stdout.log | grep 'run() start'
```

Profile stores (ttrpg :8421, ssdi :8422) must be killed individually, they restart
on-demand with the updated parent env. Note: orphaned gateway trees survive their parent's
death (PPID → 1) still holding the port; kill by port (`lsof -ti :8421`) not just by PID.

## Belt-and-suspenders: explicit `llm:` block in every tdai-gateway.yaml

Add an explicit `llm:` block to every `tdai-gateway.yaml` (per store: `memory-tdai/`,
`ttrpg-memory/`, `ssdi-memory/`):

```yaml
llm:
  baseUrl: http://127.0.0.1:8430/v1  # the local router; or any OpenAI-compatible endpoint (openrouter.ai/api/v1, etc.)
  apiKey: ***>
  model: <provider/model>
```

Config precedence in `src/gateway/config.ts` is env var > yaml > built-in default, so
the yaml never wins over a stale env, but it stops a spawner with wiped/cached env
from silently falling back to the built-in OpenAI default.
