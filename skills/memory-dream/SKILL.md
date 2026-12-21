---
name: memory-dream
description: When memory needs consolidating, run the 4-phase dream pass.
version: 1.1.1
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
- `scripts/should-dream.sh check` says `due` (a week since the last pass,
  or ANY store over its 90% budget — the guard scans the default
  `MEMORY.md`/`USER.md` plus every profile's pair, and names the offender
  in the reason, e.g. `due:memory-full:ttrpg/USER.md`)
- `~/.hermes/memory-dream/due.flag` exists (a boot-time launchd job wrote it
  — `com.hermes.memory-dream`, run at every reboot)
- Builtin memory in context looks cluttered or contradictory (you can sense
  this directly — near-identical facts, stale versions, relative dates)
- The user asks ("run memory consolidation", "dream", "clean up memory")

Run `scripts/should-dream.sh status` to see every store's size against its
budget before deciding what to cut — it prints one `store <label> <chars>/<budget>`
line per file. USER.md's budget is 1620 (1800 x 0.9) and MEMORY.md's is 2700
(3000 x 0.9) — the limits were raised to 3000/1800 on 2026-12-03, so trust
the guard's printed numbers over any figure remembered from older notes.

Pick up `due.flag` and clear it via `mark` whenever a pass completes.

**A due verdict is a trigger, not a to-do item.** Seeing DUE (health line,
`check`, or `due.flag`) means the pass runs in that turn — see Safety
doctrine 0a. Never carry it forward as pending work.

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

Do NOT add more timers. The guard's weekly floor plus the memory-full trigger
already bounds churn — a healthy store must not get daily no-op passes.

## Safety doctrine (do not skip)

0. **Autonomy split (owner mandate 2026-11-04).** Memory consolidation —
   builtin AND TDAI, default AND profile stores — runs AUTONOMOUSLY when
   due, including merges, supersedes, and wording fixes on L1 records (one
   batch, then the pass report). Contradiction-scan flags are auto-applied
   when the judge's reason checks out against a repo/doc source of truth.
   Compelling gates that still require asking: (a) credentials;
   (b) upstream-Nous PRs; (c) HARD DELETES of content not user-flagged
   junk (irreversible — `.backup` first even when cleared).
0a. **DUE means NOW, in this turn (owner correction 2026-11-10).** The
   health line saying DUE or `should-dream.sh check` printing `due:<reason>`
   is an INSTRUCTION TO ACT, not a status to relay. Run the pass in the same
   turn it is seen, BEFORE any other work that turn, and never: defer it to
   a later turn, list it as outstanding/pending work, or wait for a go-ahead.
   Surfacing "still due" twice without acting is the failure this rule
   exists to prevent — the user has already pre-authorized the pass, so
   asking again reads as refusing to do the job. Only the exceptions in
   item 0 (credentials, upstream-Nous PRs, hard deletes of non-junk) justify
   stopping, and those are narrower than the pass itself: do the pass, hold
   only the gated change.
0b. **In a workstream the builtin write is refused — hand it over instead.**
   From any workstream chat the `memory` tool answers "A workstream doesn't
   save to this bot's memory", so Phase 3's builtin batch cannot run there and
   the pass dead-ends with its proposal unlanded while the guard keeps firing
   DUE. Do not force the write and do not call the pass blocked: run Phases 1–2
   and the read-only parts of 4, write the proposed entry to
   `~/.hermes/memory-dream/<label>.proposed` (or name the existing one), and
   hand it to the coordinator in the pass report — the coordinator lands it
   from a normal session, which is the only place the write is permitted. Landing: check `~/.hermes/memory-dream/*.proposed` first — diff any earlier proposal against the live store, fold what still applies, and note the supersession in the commit; a stale proposal applied verbatim resurrects outdated facts.
1. **Diff first, apply, report after.** Produce the concrete changes
   BEFORE writing (what merges, what gets superseded, what gets fixed),
   apply in the same pass, report the diff AFTER. Big or destructive
   passes: still present the diff and wait for a go.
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
- **Embedder health first, and loudly (~3 s):**
  `python3 ~/.hermes/skills/memory-dream/scripts/embedding_probe.py`.
  It must end `verdict: live` (exit 0). Three other outcomes:
  - `verdict: THROTTLED` (exit 2) — provider quota spent, single queries still
    work. Proceed with the pass and say so in one line; do not chase it.
  - `EMBEDDER DEAD` (exit 1) — recall is keyword-only and every consolidation
    decision this pass is half-blind. Fix it first (references/embedding-health.md)
    or state plainly that the pass ran on a degraded store.
  The two signals it watches: `/search/memories` answering `strategy=fts`
  instead of `hybrid`, and the newest L1 record having no vector. It went dead
  for 19 days once because nothing looked.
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
- Contradiction scan (scripted, read-only): run
  `~/.hermes/scripts/memory-contradiction-scan.py` (default store; set
  `MEMORY_STORE_DB=<store>/vectors.db` for a profile store). It FTS-candidates
  pairs, then the Gemini Decisions API (`gemini-decision-1`) answers two
  atomic questions per pair — `contradicts` (noul) and `relation` (choice) —
  40 pairs per call, gated at P(contradicts) >= 0.70, and writes flags to
  `~/.hermes/memory-dream/contradictions.json`. Review each flag: true
  contradiction → supersede/fix per Phase 3; false positive → ignore, no
  write. Cost ~$0.003 and ~1s per 60 pairs (one call per 40 pairs).
  Exit 1 = no `GEMINI_API_KEY`; exit 2 = every retry failed. Either way note
  it in the pass report and continue — never block consolidation on the scan,
  and never let a dead judge read as a clean store. An exit-2 run whose log
  shows `HTTP 429` on the retries is the free-tier daily quota, not a bug:
  the scan stops mid-candidate-list (e.g. `judged 80/1915`), so read the
  `judged N/M` line to state real coverage, and do NOT re-run it in a retry
  loop — the quota does not clear within a pass.
  The judge was swapped from the gpt-oss-120b router path on 2026-11-21 after
  a 60-pair confirmation: Decisions found 1 true contradiction (synthetic vs
  non-synthetic splitter oil) the incumbent missed across 60 pairs, at 0.9s
  vs 351s. The router dependency, batch-4 splitting and the separate verify
  pass are gone — the noul's `false_description` carries the adversarial
  both-true reading. Don't reintroduce the router judge without a new A/B.
- **Supersession needs explicit evidence (owner rule, 2026-12-05).** Invalidate
  a fact only when a later record states the new value plainly, or the owner
  says so. Never from absence ("no mention of X"), never from an inferred
  intent, never because a summary omitted it — silence is not evidence, and an
  unmentioned fact stays live. When the evidence is there, apply the edge:
  `scripts/supersede.py --old <id> --new <id> --reason "<the newer evidence>"`.
  It merges into `metadata_json` (never replaces the object), leaves the old
  row readable, and reverts with `--undo`. To read the store the way retrieval
  *should* — live rows only — use `scripts/live_rows.py --search "..."`.
- Source of signal: this session's context, recent sessions
  (session_search / memory search), the scan flags, and the store's own
  records. Skim; don't exhaustively re-read.

### Phase 3 — Consolidate
- **Builtin memory** (targets `memory`/`user`): ONE batch memory operation
  that removes/replaces stale spans, merges duplicates, and adds anything
  new — all in a single atomic call. Follow the memory tool's entry rules
  (declarative facts, not imperatives; no task-progress logs).
- **TDAI** (per `hermes-memory-config` skill): invalidate a stale fact with
  `scripts/supersede.py --old <id> --new <id> --reason "..."` — it writes
  `superseded_by` + `superseded_reason` + `invalidated_at` on the old row and
  `supersedes` on the new one, merged into whatever metadata already exists,
  and is idempotent. `--dry-run` when unsure, `--undo` to revert,
  `--full-backup` before a large batch. Never rewrite `content` to fake a
  correction: write the new fact as a new record and point the old one at it.
  `purge-junk` only for user-confirmed junk. Metadata-only edits need no FTS
  rebuild (`metadata_json` is UNINDEXED in `l1_fts`); after any *content* edit,
  rebuild BOTH FTS indexes. Never touch `conversations/<date>.jsonl` mirrors.
- Both: patch the disagreement at its source — fix the wrong entry, don't
  add a parallel "correction" note.

### Phase 4 — Prune & index
- Builtin: end EVERY store under its own 90% trigger (MEMORY.md ≤ ~2,700 of
  3,000; USER.md ≤ ~1,620 of 1,800; same per profile), with the highest
  signal-to-noise, so a pass clears the line with room to spare. No deeper
  target — 90% is the agreed trigger and churn bound. Keep entries
  declarative and dense.
- Duplicate rules are the cheapest win: profile USER.md copies accumulate the
  same rule twice (tables stated in two entries, `Adversarial pre-mortems`
  repeated across two) — merge them before compressing wording. Then fix
  stale cross-store facts: a profile store quoting an old model chain or an
  old bridge pin contradicts the default store and misleads that profile.
- **Embedding backfill (only while L0 coverage is low):** if
  `scripts/embedding_probe.py` shows L0 coverage under ~90%, run
  `python3 scripts/reembed.py --layer l0 --batch 90 --ipm 90`. It spends
  whatever the day's budget allows and stops cleanly at the cap — **exit 5
  means "today's quota is spent, resume after midnight Pacific", not a
  failure.** Resumable: it skips rows that already have a vector, and the
  spend ledger (`.embed_spend.json`) means consecutive runs add up instead of
  each assuming a fresh day. `--budget N` caps a single run, `--reserve`
  (default 150) keeps requests free for live queries.
  **Exit 4 with `stopped after 3 consecutive failed batches`** means it gave up
  on a repeating error rather than hammering it: read the line, fix the cause.
  The ledger counts only what this script spends, so live memory searches can
  have already eaten the provider's real budget — that is why a 429 stops the
  run after two tries instead of retrying to the end of the batch list.
- TDAI scene index (scene_blocks): one line per scene, `- [Title](file.md)
  — one-line hook`, ≤ ~150 chars, whole index under ~25KB; move detail into
  the scene file, keep pointers in the index.

## Measure (every pass, ~5 s, $0)

`scripts/memory_eval.py` runs 53 grounded questions (`references/eval-corpus.json`,
every expected answer traceable to a `source_record`) through the sidecar's
`/search/memories` — the same path the memory tools use — and scores normalized
string match. No LLM judge.

```
python3 ~/.hermes/skills/memory-dream/scripts/memory_eval.py
```

Record the headline `recall@5` in the pass report and compare it with the
baseline in `references/eval-baseline.md` (2026-12-05 hybrid: **96.2%**, 51/53,
all 53 answered by `strategy=hybrid`; the earlier FTS-only line was 90.6%). Read
the `strategy:` field first — if any question answered `fts`, the embedder was
down during the run and the number is not comparable. A drop of more than ~4
points on a quiet store means the pass removed or reworded something the owner
relies on — investigate before marking the pass done. `--verify-grounding` re-checks every expected
answer against its source record; run it after any pass that rewrites L1
content.

## After an update (Hermes, the plugin, or the sidecar)

```
~/.hermes/skills/memory-dream/scripts/verify-contract.sh
```

One command, ~10 s, read-only. It re-checks every dependency this skill has on
the install (table and column names, `metadata_json` key names, the sidecar port
and auth, the embedding model and its output dimensions, the eval corpus, the
supersede write path on a throwaway copy) and prints PASS/WARN per dependency.
Exit 1 means a hard dependency moved: read `references/update-safety.md`, fix
the dependency, re-run, and only then run a dream pass.

If the update replaced the embedding model or its endpoint, the sidecar drops
`l1_vec`/`l0_vec` on restart and nothing in the package refills them — run
`python3 scripts/reembed.py` (batched, resumable, prints the token cost) before
trusting recall. `scripts/embedding_probe.py` must then say `verdict: live`.

## After the pass

- **Commit the builtin store.** `~/.hermes/memories` is a git repo (locks and
  `*.bak*` ignored). Every pass, and every standalone memory batch that
  rewrites a file, ends with:
  `git -C ~/.hermes/memories add -A && git -C ~/.hermes/memories commit -m
  "memory: <what changed>"`. A repo nobody commits to is worse than no repo —
  it looks like history and holds none. `git log -p MEMORY.md` is how a
  trimmed rule gets found again, so name the entry in the commit message.
- `scripts/should-dream.sh mark` to record the timestamp (atomic; also
  updates the lock lifecycle).
- Report the before/after: entries or `L1 records/vectors` counts, index
  size, contradiction flags found (and which were real vs false-positive),
  what was merged/superseded/pruned, and a one-line recall sanity
  check (search for a fact that should still be retrievable).
- If nothing changed (memory already tight), say so — a clean pass is a
  pass.

## Keep-alive note

This skill is behavioral and self-contained: it reads/writes only memory
files and the pass state dir, never Hermes runtime or config. Every script
lives under this skill's `scripts/` (never in `~/.hermes/hermes-agent/`, which
an update replaces, and never in `~/.memory-tencentdb/node_modules/`), reads
the schema at runtime and fails loudly when a column is missing, and opens the
store read-only unless it is applying a backed-up write. Re-verify with
`scripts/verify-contract.sh` after any update; the dependency list and the
repair order are in `references/update-safety.md`.
