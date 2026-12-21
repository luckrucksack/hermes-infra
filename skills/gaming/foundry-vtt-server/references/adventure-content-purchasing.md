# Adventure content — purchasing, redeeming, importing

Depth behind the "Adventure content & module research" section of SKILL.md.
This user buys adventures as one-time purchases — never rents or subscribes.
Maximum automation without recurring costs.

## Sources

- **Foundry VTT Marketplace** (foundryvtt.store, launched Feb 2025) —
  official store. One-time purchase, installs directly via the Setup screen.
  Publishers: Wizards of the Coast, Paizo, Free League, Kobold Press, and
  others.
- **DriveThruRPG** — Foundry-compatible content with activation codes;
  Cloudflare-gated (use the browser, not curl).
- **The DM Lair** — Foundry-specific adventure packs.

## How it works

1. Buy on the marketplace (or an external site) → receive an activation code.
2. Redeem the code at foundryvtt.com (Purchased Content page).
3. Install via Foundry's Premium Content section in the package browser.
4. Content arrives as compendiums: actors, scenes, journals, items, maps, roll
   tables — all pre-linked and ready for an AI GM bot to read.

The visible-UI install path (search the Add-on Modules dialog, click Install,
verify `Data/modules/<id>/`, delete `__MACOSX`) and the CLI world-launch
recipe live in `references/premium-content-and-world-launch.md`.

## Adventure Documents format (v13+)

Foundry's built-in Adventure Document system bundles Actors, Scenes, Items,
Roll Tables, Journal Entries, Cards, and Playlists into a single importable
file. Links between documents survive import. Quick-start adventures (v14)
can auto-populate a new world. This is the format premium content ships in —
the AI bot reads journals for narrative, actors for NPC statblocks, scenes for
maps, and roll tables for encounters.

An adventure-type module surfaces in-game as a compendium (Compendium Packs
sidebar); the GM opens it and imports — scenes/journals/actors land in the
world.

## What an AI GM consumes from purchased content

- Journal entries = adventure narrative, room descriptions.
- Actors = NPCs and monsters with full statblocks.
- Scenes = maps with walls, lights, tokens.
- Roll tables = encounters, loot, random events.

`search_compendium` (foundryvtt-mcp) is the tool that reaches INSTALLED
adventure modules — see `references/foundryvtt-mcp-bridge.md`.

## Pricing

Price extraction from the Next.js store: see
`references/store-pricing-research.md` (JSON-LD parsing; never raw-grep
dollar signs — RSC flight protocol embeds fake prices everywhere). Delta
Green content price map and buy order are in the same file.
