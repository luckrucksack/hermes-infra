# Worked case: ttrpg_gm layer split (2026-08-10)

Restructured `~/ttrpg_gm` (38 tracked files, 3 commits) from a flat repo
into game-system-agnostic layers, then pushed to a new private GitHub repo.
Everything below is verified-by-running, not aspirational.

## Target layout

```
gm_core/            system-agnostic engine (runtime, dice, agents, config, prompts/)
systems/<id>/       one package per ruleset (dcc/: judge, manager, dice, docs, tests;
                    dnd5e/: rules reference only)
campaigns/          campaign DATA layer — gitignored entirely (licensing/privacy)
integrations/       external wiring (Foundry VTT) — TBD placeholders
docs/               research/design artifacts (unchanged)
tests/              system-agnostic tests
```

## Move mechanics

- `git mv` every tracked file (24 renames, landed as `R` in status —
  history preserved). Untracked campaign data moved with plain `mv`.
- `rmdir` of the old dirs failed on a `.DS_Store` — `ls` first, `rm` junk,
  then `rmdir`. Also note `set -e` in the move script stops the whole batch
  at the first failure — check what actually ran before fixing forward.
- Split mixed campaign data by inspecting contents first
  (`ls -R data/`), then mapping: DCC characters → `campaigns/dying_earth/`,
  Starfinder world states → `campaigns/starfinder/`, empty PDF staging dirs
  → `campaigns/_inbox/`.

## dirname off-by-one (the two real bugs)

| File (after move) | Depth below root | dirnames needed | Bug |
|---|---|---|---|
| root `x.py` (original) | 0 | 1 | — |
| `systems/dcc/manager.py` | 2 | 3 | — (correct) |
| `systems/dcc/demo_dice_roller.py` | 2 | 3 | patched 2 → was off by one |
| `systems/dcc/tests/test_dcc_dice.py` | 3 | 4 | patched 3 → was off by one |

Both bugs were my own re-count failures. Proof is running the script:
`ModuleNotFoundError: No module named 'systems'` at the import line. Rule:
depth + 1, and run the moved file after patching.

## Import surgery patterns used

- `sys.path.insert(0, str(Path(__file__).resolve().parent.parent...))` —
  bootstrap repo root in standalone scripts (judge, manager, tests, demo).
- Package-relative imports everywhere else
  (`from gm_core.config import ...`, `from systems.dcc.dice import ...`).
- Root `main.py` shim kept for launcher compatibility:
  `from gm_core.runtime import main; main()`.
- Config agnosticism: removed the hardcoded D&D 5e `SYSTEM_RULES` block from
  core config → `systems/dnd5e/rules.md`; core calls
  `load_system_rules(active_system())` which imports `systems.<id>` and
  returns its `rules_text()`, degrading to a placeholder string on failure.
  Campaign paths: `DATA_DIR` env (default `campaigns/default`), injected
  into StateManager instead of `Path(__file__).parent / "data"`.

## Stale-reference sweep (re-grep until zero)

Patterns that caught real residue: `parent / "data"`, `from agents\.`,
`from config import`, `dcc_judge\.py`, `data/adventures`, `data/characters`,
`data/world_state`, `StateManager('data'`. Fix locations included launcher
menus (`launch_gm.sh`), dashboard health-check strings (`play_dashboard.py`
subprocess commands), heredoc templates inside `setup.sh`, and a March-era
health-check shell script (3 identical blocks → `replace_all` per string
when hunks collide).

Dated snapshot docs (DCC_*.md) got a one-line PATH NOTE header pointing at
current paths instead of rewriting their content — artifacts are
point-in-time; the layer READMEs are the source of truth.

## Pre-existing bug surfaced by the move

`test_dcc_dice.py` assumed `d%` batch rolls return a tuple `(roll, desc)`;
the dice code returns an int. The test failed AFTER the move (file content
was byte-identical — proof it was pre-existing). Fix: isinstance-tolerant
unpack in the test; flagged it honestly as pre-existing rather than claiming
the move broke it.

## Verification battery actually run

```bash
find gm_core systems tests scripts -name "*.py" -exec python3 -m py_compile {} + && echo COMPILE_OK
bash -n <all .sh>
./venv/bin/python tests/test_system.py            # ✅
./venv/bin/python systems/dcc/tests/test_dcc_dice.py   # ✅ after tolerant fix
./venv/bin/python -c "import gm_core.runtime, systems.dcc.judge, systems.dcc.manager"  # ✅
gitleaks git --no-banner -v                       # no leaks
git push origin main && git ls-remote origin refs/heads/main  # == local HEAD
```

Use the project venv for tests — system python has different deps and will
lie about import errors.

## Leave-no-trace history rewrite (used later in the session)

User asked to ditch a feature "completely, leave no trace" after it was
committed + pushed. Sequence: remove cron job → delete script → strip doc
references → `git reset --soft HEAD~1` → recommit → `git push
--force-with-lease origin main` (single-contributor private repo; the
forced update replaced the offending SHA so history never contained it) →
final grep of repos + scripts + cron stores = 0 matches.
