# Cron no-agent watchdogs + script-path gotchas (verified 2026-08-10)

Companion to the "Creating Cron Jobs (CLI gotchas)" section in SKILL.md.
This session built a repo drift-protection watchdog, verified it end-to-end,
then tore it down on request ("ditch it completely, leave no trace").

## The watchdog pattern (--script + --no-agent)

`--script <file> --no-agent` = the script IS the job. Semantics:
- empty stdout = silent (no notification) — the classic watchdog
- non-zero exit = scheduler sends an error alert (fail-loud for free)
- non-empty stdout is delivered verbatim

**Report vs alarm — pick one exit contract.** A pure alarm (silent when healthy) uses non-zero as its notification. A REPORT producer (drift check, digest) must exit 0 whenever it produced its report, because the report IS the delivery: a non-zero exit there marks a correct run as `last_status: error` and buries the verdict under "Script exited with code 1". For report producers, non-zero means only "the check could not run" — nothing measurable, or an unhandled crash (exit 2 with the traceback on stderr).

Shape of a working watchdog script:

```bash
REPO="$HOME/ttrpg_gm"
BANNED='(^|/)\.env$|\.env\.(local|prod|staging)$|\.db(-shm|-wal)?$'
cd "$REPO" || exit 0
if [ -z "$(git status --porcelain)" ]; then exit 0; fi      # clean -> silent
if git status --porcelain | grep -qE "$BANNED"; then          # secret guard
    echo "⚠ BLOCKED — suspicious files:"; git status --porcelain | grep -E "$BANNED"; exit 1
fi
git add -A && git commit -m "auto-sync $(date +%Y-%m-%dT%H:%M:%S)" >/dev/null 2>&1
if ! git push origin main >/dev/null 2>&1; then
    echo "⚠ PUSH FAILED — ahead of origin:"; git log --oneline origin/main..HEAD | head -5; exit 1
fi
echo "synced → <url> ($(git rev-parse --short HEAD))"
```

The secret guard is defense-in-depth: .gitignore already excludes .env / *.db;
the guard catches the case where ignore rules change. Match ONLY exact
secret names (`.env`, `.env.local`-style) — a bare `grep '\.env'` false-
positives on the legitimately-committed `.env.template`.

## Script placement is strict (verified errors)

- Absolute paths rejected: "Script path must be relative to
  ~/.hermes/scripts/". Use a bare filename.
- **Symlinks rejected too:** "Script path escapes the scripts directory via
  traversal" — the validator resolves the link and refuses when the target
  lives outside (e.g. `~/.hermes/profiles/<name>/scripts/`). Copy the file;
  keep the single canonical copy in `~/.hermes/scripts/`.

## Cross-profile cron from a session

- `HERMES_PROFILE=ttrpg hermes cron list` lists the DEFAULT profile's jobs —
  the env var does NOT reroute cron commands.
- `hermes profile` has no exec/run-in-profile subcommand.
- A profile whose scheduler isn't running persistently never fires its jobs:
  symptom = `jobs.json` `next_run_at` goes stale, `last_run_at` stays null.
  Only the gateway-owned profile's scheduler ticks. Check
  `hermes cron status` (ticker heartbeat age) for the target profile first;
  register time-critical jobs where the scheduler is demonstrably live.
- A git-sync script is profile-agnostic — profile isolation policy governs
  memory/campaign content, not which profile runs a repo sync.

## Cadence: derive it from the guarded resource's growth rate

A threshold watchdog (act when size > N) is only as good as its schedule. The
log-truncate watchdog (`truncate-hermes-logs.sh`, cap 50MB) ran monthly and hit
a 106MB log — the cap was exceeded more than 2x because a whole month passed
between checks, and the guarded log regrew 9MB in the 18h after the last
truncation. Procedure: measure the resource now, measure it again after a known
interval, compute time-to-threshold, and set the cadence comfortably inside it.
Tighter costs nothing — a silent watchdog sends no message and burns no tokens
when there is nothing to do.

## A watchdog can report healthy while guarding nothing

Exit-0-silent is the correct result AND the failure mode: nothing in the output
distinguishes "nothing to do" from "looking in the wrong place". Guarded paths
in these scripts are hardcoded file lists wrapped in `if [ -f "$f" ]`, so a
renamed or moved log is skipped silently and the watchdog reports healthy
forever. Verify by NAME, never by absence of output: confirm each guarded path
still exists, and that the guarded resource actually crossed the threshold
recently (compare its current size/mtime against the last time the watchdog
fired).

## Verify a watchdog end-to-end

`cronjob action='run'` on the job, then read the returned job object:
`last_run_at` populated, `last_status: "ok"`, `execution_success: true`.
Silent exit-0 on a clean target IS the correct result — not a no-op.

## Teardown / leave-no-trace checklist

1. `cronjob action='remove'` (jobs.json swept automatically; confirm 0 refs
   with `grep -c <name> ~/.hermes/cron/jobs.json` + the other profile's).
2. Delete the script file(s) — check BOTH `~/.hermes/scripts/` and any
   profile scripts dir a symlink/copy may have lived in.
3. Sweep docs/manifests that mention the job (hermes-infra mirror included).
4. If committed AND pushed, rewrite published history so the repo never
   contained it: `git reset --soft HEAD~1`, strip references, recommit,
   `git push --force-with-lease` — safe on a single-contributor private
   repo, never on shared branches.
5. Final proof: grep the whole surface (repos, scripts dirs, cron stores)
   for the job/script name → expect 0.

## Shell pitfall that bit this session

`mv src dst` where `dst` is an existing symlink replaces the symlink with
the real file. Following it with `rm dst` (intending to remove the old
symlink) deletes the file you just moved. `ls` before cleanup commands.

## A monitor-gated job's `script` does not run on suppressed weeks

`cron/scheduler.py` applies the monitor gate (`_apply_monitor_gate`) BEFORE the pre-run script. When
the monitor source's output is unchanged the run ends as `no_change (agent run suppressed)` and the
`script` never executes — its stdout exists only to feed a prompt that is never built. So a periodic
chore that must happen EVERY tick (a disk sweep, a quota probe, a freshness check) cannot live in
`script` on a monitor-gated job: it silently skips every healthy week.

Put it in the `monitor_script`, which runs unconditionally before the gate — and keep that script's
stdout exactly as stable as it was. Its bytes are hashed; a line that changes every week (a
free-space reading, a timestamp) turns the gate into a weekly agent run. Let the chore report
through its own log and its own notification instead of through the gate line.

Evidence: job `3a3bd98f0d6e` (memory-dream weekly fallback, monitor `memory-dream-monitor.sh`)
recorded `no_change (agent run suppressed)` on 2026-12-06 — a weekly disk sweep placed in its
`script` would have skipped that Sunday.

## An agent job's pre-run exit code is a delivery gate, not a status

For an agent job (`script` + prompt, no `--no-agent`) a non-zero pre-run exit is fatal: the model turn
never starts (`cron/scheduler.py` ~2150), so the only notice is a chat line in the job's own session
and whatever the job was supposed to deliver — a phone call, a push, a message — does not happen. A
run that produced everything worth delivering and then exited 3 over a missing attachment looks, from
the outside, exactly like a run that produced nothing.

So a wrapper that sets its own exit code exits on **deliverability**, not on health: every path with
something to hand downstream exits 0, and a non-zero code is reserved for "there is nothing to
deliver". The diagnosis goes in the stdout the turn reads, not in the exit code — that is what keeps
`last_failure` accurate while the morning still works.

The paths that deliver nothing need their own alert, because the runner's notice lands where the user
is not looking at 07:00. Send it from the script, which is the only thing that knows which stage
broke, and read the relay's answer before calling it delivered: `~/.hermes/scripts/notify-push.py`
(`NOTIFY_PROFILE` picks the bot it arrives as, `NOTIFY_LEVEL=time-sensitive` for a missed briefing;
it reports `delivered: true` or a refusal, then falls back to the macOS banner).

Evidence: job `6c3ed1007e05` (7am voice briefing, `morning-brief.sh`). 2026-12-16 — the honesty check
cut one sentence, `brief.py` exited 4, the runner read that as fatal, and the morning was silent: no
call, no text. 2026-12-17 — exit 4 mapped to 0; then exit 3 (audio failed) to 0 with `AUDIO: none`
plus a job-prompt clause so the turn never writes a MEDIA line at a non-path; exit 2 and any
unexpected code push the phone naming the stage, then exit with the real code.

## A file that exists is not audio

`edge-tts` can exit 0 having written a 0-byte mp3 (its voice fetch dies mid-stream).
`os.path.exists` passes, `afinfo` returns 0.0s so no cap is breached, and the empty file ships as the
briefing's audio. Test the size, not the existence — `briefing-2026-12-14.mp3` was 0 bytes with a
packet and script beside it.

## Also learned

- Repo pushes: `gh repo create` succeeded but the push never ran — remote
  `refs/heads/main` was empty while the repo existed. Verify with
  `git ls-remote origin refs/heads/main` == `git rev-parse HEAD` before
  reporting "pushed".
- Never narrate "creating and pushing now" until BOTH steps verified — the
  verification step is what catches the half-done claim.
