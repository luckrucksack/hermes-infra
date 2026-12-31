---
name: hermes-tool-load-audit
description: "Audit and trim the live tool load: belt vs van, measured."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [hermes, tools, tokens, config, footprint]
metadata:
  hermes:
    tags: [hermes, tools, tokens, config, footprint]
    related_skills: [hermes-agent, hermes-maintenance]
---

# Hermes tool-load audit

## When to Use

When the tool list feels heavy, a model picks the wrong tool or ignores one, token spend is
being questioned, or a new tool/plugin is about to be added and the belt needs re-weighing.
Also when auditing whether autonomous tool calls were worth their step.

Measure what the model actually carries every API call, then move idle tools into the
deferred catalog. The user's frame: a workman carries what he needs now; the rest rides in
the van and gets fetched (`tool_search` → `tool_describe` → `tool_call`) when needed.

## Measure, don't estimate

First line, no bootstrap, no API call: `hermes prompt-size --json` prints the fixed budget for a
fresh session — system prompt chars/bytes, skills index, memory, user profile, tool count and
tool-schema JSON bytes, plus the stable/context/volatile tiers. Cheap enough to run before any
hypothesis; the probe below is for per-tool detail.

Then, per tool, run `scripts/surface_probe.py` with the bootstrapped runtime (plain `python3` cannot import
`ruamel` / `hermes_bootstrap`):

```bash
PY=~/.hermes/tools/python-3.14.9*/bin/python3   # or: hermes --print-runtime-command --module x
$PY -I -c "import os,sys; sys.path.insert(0,'/Users/chriscoon/.hermes/hermes-agent'); import hermes_bootstrap; exec(open('<skill>/scripts/surface_probe.py').read())" desktop --tools
```

It prints the live belt: tool count, schema chars, est tokens (chars/4, the repo's own
`CHARS_PER_TOKEN`), the system-prompt tiers, and per-tool cost. Run it per profile with
`HERMES_HOME=~/.hermes/profiles/<name>`.

**Pitfall, the desktop surface.** `tui_gateway/agent_factory.py` imports almost nothing;
its helpers are rebound onto `server.py`'s globals at install time (`method_ctx.bind_module`).
Call `_load_enabled_toolsets` through `import tui_gateway.server as srv`, never the module
directly (direct call → `NameError: os`).

**Pitfall, the van.** Deferred tools appear only inside `tool_search`'s description. The
listing is capped by `tools.tool_search.listing_max_tokens`; past the cap it degrades to
names-only, silently. After adding entries, re-print the description and count `^- ` lines
to prove nothing fell out. Lowering `listing_max_tokens` on purpose is the lever for the
van's weight: at 500 tokens a 73-entry listing renders as names-only (1,951 chars ≈ 487 tok)
against 6,875 chars ≈ 1,718 tok for full descriptions, and every tool stays reachable through
tool_search (the search index uses full descriptions regardless of listing form).

**Pitfall, config scope.** Every profile has its own `config.yaml` with its own
`tools.tool_search` block (root config does not cover profiles). Set a tool_search change
with `hermes config set k v` and `hermes -p <profile> config set k v` for each profile, on
both hosts. `hermes config set` coerces a JSON list for `defer`.

## Baseline (measured 2026-12-08, default profile)

Check a new measurement against this before hunting for fat that isn't there:

- Belt: 19 tools, ~7.4k schema tokens (discord), ~7.7k (desktop): same count on
  cli/tui/discord/desktop, and 18–20 on all eight profiles.
- Van: 44 catalog entries, 4.3k chars ≈ 1.07k tokens, split conduit/work 24 entries
  (513 tok) · camofox 10 (186) · utility 10 (177).
- 30-day usage: camofox/browser_* 0, todo 0, cronjob 0, discord 3 all-time, process_manage 1,
  conduit/work 0. Heavy belt tools: terminal 5454, execute_code 1168, tool_call 764, patch 500.

Re-measured 2026-12-25 (`hermes prompt-size --json`, cli, default profile): 20 tools /
28,276 schema bytes; system prompt 42,547 chars (stable 27,589 · volatile 14,956 · context 0);
skills index 8,237; memory 2,819; profile 1,631. Same belt size, so a jump in the schema number
is a real change, not drift.

So a complaint of "too many tools" usually means the *van's listing* (names and one-line
descriptions in every prompt), not the belt. Trim it by lowering
`tools.tool_search.listing_max_tokens` (names-only manifest) or by disabling a whole toolset
(removes the tools).

Re-measured 2026-12-31 after the van trim (listing_max_tokens 500 everywhere, `skills_list`
deferred, same 23-name defer list on all 12 homes across Mac and hermina): Mac default 19
tools / 27,991 schema bytes (7,057 tok, was 8,384); hermina 17 tools / 25,039 bytes (6,271 tok,
was 7,035); tool_search description 1,951 chars (487 tok) on Mac, 1,334 chars (333 tok) on
hermina. Catalog: 73 entries on Mac, 39 on hermina; 32 entries never called across 12 state.dbs
(49,669 + 86,289 recorded tool calls, 651 sessions).

Per-family cost of the listing:

```bash
# tools are dicts: t["function"]["name"] / t["function"]["description"]
# group the '- ' lines of tool_search's description by name prefix, sum chars, /4 = tok
```

## Usage evidence

`scripts/usage_audit.py` aggregates `~/.hermes/state.db`: calls per tool (all time / 30d /
distinct sessions), calls by session kind (subagent vs interactive), exact-duplicate calls
within a session, and error-ish result shares. `role='tool'` rows carry `tool_name`;
`role='assistant'` rows carry `tool_calls` JSON with the arguments, the arguments are what
make duplicate storms visible.

**Pitfall, van-tool usage is invisible by tool_name.** A deferred tool is invoked through the
bridge, so `tool_calls` records `tool_call` (and `tool_search` / `tool_describe`), never the
underlying name. Counting `tool_name` makes every van tool look unused (0 calls). Parse the
`tool_call` arguments instead: `args['name']`, `args['tool']`, or each entry of
`args['calls']` (a list of dicts or strings). `role='tool'` rows also carry `tool_call`.
Search every state.db: `~/.hermes/state.db` plus `~/.hermes/profiles/*/state.db` on both hosts.

## The decision rule

- **Defer** a tool whose 30-day call count is single digits and whose absence will not change
  behaviour (a cold, event-triggered tool). Add its name to `tools.tool_search.defer`.
- **Keep on the belt** anything that shapes behaviour by being ambient: `clarify` (A/B: 18/18 →
  7/18 when deferred), `skill_manage` (self-healing loop), `memory`, file/terminal/web/code.
- `tools.tool_search.defer` replaces the default list wholesale: read the current list
  out of config first and append; setting `[]` makes everything eager.
- Memory-provider tools (`memory_tencentdb_*`, hindsight_*) are injected **after** the
  tool_search split (`agent/memory_manager_tools.py`), so naming them in `defer` does nothing.
  Verify by measuring, not by reading the config back.

## The economics that matter

Token bytes are the weakest lever. On a cached prefix (this home: ~87k cached input per call,
~94% hit rate) trimming 1k of tool schema saves cents a month. What actually costs:

1. Wasted calls: a tool offered where it can only fail (e.g. `memory` inside a workstream
   session, which the conduit plugin refuses) burns a whole step per attempt.
2. Duplicate storms: same tool, same arguments, twice in a row (`computer_use` captures,
   `browser_snapshot`) means the loop lost track of what it already had.
3. Cold prefixes per subagent: every child re-pays prompt + belt (~15k) before working.
4. Round trips the kernel cannot collapse: `execute_code` exposes only the seven names in
   `SANDBOX_ALLOWED_TOOLS` (`tools/code_execution_tool.py`, stubs in `_TOOL_STUBS`), so deferred
   and MCP tools (`tool_call`, camofox, conduit) are NOT callable from a script and a 20-step
   sweep stays 20 round trips. Prove it in-kernel: `hasattr(hermes_tools, 'tool_call')` is False.

Report those with counts from the log, not adjectives.

## Config safety

`patch`/`write_file` refuse `~/.hermes/config.yaml`; use `hermes config set k v` and read the
file back. Config changes land on the next session, never mid-conversation (prompt cache).
