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

Our writer now prunes its own family the moment the write is done:
`~/.hermes/bin/key-form` calls the pruner after the live check as `--apply --quiet
--no-manifest --only ~/.hermes/.env`, so the retention order still lives in one
file and the writer keeps no copy of it. (`bin/set-key`, its clipboard sibling,
was cut 2026-12-31: the clipboard is unreadable under TCC.) The writer we do not own (Hermes core mints a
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

## Retired 2026-12-21

- `profiles/machinery-2`, the bot roster showed it as "Machinery (copy)". A
  duplicate with 0 sessions, 0 messages, no memories and no bot identity of its
  own; the gateway's own reconcile line reported "0 adapter(s) connected" for it.
  Removed in the same pass that declared it: the block came out of `fleet.yaml`
  (backup `fleet.yaml.bak-20261221-155749`) and the profile was moved rather than
  deleted, to `~/.hermes/backups/machinery-2-removed-20261221-155749`, with a
  tarball of the same tree at `machinery-2-profile-20261221-155742.tar.gz`.
  Restore is one `mv`. `fleet-check` reads 0 findings with 11 profiles declared
  and 11 observed, so nothing was hidden to make the check quiet.

## Retired 2026-12-21 · doctrine and schedule

One doctrine file replaces two. `doctrine.md` is the single source of fleet rules and
every `SOUL.md` is generated from it plus that bot's `BOT.md`; `fleet-rules.md` is gone,
and `fleet-sync` with its launchd job. A generated file that disagrees with its source is
no longer possible.

Two morning notifiers replaced by one. `ai.hermes.daily-call-report` sent an iMessage at
08:00 every day whether or not anything had changed, and `com.hermes.event-notify` spoke
on the same timer. Both are gone; `com.hermes.daily-digest` runs at 08:00, hashes state
and stays silent when nothing moved.

`com.hermes.reliability-page` is gone. Its timer was removed first and the job left
loaded with `RunAtLoad`, which runs once and idles, so it was booted out and its plist
moved to `com.hermes.reliability-page.plist.removed-20261221`. Restore from there if the
published page is still wanted. The music monthly meter cron and the memory-dream weekly
delivery also stopped.

`machinery-2` was recreated twice before it stayed gone: the directory had been moved by
hand while the multiplexer still held it in its roster, so the gateway rebuilt it. The
supported removal is `hermes profile delete machinery-2 -y`. Recorded so it is not
learned a third time.

Guardrails tightened in the same pass: telemetry `send: false`, `redact_pii: true`,
dashboard session TTL 30 days. `sessions.auto_prune` was left false on purpose, because
pruning deletes conversation history and that is Chris's call, not a refactor's.

## Open, waiting on Chris (not deleted)

- `hermex-push`, a plugin installed and deliberately switched off since the
  double-notification bug. Re-enabling it is one command, so it stays.
- Two disabled one-shot cron records from 19 December and the three
  `mobile-webapp-*.sh` scripts they ran, the tooling that moved chat onto the
  Webapp. Chris has decided these stay: the kick script is the recovery path if
  the Webapp stops listening, and a recovery path is not dead weight.
## machinery-2 removal, second pass (2026-12-21 19:21)

The 15:57 move of `profiles/machinery-2` did not tell the running multiplexer
gateway, whose in-memory roster still served the profile; the directory was
recreated and kept updating `state.db` and `SOUL.md`. The supported removal is
`hermes profile delete machinery-2 -y`, which tombstones the profile, notifies the
multiplexer to unserve it, purges its session/routing identity and removes the
wrapper. That ran at 19:21 and the profile did not return; the recreated tree was
tarred first to `backups/machinery-2-recreated-*.tar.gz`. `fleet-check` reads
0 findings with 11 profiles declared and observed.

## Decisions made for Chris, 2026-12-21

`sessions.auto_prune` stays **off**. He delegated the call with "just do what normal
people do", and the normal practice is not to delete a user's history to save space that
is not the real problem. The store is 1.7 GB against 9.7 GiB free, and the slack inside
it is reclaimed without deleting anything: the WAL was checkpointed (64 MB back) and the
file vacuumed. Revisit at 2 GB, and then by retention (oldest first) rather than a switch.

`API_SERVER_KEY` is **not rotated**. It never reached a public copy, it is redacted in the
doc it leaked into, and since the bind is now Tailscale-only it is no longer reachable
from a shared network. Rotating it would break the phone Chris is typing on, so the
ordinary practice is to leave a contained credential alone and rotate it when the client
can be re-paired in the same sitting.

`API_SERVER_HOST` is Tailscale-only in `.env`, applied at the next gateway restart. The
restart waits for the in-flight workstream to report, because a restart ends workstream
turns mid-task.

## Retired 2026-12-22 · the fleet-rules pipeline, actually removed

The 2026-12-21 doctrine entry above recorded `fleet-rules.md`, `fleet-sync` and its launchd
job as gone. All three were still on disk, and five live skills still cited the file as the
always-on home, so this pass finished the removal and corrected the record. The 12-21 line
stays as written, because the ledger takes corrections as new lines: what it claimed is now
true, one day late.

- `~/.hermes/fleet-rules.md`, 21,379 bytes in 20 sections, superseded by `doctrine.md`'s 12
  sections and 10,353 bytes.
- `~/.hermes/bin/fleet-sync`, the only reader on the machine, and its byte-identical
  `fleet-sync.bak-20261221-185025`.
- `~/Library/LaunchAgents/com.hermes.fleet-sync.plist.bak-20261221-185025`. The job was never
  loaded; only the `.bak` existed.

Proof it was dead, from a bounded sweep rather than a filesystem walk:
`scripts/gen-architecture.py` names no fleet-rules path and composes every `SOUL.md` from
`doctrine.md` plus that bot's `BOT.md`; `launchctl list` shows no fleet job and
`~/Library/LaunchAgents` no fleet plist; and `bin`, `scripts`, `plugins`, `cron`, `fleet.yaml`,
`config.yaml`, every profile `config.yaml` and the Hermes core (`hermes-agent`, `*.py`) hold no
reference. What remains is its own history: the retirement notes in `gen-architecture.py`,
`doctrine-gate` and `instruction-hygiene`.

Five live skills cited the dead file as authority and were corrected in the same pass:
`instruction-hygiene` (layer table, candidate-test recipe, pitfalls, size measurements),
`harness-retro` (and its `references/paper-notes.md`), `hermes-maintenance`,
`subagent-driven-development`, and `native-mcp/references/skills-over-mcp.md`.

Recovery copy: all three artifacts are in restic snapshot `12213583` of 2026-12-20 20:58 PST
(the critical tier), listed under `/Users/chriscoon/.hermes/fleet-rules.md`,
`/Users/chriscoon/.hermes/bin/fleet-sync` and
`/Users/chriscoon/Library/LaunchAgents/com.hermes.fleet-sync.plist`. The repository is mirrored
off-machine to `gdrive:Hermes-recovery-restic`. A second copy of the text sits in
`~/workspace/hermes-infra/instruction-corpus/fleet-rules.md`, left alone: that is the corpus
archive, not a reader.

Verified after: `gen-architecture.py` re-ran and composed 11 `SOUL.md` files,
`ARCHITECTURE.md` no longer mentions the file, and `doctrine-gate` reads clean over 22 files.
Space: `df` read 6.1 GiB free before and 6.1 GiB after, and the four files account for about
29 KB, so the freed figure is nothing. This pass was about how many things cite a dead file.

## Retired 2026-12-31 · the Drive upload routes, down to one

The 2026-12-20 entry above retired the two Google-OAuth uploaders. This pass finishes the
consolidation: `composio_drive.py` is gone too, and the one Drive route on the machine is
`rclone gdrive:`, documented in `~/.hermes/scripts/README-drive.md`.

- `~/.hermes/scripts/composio_drive.py` (4,174 bytes) and its
  `~/.hermes/scripts/__pycache__/composio_drive.cpython-314.pyc`. Moved to Trash as
  `~/Trash/composio_drive.py.retired-20261231`, not deleted outright.

Why: it returned `HTTP 401: Unauthorized` / `Invalid API key: ak_**PLzs` on
`GOOGLEDRIVE_GET_ABOUT` with the only `COMPOSIO_API_KEY` on the machine, a value unchanged in
every `.env` backup since 2026-12-09, so the key was revoked upstream. The `composio` server is
also absent from `mcp_servers` in `config.yaml` (only `codegraph` remains). The task note that
called the script "works" was an August 2026 inbox line, written before the key died.

No caller: `bin`, `scripts`, `plugins`, `cron/jobs.json`, every LaunchAgent plist and the skills
hold no reference beyond prose (the `hermes-maintenance` approval-policy reference, corrected in
this pass to point at the README).

Verified after: `rclone about gdrive:` returned the 5 TiB quota (4.5 GiB used); `rclone copyto`
uploaded a 39-byte probe to `gdrive:Hermes-drive-route-check.txt`, `rclone lsjson` listed it
back at 39 bytes, and `rclone deletefile` removed it. `df` read 8.8 GiB free; the removal was
4 KB, so no space claim is made. `gen-architecture.py` re-ran and `ARCHITECTURE.md` no longer
lists the script.
