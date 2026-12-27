# Restructure Pitfalls — field notes from a real layer split (2026-08)

Concrete failure modes and fix recipes from restructuring a working
Python repo into gm_core/ (agnostic engine) + systems/ (pluggable game
systems) + campaigns/ (gitignored data) + integrations/ (TBD wiring).

## 1. dirname() off-by-one (hit TWICE in one session)

Moving a Python file deeper into the tree breaks `sys.path` bootstraps.
Original pattern (file at repo root) used ONE dirname to reach the root:

```python
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
```

Each directory level the file moves DOWN adds exactly one dirname():

- File at `systems/dcc/manager.py` → 3 dirnames (dcc → systems → root)
- File at `systems/dcc/demo_dice_roller.py` → 3 dirnames
- File at `systems/dcc/tests/test_dcc_dice.py` → 4 dirnames
  (tests → dcc → systems → root)

Symptom: `ModuleNotFoundError: No module named 'systems'` raised at the
FIRST import line even though the bootstrap ran earlier in the file —
an off-by-one makes the appended path one level too deep, so the
package isn't importable. The import check appeared to work when run
from the repo root (cwd was on sys.path) and only failed when the file
was executed directly with a different cwd — verify from a fresh cwd.

## 2. Blocked compound terminal commands

`terminal(command=...)` rejects payloads it parses as oversized or
malformed: nested `$(grep ... | cut -d: -f1)` substitutions, big
multi-pipe greps, chained `sed -n "$(grep ...)"`. Error text:
"BLOCKED (hardline): command parser limit or malformed executable
payload" — the command is saved to
`~/.hermes/cache/blocked-scripts/<name>.sh`; the OPERATION is fine, run
the saved script or split it into flat pieces. Lesson: keep commands
short and flat; locate lines with read_file/search_files instead of
shell substitution.

## 3. git mv + macOS .DS_Store

`rmdir` fails ("Directory not empty") on dirs containing .DS_Store —
remove the .DS_Store first. Cosmetic, but it stops `set -e` scripts
mid-run, so do data-dir cleanup as separate steps and re-check state
before continuing.

## 4. Pre-existing test bugs surface after moves

`test_dcc_dice.py` failed with "TypeError: cannot unpack non-iterable
int object" — the test assumed `batch_roll()` returns a tuple for d%
rolls; the function returns an int. File content was byte-identical
(git mv), so it was broken BEFORE the restructure. Fix: tolerate both
shapes (`if isinstance(result, tuple): ... else: ...`) and note it as
pre-existing in the commit message. Also: two March-era shell test
runners referenced character JSONs that had NEVER existed in the data
dirs — already broken. Repoint paths to the new layout and add a
STALE header note; don't silently delete or rewrite.

## 5. Gitignore for a tracked-data layer

```gitignore
campaigns/*
!campaigns/README.md
```

Keeps the layout contract tracked, excludes all data. Plain `campaigns/`
would hide the README too. Add `!campaigns/README.md` AFTER the wildcard.

## 6. The layered-repo pattern (target shape)

- `gm_core/` — agnostic engine (runtime loop, providers, state, content
  pipeline). ZERO system rules, ZERO campaign data.
- `systems/<id>/` — pluggable; contract = `SYSTEM_ID` + `rules_text()`
  in `__init__.py`; core loads rules via registry
  (`load_system_rules(active_system())` with env `ACTIVE_SYSTEM`),
  never by hardcoded import.
- `campaigns/` or data layer — gitignored; selected by a `DATA_DIR` env
  var; core never hardcodes a data path.
- `integrations/` — placeholder for the wiring that will eventually
  dictate the architecture (write it as NOTES + "TBD").
- Docs: README written for the consuming agent (layer map, entrypoints,
  env vars, invariants); STATUS.md for under-construction repos.

## 7. Verification one-liners

```bash
# compile everything moved
find gm_core systems tests scripts -name "*.py" -exec python3 -m py_compile {} +

# shell syntax
for f in scripts/*.sh systems/*/tests/*.sh; do bash -n "$f"; done

# imports from a fresh cwd (not the package dir)
python -c "import <pkg>.runtime, <pkg>.config; print('OK')"

# push truth: remote HEAD vs local HEAD
git ls-remote origin refs/heads/main
git rev-parse HEAD

# empty-repo signature: defaultBranchRef.name == "" and pushedAt == createdAt
gh repo view owner/repo --json visibility,defaultBranchRef,pushedAt

# secret scan on the new commit before pushing
gitleaks git --no-banner -v
```

## 8. Stale-ref sweep patterns

```bash
grep -rn "from agents\." --include="*.py" .
grep -rn 'Path(__file__).parent / "data"' --include="*.py" .
grep -rn "data/adventures\|data/characters\|data/world_state" --include="*.py" --include="*.sh" .
```

Sweep .md docs too (dated docs get a PATH NOTE header, not a rewrite).
Re-sweep AFTER import surgery — the first sweep misses imports you
only fixed in step 4.
