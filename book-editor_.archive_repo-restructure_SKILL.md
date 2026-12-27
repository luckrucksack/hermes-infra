---
name: repo-restructure
description: "Restructure a git repo into layers, preserving history."
---

# Repo Restructure (layer splits, moves, import surgery)

Use when reorganizing a repo — layer splits (e.g. core/ / systems/ /
campaigns/), extracting modules into packages, renaming/moving files —
while preserving git history and keeping the code working.

## Golden rules

- **Tracked files: `git mv`** (history preserved). Untracked/gitignored
  data dirs: plain `mv`. Do them in the same pass, but keep the two kinds
  separate in your head — `git mv` refuses untracked files.
- **Create target dirs first** (`mkdir -p`), then move. A `.DS_Store` or
  leftover file makes `rmdir` fail — `ls` before `rmdir`, remove junk first.
- **Verify by RUNNING, not reading.** py_compile, bash -n, import checks,
  tests, secret scan, remote HEAD match. A file that parses in your head
  can still fail at import.
- **Never claim completion before verification.** Real failure mode: a
  multi-step job (create repo → push) where the first step landed and the
  second silently didn't. Verify each step's evidence before narrating it.
- **Same-pass reference sweep:** move code AND docs together, then grep for
  old paths/names across .py/.sh/.md — including print/usage text, launcher
  menus, test scripts, and doc examples, not just imports.

## Workflow

1. **Scope first:** grep each file-to-move's imports; check launchers,
   cron/launchd references to the repo (grep profiles dir + LaunchAgents)
   before moving anything — a hidden external reference is a landmine.
2. **Skeleton + moves:** mkdir target dirs; `git mv` tracked files
   (renames land as `R` in status — history preserved); plain `mv` for
   gitignored data dirs.
3. **Import surgery:** convert `sys.path` hacks to package imports; add
   `__init__.py` to new packages; for standalone scripts, bootstrap repo
   root onto sys.path from `__file__` (see pitfalls below).
4. **Stale-reference sweep:** grep old module names, old dir names
   (`data/`, `agents/`), old file names (`dcc_judge.py`), across py/sh/md;
   fix prints and usage text too. Re-grep until zero.
5. **Layer contracts:** write a README per new layer (what lives here, the
   contract), a STATUS.md when architecture is provisional ("under
   construction, final architecture TBD by <driver>"), and repoint
   .gitignore + env templates. Date-stamped snapshot docs get a one-line
   PATH NOTE header instead of rewriting their history.
6. **Verification battery** (below), then commit → gitleaks → push →
   verify remote HEAD == local HEAD (`git ls-remote origin refs/heads/main`
   vs `git rev-parse HEAD`).

## Import-surgery pitfalls

- **dirname off-by-one (bit two files in one session):** the number of
  `os.path.dirname` calls to reach repo root = directory depth of the file
  below root + 1. Root-level file → 1; `agents/x.py` → 2;
  `systems/dcc/x.py` → 3; `systems/dcc/tests/x.py` → 4. When moving files
  deeper, re-count — reusing the old count silently points at the wrong
  directory. Prefer `Path(__file__).resolve().parent.parent...` (symlink-safe)
  and verify by RUNNING the moved script, not eyeballing.
- **Entry shim:** keep the old entrypoint at root (`main.py` shim that
  imports the moved runtime) so launchers/docs keep working.
- **Config agnosticism pattern:** when the restructure's goal is
  domain-agnostic layers, strip hardcoded domain rules out of the core
  config into a registry (`systems/<id>/rules_text()`), env-selected
  (`ACTIVE_SYSTEM`), with graceful degradation (missing system → placeholder
  string, never a crash).
- **Pre-existing bugs surface during moves** (dead code, tests asserting
  APIs the code never had). Fix tests to be tolerant (e.g. accept tuple or
  int) rather than changing runtime semantics; flag the pre-existing bug
  honestly instead of claiming you introduced it.

## Verification battery

```bash
find <layers> -name "*.py" -exec python3 -m py_compile {} + && echo COMPILE_OK
for f in <scripts>.sh; do bash -n "$f" && echo OK "$f"; done
python -c "import <core.runtime>, <system.judge>"   # import check, fresh interpreter
./venv/bin/python tests/... && ./venv/bin/python systems/<id>/tests/...
gitleaks git --no-banner -v                          # no leaks on new commits
git ls-remote origin refs/heads/main | head -1       # == git rev-parse HEAD
git status -sb                                       # clean, tracking
```

Run tests with the project venv, not system python (dependency drift will
lie to you).

## Reference

Full worked case (ttrpg_gm layer split: gm_core / systems / campaigns /
integrations — move tables, dirname table, registry code, sweep patterns,
force-with-lease history rewrite for leave-no-trace):
`references/move-and-import-surgery.md`
