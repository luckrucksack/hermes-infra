# Foundry Module Catalog Review — 2026-08-06

Verified live against foundryvtt.com + GitHub API on 2026-08-06.
Nothing installed at review time; shortlist pending user approval.

## Method (reusable)

- Catalog = 5,827 add-on modules. No public API, no popularity sort.
- Programmatic search: `curl "https://foundryvtt.com/search/?type=package&q=<q>"`
  — type MUST be `package` (`module` silently returns zero results).
  Parse slugs: `grep -oE '/packages/[a-z0-9-]+' | sort -u`.
- Category pages: `/packages/tag/<tag>` (e.g. ai-tools, dice, combat).
- Vetting = GitHub API `pushed_at` for the repo behind each candidate
  (found from the package page's Source link).
- Filters applied: (1) system-agnostic, (2) v14 compatible,
  (3) actively maintained — the relic rule (months of silence = skip).

## Verified candidates — recommended

### Dice So Nice! (JDW)
- 3D physics dice; deep customization, persistent dice, special effects,
  extensible API. v14+. AGPL. System-agnostic. Community standard with a
  huge companion ecosystem (~142 search hits). INSTALL (table baseline).

### PDF Pager
- PDFs at specific pages, form-fillable PDF as actor sheet, scene notes
  linking to PDF pages. v14-maintained (explicitly tracks v14.361 pdfjs
  restrictions). System-agnostic, free. INSTALL — big for Delta Green
  ops documents and fillable sheets.

### Simple Calendar Reborn (Fireblight-Studios fork)
- Timekeeping; custom months/years/seasons/leap rules; all systems.
- KEY FINDING: original (vigoren/foundryvtt-simple-calendar) dormant
  15 months (last push 2025-05-12, 144 open issues). Continuation =
  "Reborn" fork pushed 2026-08-02, v2.6.x. INSTALL the Reborn package,
  NOT the original. Relic rule + fork-check in action.

### Monk's Active Tiles
- Tile triggers: doors, traps, transitions, teleports, effects.
  v14+ (Verified 14), updated ~6 weeks before review. System-agnostic.
  Monk's family split into focused sub-modules (Combat Details,
  Bloodsplats, Chat Timer, Combat Marker, Sound Enhancements) — active
  maintenance pattern. INSTALL when real maps exist.

### Monk's Little Details
- QoL: token HUD, status-effect names/sorting, dominant scene colors,
  solid chat sidebar. Active, system-agnostic. OPTIONAL (cheap win).

## AI-DM relevant (Tier 3 — decision pending)

### Simulacrum: AI Campaign Copilot (Daxiongmao87/simulacrum-foundry)
- In-sidebar copilot: NL document management (create/read/update NPCs,
  items, journals), compendium tools, asset search, schema introspection,
  macro + JS execution, permission controls.
- MIT, v13+ (Verified 14), pushed 2026-07-19 (3 weeks before review),
  41 open issues — alive but small.
- Provider: ANY OpenAI-compatible endpoint with function calling —
  native DeepSeek qualifies. No SaaS, no relay.
- CAVEAT: client-side (GM browser sidebar) — dead when no browser open;
  complements, not replaces, a server-side bridge.

### Noodlr (gobsmacked1/noodlr)
- NOT in the Foundry catalog — installs via GitHub manifest URL.
  MIT, v0.4.x, daily commits, game-agnostic, OpenAI-compatible
  (DeepSeek native), real RAG memory, Foundry-authoritative dice/state.
- Same client-side caveat as Simulacrum for live play.
- Architectural favorite for the long game; Simulacrum is the more
  polished out-of-box option. Decision: pick ONE before world setup.

## Rejected (relic or SaaS rule)

- FoundryAI — dormant since 2026-03-16 (5 months), unanswered
  custom-system issue. Relic.
- foundry-mcp-bridge / foundry-api-bridge — Patreon-gated cloud relay
  (foundry-mcp.com). SaaS + world data through their server. Out.
- Loremaster — Claude-only + paid proxy. Out.
- Familiar — D&D 5e only + SaaS trial. Out.
- HTTP API module (foundryvtt.com/packages/api) — 3 years stale. Relic.
- RPGX AI Assistant — local Ollama only; weak for DM work on a
  MacBook Air. Fallback only.

## Checked and passed over

- DFreds Convenient Effects — very active (daily releases) but pre-made
  effects are 5e-leaning; marginal for system-agnostic.
- Live Actors — mic lip-sync animations; niche, needs mic permissions.
- Monk's Combat Details — combat automation; revisit when combat matters.

## Recommended install set (pending approval)

- Tier 1 (table baseline): Dice So Nice!, PDF Pager, Simple Calendar Reborn
- Tier 2 (map interactivity): Monk's Active Tiles, Monk's Little Details
- Tier 3 (AI-DM): Simulacrum vs Noodlr — one pick before world setup

## Open questions (at review time)

1. Approve Tier 1 + Tier 2?
2. Simulacrum vs Noodlr for the AI-DM slot?
3. Install before or after the Delta Green world is created?
   (Modules install at Foundry level; enable per-world via world.json
   `modules` array.)
