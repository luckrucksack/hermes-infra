---
name: hermes-memory-config
description: "TencentDB memory gateway setup, lifecycle, and diagnostics."
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [hermes, hermes, memory, config]
---

# Hermes Memory Configuration (TencentDB Gateway)

## When to Use

Use when setting up, diagnosing or reconnecting the TencentDB memory gateway.

Always-on rules for the TencentDB Agent Memory gateway: lifecycle, health,
embedding config, extraction provider/billing, and content edits. Topic depth
lives in `references/` index at the bottom.

## Operating Principles (verified SOTA, 2026-08-03)

Five rules; sources and provenance in `references/memory-landscape-2026-08.md`.

1. Provenance over deletion: prefer marking `superseded_by` in metadata
   over hard-deleting; but when the user says something is junk, hard-delete
   (records + vectors + FTS together).
2. Merge, don't pile: near-duplicate captures collapse into one canonical
   record with unique tails appended (no information loss) and
   `merged_from` in metadata.
3. Secrets never persist: redact API keys/tokens from L1 AND L0, then
   rebuild both FTS indexes (they hold their own text copies, see runbook).
4. Decay stale facts as retrieval policy: supersede outdated claims with
   reason + date; note: this gateway's search ignores metadata & priority, so
   for the main store superseding is provenance-only, the corrected fact must
   exist as its own record.
5. Re-embed after embedding repair: the gateway computes `needsReindex`
   but never runs it; after any embedding-config change, run
   `memory-store-tool reindex` (see Store Hygiene).

## Quick Verification

```bash
# Is the gateway running?
curl -s http://127.0.0.1:8420/health | python3 -m json.tool

# Key fields to check:
#   stores.embeddingService: true/false
#   stores.vectorStore: true/false
#   services.stateBackend: "connected"
```

## Gateway Process Management

The gateway runs as a Node.js process on port 8420.

```bash
# Find running gateway
lsof -i :8420 | grep LISTEN

# Kill all gateways on the port
kill -9 $(lsof -ti :8420)

# Verify port is clear
lsof -i :8420 | grep LISTEN || echo "Port clear"
```

Start the gateway:
```bash
export OPENROUTER_API_KEY="sk-or-..."
export TDAI_GATEWAY_CONFIG="$HOME/.memory-tencentdb/memory-tdai/tdai-gateway.yaml"
export TDAI_LLM_API_KEY="<key for extraction provider>"
export TDAI_LLM_BASE_URL="http://127.0.0.1:8430/v1"        # current: local llm-router failover chain
export TDAI_LLM_MODEL="openai/gpt-oss-120b"                  # see references/gateway-cost-tuning.md for provider selection

cd ~/.memory-tencentdb/node_modules/@tencentdb-agent-memory/memory-tencentdb && \
  ~/.memory-tencentdb/node_modules/.bin/tsx src/gateway/server.ts
```

Verify:
```bash
curl -s http://127.0.0.1:8420/health | python3 -m json.tool
# Expected: stores.embeddingService=true, stores.vectorStore=true, status="ok"
```

Normal operation is launchd-managed (`com.hermes.tencentdb-gateway`, KeepAlive);
env comes from `.env`, not the plist. Lifecycle, registration warnings, config
nesting, port conflicts and key masking:
`references/gateway-lifecycle-and-registration.md`.

## Embedding Configuration

Full provider research, config shape, Matryoshka pitfall, local server:
`references/embedding-provider-research.md`.

- Config must nest under `memory:` a top-level `embedding:` block is silently ignored.
- The gateway speaks OpenAI-compatible embeddings; `provider: local` is blocked at
  the config parser, use a remote or locally-hosted endpoint.
- Default: OpenRouter `nvidia/llama-nemotron-embed-vl-1b-v2:free` with
  `dimensions: 2048, sendDimensions: false` (the model ignores the field and outputs
  2048; a lower value stores 2048d vectors that N-dim queries can't match → FTS-only).
- Never assume the chat provider has embeddings: DeepSeek has none.
- After a change: restart, confirm `stores.embeddingService: true`, capture with a fresh
  `session_key`, and confirm search returns `strategy: "hybrid"`. Old records stay FTS-only
  by design.

### `strategy: fts` in a response means the embedding call produced no vector

The response cannot say why; the gateway's log can, so read it before touching config:

```bash
grep -E '\[hybrid-vec\] Embedding search failed|\[embed-failover\]' ~/.hermes/logs/tencentdb-gateway.error.log | tail -5
grep -c 'Skipping vec write' ~/.hermes/logs/tencentdb-gateway.log   # writes that lost their vector
~/.hermes/scripts/memory/memory-store-tool.ts coverage                     # exact holes per layer
```

- `HTTP 429 ... embed_content_free_tier_requests, limit: 1000` is quota, not config:
  1000 embedding requests per Google project per day, and this fleet runs about
  1900/day, so recall falls back to keyword-only late in most days. Nothing in the
  config is wrong when that line appears, and `strategy` is derived from the result
  sets, so a 429 shows up only as `fts`.
- The key-failover guard (`scripts/models/tencentdb-embed-failover.mjs`, loaded via
  `NODE_OPTIONS=--import` from `start-tencentdb-gateway.sh`) retries on
  `GEMINI_API_KEY_2` and writes a pid marker into `~/.hermes/run/embed-failover/`; no
  marker for the live pid means the guard silently failed to load. `canary` probe b
  checks this and reports the cause instead of "the embedding path did not run".
- A skipped vector write is permanent: 225 of 1741 L1 records and 944 of 7952 L0
  conversations carried no vector on 2026-12-24. `memory-store-tool.ts reindex`
  re-embeds them, but only once embeddings work again.
- `/health`'s `stores.vectorStore` is `!!getVectorStore()`: it reports that the object
  was constructed, so it reads true through a total quota outage. Never use it as the
  health signal for the embedding path.

## LLM Extraction Provider & Failover

### LLM failover router (live state 2026-11-10)

The gateway has NO native LLM failover (single llm block; the "fallback" in
config.ts is a data-directory migration, unrelated). Groq's 8k-TPM free tier
413'd extraction payloads >8k tokens and was dropped from the chain on
2026-11-06, so all extraction flows through **`~/.hermes/scripts/models/llm-router.py`**
(launchd `com.hermes.llm-router`, port 8430; wrapper `start-llm-router.sh`
sources `~/.hermes/.env`). The 4 env files' `*_LLM_BASE_URL` point at
`http://127.0.0.1:8430/v1`; model/key there are inert (router overrides).

chain order = failover order set ONLY in plist LLM_ROUTER_CHAIN (live 2026-11-10:
`openrouter:openrouter/free,deepseek:deepseek-flash`; Groq, Mistral and Gemini
were dropped 2026-11-06). ALWAYS read the live chain from router `/health`
never trust a list written in a doc, including this one. The per-provider slot
notes in `references/gateway-cost-tuning.md` are HISTORICAL: real findings if a
slot is ever re-added, not a description of what is live. Providers whose
`<NAME>_API_KEY` is absent from the env are skipped automatically, adding a key
lights the slot up with a router restart, nothing else moves.

Router logs one line per attempt to `~/.hermes/logs/llm-router.log`; its own
`/health` shows the active chain. Restart:
`launchctl kickstart -k gui/$(id -u)/com.hermes.llm-router`.

### Split-billing trap on provider switch

The TDAI memory gateway has TWO independent API consumers, each with its own config path:
1. Embeddings: `memory.embedding` in `tdai-gateway.yaml` (baseUrl, apiKey, model)
2. **LLM extraction** (L1/L2/L3): `TDAI_LLM_BASE_URL`, `TDAI_LLM_API_KEY`, `TDAI_LLM_MODEL` (and `MEMORY_TENCENTDB_LLM_*` duplicates) in `.env`

When switching Hermes from one provider to another (e.g., DeepSeek native → OpenRouter → Groq), the Hermes model/provider config changes the conversation path, **but NOT the TDAI extraction path**. The TDAI LLM env vars must be updated separately or extraction continues billing the old provider's key silently. This is the most common cause of "split billing" the main chat appears on the new provider, but memory background work keeps burning the old key.

**The TDAI LLM vars live in FOUR env files, and all four must change together** (verified 2026-10-25 while killing the last direct-DeepSeek calls):
1. `~/.hermes/.env` launchd default store (:8420)
2. `~/.hermes/profiles/ttrpg/.env` cloned at profile creation; independently stale
3. `~/.hermes/profiles/ssdi/.env` same
4. `~/hermes-webui/.env` the WebUI backend spawns profile gateways too and sources ONLY its own repo `.env`, NOT `~/.hermes/.env`; a webui-hosted ttrpg/ssdi session inherits stale provider env from here alone.

Miss any one file and that spawn path keeps billing the old key. Each set has six vars to flip: `TDAI_LLM_{BASE_URL,API_KEY,MODEL}` + `MEMORY_TENCENTDB_LLM_{BASE_URL,API_KEY,MODEL}`. The agent's `patch`/`write_file` cannot write any `.env` under a Hermes home: every home is a credential-store directory and `HOME_ENV_FILES=('.env','.op.env')` is in the deny list (`agent/file_safety.py`; message "Write denied: '<path>' is a protected system/credential file."). That deny is core and update-managed, with no approval override (unlike `~/.ssh/config` and the shell rc files). The CLI's own writer is a separate layer: `hermes_cli.config.save_env_value`, gated only by `env_write_refusal` (managed install, managed scope), can write a key such as `MEMORY_TENCENTDB_GATEWAY_PORT` on a non-managed install. Prefer a derivation over a per-profile literal either way: `hermes profile create` clones `.env` verbatim.

**Belt-and-suspenders:** add an explicit `llm:` block to every `tdai-gateway.yaml` precedence is env > yaml > built-in default, so it never beats a stale env, but it stops a spawner with wiped/cached env from falling back to the built-in OpenAI default. Payload + rationale: `references/profile-store-spawn-env.md`.

**Never trust the files, verify the RUNNING process env.** Long-lived parents
(launchd, WebUI, desktop app) cache the env they started with, so a freshly edited
`.env` does not reach an already-running process or its children. The straggler
sweep, restart order, and proof commands: `references/profile-store-spawn-env.md`.

## Cost & Tuning Levers (token burn)

The gateway bills LLM calls outside the main loop (extraction + embeddings). Verified knobs:

- **Extraction model:** `TDAI_LLM_MODEL` in `.env` current: `openai/gpt-oss-120b`, served by the local router (:8430) which picks the real provider from its live chain (`openrouter/free` → `deepseek-flash`). The model string is a label; the router decides who answers. Keep extraction on the cheapest permanently-free capable tier, never a premium model. Full provider selection: `references/gateway-cost-tuning.md`.
- **Extraction cadence (defaults):** L1 extraction every 5 turns, L2 persona synthesis every 50 new memories. Stretching L1 cadence (every 10 turns) cuts extraction calls ~half; L0 raw is always retained for exact recall, so freshness loss is bounded. Keep the persona cadence (narrative quality).
- **Recall caps:** retrieval is capped by item count + char budget; tighten the budget rather than lowering k to preserve precision.
- **Retrieval language: there is nothing to set on this store, and an earlier
  note here saying "set `en`" was wrong.** `memory.bm25.language` (default `zh`)
  is read only to build the encoder the **Tencent Cloud VectorDB** backend uses
  for its stored sparse vectors. The local `backend=sqlite` store never receives
  it: `factory.ts` builds the encoder, and only `tcvdb.ts` consumes it, so on
  this machine the key is inert (verified 2026-12-24 by grepping every
  `bm25Encoder` use in the package, and by the gateway log reading
  `Store created: backend=sqlite`). The local keyword half is SQLite FTS5's own
  `bm25()` over `unicode61` tokens of jieba-pre-segmented text, and jieba's
  `cutForSearch` passes English through intact, so English recall is not
  degraded by it. Check the backend before touching this key: on `tcvdb` a
  switch to `en` also needs every stored sparse vector re-encoded (they are
  built at upsert).
- **L0 retention:** `capture.l0l1RetentionDays` disk, not tokens; leave 0 unless disk matters.
- **Embeddings:** free-tier OpenRouter models (`nvidia/llama-nemotron-embed-vl-1b-v2:free`) or the local server: see Embedding Configuration.

Full detail + 2026-08 price-hike context: `references/gateway-cost-tuning.md`.

## Pitfalls (quick rules)

- **"Provider configured but not installed" at startup** = missing per-home registration symlink, not an outage; re-link for every home, never inside the hermes-agent checkout.
- **Config nesting:** `memory.embedding`, never top-level. **EADDRINUSE after full init:** kill the old process first. **Key masking:** use `${ENV_VAR}` expansion.
- Dormant profile port is normal: every profile gateway spawns on demand, so between uses its port refuses connections; never report it as breakage.
- **Profile spawn env** is the parent's, not the profile's: a missing key means silent zero vectors; diagnose with `memory-store-tool coverage`, fix per `references/profile-store-spawn-env.md`.
- **Offload ingest needs the Gateway bearer token; a missing one is a 401, not an empty result.** The Gateway enforces `server.apiKey` (`tdai-gateway.yaml`), and `_resolve_gateway_api_key()` reads only `os.environ`, which the supervisor exports into the agent it starts. A standalone script, or a shell someone types a command into, has no token: `POST /v2/offload/ingest` answers 401, `grep` finds no session id in `~/.hermes/logs/tencentdb-gateway.log` (the body is never parsed, so nothing session-scoped is logged), and `offload/<session>/` holds `ledger.jsonl` with no `refs/`. Resolve the token from `~/.hermes/.env` as well, and report a refusal as `cannot check` with the HTTP status, never as a failed result. At runtime this is not silent: `on_pre_compress` wraps the ingest in `except Exception` and logs `memory-tencentdb pre-compress digest skipped: <err>` at warning, and the ledger in the summary is written locally regardless, so a 401 costs the digest index and never the recovery guarantee.
- **The L1 digest is debounced ~30s after the ingest, not synchronous.** The ref appears on `[local-timer] Timer fired: offload-l1:default:<session>` roughly 30s after `pending.jsonl` is appended, writing `offload/<session>/refs/<id>.md` then `entries.jsonl`. A check that waits under ~35s reports a false negative. The context ledger itself is written locally into the summary and needs no Gateway.

Details and transcripts: `references/gateway-lifecycle-and-registration.md`,
`references/profile-store-spawn-env.md`, `references/gateway-log-patterns.md`.

## Store Hygiene & Re-embed

**Runbook:** `references/hygiene-runbook-2026-08.md` the full maintenance
procedure proven on the main store: FTS5 keeps its own text copies (rebuild
both indexes after ANY direct content edit or secrets leak through search),
secrets must be scrubbed from L1 AND L0, supersede markers are provenance-only
in the gateway (search ranks by distance/bm25, ignores metadata & priority),
`needsReindex` is computed but never consumed (manual re-embed required),
WAL-safe backups via `.backup`, and vec0-query gotchas.

**Tool:** `~/.hermes/scripts/memory/memory-store-tool.ts` `coverage`, `verify`, `delete-orphans`, `reindex`, `semantic-test <query>`, `purge-junk`; `MEMORY_STORE_DB=<path>/vectors.db` targets a profile store. Full command detail: `references/hygiene-runbook-2026-08.md`.

## Content-Level Edits (v2 Admin API)

For deletes, scene-block rewrites, and persona edits, use the v2 admin router,
it maintains vectors.db consistently (deletes remove vectors; writes re-embed and
refresh the scene index). Auth: `Authorization: Bearer <TDAI_...EY>` +
`x-tdai-service-id` (any non-empty value in standalone mode, the value is ignored,
only presence is checked).

Key facts that bite:
- `POST /v2/conversation/delete` removes L0 + vectors but does **NOT** scrub the append-only `conversations/<date>.jsonl` mirrors: rewrite those files manually.
- `POST /v2/scenario/write` needs an existing path (no upsert) and content WITHOUT the `-----META-START-----` block; the handler rebuilds META preserving `created`/`heat` (pass `summary` to update it).
- `POST /v2/core/write` strips the Scene Navigation footer server-side: send the persona body without it.
- Multi-profile: the plugin derives each profile's store and port from the profile itself (`default` keeps `~/.memory-tencentdb/memory-tdai` on 8420; a named profile gets `<root>/<profile>-memory` and the next free port from 8430, recorded in `<store>/.gateway-port`). A port another profile already holds in its record or declares in its `.env` is refused, so a profile cloned from another cannot inherit its way into that profile's memories. `MEMORY_TENCENTDB_GATEWAY_PORT` still wins when it is free. The gateway binds on `TDAI_GATEWAY_PORT` and stores on `TDAI_DATA_DIR` (both in `config.ts`), and the plugin's supervisor exports both, so those beat any config file or launch-command shell. A stopped gateway is dormant and its cron never fires (empty `profiles/<name>/cron/executions.db`).
- **A dormant port is NOT a fault: never report it as breakage.** Verify by exercising the profile, not by probing its port from another session.

Full endpoint + payload reference, purge workflow, dormant-port rule, and the
direct-SQLite metadata fallback for odd `atomic/query` shapes:
`references/v2-admin-api.md`.

## Background-review memory staging: DISABLED (2026-11-01)

`auxiliary.background_review.enabled=false`. The fork made user-visible "Recap review
request" sessions plus approval asks; it is redundant because consolidation happens attended.

- Re-enable: `hermes config set auxiliary.background_review.enabled true`
- **If re-enabled:** staged batches land in `~/.hermes/pending/memory/`
  (`tools.write_approval`, record id). Resolve attended, apply via the `memory` tool, or
  discard via `write_approval.discard_pending`.
- The fork's delete gate is unconditional by design: **never patch it**.

## Maintenance: two layers, and the write-time one carries most of it

The gateway's L0→L1→L2→L3 pipeline extracts structured memories from
conversation and it **does** maintain them at capture: `enableDedup: true` runs a
batch conflict check on every extraction, recalling the nearest existing records
(`conflictRecallTopK`, default 5) and asking one LLM call for a decision per new
memory (store / update / merge / skip). An earlier version of this note called
that "write-time dedup only" and implied a gap. Measured 2026-12-24, it is the
primary layer and it works, not a stopgap.

- Measured across the gateway log (8 batches, 23 memories judged): 14 merges, 4
  skips, 5 stores. **78% of what it judged was a duplicate**, so the call earns
  its keep rather than spinning.
- Cost, all in the background (`mode=async-bg`, never on the turn path):
  6.5-36 s per batch (median 19 s), 2.5-5.7k input and up to 1k output tokens,
  about 11 s of LLM time per hour of running. Negligible.
- Candidate recall has **no similarity floor**: the store returns the top-K
  nearest whatever their distance, so the "no candidates, store all" fast path
  has never fired and the judgment runs on every batch. A floor would skip only
  the batches where nothing is close, measured at 2 of 8 (25%), and it needs a
  patch to a vendor package that the Sunday `npm update` rewrites. Not worth it.
- The retrospective layer is the `memory-dream` pass (merge, supersede,
  contradiction scan). The gateway's own `memoryCleanup` timer is
  **deletion**-based (retention on L0/L1 shards, off unless `capture.retentionDays`
  is set), so leaving it off is correct: it prunes history, it does not
  consolidate.

### Temporal facts: evaluated, parked (2026-08)

The gateway has NO bi-temporal modeling (no valid_from/valid_to, no
fact-invalidity windows, no automatic supersession). Graphiti would add
that but is intentionally NOT installed, the user's preference evolution
is append-only and state facts live in ARCHITECTURE.md. Revisit only if
campaign timeline queries become real: `references/temporal-facts-graphiti.md`.

### Working style (user)

Before proposing any new automation for this stack, state the before/after
, is there a real problem, and what changes?, and prefer a small change
to existing scripts over new machinery (new cron/service/tool). The user
pushed back on a nag-watcher with "keep it efficient and modern"; the
accepted fix was ~5 lines of age-carrying data, not a new watcher.

## Schema & Diagnostics

`metadata_json` (FTS-indexed tags) and `priority` (hot/cold tiering) are the two
no-migration hooks in `vectors.db`; `sqlite3 ... ".schema l1_records"` inspects it.
The data dir should hold `conversations/ records/ scene_blocks/ vectors.db`.
Schema details and diagnostic commands: `references/schema-and-diagnostics.md`.

## References

- `references/embedding-provider-research.md` provider research, DeepSeek dead end, three-layer lock, yaml shape, local server.
- `references/gateway-cost-tuning.md` cost event, env inventory, cadence, extraction provider selection, historical router slot notes.
- `references/gateway-lifecycle-and-registration.md` launchd, registration symlink warning, config nesting, port conflicts, key masking.
- `references/profile-store-spawn-env.md` profile gateway spawn env, silent zero vectors, split-billing process verification.
- `references/hygiene-runbook-2026-08.md` FTS rebuild, secret scrub, reindex, backups, vec0 queries, junk/session purges.
- `references/v2-admin-api.md` v2 endpoints, purge workflow, multi-profile dormancy, SQLite metadata fallback.
- `references/version-and-update-verification.md` npm/tarball version checks, in-place update, 1.0.x findings and verdicts.
- `references/schema-and-diagnostics.md` schema hooks and diagnostic commands.
- `references/gateway-log-patterns.md` correct vs broken startup/search log lines.
- `references/temporal-facts-graphiti.md` bi-temporal gap and Graphiti decision.
- `references/memory-landscape-2026-08.md` Hy-Memory / v2.0 / agentmemory landscape assessment.
