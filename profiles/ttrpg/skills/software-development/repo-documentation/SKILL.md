---
name: repo-documentation
description: "Use when writing or auditing a repo's docs for newcomers."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [docs, readme, quickstart, audit, plain-writing, repo]
---

# Repo documentation

Writing and auditing a repository's public documentation: the README, the
quickstart, the docs site. The owner's standard is that a newcomer gets from a
fresh clone to a working setup without reading anything they do not yet need,
and that every command in the instructions actually runs.

## When to use

- Writing or revising a README, quickstart, or docs page for any repo.
- Auditing docs after several workstreams have appended to the same repo, which
  is when duplicated paths and stale literals accumulate.
- Any time the owner says the wording is long, jargon-heavy, or that the
  instructions need checking.

## The standard

- **One front door.** The README is for someone who has never seen the project:
  what it is, what they need, and one pointer to the setup path. Two competing
  quickstarts, or a docs home that repeats the README, make the reader choose
  before they understand the choice.
- **Two depths, kept apart.** The newcomer gets what to do next and nothing
  else. Machine detail (CLI reference, architecture, file formats) sits behind a
  clear break for readers who chose to go deeper. Do not make anyone understand
  a component before they need it: name the thing they already know ("the AI",
  "your table") over the internal name of the module.
- **Plain prose.** Short sentences. Cut the adjective that carries no
  information and the sentence that repeats the last one.
- **Lists over tables.** He reads docs on a phone and wide tables wrap
  off-screen, so use prose and bullets. Documentation also obeys the fleet's
  writing bans: no "not X, it's Y" reversal, no closing flourish, no emoji
  checklists, no bold-label bullets.
- **Delete, do not park.** A redundant page is worse than no page, because it
  can be read and believed.

## Verify the instructions, do not just read them

Prose can read perfectly while a command inside it is wrong, and a wrong command
leaves the reader with a broken setup and no error that names the document. Work
the pathways:

1. **Inventory first.** `wc -l` across the top-level markdown and the docs tree
   to find the bloat, the duplicates, and the files worth reading.
2. **Grep the literals that drift.** Ports, hostnames, key names, paths and
   script flags get copy-pasted and go stale in a dozen files at once while
   nobody re-reads them. Sweep every occurrence, not the first one found.
3. **Check each command against the script that runs it.** Read the script's
   `usage()`/`--help` and confirm the flags and arguments exist. A step that
   names a credential the profile does not use leaves a bot with no model: get
   the provider from `hermes -p <profile> config get model.default`, and the key
   name follows from that rather than from habit.
4. **Check the order.** "Create the account, then run the installer that asks
   for its password" can be followed; the reverse cannot. A correct command in
   the wrong sequence is still a broken pathway.
5. **Prove the build.** The docs site must build clean: `mkdocs build --strict`
   fails on a broken link or a nav entry with no file, which is the check that
   catches a rename orphaning a page.

## Sort every markdown file into one of three homes

Before moving anything, classify each file, because the right home differs:

- **Published pages** — in the nav, written for a visitor.
- **Internal working docs** — a backlog, a pinned-future list, running development
  notes. Current, not history, and not for a visitor. Give these a top-level
  `notes/` directory, not a hole in `docs/`: the published tree holds only pages a
  visitor reads, and a live file left in `docs/` out of the nav is invisible and
  mis-filed at once.
- **History** — dated research, superseded architecture revisions, postmortems.
  These move to `docs/archive/`, kept in the repo as the record and taken out of
  the site build:

  ```yaml
  # mkdocs.yml — the archive is built nowhere, navved nowhere, and its own
  # old internal links are not chased
  exclude_docs: |
    archive/
  ```

  That key needs mkdocs 1.5+. Without it the archived pages are still built and
  their stale cross-links still checked, so each move drags in link repair you did
  not sign up for. Archiving is the cheap reversible move; ask before deleting
  history when the call is not obvious.

## Relocating pages without dangling pointers

A move breaks every path that named the file, and the references are scattered
past the docs tree. Work in this order:

1. Fix every reference, not the first found: grep the old path across
   `git ls-files` (docs, README, `AGENTS.md`, doctrine and skill files, scripts,
   status documents).
2. Verify mechanically. Resolve each remaining reference against the filesystem
   and print the ones that do not exist, so the check is exhaustive rather than a
   spot-read.
3. **Leave `CHANGELOG.md` as written.** A changelog records what was true then;
   repointing its old path mentions falsifies the history it exists to keep. Point
   the current-state document at the new paths and let the log stand.
4. `git mv` rather than delete-and-add, so the diff reads as a rename.
5. Finish with `mkdocs build --strict`, which fails on any link or nav entry the
   move orphaned and so proves the sweep complete.

## Landing a docs pass

A docs pass usually lands on a tree another workstream has modified. Stage
explicit paths (never `git add -A`), leave foreign modifications unstaged, and
name in the report which files were left alone.

## Pitfalls

- **A wrong literal survives a proofread.** Every review pass reads for sense,
  and the sense is intact when a port is stale. Sweep literals mechanically,
  because the reading eye will not catch them.
- **A new page is a nav debt.** Adding a docs file without a nav entry makes it
  unreachable; removing one without clearing its links fails the build. Do both
  in the same pass and let the strict build prove it.
