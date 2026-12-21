# Embedding health

Recall is hybrid: FTS5 keyword + a vector leg. When the vector leg dies, search
still works — it just quietly stops understanding paraphrases. That happened for
19 days (2026-11-16 → 2026-12-05) and nothing said so. This file is what makes it
say so.

```
python3 ~/.hermes/skills/memory-dream/scripts/embedding_probe.py   # exit 1 = dead
```

## Current configuration (migrated 2026-12-05)

```
provider   gemini (Google, OpenAI-compatible /v1beta/openai/embeddings)
model      gemini-embedding-001, 2048 dims via Matryoshka truncation
key        GEMINI_API_KEY from ~/.hermes/.env, written into tdai-gateway.yaml
fallback   GEMINI_API_KEY_2 (a second Google Cloud project) — see Key rotation
config     ~/.memory-tencentdb/memory-tdai/tdai-gateway.yaml -> memory.embedding
backup     same dir, tdai-gateway.yaml.bak-<stamp>
L1         644/644 vectors (100%) — the recall path, fully migrated
L0         82/3,609 (2%) — raw conversation search, backfill throttled (below)
```

`dimensions` is not cosmetic: the gateway sends `dimensions: 2048` in the request
body. Omit it and Google answers 3072 dims for the same model, which the store
cannot use. Measured 2026-12-08: same key, same model, `200 / 2048` with the
field, `200 / 3072` without it.


Measured after the migration: `/search/memories` answers `strategy: hybrid`,
recall@5 96.2% (was 90.6% keyword-only).

## What the check watches

1. **`strategy` on `/search/memories`** — `hybrid` means the query embedding call
   worked; `fts` means the vector leg was skipped or failed.
2. **The newest L1 record has a vector** — catches "queries embed but new writes
   never do". A record under 15 minutes old gets grace for the in-flight write.

Both must pass for `verdict: live`. Semantic hit rate is printed as *quality*,
not liveness — a live-but-mediocre embedder must not fail the check, or the check
gets ignored. A 429 is reported as quota contention, not death.

## What broke, and what it cost to learn

- OpenRouter removed every embedding model from its catalog. The configured
  `nvidia/llama-nemotron-embed-vl-1b-v2:free` began returning
  `HTTP 404 No endpoints found`, while `/health` kept reporting
  `embeddingService: true`. **`/health` reports configuration, not function.**
- The sidecar logs the failure at DEBUG and writes the record anyway
  (`will write metadata only`), so nothing surfaces.
- Vectors from a dead model are not stale-but-usable: a new model produces a
  different space, so `l1_vec`/`l0_vec` must be rebuilt, not appended. The
  sidecar drops them itself when `memory.embedding` changes — **nothing in the
  package calls `reindexAll`**, so they stay empty until `reembed.py` runs.

## Free-tier reality (measured 2026-12-05, twice)

Google counts **each input text as one request**, not each HTTP call, and the
counter is per model and per day:

- `gemini-embedding-001`: **1,000 requests/day**.
- `gemini-embedding-2`: **100 requests/day** — a newer model is not a bigger
  bucket. A 100-text call returns `429 ... embed_content_free_tier_requests,
  limit: 100`, while a 5-text call succeeds immediately before it. That pair of
  results is the proof the counter is per text.
- Resets at **midnight Pacific**, not UTC; the 429 body says
  `Please retry in 21h51m43s`. Two models on one key are two buckets but two
  vector spaces — never split one layer across them.
- Daily query load (a few hundred) fits. The ~4,300-row backfill does not: at
  ~850 usable requests a night it takes about five nights.

`reembed.py` spends the budget deliberately instead of discovering the cap:

- `--daily-cap` (default: the configured model's free-tier number; `0` =
  unlimited), `--reserve` (default 150, held for live queries), `--budget N`
  (hard cap for this run).
- A spent day exits **5** with the reset time. A daily 429 is raised as
  `QuotaExhausted` and stops the run in ~1 s — the old behaviour slept and
  retried, which is what turned every attempt into an hours-long 429 loop.
- Spend is ledgered in `~/.memory-tencentdb/memory-tdai/.embed_spend.json`,
  keyed by Pacific date, so back-to-back runs add up rather than each assuming
  a fresh day.


## Key rotation: two projects, one model (2026-12-08)

The daily quota is **per Google Cloud project**, per model, per day — the 429 body
names it: `embed_content_free_tier_requests, limit: 1000, model:
gemini-embedding-1.0`. A second key minted in the *same* project shares the
exhausted bucket and buys nothing; a key in a *second* project gets its own 1,000.

Wiring, all outside the package:

```
key        GEMINI_API_KEY_2 in ~/.hermes/.env (mode 600, next to GEMINI_API_KEY)
failover   ~/.hermes/scripts/tencentdb-embed-failover.mjs
           global fetch preload: on HTTP 429 from .../embeddings, retry the same
           request once with key 2. 400/403 are passed through untouched so a bad
           key still fails loudly instead of being papered over.
launcher   ~/.hermes/scripts/start-tencentdb-gateway.sh sets
           NODE_OPTIONS=--import file://<failover> (skipped if the file is absent)
```

There are **two** things that start this gateway, and both must go through that
one launcher — a second start path is how the guard silently disappears:

```
launchd    com.hermes.tencentdb-gateway -> /bin/bash start-tencentdb-gateway.sh
plugin     Hermes memory plugin supervisor -> MEMORY_TENCENTDB_GATEWAY_CMD,
           which now runs the same launcher instead of its own npx line
```

The preload logs `[embed-failover] active pid=<pid>` once per boot, and writes
`~/.hermes/run/embed-failover/<pid>.json` for the same reason. The marker is the
one the probe trusts, because the stderr line lands in `tencentdb-gateway.error.log`
only when launchd started the process — a plugin-spawned gateway pipes stderr into
Hermes's own log. `embedding_probe.py` compares the marker (or the log line) against
whatever is listening on the gateway port: key 2 configured but neither present
means **DEGRADED** (exit 1), not `live`. Dead-pid markers are pruned on each probe run.

Two traps, both already paid for:
- `NODE_OPTIONS` is an environment variable, so it never appears in a cmdline and
  `ps` on the `npm exec` / `npx` wrapper proves nothing. Check the **node** pid
  that owns the listening socket (`lsof -nP -iTCP:8420 -sTCP:LISTEN -t`).
- `--import` runs in every node process in the chain (npx, tsx, server), so one
  boot writes three markers. Killing the wrapper does not kill the server: a
  `kill` on the `sh`/`npx` parent leaves an orphan node holding :8420 and launchd
  then exits 1 on `EADDRINUSE`. Kill the listening node first, then kickstart.



Nothing under `node_modules` is edited, so `npm install` / a package upgrade
cannot undo it, and the vendor's own retry/backoff and keyword fallback are
unchanged when both keys are spent.

Diagnose an outage in one step:

```
grep '\[embed-failover\]' ~/.hermes/logs/tencentdb-gateway.error.log | tail
```

`primary key HTTP 429 — retrying once with GEMINI_API_KEY_2` followed by
`fallback key result: HTTP 200` means the primary project is spent and recall is
healthy on the second. Two 429s in a row means both projects are spent: recall is
keyword-only until midnight Pacific, and nothing is broken.

After changing either key: `launchctl kickstart -k gui/$(id -u)/com.hermes.tencentdb-gateway`
(the wrapper sources `.env` on every start, so no plist edit is needed).

Proven 2026-12-08, on a live outage (primary project already at its cap): a
`/search/memories` call with a proxy that 429s the primary logged
`429 → key 2 → Google 200 dims=2048` and returned `strategy: hybrid`. Before the
wiring, the same gateway had logged 741 `strategy=fts` answers.

## Recovering from a dead embedder

1. Confirm the model still exists: `POST {baseUrl}/embeddings` with one string.
   A 404 means the model is gone; a 429 means quota, not death.
2. Point `memory.embedding` at a live model, `dimensions` matching the store
   (2048), `sendDimensions: true` when truncation is supported. Back the YAML up.
3. Restart the sidecar — it drops the vector tables on a config change.
4. `python3 scripts/reembed.py` (L1 first; L0 as quota allows).
5. `embedding_probe.py` must print `verdict: live`, then `memory_eval.py` and
   compare with `references/eval-baseline.md`.

## Package status (asked 2026-12-05: has Tencent moved on?)

Installed `@tencentdb-agent-memory/memory-tencentdb` **1.0.2**; npm `latest` is
**1.0.3** (2026-09-22). Releases ran every 1–3 weeks from 0.3.x through 1.0.3,
then stopped ~2.5 months ago. Not abandoned, not cutting edge; no successor
package under that scope. The embedder break was an upstream *catalog* change,
not a version issue — upgrading would not have prevented it.
