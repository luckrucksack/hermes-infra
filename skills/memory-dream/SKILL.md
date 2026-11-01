---
name: memory-dream
description: When memory needs consolidating, run the 4-phase dream pass.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [memory, consolidation, maintenance]
    related_skills: [hermes-memory-config]
---

# Memory Dream (consolidation pass)

Mirror of Claude Code's AutoDream for this stack: an occasional reflective
pass that keeps memory accurate, deduplicated, and lean — so future sessions
orient fast instead of re-reading stale or contradictory facts.

## When to Use

A pass is due when **any** of these is true:
- `scripts/should-dream.sh check` says `due` (24h since last pass, or
  `MEMORY.md` is > ~90% of its budget)
- `~/.hermes/memory-dream/due.flag` exists (a boot-time launchd job wrote it
  — `com.hermes.memory-dream`, run at every reboot)
- Builtin memory in context looks cluttered or contradictory (you can sense
  this directly — near-identical facts, stale versions, relative dates)
- The user asks ("run memory consolidation", "dream", "clean up memory")

Pick up `due.flag` and clear it via `mark` whenever a pass completes.

## Triggers (layered so it never falls to chance)

1. **In-band (fast path):** this skill + the guard ride session starts where
   memory is already in context — zero background machinery.
2. **Reboot (event, no agent needed):** launchd `com.hermes.memory-dream`
   runs `should-dream.sh flag` at every boot; if due it writes `due.flag`,
   which any later session's agent picks up regardless of context.
3. **Weekly fallback (guaranteed):** Hermes cron "memory-dream weekly
   fallback" (Sundays), gated by `~/.hermes/scripts/memory-dream-monitor.sh`
   — the agent only wakes when the guard reports due, so a healthy week
   costs nothing. This is the accepted "cron for genuinely time-based work"
   case; it is widely spaced by design.

Do NOT add more timers. The 24h floor in the guard already bounds churn.

## Safety doctrine (do not skip)

0. **Autonomy split.** Builtin memory compaction at >90% budget is the
   intended, low-stakes path — run it when due WITHOUT asking (single atomic
   batch; the memory tool is built for it). Dry-run + explicit go stays
   mandatory for TDAI-store writes and any destructive prune.
1. **Dry-run first.** Produce the concrete diff/proposal BEFORE any write.
   Describe what merges, what gets marked stale, what gets pruned. Apply
   only after the diff is generated; for big or destructive passes, present
   it and wait for a go.
2. **Append-only evidence stays.** Never delete raw L0/TDAI conversation or
   unscored capture; consolidation only rewrites *views* (L1 records,
   scene summaries, builtin memory files).
3. **Supersede, don't silently rewrite.** Mark replaced entries
   (`superseded_by` in metadata / a replacement line in builtin memory)
   instead of erasing them with no trace.
4. **Absolute dates.** Convert relative refs ("yesterday", "last week") to
   real dates (2026-11-01) — relative time dies within days.
5. **No concurrent passes.** If `~/.hermes/memory-dream/state.json.lock`
   exists and is fresh, another pass is running — abort.

## The 4 phases

### Phase 1 — Orient
- Builtin: read `~/.hermes/memories/MEMORY.md` and `USER.md` (per profile:
  `~/.hermes/profiles/<p>/memories/`). Note current size vs budget.
- TDAI: `coverage` and `verify` on the target store:
  `MEMORY_STORE_DB=<store>/vectors.db ~/.memory-tencentdb/node_modules/.bin/tsx
  ~/.hermes/scripts/memory-store-tool.ts coverage`
  (default store: no `MEMORY_STORE_DB`). Capture the before-numbers.

### Phase 2 — Gather signal
- What drifted: entries contradicted by newer facts or deleted references.
- What's redundant: near-duplicate facts captured in different sessions.
- What still matters: standing conventions, decisions, environment facts.
- Source of signal: this session's context, recent sessions
  (session_search / memory search), and the store's own records. Skim;
  don't exhaustively re-read.

### Phase 3 — Consolidate
- **Builtin memory** (targets `memory`/`user`): ONE batch memory operation
  that removes/replaces stale spans, merges duplicates, and adds anything
  new — all in a single atomic call. Follow the memory tool's entry rules
  (declarative facts, not imperatives; no task-progress logs).
- **TDAI** (per `hermes-memory-config` skill): supersede stale facts via
  metadata_json (`superseded_by` + reason + date) through direct SQLite
  writes or the v2 admin API; run `purge-junk` only for user-confirmed junk;
  after any direct content edit, rebuild BOTH FTS indexes. Never touch
  `conversations/<date>.jsonl` mirrors.
- Both: patch the disagreement at its source — fix the wrong entry, don't
  add a parallel "correction" note.

### Phase 4 — Prune & index
- Builtin: end under the 90% trigger (≤ ~1,980 of 2,200 chars) with the
  highest signal-to-noise, so a pass clears the line with room to spare.
  No deeper target — 90% is the agreed trigger and churn bound. Keep
  entries declarative and dense.
- TDAI scene index (scene_blocks): one line per scene, `- [Title](file.md)
  — one-line hook`, ≤ ~150 chars, whole index under ~25KB; move detail into
  the scene file, keep pointers in the index.

## After the pass

- `scripts/should-dream.sh mark` to record the timestamp (atomic; also
  updates the lock lifecycle).
- Report the before/after: entries or `L1 records/vectors` counts, index
  size, what was merged/superseded/pruned, and a one-line recall sanity
  check (search for a fact that should still be retrievable).
- If nothing changed (memory already tight), say so — a clean pass is a
  pass.

## Keep-alive note

This skill is behavioral and self-contained: it reads/writes only memory
files and the pass state dir, never Hermes runtime or config. Safe across
updates.
