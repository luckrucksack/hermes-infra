---
name: ttrpg-cozyvtt-bridge-refs
description: "Reference files for CozyVTT MCP tools"
version: 0.1.0
author: Hermes Agent
license: MIT
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are synced from it by scripts/sync-skills.sh) -->

# CozyVTT MCP Tool Reference — Documents (Journals, Handouts)

CozyVTT's document system replaces Foundry's journals. Documents are assets (PDF, txt, md) that can be scoped USER (personal), CAMPAIGN (shared with campaign), or GLOBAL. The GM uses these for NPC dossiers, adventure handouts, maps, and session logs.

## Document workflow for published adventures

1. **Import adventure PDFs** via `document_upload` (scoped CAMPAIGN)
2. **Create NPC dossiers** as txt/md via `document_create` (scoped CAMPAIGN, GM-only by not sharing)
3. **Create handouts** as txt/md via `document_create` (scoped CAMPAIGN, then share if players need them)
4. **Read documents** via `document_read` or `campaign_document_list`

---

## document_upload

Upload an existing local PDF/txt/md file as a document asset using multipart REST.

```python
result = mcp_cozyvtt_document_upload(
    file_path="~/adventure.pdf",
    scope="CAMPAIGN",
    name="Delta Green: Extremophilia",
    description="Published adventure module",
    tags=["adventure", "delta-green"]
)
```

Reads the MCP server/container filesystem; client-local paths must be mounted. Creates an asset on each accepted call, so retries may duplicate it.

---

## document_create

Create a new txt/md document from inline content through REST.

```python
result = mcp_cozyvtt_document_create(
    name="Sheriff Dan Oakley — NPC Dossier",
    format="md",
    content="# Sheriff Dan Oakley\n\n## Identity\n...\n## Voice\n...",
    scope="CAMPAIGN",
    description="NPC dossier for Sheriff Potter"
)
```

**Content limit:** 900 KiB UTF-8. Rejects C0/DEL controls except TAB/LF/FF/CR.

**PDFs require `document_upload`** — this tool only creates txt/md.

---

## document_list

List document assets with scope, search, and page filters.

```python
result = mcp_cozyvtt_document_list(
    scope="CAMPAIGN",
    page=1,
    limit=50,
    search="Oakley"
)
```

Use `campaign_document_list` to discover personal documents shared into this campaign; use `document_read` for content.

---

## campaign_document_list

List native and shared documents visible in the configured campaign.

```python
result = mcp_cozyvtt_campaign_document_list()
# Returns documents with "shared": true/false
# shared=false = native document (no separate link to revoke)
```

Read-only for members. Use `document_read` for content.

---

## document_read

Read an accessible document as text or a local binary download.

```python
result = mcp_cozyvtt_document_read(document_id="doc123...", etag=None)
# Text returns: { "mime_type": "text/markdown", "etag": "...", "content": "..." }
# Binary (PDF) returns: { "mime_type": "application/pdf", "etag": "...", "file_path": "/path/to/downloads/doc123.pdf", "file_size": 12345 }
```

**ETag caching:** Pass `etag` unchanged for conditional read — 304 returns `not_modified=true` without content, so retain your cached copy.

**Binary downloads** atomically replace `downloads/<id>.pdf` (or `.bin`) locally. `readOnlyHint` refers to the upstream resource.

---

## document_update

Replace an entire txt/md document's content with upstream-enforced edit rights.

```python
result = mcp_cozyvtt_document_update(
    document_id="doc123...",
    content="# Updated Dossier\n\nNew information..."
)
```

This is **replacement, not merge-patching**, and cannot edit PDF content. Empty content clears the text.

---

## document_share

Link a shareable document asset into the configured campaign (DM only).

```python
result = mcp_cozyvtt_document_share(document_id="doc123...")
```

Use `campaign_document_list` to inspect existing links. `shared=false` denotes a native document without a separate link to revoke; `document_unshare` cannot remove that source of access.

---

## document_unshare

Remove one document share link from the campaign (DM only).

```python
result = mcp_cozyvtt_document_unshare(document_id="doc123...")
```

Inspect `campaign_document_list` first: `shared=false` denotes a native document with no separate link to revoke. Use `document_delete` only to delete the asset everywhere.

---

## document_delete

Delete a document asset and all of its share links.

```python
result = mcp_cozyvtt_document_delete(document_id="doc123...")
```

Deletion is destructive; local downloaded copies remain. Upstream enforces uploader/DM/admin permissions according to scope. No undo tool.

---

## NPC Dossiers on CozyVTT

Each significant NPC gets a CAMPAIGN-scoped md document (GM-only, not shared with players):

```python
# Create dossier
mcp_cozyvtt_document_create(
    name="Sheriff Dan Oakley — NPC Dossier",
    format="md",
    content=dossier_markdown,
    scope="CAMPAIGN",
    description="NPC dossier for Sheriff Potter"
)

# Read before voicing NPC
dossier = mcp_cozyvtt_document_read(document_id="doc123...")
```

**Dossier structure (same as Foundry):**
1. Identity & Role
2. Attributes & Skills
3. Bonds & Motivations
4. Disorders & Gear
5. Voice & Perception directives
6. Appendix: Knows / Fears-but-doesn't-know / Does-not-know
7. Binding play canon

**Knowledge boundaries are hard.** Nothing under "does not know" ever surfaces — not a hint, not narration, not a slip.

---

## Adventure Handouts

Handouts for players are CAMPAIGN-scoped documents that get **shared** when handed out:

```python
# Create handout (private to GM initially)
handout = mcp_cozyvtt_document_create(
    name="Autopsy Report — Handout",
    format="md",
    content=report_markdown,
    scope="CAMPAIGN"
)

# When players earn it, share it
mcp_cozyvtt_document_share(document_id=handout["id"])
```

---

## Session Logs

Session logs go in CAMPAIGN-scoped documents (GM-only):

```python
mcp_cozyvtt_document_create(
    name="Session 3 — 2026-12-15",
    format="md",
    content=session_log_markdown,
    scope="CAMPAIGN",
    description="Session log"
)
```

---

## Comparison: Foundry Journals → CozyVTT Documents

| Foundry Journals | CozyVTT Documents |
|------------------|-------------------|
| Journal entries (pages) | Document assets (txt/md/PDF) |
| GM-only by permission | Scope USER/CAMPAIGN/GLOBAL + share links |
| No versioning | ETag caching for conditional reads |
| Folder organization | Search + tags |
| Handouts = separate entries | Share links control access |
| Rich text editor | Markdown (txt/md) or PDF upload |

The doctrine is the same: **GM authors, players read when shared.** The mechanics differ but the workflow maps 1:1.
