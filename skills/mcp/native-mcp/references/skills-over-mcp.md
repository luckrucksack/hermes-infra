# Skills over MCP — what it is, and why this fleet does not adopt the transport

## What exists (verified 2026-12-15)

The MCP **Skills extension** is Final (SEP-2640), extension id
`io.modelcontextprotocol/skills`. Servers declare `resources` + the extension in
`server/discover`, then implement `skills/list` and `skills/get`; skill files are read with the
existing `resources/read` (optional `resources/directory/read`). A skill is a directory with a
`SKILL.md` and optional supporting files — the same Agent Skills layout used here.

- Spec: `modelcontextprotocol.io/extensions/skills/overview`
- Repo: `github.com/modelcontextprotocol/ext-skills`
- Shipped in: FastMCP `4.2`+, VS Code (Nov 2026), Claude (public beta)

FastMCP's implementation (repo `PrefectHQ/fastmcp`, was `jlowin/fastmcp`):

- `fastmcp_slim/fastmcp/skills/skill.py` — the `Skill` class
  (`from_directory` / `from_package` / `from_files`)
- `fastmcp_slim/fastmcp/skills/provider.py` — `SkillCatalogProvider`, `SkillsDirectoryProvider`
- `fastmcp_slim/fastmcp/skills/extension.py`, `models.py`, `_snapshot.py`, `client.py`
- `fastmcp_slim/fastmcp/server/providers/skills/` — 4.1-style provider, deprecated in 4.2,
  removed in 4.3

Minimal server, runs on demand (nothing persists):

```python
from fastmcp import FastMCP
from fastmcp.skills.provider import SkillsDirectoryProvider

mcp = FastMCP("skills", providers=[SkillsDirectoryProvider("<root>")])
```

```bash
uvx --with fastmcp fastmcp list server.py --skills
```

## Why the transport is a non-fit here

Lowin's three problems — **colocation, freshness, distribution** — are already solved by the
canonical-skills + symlink model: one copy of each skill under `skills-canonical/`, symlinked into
every profile, with `fleet-sync` / `fleet-check` auditing drift. Serving skills over MCP would add
a server process and a network hop to reproduce what a symlink does locally, with no gain in a
single-machine fleet.

## The blocker if it is ever wanted

`SkillsDirectoryProvider` **refuses a skill whose `SKILL.md` is a symlink** and aborts the whole
listing (`Error: Connection closed`). Measured against `~/.hermes/skills-canonical`: 153 skills,
14 with a symlinked `SKILL.md` (the `ttrpg/*` skills, each linked to its source in
`~/ttrpg_gm/bot/skills/`). Every one of the 14 resolves to a live file, so the fix is a catalog
provider that follows links — not the directory provider. Verify with:

```bash
find ~/.hermes/skills-canonical -name SKILL.md -type l | wc -l
```

## The two ideas worth keeping

1. **A skill can be a value, not a file** — one URI can serve different instructions depending on
   who asks. Symlinks cannot do that; a per-profile skill currently has to be a separate file.
2. **Do not encode a multi-step workflow as a skill that needs every tool up front.** A 15-step
   skill hands the agent the destructive tool at step one; capabilities should be granted as the
   workflow reaches them. This is the same instinct as `hermes-tool-load-audit` (belt vs van).
