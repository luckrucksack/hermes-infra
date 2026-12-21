# Cron roster audit & delivery truth

Answering "what jobs do we have?" or "is anything broken?" from `cron list` alone is wrong.
Layer the sources below.

## Cron roster audit (what `cron list` hides)

Answering "what jobs do we have?" or "is anything broken?" from the list alone
is wrong. Layer the sources:

- **`~/.hermes/cron/jobs.json`** — the scheduled truth: `failure_deliver`,
  `failure_streak`, `last_dispatch.{kind,lateness_seconds}`, `deliver`,
  `no_agent`, `pinned`, and the `origin` block. `kind: late` with a five-figure
  `lateness_seconds` means the machine was asleep and the job fired hours after
  its slot — not a fault, but never describe the schedule as if it held.
- **`~/.hermes/cron/executions.db`** — `executions` (`status`,
  `delivery_outcome`, `scheduled_instant`) and `cron_incidents` (deduped
  failure history: `error_sig`, `state`, `first_seen_at`/`closed_at`, `error`).
  **A job can be `status: completed` while `delivery_outcome: failed`** — the
  run succeeded and the notification went nowhere (`unknown platform 'webui'`
  is the recurring instance). Run success is NOT delivery success; read both
  columns. A job with a long incident history is the one worth questioning.
- **`source='builtin'` rows are the scheduler's own internal jobs** (the
  ticker, the webui-stale watchdog) — they appear in `executions` with NO
  `jobs.json` entry and thousands of rows. Check the `source` column before
  calling an unknown job_id an orphan or ghost; they are not yours to sweep.
- **`~/.hermes/cron/output/<job-id>/`** — one file per run; the body after
  `## Response` is what the user was (or was not) told. Status lines here read
  `silent (empty output)` or `script failed`.

### `deliver: local` is invisible by construction

Output goes only to `cron/output/<job-id>/` — no notification, on success or
failure. A job can run daily for months and never once surface to the user.
That is a design choice, not a malfunction, and the user experiences it as
"you have never done X". For every job ask: *if this fired and nobody opened
the file, would anything reach the user?* If not, either repoint the delivery
to a real channel (cron→WebUI origin delivery is unreliable — use
`discord:<channel_id>`) or say why the job exists. `deliver: local` belongs to
silent watchdogs and log-only records, never to anything captured for the user
to act on.

### Every capture job has a consumer — check it before deleting the producer

Removing a producer silently orphans its reader: the weekly digest job read the
file the daily capture job wrote, so deleting the writer leaves a job that runs
forever against a frozen artifact, still spending tokens and still reporting.
Before removing one, grep the roster for jobs that read the same artifact and
flag or repoint them in the same change.

### Job residue vs the artifact it produced

The job's own records (output dir, `executions`/`cron_incidents` rows, its
exclusive `--script` + state file, the `hermes-infra/scripts/` symlink) are
residue — delete and verify zero. The artifact the job MAINTAINED is the user's
content (a capture file holding open items, a report they asked for) — never
delete that as "residue"; ask. The producer being unloved does not prove its
output is worthless.
