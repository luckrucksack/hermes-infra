# Version & Update Verification

When asked "did we update TencentDB Agent Memory?" or "what's new in
the beta?", verify against npm + the installed tree — never answer
from memory (versions drift).

## Installed vs published

```bash
# Installed version (package lives under ~/.memory-tencentdb, NOT ~/.hermes/plugins)
node -e "console.log(require(process.env.HOME + '/.memory-tencentdb/node_modules/@tencentdb-agent-memory/memory-tencentdb/package.json').version)"

# Latest published + dist-tags
npm view @tencentdb-agent-memory/memory-tencentdb version
npm view @tencentdb-agent-memory/memory-tencentdb dist-tags

# Publish timeline (proves ordering: beta before stable = likely same code)
npm view @tencentdb-agent-memory/memory-tencentdb time --json
```

## Beta-vs-stable delta — ground truth via tarball diff

Beats changelog guessing and GitHub archaeology; the changelog often only
documents the final release.

```bash
cd /tmp && mkdir -p tdai-diff/{beta,final}
npm pack @tencentdb-agent-memory/memory-tencentdb@<beta-version> --silent
npm pack @tencentdb-agent-memory/memory-tencentdb@<stable> --silent
tar xzf *-<beta>.tgz -C beta && tar xzf *-<stable>.tgz -C final
diff -rq beta/package final/package   # then diff the differing files
```

## Applying an update in place (verified)

```bash
cd ~/.memory-tencentdb && npm install @tencentdb-agent-memory/memory-tencentdb@<version>
launchctl kickstart -k gui/$(id -u)/com.hermes.tencentdb-gateway   # restart the runtime
curl -s http://127.0.0.1:8420/health   # status ok + embeddingService/vectorStore true
```

The Hermes plugin is a SYMLINK into the npm package (`<pkg>/hermes-plugin/memory/memory_tencentdb`),
so one `npm install` moves BOTH the plugin and the gateway — there is no second copy to keep in
step. Registration lives PER HOME at `$HERMES_HOME/plugins/memory_tencentdb` → the npm provider
dir (default home, plus `~/.hermes/profiles/{ttrpg,case-support}/plugins/memory_tencentdb`) — deliberately
NOT inside the `~/.hermes/hermes-agent` checkout, whose update/`git` operations silently prune
untracked files (this is what broke it once: the provider vanished from the bundled
`plugins/memory/` dir and nothing showed it until the startup warning). Verify all homes with
`provider_present('memory_tencentdb', home)` via `~/.hermes/hermes-agent/venv/bin/python3`. Answer
"what's new?" from a tarball diff of the two versions, not the CHANGELOG (it
ships in Chinese and documents only the final release); `npm view <pkg> version`
is what "latest" even means.

## Findings worth knowing (2026-08 verification)

- **1.0.1-beta.2 ≡ 1.0.1**: byte-identical except the `version` string
  in package.json. Beta promoted to stable 77 minutes later, no code
  changes. "What's on the beta that's not on stable?" → nothing.
- **One repo, two product lines (verified 2026-12-19).**
  `TencentCloud/TencentDB-Agent-Memory` publishes BOTH: the npm plugin this
  stack runs (`@tencentdb-agent-memory/memory-tencentdb`, 1.0.x, standalone
  gateway + sqlite, tag `v1.0.3`) and the team/server edition (`v2.0.x`, Docker
  `memory-core` + `memory-hub` + `proxy` + panel, default branch
  `feat/server_team`). A GitHub release date therefore says nothing about
  whether our package moved: read the release's tag line first. The v2 HTTP API
  inside 1.0.0 is unrelated to the v2.0.x product line.
- 1.0.1 (Jul 2026) contains two fixes: L2 scene-extraction timer
  routing (#227) and cos-nodejs-sdk-v5 → 3.0.0 (security).

## Verifying the live gateway (proven 2026-12-19)

- `/health` is open; every other route needs the `Authorization: Bearer $TDAI_GATEWAY_API_KEY`
  header (key in `~/.hermes/.env`), else it answers
  `{"error":"Unauthorized: missing Bearer token"}`. Read the key into a shell
  variable, never echo it.
- Fresh capture: `POST /capture {user_content, assistant_content, session_key}`
  → `{l0_recorded, scheduler_notified}`; the line lands in
  `conversations/<date>.jsonl`. Recall: `POST /search/memories {query, limit}`
  and `POST /recall {query, session_key}` both return `strategy: "hybrid"` when
  embeddings are live.
- Integrity: `npm pack <pkg>@<installed-version>` into scratch and
  `diff -rq package <installed dir>`. Only runtime artifacts (`__pycache__`)
  should differ.
- Secret sweep: scan `records/`, `conversations/`, `scene_blocks/`, `persona.md`
  and both gateway logs for real key shapes (`sk-or-v1-`, `gho_`/`ghp_`, `AIza`,
  `AQ.`, `Bearer <token>`). Mentioning a prefix in prose is not a leak; require
  a key body. Confirm a hit is gone by counting raw bytes of the token in
  `vectors.db`, `vectors.db-wal` and the jsonl mirror.
- Redacting one L0 message (proven 2026-12-19) is three writes plus a
  checkpoint: `UPDATE l0_conversations SET message_text=...`, `DELETE` then
  `INSERT` the same rowid in the standalone `l0_fts` (its `message_text_original`
  holds its own copy), rewrite the `conversations/<date>.jsonl` line, then
  `PRAGMA wal_checkpoint(TRUNCATE)` so the old page does not survive in the WAL.

## Update verdicts (tracked so we don't re-check)

- **1.0.3 (2026-09-22) is the newest of the line we run; nothing published
  since** (checked 2026-12-19). dist-tags: latest 1.0.3, beta 1.0.3-beta.1; the
  npm timeline has no entry after 2026-09-22. The GitHub release dated
  2026-11-19 is **v2.0.4 of the team/server edition** (images
  `agentmemory/memory-core|memory-hub|memory-proxy:1.0.4`, pushed the same
  day), so "there was an update on 11/19" is a different product, not a version
  of this package. Verdict: no action; `stack-update` checks this package on
  every pass and reports it current. Adopting v2.0.4 would replace the local
  gateway rather than update it: it claims port 8420, needs Docker running plus
  roughly 857 MB of compressed images, and re-points Hermes model traffic at
  the proxy (`base_url: http://<host>:8096/hermes/<spaceId>` with
  team/agent/task headers and a manually changed `x-conversation-id`).
- 1.0.3's own changes were OpenClaw-host-only (Linux `vec0.so` loader, hook-patch
  scheduling, TCVDB migration tooling), nothing that mattered to this standalone
  macOS sqlite gateway.


- Re-checked 2026-12-19: registry confirms `memory-tencentdb` latest = 1.0.3
  (published 2026-09-22), which is installed, and `memory-tencentdb-v2` =
  1.0.0-beta.1 (published 2026-08-06), older than our stable. Repo release
  v2.0.4 (2026-11-19) is the v2 product tree and has no `hermes-plugin/`.
  Verdict unchanged: no action, nothing owed.
