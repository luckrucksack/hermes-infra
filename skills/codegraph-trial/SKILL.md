---
name: codegraph-trial
description: Wire, measure, revert or uninstall the local CodeGraph MCP trial in Hermes or Antigravity.
---

# CodeGraph local trial (v1.6.7)

Local SQLite code knowledge graph exposed to agents over MCP as one tool,
`codegraph_explore`. MIT, no account, no key, no paid tier. Self-contained
bundle; nothing to build. SpannerCG (its enterprise sibling) is NOT part of
this trial: it needs Cloud Spanner or the 90-day Spanner Omni dev edition.

## Current state
- CLI: `/Users/chriscoon/.local/bin/codegraph` -> `~/.codegraph/versions/v1.6.7/bin/codegraph`
- Bundle: `~/.codegraph` (~295M incl. vendored Node)
- Hermes, every profile (`~/.hermes/config.yaml` for default, `profiles/<name>/config.yaml` otherwise):
  `mcp_servers.codegraph` = command `/Users/chriscoon/.local/bin/codegraph`,
  args `["serve","--mcp"]`, timeout 120, connect_timeout 60, enabled true
- Antigravity: NOT wired. The entry was removed 2026-12-23
  (`agy mcp remove codegraph`) and the plugin rule deleted, because agy 1.6.1
  stalls at the `codegraph_explore` call. The finding lives in the
  `codegraph-discovery` skill; do not re-wire without re-testing it.
- Telemetry OFF globally (`~/.codegraph/telemetry.json` enabled false, queue
  cleared). Re-enable: `codegraph telemetry on`.
- Indexed: `~/ttrpg_gm` (111 files, 2,523 nodes, 6,348 edges, ~8.4M).
  `~/hermes-cleanup` deliberately NOT indexed (docs-only, 0 nodes).
- Backups: `config.yaml.w122-codegraph.bak` (default) and
  `profiles/<name>/config.yaml.w122-codegraph.bak`; Antigravity
  `~/.gemini/config/mcp_config.json.w122-codegraph.bak`.

## Why the absolute path
The Hermes gateway PATH is
`...:~/.hermes/node/bin:/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin` — no
`~/.local/bin`. A bare `command: codegraph` therefore fails; always use the
absolute path.

## Provenance (verified)
v1.6.7 darwin-arm64 tarball sha256
`76ed0835ec605ee7c3542325c33af358e53f75db9280eae1eea6636f62f7542e`,
matched against the release `SHA256SUMS`; `gh attestation verify` matched
(Sigstore, workflow `release.yml`, `refs/heads/main`).

## Wire one Hermes profile
`hermes -p <profile> config set mcp_servers.codegraph.command /Users/chriscoon/.local/bin/codegraph`
`... set mcp_servers.codegraph.args '["serve","--mcp"]'`
`... set mcp_servers.codegraph.timeout 120`
`... set mcp_servers.codegraph.connect_timeout 60`
`... set mcp_servers.codegraph.enabled true`
(`codegraph install --print-config hermes` prints the equivalent snippet but
with the bare name, which breaks here.)

## Revert one Hermes profile
Restore its backup: `cp -p profiles/<name>/config.yaml.w122-codegraph.bak profiles/<name>/config.yaml`
(or `hermes -p <name> config unset mcp_servers.codegraph` to remove just the block).

## Uninstall / remove
- Remove the MCP entry: Antigravity `agy mcp remove codegraph`; Hermes restore
  the profile config backup.
- Remove the index: `codegraph uninit <repo>` (deletes `.codegraph/`).
- Remove the CLI: `codegraph uninstall --target <agent> --keep-cli`, or
  `install.sh | sh -s -- --uninstall`. Note: `uninstall` leaves
  `~/.codegraph/telemetry.json`, `update-check.json` and the queue behind;
  delete those by hand if you want a full removal.

## Measured on this machine (~/ttrpg_gm, question: which modules call merge() in adventurekit/ir.py)
- Graph available, natural prompt: agent never called it (17 and 7 execute_code
  calls; 677k / 193k tokens; 98s / 40s).
- Graph disabled: 13 calls (12 execute_code + 1 read_file), 487k tokens, 62s.
- When told explicitly to call it: 1 call answered the whole question.
- Conclusion: the tool works but is not reached for by the agent as wired. MCP
  servers launch with no default project, so every call must pass `projectPath`.
- Antigravity: removed. agy 1.6.1 stalls at the codegraph call (see the
  `codegraph-discovery` skill); the MCP entry and the plugin rule are gone.
- Caveat: a CodeGraph answer is one dense verbatim payload that stays resident
  (~80% more context than grep-and-read per the vendor), which matters on a
  small window even though it is cheaper per answer.

## What is awkward
- The agent prefers `execute_code`/grep, so the graph earns nothing until the
  agent is nudged (a rule or skill naming `codegraph_explore` and `projectPath`).
- One `serve --mcp` process per agent session; the per-project watcher has a
  5-min idle timeout and exits, so nothing should persist, but idle servers
  linger until their client drops.
