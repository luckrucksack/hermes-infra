# MCP tools: scenes & journals

Journal read/write tools and the scene-info reader. Parameters are copied
verbatim from the installed server. This bridge is a vendored patched build, so
journal behaviour differs from stock — see below.

## Scenes & journals

```
mcp_foundry_get_scene_info()              # active scene
mcp_foundry_get_scene_info(sceneId="...")
mcp_foundry_search_journals(query="...")  # matches names and page content
mcp_foundry_get_journal(journalId="...")  # full page text (patched bridge)
mcp_foundry_create_journal_entry(
    name="Session 1",
    pages=[{name: "Notes", content: "..."}]
)
mcp_foundry_delete_journal_entry(journalId="...")   # destructive, no undo
```

`create_journal_entry` is **GM-only by default**; pass `visibility` to widen it.
Each page is `{name, content}` where `content` is HTML or plain text.

This bridge is a **vendored patched build** (`bridge/vendor/setup.sh`), so
`get_journal` returns full pages (the stock server truncates every page to its
first 500 characters) and `delete_journal_entry` exists (upstream has no journal
update or delete; an edit means reading the entry, deleting it, and recreating
it with the corrected text; never recreate without deleting first).

## Editing an entry (no update tool)

Upstream has no journal update or delete. To change an entry: read it, delete
it, recreate it with the corrected text. Never recreate without deleting first,
or the world keeps two copies.

## Reading a journal's full text

`node bridge/foundry/read-world.cjs journal <id|name>` returns every page, full text —
use it when the bridge cache is suspect (see `verification-and-readers.md`).
