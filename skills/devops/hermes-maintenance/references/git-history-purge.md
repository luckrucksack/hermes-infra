# Purging content from git history (and its server-side copies)

Use when content must leave a repo's history, not just the working tree:
sample/filler content, leaked secrets, licensed material — anything that should
never have been published.

## Gate

- **Get an explicit OK before the force-push** (see the approval-gate pitfall in
  SKILL.md). Rewriting history mints new SHAs; every existing clone diverges and
  the next pull conflicts. That is a different authorization from "delete the
  file" — describe the consequence and wait.
- Say the residual truth up front: **GitHub keeps unreachable commits resolvable
  by SHA after the rewrite** (`api.github.com/repos/<o>/<r>/commits/<old-sha>`
  returns 200 until their GC runs). A fresh clone looks clean while the old
  objects stay fetchable by anyone holding a hash. The only complete fixes are a
  GitHub Support purge request or delete-and-recreate the repository — both the
  user's call, never a unilateral cleanup.
- **The remote IS the backup until you push.** Verify the rewrite locally first;
  pre-rewrite history stays on origin, so a mistake is recoverable by re-cloning
  right up to the push.
- **The working tree must be clean.** Commit the doc/content edits first so they
  are part of the rewritten history.

## Step 1 — purge paths

```bash
export FILTER_BRANCH_SQUELCH_WARNING=1
git filter-branch --force \
  --index-filter 'git rm -r --cached --ignore-unmatch <path1> <dir/>' \
  --prune-empty --tag-name-filter cat -- --all
```

A path purge is half the job: the content usually survives inside OTHER files
and inside older revisions of tracked files. Always do Step 2.

## Step 2 — purge content

`--tree-filter` can edit contents (slower than `--index-filter`; fine for tens
to hundreds of commits):

```bash
cat > /tmp/patterns.txt <<'PATTERNS'
kill:    ^\s*echo "2\. Play 'The Demo Title'"$
heredoc: cat\s*>\s*\S*sample_adventure\S*\s*<<
sub:     \bmorwen\b => <pc>
PATTERNS

git filter-branch --force \
  --tree-filter 'python3 <skill-dir>/scripts/scrub-history-content.py /tmp/patterns.txt' \
  --prune-empty --tag-name-filter cat -- --all
```

`scripts/scrub-history-content.py` supports the three removal shapes this class
of work needs (pattern-file format is in its docstring):

- **heredoc blocks** — a script that GENERATES the deleted artifact
  (`cat > .../sample_x.json << 'EOF'` … `EOF`). Removing only the filename line
  leaves the generated content sitting in the revision.
- **whole lines** — menus, dashboards, doc mentions that exist only to name it.
- **token substitution** — examples that must stay readable and usable
  (`!spell morwen 2` → `!spell <pc> 2`) instead of deleting the line.

Keep patterns precise (filename form, quoted title). A bare phrase also matches
the rules file that *prohibits* the thing ("never create sample adventures…") —
stripping that removes the guard rail instead of the content. Read every
remaining hit before widening a pattern. Re-run this step until the byte scan in
Step 4 returns zero: partial passes leave leftovers (orphaned comment lines
naming what the removed block used to create).

## Step 3 — drop the old objects locally

```bash
rm -rf .git/refs/original
git reflog expire --expire=now --all
git gc --prune=now --aggressive
```

## Step 4 — verify locally, byte-level

```bash
# paths
git log --all --name-only --pretty=format: | sort -u | grep -i '<marker>'

# every object's CONTENT — the real proof. --batch-all-objects includes anything
# GC has not pruned, which is exactly where a half-finished purge hides.
git cat-file --batch-all-objects --batch-check | awk '$2=="blob"{print $1}' \
| while read b; do git cat-file blob "$b" 2>/dev/null | grep -qi '<marker>' && echo "TRACE $b"; done

# directories the deletion left behind
find . -type d -empty -not -path './.git/*'
```

## Step 5 — push (pinned lease)

```bash
REMOTE_SHA=$(git ls-remote origin refs/heads/main | cut -f1)
git push --force-with-lease=main:$REMOTE_SHA origin main
```

`filter-branch` also rewrites `refs/remotes/origin/main` locally, so a bare
`--force-with-lease` compares the remote against the REWRITTEN value and is
rejected. Always pin the lease to the SHA read live from the remote.

## Step 6 — verify the remote and every published surface

```bash
# independent proof: fresh clone, re-run the byte scan there
git clone -q <remote-url> /tmp/verify && cd /tmp/verify   # ... same scans ...
```

Then sweep the derived surfaces:

- **Rendered/published output.** A generated site keeps serving the deleted text
  until it is rebuilt and redeployed. After CI finishes
  (`gh run watch <run-id> -R <o>/<r> --exit-status`), check the live URL with a
  cache-buster: `curl -s "https://<site>/?v=$(date +%s)"` then grep it.
- **CI artifacts of pre-purge builds** are downloadable copies of the old site:
  `gh api repos/<o>/<r>/actions/artifacts --jq '.artifacts[] | "\(.id) \(.created_at)"'`
  then `gh api -X DELETE repos/<o>/<r>/actions/artifacts/<id>`. Delete the ones
  older than the purge; keep the newest (the live deployment came from it).
- **Forks** still hold the old history: `gh api repos/<o>/<r>/forks`.
- Delete the `/tmp` verification clone and the pattern/scrub files — they are
  copies of the content you just spent the session removing.

## Pitfalls

- `--prune-empty` drops commits that become empty after filtering. Expected, but
  the commit count shrinks — do not read that as data loss.
- A successful path purge is not a content purge. Verify by bytes, on a fresh
  clone, before claiming zero.
- `<dir/>` in the `git rm` filter removes that directory tree at every revision —
  use it for build output that should never have been committed (`site/`,
  `dist/`, `_site/`), which is repo-wide trace removal for free.
- Never rewrite a repo someone may have cloned without telling them their clones
  now diverge; never rewrite at all without an explicit OK.
