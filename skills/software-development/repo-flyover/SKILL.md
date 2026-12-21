---
name: repo-flyover
description: "Use when sweeping a repo. Hotspot-led, no full reads."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Code-Quality, Repo-Audit, Refactoring, Git, Delegation]
    related_skills: [github-code-review, subagent-driven-development, autonomy-gating]
---

# Repo Flyover

A flyover answers "what here is sloppy, stale, inelegant, or risky?" without reading the repo. Mechanical signals pick the targets, subagents read only their targets, the parent synthesizes. The parent's context must never hold the codebase.

Use it when the ask is a whole-repo sweep. Use `github-code-review` when the ask is a specific diff or PR — different job, different budget.

## When to Use

- "fly over this repo", "what's rotting in here", "audit the codebase at a high level"
- before starting work in an unfamiliar or long-neglected repo
- after a long gap in a personal repo, to find stale docs, dead paths, and oversized modules
- NOT for: reviewing one PR or diff (`github-code-review`), or a single-file question.

## Stage 0 — scope and budget

Fix the budget before the first command:

- default cap: **8 hotspots**, **~40 files read** across all subagents, **one helper run**
- helper runtime is capped by `--deadline` (default 55s). Do not raise it without saying why.
- if a run needs more than the cap, state the reason: "12 hotspots because the first 8 were one cluster" is fine; silently reading 30 files is not
- one repo per flyover. A monorepo is scoped to the subdirectory being swept, not the root.

## Stage 1 — mechanical sweep (never read the tree first)

```bash
~/.hermes/bin/repo-flyover <repo-path>
# writes ~/workspace/flyovers/<repo>-<YYYY-MM-DD>.hotspots.json
```

Read **only** the JSON (or the stdout summary). No directory listing, no source files, no "getting oriented" — orientation is the script's job. Exit code 3 means zero hotspots, which the script itself calls "not a clean bill": treat it as a failed run, not a verdict.

## Stage 2 — triage

Rank by `severity`, then by `score`, then by signal weight (`churn_size` and `long_function` beat `size_outlier` beat doc signals). Keep the top N within budget.

Every dropped hotspot gets a stated reason, one line each — "dropped: CHANGELOG.md size outlier, generated file", "dropped: 6 test churn entries, tests churn by design". Write the drop ledger into the report. This is what makes "nothing to report" impossible: an empty report is only valid with a full ledger and a stated reason for every item in it.

Usual noise: CHANGELOG/i18n/lockfiles/vendored trees, generated docs, test files flagged for churn alone, docs flagged only for size when the doc is an index.

## Stage 3 — targeted reads, one subagent per cluster

Cluster the kept hotspots (the JSON already assigns `cluster`). One `delegate_task` subagent per cluster — never one per hotspot. Each subagent is handed:

- ONLY its file list: paths plus the line anchors from the JSON
- ONE question, phrased so it has an answer: "is `get_available_models()` at api/config.py:9535 one responsibility or several, and what is the cheapest split?"
- the output contract: claim + evidence `file:line` + severity + suggested fix, under ~250 words
- an explicit instruction to read only the named regions (±60 lines around the anchor, or the function body), never the whole file

**The parent does not read the files itself.** If the parent opens a source file, stage 3 has failed — the fan-out exists so the code never enters the parent's context.

## Stage 4 — synthesis

Dedupe (one file commonly yields a churn hotspot and a size hotspot), classify each survivor as **sloppy / stale / inelegant / risky**, then write:

`~/workspace/flyovers/<repo>-<YYYY-MM-DD>.md`

Shape: TLDR → ranked action list (highest value first, each with `file:line` and the one-line fix) → per-finding detail with the evidence → dropped-hotspot ledger → what was not verified.

Do not promote a subagent claim to a fact without checking the line it cited. If you cannot verify it, write "claimed, unverified" next to it.

A proposed boundary is the claim most likely to be wrong: check that the cited line is a real seam and not a comment that *introduces* the next block. Prefer boundaries the code itself labels ("Phase 1: …") over ones inferred from indentation or a comment's position. When two subagents disagree on a line number, read that line — the disagreement is usually one agent counting the comment and the other counting the statement.

## Stage 5 — act

Per hotspot, under the standing autonomy rules (`autonomy-gating` skill):

- personal repo → fix, verify, commit, push, report. No approval needed.
- upstream NousResearch repo, or any repo the user does not own → propose only: report plus patch text, never push
- credentials, secrets, account changes → always ask
- never batch-fix unverified findings. Fix one, verify it, then the next. A flyover that ends in an untested 20-file commit is worse than a report.

## Anti-patterns (banned)

- **Reading whole files "to understand the codebase."** Banned. Sample the hotspot region only: a ±60-line window around the cited line, or the function body.
- **A flyover that finds nothing.** Zero findings means the triage was too generous or the run failed. Re-read the JSON before believing it.
- **One subagent per hotspot.** 44 hotspots do not get 44 subagents. Cluster them.
- **The parent reading code.** See stage 3.
- **Unstated drops.** Every dropped hotspot gets a reason, in writing.
- **Fixing during the sweep.** Stage 5 is a separate pass that starts after the report exists.
- **Metrics from memory.** Runtimes and counts come from the JSON's `runtime_s` and `summary`, never from recollection.

## Helper reference

`~/.hermes/bin/repo-flyover` — python3 stdlib, ~46KB, no deps, hard `--deadline` so it cannot hang.

Flags (defaults in parentheses):

- `path` (cwd) — repo to sweep
- `--json PATH` (`~/workspace/flyovers/<repo>-<date>.hotspots.json`) — output file
- `--top N` (12) — hotspots in the stdout summary
- `--max-hotspots N` (60) — cap on emitted hotspots
- `--deadline SECONDS` (55.0) — hard wall-clock budget
- `--since-days N` (180) — staleness window
- `--churn-commits N` (200) — commits scanned for churn
- `--min-churn N` (6) — min changes before a file counts as churny
- `--min-markers N` (2) — min TODO/FIXME/HACK markers per file
- `--no-lint` — skip configured linters
- `--quiet` — suppress the stdout summary

JSON shape: `schema`, `generated`, `repo` (path, name, branch, head, commits, tracked_files, dirty_entries, corpus, docs, dropped_hotspots), `window`, `summary` (hotspots, by_severity, by_signal, files_with_hotspots), `clusters[]`, `hotspots[]`, `notes[]`, `runtime_s`.

Each hotspot: `id`, `signal`, `label`, `severity`, `score`, `path`, `line`, `cluster`, `title`, `detail`, `action`, `metrics`, `status`.

Signals (14): `churn_size`, `size_outlier`, `long_function`, `debt_marker`, `stale_referenced`, `unreferenced`, `doc_drift_link`, `doc_drift_path`, `doc_orphan`, `doc_superseded`, `config_rot`, `action_deprecated`, `test_gap`, `lint`.

Measured runtimes (real runs, this machine, 2026-11-10):

- `ttrpg_gm` — 52 files, 0.25s → 13 hotspots (1 med)
- `hermes-webui` — 2,290 tracked files, 3.71s → 44 hotspots (5 high, 23 med, 16 low)
- `hermes-agent` — 22,551 files, 9.3s → 60 hotspots

The sweep is cheap; the reads are the expensive part. Count the budget in files read, not seconds.

## Known limits

- `doc_drift_path` has three false-positive classes seen on real repos: paths that are build-time generated (setuptools-scm, `_version.py`), paths documented as living in a maintainer workspace or a sibling repo, and full `https://` URLs into another repo whose path tail looks like a relative link. Check the citing line before writing a doc-drift finding.
- `unreferenced` is skipped on large corpora (name absent from a partial corpus is not evidence). Check `notes[]` before trusting a dead-code claim.
- Lint runs only if a configured linter is installed; otherwise `notes[]` says it was skipped.
- The helper reports `size_outlier` and `long_function` as separate signals on the same file — dedupe in stage 4.
