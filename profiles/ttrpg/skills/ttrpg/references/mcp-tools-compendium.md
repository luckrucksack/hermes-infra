# MCP tools: compendium & world search

Search across installed adventure-module content and across every world
collection, without importing first.

## Reading adventure content

```
mcp_foundry_search_journals(query="Chapter 1")
mcp_foundry_get_journal(journalId="...")
mcp_foundry_search_compendium(query="Moses")
mcp_foundry_search_world(query="dagger")
```

- `search_compendium` reaches content inside installed adventure modules
  (journals, NPCs, items) without importing it first. Scope with
  `filters={compendiumId: "..."}` or `filters={packType: "Actor"}`.
- `search_world` searches all collections at once and groups by type.

## Provisioning dependency

`search_compendium` and the diagnostics tools return nothing without the local
REST API module plus `FOUNDRY_API_KEY`. That is a provisioning gap, not a broken
tool. Install recipe in `docs/foundry-operations/mcp-bridge.md`.

## Locked adventure packs

Adventure packs with `locked: true` block `importAll()` silently. The pack
returns empty success and writes zero documents; only the Adventure folder shell
appears. Unlock first (ownership dialog or the Compendium context menu), then
import. The `pack.locked = false` assignment is in-memory only and does not
persist.
