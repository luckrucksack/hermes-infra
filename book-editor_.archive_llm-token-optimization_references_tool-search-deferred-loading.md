# Hermes `tool_search` Deferred Tool Loading — Mechanics & Levers

Verified 2026-08-07 against `tools/tool_search.py` and live config on Chris's
machine (Hermes v2026.7.30-783). Purpose: understand what actually rides in the
system prompt when an MCP server exposes many tools, and how to shrink it.

## What deferral actually does

When MCP/plugin tools exist, Hermes does NOT inject their full JSON schemas
into the prompt. Instead:

- **Core tools** (`toolsets._HERMES_CORE_TOOLS`) always load — never deferred.
- **Deferrable tools** (MCP servers, plugins) hide behind a `tool_search`
  bridge: three small tools (`tool_search`, `tool_describe`, `tool_call`).
- A **catalog listing** — name + short description per deferred tool — is
  embedded in the `tool_search` description so the model knows the tools
  EXIST (the "index card" / skills-listing pattern). Full schemas load only on
  demand via `tool_describe`.

Live log evidence (`~/.hermes/logs/agent.log`):

```
tool_search activated (tier 1): 31 core/visible tools kept, 77 deferred (~40038 tokens), listing full (budget ~4000 tokens)
```

~40K tokens of schemas deferred; only the listing rides. The listing itself
costs ~1,900 tokens for 77 Composio Drive tools (name + first-sentence
description clipped to 60 chars per tool).

## Config

```yaml
tools:
  tool_search:
    enabled: auto        # auto | on | off
    threshold_pct: 10    # listing budget as % of context window
    search_default_limit: 5
    max_search_limit: 20
    # listing_max_tokens: 4000   # absolute cap on embedded listing
```

Effective listing budget = `min(listing_max_tokens, threshold_pct% of context)`.

## Listing renderer — degradation chain

`build_catalog_listing_with_form()` in `tools/tool_search.py` tries, in order:

1. **full** — `- name: short_desc` per tool, grouped by server (`composio tools (77):`)
2. **names** — comma-separated names per server group
3. **mixed/groups** — largest servers collapse to a summary line (`X tools — names not listed; discover via tool_search`); small servers keep per-tool names
4. **none** — bare bridge, nothing listed

`_short_desc()` = first sentence of the tool's OWN description (from the MCP
server, not Hermes), whitespace-collapsed, hard-clipped to 60 chars with `…`.
Hermes does not write these descriptions — you cannot edit the wording, only
the budget that decides which form fits.

**Key lever:** there is no explicit "names-only" config flag, but lowering
`listing_max_tokens` (e.g. to 1000) makes the full form exceed budget and the
renderer degrades to names-only automatically. Tool names like
`GOOGLEDRIVE_FIND_FILE` are self-describing, so recognition survives; the few
ambiguous clusters (e.g. three `UPDATE_FILE_METADATA` variants) can still be
disambiguated via `tool_search` before calling.

## Per-server `tools.include` / `tools.exclude` (the "Jul 31" feature)

MCP servers accept a tool filter — the layer beyond deferral:

```yaml
mcp_servers:
  composio:
    url: https://backend.composio.dev/...
    headers: {x-api-key: "..."}
    tools:
      include: [GOOGLEDRIVE_FIND_FILE, GOOGLEDRIVE_UPLOAD_FILE]  # whitelist (wins if both set)
      # exclude: [GOOGLEDRIVE_DELETE_FILE]                        # blacklist
      resources: false    # kill list_resources/read_resource wrappers
      prompts: false      # kill list_prompts/get_prompt wrappers
```

- `include` set → ONLY those server-native tools register (exact names or fnmatch globs).
- `exclude` set (no include) → everything except those.
- Both set → include wins.
- Empty result → no toolset created for that server at all.
- Effect at registration time; apply with `/reload-mcp`, no restart.
- Use ORIGINAL MCP tool names in filters (hyphens/dots), not the sanitized
  `mcp__server__tool` form.
- Interactive path: `hermes mcp configure <name>` / `mcp_catalog.py` persists
  prior `tools.include` per server.

## Cost math (77 Composio Drive tools, DeepSeek native rates)

- Full schemas injected: ~40,000 tokens (the OLD pre-deferral problem — killed 2026-07-23)
- Full listing (current): ~1,900 tokens
- Names-only listing: ~775 tokens
- 10-tool whitelist: ~250 tokens

At DeepSeek V4 Flash rates the monetary difference is ~$0.0002/turn — the real
win from shrinking the listing is attention/noise, not money.

## Verification commands

```bash
grep "tool_search activated" ~/.hermes/logs/agent.log | tail -1   # deferral active?
hermes mcp list                                                    # servers + tool counts
hermes config get tools.tool_search                                # current budget
```

## Pitfalls

- Don't assume "MCP tools are injected" on current Hermes — check the log line first.
- The listing is stateless and rebuilt every assembly (byte-stable across turns
  to preserve prompt caching).
- Tool changes apply on `/reset` (new session), NOT mid-conversation — prompt
  cache invariant.
- `tools.include` filters what REGISTERS; deferral decides what's in the prompt.
  They compose: whitelist first, then deferral trims the listing of what's left.
