---
name: codebase-restructuring
description: "Restructure repos: layer split, package moves, import fixes."
category: software-development
---

# Codebase Restructuring

Use when reorganizing a repo: split into layers/packages, move modules
between directories, extract an agnostic core from system-specific code,
move data out of the codebase, or make a repo "agent-facing" (consumed by
an agent that will port/bridge/wire it elsewhere). Also covers the
verification battery that must follow any large move.

## Trigger

- "Restructure / reorganize the repo"
- "Make X game-system / platform / provider agnostic — put specific things in their own thing"
- "Move campaign / data / config out of the codebase"
- "Structure it so an agent can consume it directly (ported/bridged/wired)"
- Any task that moves >5 files or changes import topology

## Workflow

### 1. Inspect before moving

- Entrypoint imports: `grep -nE "^import |^from " main.py` and friends
- Launcher scripts and every path they reference (also subprocess strings inside Python)
- External references to the repo path (cron, launchd, profiles):
  `grep -rn "<reponame>" ~/.hermes/profiles/*/scripts ~/Library/LaunchAgents ~/.hermes/cron`
- Test files' sys.path bootstraps — they break first when files move
- Hardcoded paths: `grep -rn 'Path(__file__).parent / "data"' --include="*.py" .`

### 2. Write the layer contracts FIRST

Layer READMEs define what belongs where — write them before/with the
moves. For agent-facing repos: README = layer map + consumption brief
(entrypoints, env vars, contracts, invariants), written for the consuming
agent, not a human. Under-construction repos get a top-level STATUS.md
("final architecture TBD — will be dictated by <the integration target>")
plus a one-line pointer at the top of the README.

### 3. Move with `git mv` (history preserved)

- `mkdir -p` targets first, then `git mv` all tracked files; plain `mv`
  for untracked data dirs
- Data layer + gitignore: `dir/*` + `!dir/README.md` — keeps the layout
  doc tracked while excluding all data (plain `dir/` would hide the
  README too)

### 4. Import surgery

- Rewrite imports in entrypoints, tests, launcher scripts, and subprocess
  command strings (scripts love to shell out to old module paths)
- sys.path bootstraps: count dirname() levels to the repo root — the
  classic off-by-one. File moved N levels deeper = N more dirname() calls.
  Recipe + real numbers: references/restructure-pitfalls.md

### 5. Stale-reference sweep — run TWICE (after moves, after surgery)

grep for old package prefixes (`from agents.`), old data paths (`data/`,
`Path(__file__).parent / "data"`), old filenames, old subprocess strings.
Cover .py AND .sh AND .md. For dated docs with stale paths: add a one-line
PATH NOTE header pointing at the live map — don't rewrite history.

### 6. Verification battery (never claim before running)

- `python -m py_compile` on every moved .py
- `bash -n` on every .sh
- Import check from a fresh cwd: `python -c "import <pkg>; ..."`
- Run the real tests, not just compile
- Secret scan before push (gitleaks)
- If pushed: verify remote HEAD == local HEAD (`git ls-remote origin`)
  and `pushedAt` advanced past `createdAt` (`gh repo view --json ...`)

### 7. Handle pre-existing breakage honestly

`git mv` preserves content byte-for-byte — so anything that fails after
the move was failing before it. Fix trivial bugs (one-line syntax errors,
shape-tolerance in tests), mark stale scripts with a header note, and say
"pre-existing" in the commit message. Never leave broken files silent.

## Pitfalls

- **dirname() off-by-one** — the #1 breakage when moving Python files
  deeper. Symptom: `ModuleNotFoundError` on the first import even though
  the sys.path bootstrap ran. Count parents to root; verify by importing
  from a different cwd.
- **Nested `$()` / giant compound terminal commands get blocked** — the
  command parser rejects oversized/malformed payloads (saved under
  `~/.hermes/cache/blocked-scripts/`). Keep commands flat and short; use
  read_file / search_files instead of `$(grep ... | cut ...)` shell
  substitution.
- **Parallel patches to the same file can race** — use one V4A multi-hunk
  patch per file instead of several replace calls in one batch.
- **Never narrate completion before verification** — "creating and
  pushing now" ended with the repo created and nothing pushed. Verify
  with `git ls-remote` + `gh repo view` before claiming; an empty repo
  shows `defaultBranchRef.name == ""` and `pushedAt == createdAt`.
- **Verify event dates with real timestamps, not session metadata** —
  a session's `when` is its START time; long sessions span days, so an
  event in the tail (handoff, push, final commit) can be much later
  than the session date. When a restructure or push's date matters,
  read it from git log author/committer dates, `gh repo view --json
  createdAt,pushedAt`, or local `date` — a handoff was once reported
  at the session's start date when it actually happened two days later.
- **macOS `.DS_Store` blocks `rmdir`** — remove it before rmdir in trees
  that were opened in Finder.

## References

- references/restructure-pitfalls.md — concrete failure modes + fix
  recipes from a real layer-split restructure (off-by-one numbers,
  blocked-command examples, gitignore pattern, verification one-liners).
