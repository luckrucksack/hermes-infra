# Trigger policy — when a dream runs

Borrowed from Anthropic's AutoDream (24h + activity) and grandamenium's
dream-skill stop-hook, adapted to this stack's rule: **event-driven, no
polling cron.** The guard is a cheap check the agent already-awake can run;
it is never a background timer.

## Signals (any one → run)

1. **Time since last pass ≥ 24h** — state file
   `$MEMORY_DREAM_STATE_DIR/state.json` (default
   `~/.hermes/memory-dream/state.json`), field `last_consolidated_at`.
2. **Builtin memory near budget** — `~/.hermes/memories/MEMORY.md` size
   > ~90% of the memory char limit (default 2200 × 0.9 ≈ 1980 bytes). A
   near-full MEMORY.md is the strongest signal; it degrades every session.
3. **Visible rot** — the agent, holding the memory block in context, sees
   duplicates/contradictions/relative dates. The human sense beats any
   heuristic; never skip a pass because the file "isn't due" when it's
   obviously stale.

The 24h clock exists to bound churn (don't rewrite memory hourly). The
volume signals exist to catch real problems early. Both are soft.

## State file

```json
{"last_consolidated_at": 1793520000, "updated_at": "2026-11-01T00:00:00Z"}
```

Per-profile passes use `~/.hermes/profiles/<p>/memory-dream/state.json`
(`MEMORY_DREAM_STATE_DIR` overrides). Writes are atomic: temp file +
`mv`. A sibling `state.json.lock` (flock) guards concurrency — check it
before starting a pass, release after.

## Why not a cron

A scheduled sweep re-introduces the failure this stack already retired
(nag-watchers nobody reads) and costs a wake-up per interval for
single-digit benefit. The natural trigger — session starts, memory touches
budget, or the user asking — covers the real failure modes with zero
background machinery.
