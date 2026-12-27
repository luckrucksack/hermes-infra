---
name: project-documentation
description: "Use when updating project docs, STATUS files, or posts."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [docs, architecture-docs, status-file, mkdocs, github-pages, readme, writing, voice]
    related_skills: [architectural-recall, technical-investigation, github-push-and-backup]
---

# Project Documentation — living docs and public write-ups

Writing and maintaining the written record of a project: the versioned
architecture doc, the STATUS file, the docs-site index/nav, and the
public-facing copy (README, announcement, forum post) that points at them.
Reference implementation of the shape: `~/ttrpg_gm` — a dated
`docs/<project>-architecture-<date>.md` chain, a `STATUS.md`, and an MkDocs site
published to GitHub Pages by CI.

## When to Use

- The owner asks for a write-up, rundown, or status of what a project has
  built, or asks to update/refresh an architecture doc.
- The docs have fallen behind the system, or a doc's claims need re-checking
  against the running services.
- A public post, README, or announcement is going out and must be accurate,
  in the owner's voice, and pointing at a repo with no stale claims.
- Any edit that changes what a project's docs index, nav, or STATUS file must
  point at.

Not for: writing implementation plans (see `writing-plans` / `plan`) or
locating past design decisions when nothing needs writing (`architectural-recall`).

## Standing rules (always on)

1. **Ground every claim in the live system before writing it.** Run the
   project's own harness (bridge check, `/health`, `--version`, the installed
   config) and read the real values. A doc written from the previous doc
   inherits its drift — the system moved on, and the next reader trusts the doc
   over the system.
2. **Version architecture docs; never overwrite them.** New dated file, old one
   kept, header naming what it supersedes, and a one-line "Superseded <date> by
   <link>" pointer added at the top of the old one. The decision trail is the
   artifact — but a stale doc read as current is worse than no doc.
3. **Wiring is part of the edit, not a follow-up.** The landing page, the site
   nav, and the STATUS file must point at the new canonical doc in the same
   pass. `search_files` for the old filename to find every reference instead of
   assuming there is one place.
4. **Sweep the files the write-up will link to for claims that are now false,
   and fix them in the same pass — the public README first.** The write-up
   drives traffic to a file you did not touch, and that file is the one that
   contradicts you. Fastest-drifting claims: provider/model names, "not built
   yet" status of a feature, version pins, and anything copied between docs.
   Report each fix in one line.
5. **Verify the artifact renders before calling it done.** Build the docs site
   strict and check relative links resolve. Harness:
   `scripts/check-doc-links.py`. MkDocs: `python3 -m mkdocs build --strict`.
6. **Non-nav pages still publish.** On a MkDocs/Pages site, a markdown file
   omitted from nav is still built and reachable by URL — nav omission is not
   privacy. Keep internal ops notes, session handoffs, and anything with
   credentials or private addresses out of the published docs tree, or exclude
   them in config.
7. **Never commit, push, or publish without explicit approval.** Leave the
   change on disk, report what changed, and offer the commit in one line.

## Procedure — updating project docs

1. Read the current canonical doc and the status file **in full**. Not summaries.
2. Verify live state: the project's check harness, service health endpoints,
   installed package versions, `git log --oneline`. Batch these reads.
3. Diff the doc against live state and list what changed since the doc's date.
   This list is the reason the update exists — write it down before editing.
4. Write the new versioned doc in this order: what it is (the bar it is held to)
   → principles → layer/ownership map (who owns what, and the conflict rule) →
   verified-state ledger → roadmap → open items → revision history.
5. Wire it: landing page, site nav, STATUS file, superseded pointer on the old doc.
6. Sweep linked files for stale claims (rule 4).
7. Build strict + link check (rule 5).
8. Report: what changed, what is verified, what is left. Offer the commit.

## Writing the verified-state ledger

- State what is **verified right now** with the evidence (command run, tool
  count, service status), never "should work".
- Keep an explicit **"not yet / what does not work"** section. Naming the gaps
  is what makes the rest of the doc credible, and the owner reads that section
  first. An all-green ledger reads as marketing and gets discounted.
- Record the operational knowledge that cost real time as rules with their
  mechanism attached (why the failure looks the way it does), one line each —
  it is the highest-value part of the doc and the part nobody can reconstruct.
- Numbers over adjectives: tool counts, ports, versions, record counts.

## Public write-ups (posts, READMEs, announcements)

Voice, structure, and venue tailoring: `references/public-post-voice.md`.
Always-on subset: regular language, no hype adjectives, no folksy register, no
markdown tables, honest about what does not work, one artifact per message
(the owner reads on a phone and can only copy a whole message).

When the write-up is public, the repo it links to is part of the deliverable:
run the stale-claim sweep (rule 4) *before* publishing, and say in the handoff
what you fixed so the post does not ship pointing at a wrong claim.

## Supporting files

- `references/public-post-voice.md` — the owner's voice for public copy,
  paragraph structure, do/don't list, per-venue adjustments.
- `scripts/check-doc-links.py` — report relative `.md` links that do not
  resolve; run before declaring a docs edit done.
