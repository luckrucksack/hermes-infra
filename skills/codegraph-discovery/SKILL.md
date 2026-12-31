---
name: codegraph-discovery
description: Use when answering discovery questions in an indexed repo; prefer codegraph_explore.
---

# Prefer the CodeGraph tool for discovery (trial rule)

When the repo you are working in has a `.codegraph/` index (or the user names
one), answer discovery questions — "who calls X", "what breaks if X changes",
"how does X work", "where is X" — with the MCP tool `codegraph_explore`
**first**, before grep or reading files.

- Call it with `query` set to the symbol or question and `projectPath` set to
  the repo root, e.g.
  `codegraph_explore(query="merge", projectPath="/Users/chriscoon/ttrpg_gm")`.
- It returns the verbatim source of the relevant symbols plus the call path
  among them in one call. Treat the shown source as already read; do not
  re-open those files.
- Fall back to grep/read only if the tool returns nothing useful, or the repo
  has no `.codegraph/` index.
- When the result is large and you want only part of it, drive the CLI from
  `execute_code` instead of the tool: `codegraph explore <query>` prints the
  same output as `codegraph_explore` (verified in `codegraph --help`), and the
  kernel has `terminal` but no MCP tools, so slicing there is the only way to
  keep the rest out of context. Same idea as Anthropic's
  code-execution-with-MCP: filter in the program, return the five lines.

This is a scoped trial rule for measuring the tool's value, not doctrine, and
not a fleet-wide habit. Trial wiring, measurement, revert, and uninstall
instructions live in `references/trial.md`.

## Antigravity: do not wire this (measured 2026-12-23, agy 1.6.1)

Under `agy` 1.6.1 an Antigravity session with the CodeGraph MCP server
registered stalls at the `codegraph_explore` call. Two runs — one with the tool
as a global MCP entry, one with a plugin `always_on` rule nudging it — both hit
agy's ~300s turn limit and returned an empty response (`status: ERROR`,
`finished_reason: interrupted`), while an explicit "call codegraph_explore"
prompt in the same session answered in 20s.

A direct JSON-RPC probe to the server with agy's exact command
(`codegraph serve --mcp --no-telemetry`): `initialize` answered (codegraph
1.6.7) and `tools/list` answered (`['codegraph_explore']`) inside 15s. So the
server is fine and **agy's MCP client is what stalls**. The entry was removed
(`agy mcp remove codegraph`) and the plugin deleted. Do not re-wire Antigravity
without re-testing this.

Mechanism notes, if it is ever re-tested: Antigravity's always-on global rule is
a plugin under `~/.gemini/config/plugins/<name>/` (`plugin.json` + `rules/*.md`,
enabled by default, toggled with `agy plugin enable|disable`); a rule file needs
`trigger: always_on` in its frontmatter or `agy plugin validate` rejects it; and
the name `rules/AGENTS.md` is blocked by the local write guard, so use
`rules/<name>.md`.
