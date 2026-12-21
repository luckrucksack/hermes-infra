# Cron jobs: timeout, zombie pins, CLI gotchas, full teardown

Job-level mechanics. Roster/delivery auditing is `references/cron-roster-and-delivery-audit.md`;
no-agent watchdogs and script-path rules are `references/cron-watchdogs-and-script-gotchas.md`.

## Cron Timeout

`clarify_timeout` controls cron idle timeout (not just clarify-tool). Default 600s. Bump to 1200s for slow providers. Error: "idle for Xs (limit Ys) — waiting for non-streaming API response".

```bash
hermes config set agent.clarify_timeout 1200
```

## Zombie Cron: unpinned job skipped after model drift

**Symptom:** a cron job errors on EVERY run since some date, with
`RuntimeError: Skipped to prevent unintended spend: global inference config
drifted since this job was created (model 'X' -> 'Y'), and this job is
unpinned. No inference call was made.` The job fires on schedule, fails,
repeats — a silent zombie that never resolves itself.

**Root cause:** the job was created with a model alias that later retired or
changed (`deepseek-chat` -> `deepseek-v4-pro` on 2026-07-24). The runtime
refuses to run unpinned jobs on a drifted config — an intentional
anti-surprise-spend guard, so the fix is to PIN the job, not fight it.

**Fix (CLI only — the cronjob tool cannot set a model pin):**

```bash
hermes cron edit <job_id> --model deepseek-v4-flash --provider deepseek
```

**Verify:** `hermes cron run <job_id>` then `hermes cron list` — the job
should show `Execution: running` (an LLM job takes minutes; it may still
show the OLD error in "Last run" until it completes). The transition from
instant-skip to real execution is the proof the pin took.

**Decide pin-vs-delete:** pin if the job has a purpose no other job covers
(the Discord orphan-scan covers only lost messages — a session-recovery
check-in is a different job). Delete if another cron overlaps it. `hermes
cron run` blocks the terminal until the run finishes or the scheduler
tick — use a short foreground timeout and check status separately.

## Creating Cron Jobs (CLI gotchas, verified 2026-08-09)

The agent's `cronjob` tool cannot set a model pin — creating pinned jobs
requires the CLI.

- **`--script` must live in `~/.hermes/scripts/` and is run by EXTENSION (2026-11-10).** `cron/scheduler_script.py` resolves the name inside HERMES_HOME/scripts/ and refuses any path that resolves outside it — a symlink to `~/.hermes/bin/<tool>` is refused too. A bare name with no extension is compiled as PYTHON: a `#!/bin/sh … exec …` shim dies with `SyntaxError: Missing parentheses in call to 'exec'`. Keep the implementation in `~/.hermes/bin/` and make the scripts/ entry a PYTHON shim (`os.execv(target, [name, *sys.argv[1:]])`), which forwards stdout and the exit code unchanged.
- **A non-zero exit from a `--no-agent` script is a FAILED run** (`last_status: error`, `failure_streak` climbs), and the delivered text is `Script exited with code N` + stderr + stdout (stdout is NOT dropped). A REPORT is not a failure: when the script's job is to produce a report (drift check, digest), exit 0 whenever a report was produced — drift or not — and put the verdict in the text. Reserve non-zero for "the check could not run" (no layer measurable, or a crash). The drift alarm learned this the hard way: `VERDICT: DRIFT` on exit 1 turned every correct weekly report into a red ERROR row. A pure alarm that is silent when healthy is the opposite case — there non-zero exit IS the notification.
- **Classify processes by executable, not by substring.** A `gh run watch -R …/hermes-webui` shell wrapper carries the repo path AND a PATH containing `python`, so a naive `hermes-webui` + `python` match reads it as a webui server and reports a phantom stale process. Skip shell wrappers (`/bin/zsh`, `/bin/bash`, `/bin/sh`, `sh -c`) and require the server entry point (`hermes-webui/server.py`, or a node process named `server`).
- **Prompt is POSITIONAL, not a flag:** `hermes cron create '<schedule>'
  '<prompt>' --name ...` — `--prompt` errors with "unrecognized arguments".
- **Schedules are 5-field standard cron.** A 6-field `0 30 10 * * *` is
  rejected ("not acceptable, out of range") — use `30 10 * * *`.
- **Pin at create time:** `--model deepseek-v4-flash --provider deepseek`
  (also settable later via `hermes cron edit <id> --model ...`). Unpinned
  jobs become zombies on model drift — see Zombie Cron above.
- **`--script` hybrid mode (default):** the script runs first and its stdout
  is injected into the agent prompt — ideal for bounded-context mining (e.g.
  extracting a window of user messages as candidates). Add `--no-agent` to make the script the whole
  job: stdout delivered verbatim, empty stdout = silent watchdog.
- **`--deliver local`** = file-only output (~/.hermes/cron/output/), no
  platform ping. Explicit targets: `--deliver discord:CHANNEL_ID` or
  `platform:chat_id` (proven pattern; cron→WebUI origin delivery is not
  reliable, prefer a real platform channel for anything the user must see).
- **`--failure-deliver` overrides where FAILURE notices go; omit it and
  failures follow `--deliver`.** So a `deliver: local` job is silent on
  success AND on failure unless `failure_deliver` is set. Verified pattern:
  `deliver: local` + `failure_deliver: discord:<home-channel>` = silent
  unless something breaks; `failure_deliver: local` suppresses failure
  notices entirely. Inspect existing jobs in `~/.hermes/cron/jobs.json`
  (`failure_deliver`, `failure_streak`, `last_status`, `last_error`,
  `last_dispatch`) — richer than `cron list` output.
- **Kanban CLI quirk:** `hermes kanban create 'title' --body '...'
  --priority <INT>` — priority is an integer (1/2/3), not
  'high'/'medium' ("invalid int value" otherwise).
- **Removing a job prompts — there is no `--yes` flag.** Pipe the
  confirmation: `yes y | hermes [--profile <p>] cron remove <id>` (a bare
  retry gets swallowed by the prompt and looks like a no-op). Jobs are
  per-profile stores — check each profile that could hold one.
- **launchd one-shots must never point at `cache/scratch`.** Scratch entries are pruned
  after 24h, so a plist whose ProgramArguments reference a scratch script dies with exit
  **127** — silently, and again at every login (RunAtLoad). Put one-shot scripts under
  `~/.hermes/scripts/`. When a job shows 127: `launchctl disable gui/$(id -u)/<label>`,
  then delete the plist (verified 2026-11-10: `ai.hermes.webui.deploy-once` had been
  failing since its Oct 10 creation because its script was pruned).
- **Job deletion = record layer too.** A removed job still leaves: run outputs
  (`cron/output/<job-id>/`), rows in `cron/executions.db` (`executions`,
  `cron_incidents` — delete, then `VACUUM`), notepad rows keyed by the job id
  in `notepad.db`, and the fire lock `cron/.fire-<hex>.lock` where
  `hex = uuid5(NAMESPACE_URL, f"{cron_dir.resolve()}::{job_id}").hex` —
  compute and match the hash before deleting; a stale lock for another job is
  not yours to touch.
- **Also sweep the job's exclusive `--script` and its state file**
  (`~/.hermes/scripts/<name>` plus any `hermes-infra/scripts/` symlink mirror)
  — nothing calls them once the job is gone. The mirror is a SYMLINK, so the
  repo stores only the target path: deleting the live script is a PERMANENT loss
  of its content (git history holds no copy of it), and it leaves a dangling
  symlink unless that is deleted too. Confirm with the user before a script goes.

## Nuking cron completely: jobs ≠ sessions ≠ execution history

"Delete all cron jobs" is three layers, and the WebUI's Projects → "Cron Jobs"
count shows layer 2, not layer 1:

1. **Job definitions** — `cronjob_manage action=list|remove` per job. The list
   shows only the ACTIVE profile, so verify each home's store separately:
   `~/.hermes/cron/jobs.json`, `~/.hermes/profiles/*/cron/jobs.json` (a profile
   may have NO `jobs.json` at all — that is zero jobs, not a broken store).
   Verify final `count: 0`.
2. **Run sessions** — the WebUI "Cron Jobs" project count is the number of
   cron-run SESSIONS in state.db (`SELECT id FROM sessions WHERE
   LOWER(COALESCE(source,''))='cron'`), NOT the live job roster. Deleting the
   definitions leaves every past run visible in that project — a roster of 4
   jobs can show a count of 65. Delete sessions through the WebUI's own API so
   transcripts, journals, and sidecars go together (never raw-delete state.db
   rows while the gateway is live — that strands the sidecar JSONs):
   - login once into a cookie jar: `POST /api/auth/login {"password": <webui pw>}`
   - per session id: `POST /api/session/delete {"session_id": <id>}` (200 + ok
     = gone; busy/refused → report, not force)
   - verify: 0 cron rows in state.db AND 0 `~/.hermes/webui/sessions/cron_*.json`
3. **Execution history** — clear `executions` (and `cron_incidents` where the
   table exists) in each `cron/executions.db`. Profile execution DBs are not
   schema-identical — one profile's DB can lack `cron_incidents` entirely, and
   a bare DELETE on it errors; query `sqlite_master` first or tolerate the
   missing-table error.

**Exception, verified 2026-11-15:** `source='cron'` rows with `message_count=0`
never became WebUI sessions — no sidecar, no journal — so one raw transaction
(`session_admissions` -> `sessions`, then `PRAGMA integrity_check` and
`foreign_key_check`) is safe even with the gateway live. Prove it first: no
`local-*` files in `webui/sessions/_turn_journal/`, and no sidecar JSON whose
`session_id` is one of the doomed ids. Rows WITH messages still go through the
WebUI API.

Rule that outlives any single job: a retired/deleted cron job keeps its past
runs visible in the WebUI Cron Jobs project until the SESSIONS are deleted too
— the count the user quotes is session history, so match the layer to what
they are looking at before reporting "done".
