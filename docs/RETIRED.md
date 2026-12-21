# What stopped being maintained

Started 2026-12-20 by the subtraction pass (P4 of the ChatGPT-review job, W105).
One line per thing that stopped, with what replaced it. Nothing is added here
until it is gone from the machine and a real command has shown no trace of it.

## 2026-12-20 · first pass, 18 files, no service touched

Superseded copies that were sitting in live directories (9 files). Each was a
pre-change snapshot of a script that is still live and newer, and nothing on the
machine read any of them. `llm-router.py` still serves :8430 (health 200 after
the removal) and `disk-guard.sh` is unchanged and still on its 900-second tick.

- `~/.hermes/scripts/com.hermes.llm-router.plist.bak-20261110-104422`
- `~/.hermes/scripts/llm-router.py.bak-20261110-104422`
- `~/.hermes/scripts/llm-router.py.bak-chain-20261106-130039`
- `~/.hermes/scripts/llm-router.py.bak-deepseek-shape-20261110-192044`
- `~/.hermes/scripts/llm-router.py.pre-w77`
- `~/.hermes/scripts/start-llm-router.sh.pre-w77`
- `~/.hermes/scripts/memory-contradiction-scan.py.bak-20261110-111725`
- `~/.hermes/scripts/disk-guard.sh.pre-poolfix-20261220`
- `~/.hermes/scripts/disk-guard.sh.pre-truncatefix-20261220`

One-off scripts whose job a better tool now does (4 files).

- `~/.hermes/scripts/start-hermes-webui.sh`: the WebUI is started by
  `~/hermes-webui/start.sh`, which is what the launchd job runs.
- `~/.hermes/scripts/stack-update-core.sh`: a one-line wrapper around
  `~/.hermes/bin/stack-update`, which the launchd job runs directly.
- `~/.hermes/scripts/upload_to_drive.py` and `upload_drivethru_to_drive.py`:
  Google OAuth uploaders from August; Drive uploads now go through `rclone gdrive:`.

Loose artifacts (5 files). A zero-byte file named `=` from a shell typo on
29 November; two backups of `ARCHITECTURE.md` from 10 November, which is a
generated document (the generator was re-run, rc=0); a stale copy of the disk
guard's state file from the pool test; and a stray `.pyc` in `~/.hermes/bin`
that an import had written for the extensionless `recovery-status` script.

The generated inventory (`ARCHITECTURE.md`, all ten profiles) was re-run after
the removal, so it no longer lists any of these. No dangling reference remains.

Space: `df` read 9.3 GiB free before and 9.3 GiB after for the scripts, 10 GiB
before and 10 GiB after for the artifacts. The `du` of the whole set accounts
for 208 KB, which is why the honest freed figure is nothing. This pass was about
how many things are on the machine, not how much disk they use.

## 2026-12-20 · second pass, 29 files, credential copies only

The pile of `config.yaml` and `.env` backups spread through `~/.hermes` and the
profile directories, each carrying live secrets. 85 copies had accumulated, which
is well past the standing order of two newest per family; the tool that
implements that order, `~/.hermes/bin/prune-credential-backups`, is value-free
(it records path, size, mtime and hash, never a value) and had never been run
against the current pile.

- 29 deleted, 28 kept, 455,938 bytes accounted for by `du`.
- `df` read 9.5 GiB free before and 9.4 GiB after: the freed figure is nothing
  measurable, and the machine was writing to disk while this ran.
- Every live config still parses after the prune (root, music, ttrpg, fleet.yaml
  all read back clean), and the tool left alone any family whose live file is
  missing.
- It kept, as designed, the newest copy that carries a key name the live `.env`
  no longer has, so a credential dropped from a live file is not lost with it.
- Manifest: `~/.hermes/logs/credential-backup-prune-20261220T125229Z.log`

Root cause of the pile, named rather than patched around: every config write
mints a fresh timestamped copy beside the live file, and nothing ran the pruner
afterwards, so the pile grew back. Running the pruner by hand was the duct tape.

## 2026-12-20 · the producers fixed, and the backstop moved onto the guard

Both writers of ours now prune their own family the moment the write is done.
`~/.hermes/bin/set-key` calls the pruner after the write, `~/.hermes/bin/key-form`
after the live check, both as `--apply --quiet --no-manifest --only
~/.hermes/.env`, so the retention order still lives in one file and neither
writer keeps its own copy of it. The writer we do not own (Hermes core mints a
per-profile `config.yaml` copy on a config write) cannot be reached, so
`disk-guard.sh` runs the same tool on the tick it already has, right after the
spend check. No new job, no new timer, no new executable.

- Proved through the real writer, not by reading the code: a throwaway key was
  set through `key-form`, and the family came back where it started. Copies
  before 3 (2 `.bak` plus `.pre-update`), after 3: the write added one and the
  prune removed the oldest. The prune reported `kept 3, deleted 1, 23464 bytes`
  and the page said so. It kept `.env.bak-20261209T233725Z` for a reason it can
  show: that copy still carries `HERMES_DASHBOARD_BASIC_AUTH_USERNAME` and
  `..._PASSWORD`, which the live `.env` no longer has, while the copy it did
  delete (`.pre-update`) carried no key name the live file lacks.
- Proved through the guard's own tick: a real tick logged
  `COPIES --apply kept 33, deleted 9, 150523 bytes` after the `BALANCE` line.
  `df` read 8.7 GiB free before and 8.7 GiB after, and the guard's own KB pair
  moved 44 KB the wrong way while other writers were busy: the freed figure is
  nothing, and this was never a space claim.
- `.env` was put back byte for byte after the test (sha256 before
  `79e16c30…c9c28e`, identical after) and the one test copy was deleted. No
  manifest was written by either automated caller, so the log line is the record.
- A pruner that cannot run logs `COPIES-CANNOT` with the reason and deletes
  nothing, so an unreadable tree never reads as a clean pile.

## Open, waiting on owner (not deleted)

- `hermex-push`, a plugin installed and deliberately switched off since the
  double-notification bug. Re-enabling it is one command, so it stays.
- Two disabled one-shot cron records from 19 December and the three
  `mobile-webapp-*.sh` scripts they ran, the tooling that moved chat onto the
  Webapp. The owner has decided these stay: the kick script is the recovery path if
  the Webapp stops listening, and a recovery path is not dead weight.