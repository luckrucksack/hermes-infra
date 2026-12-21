# Temporal Facts & Graphiti — Evaluation (2026-08)

## Capability gap in the current stack

The TencentDB gateway has:

- Record timestamps + decay scoring (recency bias) — YES
- Contradiction detection with DM-review flags — NO
- Bi-temporal fact modeling (`valid_from`/`valid_to`, "as of date X") — NO
- Automatic fact invalidation/supersession on contradiction — NO
- Entity-centric timelines with provenance — NO

Grep verification (2026-08): no `valid_from`/`valid_to`/`invalid`/`supersede`
semantics anywhere in the plugin source — the only "invalid" hits are cache
invalidation. The Aug 3 cleanup's "13 supersedes" were done by hand.

## What Graphiti would add

- Validity windows (`valid_at` → `invalid_at`) separate from ingestion time
- Automatic supersession: a new fact closes the old fact's window
- Provenance links back to source episodes
- "What did we believe about X on date Y" as a first-class query

Cost: a second store + graph DB (FalkorDB light / Neo4j heavy on a laptop),
a Python service + MCP server, and LLM calls for fact extraction/entity
resolution.

## Decision: parked (2026-08)

- The user's preference evolution is APPEND-ONLY: old stances stay visible
  unless there's a real reason to retire them. Aggressive supersession
  (Graphiti's default) is the wrong default for that.
- State facts (dead API keys, model switches, versions) already live in
  `~/.hermes/ARCHITECTURE.md` and are hand-maintained — the easy half.
- Campaign "when did the party learn X" timeline queries don't exist yet.
  NOTE 2026-11-04: campaign is NO LONGER dormant — live Foundry session
  logged 2026-09-28, Delta Green 2.0.1 + Extremophilia installed, dedicated
  bot cloned. First half of the revisit trigger has fired; DM wanted the
  queries is still outstanding (cheap path first: session-log markdown +
  Foundry journals, Graphiti only if that fails).

## Revisit trigger

Only when campaign timelines become a real recurring need (campaign resumes
AND the DM wants timeline queries). If so: run Graphiti on deliberate writes
only, NEVER as a second auto-conversation-writer — two auto-writers drift.
Configure append-mostly, not supersede-aggressively.
