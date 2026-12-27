---
name: github-push-and-backup
description: "GitHub push verification, hygiene, and drift protection."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [GitHub, Git, Backup, Secrets, Verification]
    related_skills: [github-repo-management, github-auth]
---

# GitHub Push & Backup

Safely push local git repos to GitHub and keep the backup alive: verify pushes actually landed, run pre-push secret hygiene, protect against silent drift, and date events forensically. Complements the bundled `github-repo-management` (creation/clone/fork commands live there; this skill covers what it doesn't: verification, hygiene, drift, forensics).

## 1. Verify a push actually landed (deterministic)

Repo creation and "repo exists" are NOT the push. Run `scripts/verify-push.sh` from the repo (or by hand):

```bash
LOCAL=$(git rev-parse HEAD)
REMOTE=$(git ls-remote origin refs/heads/main)   # empty output = nothing ever pushed
[ "$REMOTE" = "$LOCAL" ] && echo "in sync" || echo "NOT pushed"
gh repo view OWNER/REPO --json visibility,createdAt,pushedAt
```

- Empty `ls-remote` while `gh repo view` shows the repo = **created-but-empty** (e.g. `gh repo create --source .` without `--push`, or a turn interrupted between create and push): `git push -u origin main`, then re-verify.
- "Repo exists" and "push landed" are independent facts — check both.
- Exit codes from the script: 0 in-sync, 1 no remote, 2 created-but-empty, 3 diverged.

## 2. Pre-push secret hygiene

- `git ls-files` lists the **tracked** set; `ls -la` shows gitignored secrets sitting on disk. Verify against the tracked set, not the working dir.
- gitleaks over tracked files (`gitleaks git -C . 2>/dev/null || gitleaks detect`); grep tracked files for key patterns if not installed.
- Individually eyeball suspicious small files (`.channel_ids*`, JSON placeholders) before pushing.
- Confirm `.gitignore` excludes env files, licensed content, runtime dirs — and that `.env.template` (not `.env`) is what got committed.

## 3. Drift protection — a one-time push is a snapshot, not a workflow

Repos that receive ongoing work (cron output, per-profile session work) silently decay into stale snapshots if nothing commits+pulls+pushes afterward. For any repo that isn't a finished artifact: set up an end-of-session commit+push ritual, or a cron/watchdog that detects a dirty tree. "Source of truth" requires the backup to keep moving.

## 4. Timeline forensics — session metadata ≠ event dates

Session records carry the session START date; long-running sessions span midnight and multiple days. To date an event: git commit dates (`git log --format="%h  %ad" --date=iso`), `gh repo view --json createdAt,pushedAt` (UTC), converted to local with `date`. Full procedure and worked example: `references/timeline-forensics.md`.

## 5. Rewriting published history (purge content, don't just delete it)

Deleting a file from the working tree leaves its content in history, and a public
repo's history is world-readable. Recipe and pattern-file format:
`references/git-history-purge.md`; content scrubber:
`scripts/scrub-history-content.py`.

The shape:

1. **Gate.** A force-pushed rewrite needs its own explicit OK (see the approval
   pitfall below). Before the user approves, tell them: every existing clone
   diverges, and GitHub keeps unreachable commits resolvable by SHA until their
   GC — a fresh clone scans clean while
   `api.github.com/repos/<o>/<r>/commits/<old-sha>` still returns 200. Only a
   GitHub Support purge request or delete-and-recreate is complete.
2. **Clean tree first.** Commit the content/doc edits so they become part of the
   rewritten history. The remote IS the backup until the push lands.
3. **Two purge passes** — paths (`--index-filter` + `git rm -r --cached
   --ignore-unmatch`) then content (`--tree-filter` + the scrubber). The filename
   being gone says nothing about the bytes.
4. **Drop local objects:** `rm -rf .git/refs/original`,
   `git reflog expire --expire=now --all`, `git gc --prune=now --aggressive`.
5. **Verify by bytes, on a fresh clone** — enumerate every blob
   (`git cat-file --batch-all-objects --batch-check`) and grep its content, not a
   path listing.
6. **Push with a pinned lease:**
   `REMOTE_SHA=$(git ls-remote origin refs/heads/main | cut -f1)` then
   `git push --force-with-lease=main:$REMOTE_SHA origin main`.
7. **Sweep the published surfaces:** the live site after CI rebuilds
   (cache-busted `curl`), stale CI artifacts of pre-purge builds
   (`gh api -X DELETE repos/<o>/<r>/actions/artifacts/<id>`), and any forks.

## Pitfalls

- **Never narrate completion before verification.** "Creating and pushing now" with the turn ending leaves the push unconfirmed — creation can land while the push never runs. Verify remote ref == local HEAD as part of finishing; after any user nudge ("go ahead"), re-check live state before assuming anything.
- **User corrections are evidence requests.** When the user corrects a date/fact, pull the real timestamps (git + gh API + local TZ) and confirm — then restate with evidence so the correction is checkable. A mislabeled timeline usually comes from session start-date metadata.
- **Critique what's there, not what docs claim.** Before critiquing or reporting on a repo: run the smoke test, grep for the claimed classes/handlers, check LICENSE/tests actually exist. README claims (license, test dir, feature list) are claims.
- **User-approval gate on all pushes.** Do not push branch changes, create PRs, force-push, or push commits to any GitHub project — including the user's own repos or upstream forks — until the user explicitly says 'ok', 'go ahead', 'push it', 'ship it', or gives an equivalent greenlight. Pushing without explicit approval wastes their time, creates notification noise, and may publish work they wanted to review first. When you have work ready to push, say so and wait. This covers the entire push/PR lifecycle, not just the first push.

- **A bare `--force-with-lease` is rejected right after `filter-branch`.** The
  rewrite also rewrites `refs/remotes/origin/main` locally, so the lease compares
  the remote against the REWRITTEN value. Pin the lease to the SHA read live from
  the remote (`git ls-remote origin refs/heads/main`).
- **GitHub keeps unreachable commits resolvable by SHA after a rewrite.** A fresh
  clone can scan clean while the old commits still answer on the API. Report that
  residual with the two real remedies; do not claim zero.
- **Stale CI artifacts are downloadable copies of pre-purge builds.** Delete the
  artifacts older than the purge and keep the newest (the live deployment came
  from it), then re-check the published URL once the rebuild deploys.

## Support files

- `scripts/verify-push.sh` — deterministic push-completion check (in-sync / created-but-empty / diverged).
- `scripts/scrub-history-content.py` — content scrubber for `--tree-filter` rewrites (heredoc blocks, whole lines, token substitutions), driven by a pattern file.
- `references/timeline-forensics.md` — dating events from git + gh timestamps, TZ conversion, worked example.
- `references/git-history-purge.md` — purging content from history: the gate, both purge passes, object GC, byte-level + fresh-clone verification, published-surface sweep, and the GitHub unreachable-object residual.
