# Verification Playbook — concrete check recipes

Recipes proven in the 2026-08-04 review of PR #6745 (chat/start continuation), a guard NUL-byte crash fix, and a stale-runtime watchdog. Use alongside SKILL.md.

## 1. Scan-path coverage check (fast path vs fallback)

When logic reads the same data from multiple sources, EVERY source must carry the fields the logic depends on.

- Find where the "fast" source is written: index entries are often serialized session objects (e.g. `Session.compact()`), not raw rows — check the serializer includes the field (`session_source`, `parent_session_id`, `pre_compression_snapshot`), not just the sidecar writer (`METADATA_FIELDS`).
- Check the membership-completeness guard: does the fast path bail to the full scan when a sidecar is missing from the index? If yes, the fast path is sound even with stale entries.
- Result in this review: fork-exclusion held on all three paths (memory objects, index entries, sidecar metadata) — verified, not assumed.

## 2. Red-without-fix reasoning (when tests cannot run)

For each test, simulate the code at three points: pre-fix baseline (origin/master), intermediate round (e.g. round-1), and the fix. Ask:

- Would `_start_run` receive the wrong session id pre-fix? (assertion on the seam's captured arg)
- Would the error-path assertion fail pre-fix because the old code fell through to the action (200 instead of 409)?
- Is the test a **pin test** (green both with and without the fix, red only on master)? Pin tests are legitimate regression guards — label them as pins in the findings; they don't prove the fix.
- Count the claimed "N red without fix" against your own per-round simulation; the claim's reference point (master vs round-1) may differ from yours.

## 3. Test harness fidelity

The fake must capture what the REAL code writes:

- Trace the error helper chain: `bad()` often delegates to `j()`, which may be a DIFFERENT module's function than the one the test patches (`routes.bad` → `helpers.bad` → `helpers.j`, while the test patches `routes.j`). The status assertion then only works if `helpers.j` calls `handler.send_response(status)` first — verify that line.
- Check the fake handler stubs every method the real chain touches (`send_response`, `send_header`, `end_headers`, `wfile`).
- Determine which store path the fixtures exercise: does `save()` write sidecar AND index AND populate the in-memory dict? The docstring's claim ("mirrors harness #5532") may be wrong about which path runs.
- Real-resolver-under-test is a feature: stubbing only the HTTP/run seams (not the resolver or store) means the tests exercise production logic.

## 4. Process evidence for "old code still running" claims

- `ps -p <pid> -o lstart=` vs `stat -f '%Sm %N' -t '%Y-%m-%d %H:%M:%S' <file>`: process start BEFORE file mtime ⇒ process holds pre-fix code in memory. This is the proof for "fixes load only on restart".
- Cross-check claimed timelines against artifacts: `git log -1 --format='%ct %H %s'` (commit time), `launchctl list | awk '$3 == "<label>" {print}'` (PID/status), cron output files (`~/.hermes/cron/output/<jobid>/`), `date -r <epoch>`.
- Claimed incident times ("updated 01:29") routinely mismatch artifacts (actual HEAD move 00:50, file mtimes 01:48) — the MECHANISM still verifies; note the discrepancy as NIT-level documentation inaccuracy, don't dismiss the claim.
- Verify watchdog/ops scripts by executing them with `DRY_RUN=1` (safe, read-only): exit code + silence on the healthy path + the dry-run line on the stale path. Also check the cron job's own output file for "silent (empty output)".

## 5. Trigger-condition gap (the highest-value finding class)

Find where the fix's trigger flag is WRITTEN, then ask whether the scenario in the fix's own docstring/PR body sets it:

- Grep all writers: `grep -rn "pre_compression_snapshot\s*=\s*True" api/` found only the in-process compression preservation (streaming.py) — the materializer (which handles gateway-sealed sessions) never stamps it ⇒ the fix is inert for the exact scenario the PR body describes (gateway-side sealing). MAJOR.
- Distinguish "only writer" claims: `grep -rn 'session_source.*fork'` found TWO writers (branch endpoint + compression-recovery "focused continuation") — the refutation's conclusion still held (gateway schema lacks the column), but the sub-claim was false and the second writer had UX consequences (recovery forks wrongly excluded by fork filters).

## 6. Watchdog/guard coverage analysis

For any guard + watchdog pair: enumerate the guard's trigger set, then check the watchdog covers ALL of it.

- Guard fires on ANY HEAD-hash change; watchdog kicked only when `commit_time > webui_start` ⇒ reverts/backward moves leave the webui 409-ing forever with a silent watchdog. MAJOR. Fix pattern: record `(pid, start_epoch, HEAD hash)` per run; kick when hash changed between runs with unchanged start epoch.
- Timestamp-heuristic fidelity: if the app captures the guarded revision at first import ≈ process start (module-level import at boot), the heuristic is a good proxy; if lazy, there's a false-kick window (benign restart) — check import timing before calling it a bug.
- Watchdog only restarts the webui, not the gateway ⇒ the crash-loop site stays exposed until a manual restart; deployment prerequisites must be listed in the verdict.
- "Safe by construction" comments: in-flight work is NOT refused by a start-of-turn guard — a `kickstart -k` can drop it. Overstated comments are findings (MINOR).

## 7. Worked-example anatomy (2026-08-04 findings)

- MAJOR: sibling turn-start paths (process-wakeup, goal kickoff) call the shared run function with no resolution — class-fix gap, un-named in PR body.
- MAJOR: trigger flag not set for the scenario the PR body describes (gateway-sealed sessions).
- MAJOR: watchdog blind to backward HEAD moves.
- MINOR: stale PR body still describing rejected round-1 fail-open behavior.
- MINOR: recovery-fork exclusion consequence (matches explicit maintainer ask — calibrated down).
- MINOR: size-bound false-positive with misleading lifecycle error message; `len(str)` counts chars not bytes (local bound is bytes).
- NIT: claimed timeline vs artifact mismatch; "only writer" sub-claim false.
- Verdict structure: no blockers; three prerequisites before re-review/deployment; explicit could-not-verify list (test runs, telemetry numbers, client app behavior, config file not read).
