---
name: hermes-maintenance
description: "Update, verify, and debug Hermes. Dashboard, cron, models."
version: 2.2.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [hermes, maintenance, update, gateway, cron, launchd, diagnostics]
    related_skills: [hermes-webui-maintenance, macos-major-upgrade, hermes-model-routing, hermes-profiles-and-models, update-storage-reclaim]
---

# Hermes Maintenance

Procedures for updating Hermes, verifying health, and debugging infrastructure. This file is the
always-on spine, doctrine, decision points, short recipes, one line per rule. Topic depth (the
explanations, the measurements behind a rule, the extended examples) lives in
`references/<topic>.md`, linked at the point of need; load the reference when the rule fires.

## When to Use

- **Updating Hermes**, or judging whether an update is safe: pre-flight audit, receipts, migration.
- **Dashboard/gateway not responding**, or any service looks stale or dead: gateway, dashboard,
  webui, Desktop backend, memory gateway.
- **Cron timeout failures** or any cron misbehaviour: zombie/unpinned jobs, jobs that never
  surface, teardown.
- Post-update verification: receipts, stale processes, config migration, dropped behaviours.
- Model or provider questions: DeepSeek aliases, native ⇄ OpenRouter, verifying a name/price.
- Something must be deleted, or a claim verified: state probes, fragment sweeps, config drift.

Siblings, so this stays focused: WebUI/Hermex app code, session compression, the webui test suite →
`hermes-webui-maintenance`; macOS major upgrades → `macos-major-upgrade`; model choice, price and
routing policy → `hermes-model-routing`; session-library chores → `session-librarian` (user-owned).

## Non-negotiables

1. **Read the receipt, not the exit code.** `~/.hermes/logs/update_receipts/latest.json` is
   authoritative; `outcome: failed` is often cosmetic. Check WHICH step failed, then confirm
   substance independently (`git log -1`, `_config_version`, `load_memory_provider(...)`).
2. **Restart is the last step, always.** An update can leave the gateway on OLD code. Restart
   order after an update: **webui → dashboard → gateway** (gateway last).
3. **The launchd plist is GENERATED.** Any update or restart rewrites `EnvironmentVariables` down
   to `HERMES_HOME` + `HERMES_SUPERVISED_CHILD` + `PATH`; hand-added vars are silently wiped.
   Env-only knobs belong in `~/.hermes/.env`; knobs with a config surface beat env vars.
4. **Verify the live system, never an artifact.** Docs, status files, memory and this skill
   describe the system as it was when written. Run the probe and diff.
5. A `deliver: local` job is invisible by construction: no notification on success or failure.
   Anything the user must act on delivers to a real channel (`discord:<channel_id>`).
6. **Names are not content.** A filename grep proves nothing; scan bytes, then re-scan.
7. Never echo a secret: not a token, not a password, not even to compare. Compare `sha256`.
8. **Patching disk ≠ patching the running process.** Modules load at startup; the gateway executes
   old code until restarted, and deleting `__pycache__` changes nothing.
9. **Classify processes by executable, not by substring.** A shell wrapper carrying a repo path is
   not the server it names.
10. **Never restart the gateway from inside the gateway.** The terminal guard refuses it by design.
    Hand the user `hermes gateway restart` (or `launchctl kickstart -k gui/$(id -u)/ai.hermes.gateway`)
    in a real shell. `launchctl submit` is hard-blocked in a supervised session. `bootstrap` and
    `bootout` are NOT: measured 2026-12-20, three `com.hermes.*` LaunchAgents were parked and
    restored from inside a supervised session with rc 0 both ways. The block is about the gateway's
    own label, so do not read it as a ban on touching other jobs.
11. A watcher notifies once per distinct failure, and once when it clears: never on every fire.
    An event-driven job that re-runs a broken mechanism is not a retry, and the 3-attempts-then-stop
    rule does not license it to re-announce a known-broken input. One broken generator behind a
    file-change trigger produces a notice per fire, which is a notification source he learns to
    ignore, the same failure the dedupe in the `fleet-check` and `canary` blocks exists to prevent.
    Dedupe on the error text so a *new* failure still speaks at once, clear the signature on success,
    and notify the recovery once. `arch-watch.sh` carries the pattern for all three of its blocks;
    check any new trigger against it (`update-watch.sh`, `drift-check`, `disk-guard`).

## Update

```bash
cp ~/.hermes/config.yaml ~/.hermes/config.yaml.pre-update
cp ~/.hermes/.env ~/.hermes/.env.pre-update
hermes update --backup --yes
```

- **Never run `hermes update` in a foreground tool call with a hard timeout.** Run it
  `background=true, notify=true` and let it finish: the desktop packaging step runs minutes after
  the CLI stops printing, and killing the caller orphans the detached
  `source_completion.py --finish-update` worker, the receipt stays `outcome: running` and the next
  update refuses on the lock. Lock recovery, autostash: `references/update-receipts-and-recovery.md`.
- Pre-flight scope, per-subsystem diffstat and decision rules:
  `references/update-preflight-and-audit.md`. **Probe the path list first**, a moved path returns an
  empty diff, indistinguishable from "no changes". Wedged drains, dashboard restart, `hermes pm
  doctor` digests, truncated receipts: `references/update-restart-traps.md`.
- **A raised `agent.restart_drain_timeout` disables the shutdown watchdog and turns every stop into a
  timeout kill.** The unit is sized `TimeoutStopSec = max(drain, cron_drain_timeout + 10) + 30`
  while the watchdog's leash is `drain + 60`, so the watchdog can only fire when
  `cron_drain_timeout + 30 > restart_drain_timeout` — with the shipped cron drain of 30, **any drain
  above 0 leaves the backstop dead.** Measured 2026-12-29 on the box: drain 180 gave
  `TimeoutStopSec=210` against a 240 s leash, so every stop burned the full 210 s and ended as
  `Failed with result 'timeout'`; drain 0 regenerates the unit to 70 against a 60 s leash and the
  stop completes on its own in 2 s. Fix the drain, not the unit — the leash's 60 s grace exceeds the
  unit's 30 s headroom by construction, so raising `TimeoutStopSec` only buys a longer kill. The
  sizing itself is a Hermes-level mismatch worth reporting upstream.
- **Space is a precondition, not an afterthought.** An update plus the Desktop rebuild wants a few
  GiB of headroom and will delete its own build staging below ~2 GiB free. If `df` on
  `/System/Volumes/Data` reads under 15 GiB, run `devops/update-storage-reclaim` first.

### Pre-fix the bespoke layer, before the update

An update restores core and none of the hand-built surface, so fix the hand-built surface against
the new source first and the update lands on already-compatible code.

- **Read the target tree without installing it:** `git show <tag>:path` (cheaper than a worktree).
- Core symbols move between modules; make imports dual-path, new path first: and prove BOTH
  sides, or the guard is worse than no guard.
- **A key the installed version doesn't know needs `--force`:** `hermes config set … --force`.
- `export HERMES_HOME=...` leaks into later terminal calls: a config write then lands in the
  throwaway home and looks successful. `unset` it before touching the real home.
- **`venv/bin/python script.py` re-launches under the managed runtime** and can lose the venv's
  packages; probe with `-c "exec(compile(open(p).read(),p,'exec'))"`.
- **A rebuilt Electron bundle is not a running one.** Grep the built code,
  `Contents/Resources/app.asar.unpacked/dist/`, never `app.asar`, which greps empty, and never
  relaunch for him when the reason he cares is draft durability: the relaunch kills a parked draft.
- **A constraint that preserves an artifact has to name the tool that owns its lifecycle.** A bare
  "preserve X" is read by whoever runs next as a request to skip that tool.
- `gen-architecture.py` probes the bespoke layer: extend its probes and re-run; never hand-edit
  `ARCHITECTURE.md`.
- The dual-path proof, the worktree recipe and the ordering trap where the build stage predates the
  patch series: `references/bespoke-layer-prefix.md`.

### The standing update pass`~/.hermes/bin/stack-update`

One command covers every moving part, not just core: Hermes core, plugins, the TencentDB memory
package, MarkItDown, SearXNG, camofox, the Hermex webui, Homebrew formulae, then a reconnect sweep
over every port the architecture doc lists.

```bash
stack-update                                  # check only (default)
stack-update --apply --only memory,camofox    # subset
stack-update --json                           # state.json on stdout
```

- Weekly by launchd `com.hermes.stack-update` (Sun 04:00, `--apply`), writing
  `~/.hermes/run/stack-update/state.json`, which `gen-architecture.py` renders as the software
  inventory. A plist dropped into `~/Library/LaunchAgents` is inert until the next login.
- A port that answers can still be running old code: a long-lived process keeps the modules it
  imported at start, so an update that moves a symbol leaves it broken on the first turn that touches
  it. The stale-process sweep restarts services whose start time predates their code; restarting is
  the whole fix, never patch imports around it.
- Contract per component: read the real source → apply → PROVE the service answers → roll back to the
  version it came from if it does not. A service that will not boot is worse than a stale one.
- **The script must contain no gateway kickstart** (the guard scans script text); `:8642` is
  delegated to `scripts/update/post-update-land.sh`, launched detached so it outlives the gateway it replaces.
  Detached means launchd-owned (`launchctl submit -l com.hermes.post-update-land`), not `nohup … &`:
  a nohup child stays in the job's process group and launchd SIGTERMs that group on exit. Measured
  twice (2026-12-12 19:39, 2026-12-20 09:05): the lander's `sleep 90` logged `Terminated: 15` and no
  restart followed, while the `kill -0 $!` proof three seconds after the fork passed, that window is
  exactly when a doomed child is still alive. Prove the delegation with `launchctl print gui/$UID/<label>`.
- **`launchctl submit` registers the job with keepalive, so a submitted one-shot waiter never
  disarms.** Reproduced 2026-12-20 on a dummy label: `launchctl print` shows
  `properties = keepalive | inferred program`. launchd therefore starts the lander again the moment it
  exits, and each run slept 90s and restarted the gateway: one v1.0.8 build was landed five times
  between 19:33 and 20:01, the third restart hit its own 900s cap mid-command and destroyed the turn
  that was deploying it. Do not fix this at the arming (the `submit` is what makes the child survive);
  fix it in the waiter, with a guard on the build key it already writes, a re-run for a build that has
  already landed is a no-op that exits in ~3s, and that no-op is also where the job disarms itself.
  Disarm from a `setsid` child: `launchctl remove <own label>` terminates the job's process group,
  so a plain call kills the script before it can verify; `python3 -c 'import os,subprocess;
  os.setsid(); subprocess.run(["launchctl","remove",label])'` runs in its own session, survives, and
  can then assert the label is gone in the log. Verify the whole thing in a sandbox by pointing `HOME`
  at a throwaway tree, the script reads `$HOME/.hermes` and a stub `hermes` plus a one-commit git repo
  is enough to drive both branches.
- **Only the lander writes `run/update-watch/version`.** The key means "a restart happened";
  `post-update-land.sh` writes it after proving the new process. `update-watch.sh` writing it before
  delegating silences that build permanently (the key-equality early exit), so the same build never
  re-checks. Measured 2026-12-20: the 04:39 run wrote the key, delegated nothing, and the gateway kept
  serving pre-update modules, at 06:00 and 07:00 a cron dispatch queued a turn, the session drain task
  called `session_queue_hold.is_held` (added by the landed commit, absent from the running module), the
  drain died, the job still recorded `ok` and moved to tomorrow. The 07:00 briefing never ran.
- **A stale gateway is not gated on unrelated check failures.** The restart branch required staleness to
  be the ONLY ✗; on 2026-12-20 it closed on an unapplied patch and a cert error, and since
  post-update-land is the only restart path, the fleet stayed stale for four hours. A detected stale
  process delegates the restart whatever else is failing; the other ✗ lines ride the same notification.
- **Never wrap `hermes update` in a timeout inside the script.** Git checkouts fast-forward only: a
  fork both ahead and behind is `manual`, because merging is a decision, not a timer. Homebrew
  formulae only, never casks (a cask can prompt, and nobody is at the keyboard at 04:00).
- Script constraints, the detached-child trap, the stale-process class:
  `references/stack-update-and-stale-processes.md`.

**A bare `hermes update` restarts the gateway the moment the code lands, and that restart ends every
turn running in every profile.** Measured 2026-12-16: the receipt for that update
(`update_20261216_020303_*`) carries `gateway_restart.restarted_services: ["ai.hermes.gateway"]` and
finished 02:07Z, while `logs/post-update-land.log`'s last real entry before it was 2026-12-11 19:19,
so the update took the ungated path, with nothing between it and a live turn.

The gated path is `hermes update --no-gateway-restart`, with `scripts/update/post-update-land.sh` (launched
detached, the way `stack-update` launches it) doing the restart behind `scripts/checks/fleet-idle.sh`: exit 0
idle, 1 busy naming the profile and its last activity, 2 cannot look. `~/.hermes/bin/fleet-idle-gate-check`
proves both halves, the probe's three answers, and that the gate's wait loop logs three distinct
lines, so a gate that reports a corrupt database as a cap fails the check.

A restart from inside a gateway session is the same restart: do not double-restart. Verify by process
identity: the gateway PID's start time must be AFTER `git log -1` HEAD commit time.

- `hermes update` also rebuilds and packages the Desktop Electron app: no separate
  `pnpm run dist`; a running Desktop process still executes the OLD bundle until quit-and-reopen, and
  `/Applications/Hermes.app` is the 0.0.1 `Hermes-Setup` stub, not the app.
- **`--no-gateway-restart` leaves the fleet stale and the CLI warns on every command.** The leftover
  needs `hermes gateway restart` from a real shell; never hand-roll a SIGUSR1/kill.
- A false "did not restart running gateways" warning survives a real restart: the host
  obligation record is FAIL-CLOSED. Confirm `hermes gateway list` says `(current)` and the gateway PID
  postdates HEAD, then discharge it with the module's own function; re-running `hermes update` to
  clear it retries the stop and can leave the gateway down.
- `hermes sessions optimize-storage` refuses while a writer holds `state.db`: correct, not a
  fault; `--force` under a live writer is the path to the retired `state.db-wal` error.
- Discharge command, packaging flags, the ~40s bind, the WebUI 409:
  `references/desktop-rebuild-and-restart-markers.md`.

## Post-update verification

**Run `~/.hermes/bin/post-update-check` first.** It is the list below as live probes, version, :8420
health, the embedding-key failover marker against the live gateway pid, the aux rail, config keys,
every hand-built plugin's enabled state, chat surfaces, the cron roster per profile, `hermes doctor`
 and exits non-zero naming what broke. `--deep` adds a real paid Gemini call.

- Run it only after the update has actually finished: mid-update every probe lies (aux/plugin
  probes fire before the plugin sync lands; `config get` is prefixed by the unfinished-update
  warning), so a run there reports 3 failures that are all artifacts.
- **A probe that could not look must not print the same red as a probe that looked and failed.**
  `update-watch` runs this check the moment the version marker moves, which is inside the window
  where every `hermes` invocation exits non-zero with "an update is still running" on stderr, so
  `hermes config get` and `hermes plugins list --json` came back empty and the check read the empty
  as a value: 2026-12-24 that run reported 6 failures, of which four were artifacts (`model.default
  is unset` and `dashboard.sessions is unset` with both keys set, `camofox is ` and `conduit_push is `
  with blank values). §4 and §5 now print `cannot check` and count as warnings when the CLI was
  blocked; only a list that parsed may call a plugin absent, and a plugin that is not installed at
  all satisfies the hermex-push line it guards. Same run after the fix: 1 failure, 2 warnings.
- `hermes doctor` takes ~3m15 on v1.0.0: its probe needs a 300s timeout (180s read the kill as
  "unfamiliar error"). "Run 'hermes setup' to configure missing API keys" is benign, hence the
  benign-regex.
- **A report's section verdict must count only real result lines (`^  ✗`), never every line
  containing a ✗.** The check's own trailer ("Fix the ✗ lines before trusting this install.") carries
  one, and a parser that counts it attributes a failure to the LAST numbered section: measured
  2026-12-20, every `post-update-*` report read `✗ 10. collapse this update's snapshots` for a section
  that had passed. The same parser folded unnumbered sub-sections into the numbered one before them,
  so the two real failures (`1b. Re-apply our patches`, `7b. Semantic canaries`) read as `✗ 1. Version
  and tree` and `✗ 7. Services he depends on`, a report that names the wrong sections sends the next
  reader to the wrong file. Match section headers with `/^[0-9]+[a-z]?\. /` and failures with `/^  ✗/`.
- **The webui and dashboard take ~40s to bind** after `launchctl kickstart -k`; an immediate `lsof`
  shows no listener and looks like a failed restart. Re-probe before reacting.
- A quota answer is not a broken rail: a `429` on the primary embedding key means the failover is
  carrying the load, prove the store with the semantic canary, never with that line.

```bash
hermes config get model.default && hermes config get fallback_providers
curl -s http://127.0.0.1:8420/health
hermes cron list && hermes --profile ttrpg cron list
hermes config check && hermes gateway status
hermes doctor          # read its issue list — a dropped behaviour is invisible in normal use
```

- WebUI 409s `agent_runtime_stale` after every agent update (expected, not a fault):
  `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`. The Desktop backend (`hermes serve`) goes
  stale too; the app respawns its own child after a TERM. Verification detail, the Desktop token
  check and the Electron-bundle trap: `references/post-update-service-restarts.md`.
- Restarting from a phone session, where there is no shell to fall back on:
  `references/restarting-services-from-a-phone-session.md`.

## Surfaces: dashboard, WebUI, Tailscale

- **Hermex (the iPhone app)** talks to **hermes-webui** on **8787**.
- **"The Hermes dashboard"** is `hermes dashboard` (launchd `ai.hermes.dashboard`, port **9119**
  here). It has nothing to do with Hermex.
- Resolve both from the live system: `lsof -nP -iTCP -sTCP:LISTEN`, then `ps -o pid,command= -p <pid>`.
- Dashboard credentials: the running process env beats `config.yaml` (`ps eww`), and `--host 0.0.0.0`
  is LAN exposure, not just tailnet.
- **`hermes dashboard password --password-stdin` takes effect on the LIVE listener: no restart.** It
  writes only the scrypt hash, creates `secret` when missing, and deletes
  `HERMES_DASHBOARD_BASIC_AUTH_USERNAME/PASSWORD` from `.env` (those overrode `config.yaml` check
  they are gone). Prove it: `POST /auth/password-login` → `{"ok":true}` + cookie, a wrong password →
  401, then `curl -b <jar> /api/auth/me` naming the user. A hash on disk is not a working password.
- The 8787 collision, the loopback-only tell, the `disable` + `kill` + `kickstart` recovery:
  `references/dashboard-and-webui-surfaces.md`.

## Cron

- **Idle timeout:** `clarify_timeout` (default 600s; 1200s for slow providers):
  `hermes config set agent.clarify_timeout 1200`.
- **Zombie job after model drift:** an unpinned job fails forever with "global inference config
  drifted". Pin it, CLI only, the `cronjob` tool cannot:
  `hermes cron edit <id> --model deepseek-v4-flash --provider deepseek`.
- **Roster truth is layered:** `cron/jobs.json` (schedule, `failure_deliver`, `failure_streak`,
  `last_dispatch`), `cron/executions.db` (`status` AND `delivery_outcome` a job can be `completed`
  while delivery `failed`), `cron/output/<job-id>/`. `source='builtin'` rows are the scheduler's own
  jobs, not yours to sweep.
- **`deliver: local` is invisible.** Every capture job needs a consumer: check it before deleting
  the producer. Job residue is not the artifact the job maintained.
- **A monitor-gated job's `script` runs only when the gate OPENS.** The monitor source is evaluated
  first and an unchanged hash returns `no_change` before the pre-run script, so a chore that must run
  every tick belongs in `monitor_script` and that script's stdout must stay stable, or it wakes the
  agent every week: `references/cron-watchdogs-and-script-gotchas.md`.
- **An agent job's pre-run exit is a delivery gate:** non-zero means no model turn at all, so a run
  with anything to deliver must exit 0 and push its own phone alert for the rest,
  `references/cron-watchdogs-and-script-gotchas.md`.
- Creating jobs (positional prompt, 5-field schedules, `--script` confined to `~/.hermes/scripts/`,
  the exit-code contract, `--failure-deliver`): `references/cron-jobs-cli-and-teardown.md`. Roster and
  delivery auditing, consumer checks, residue-vs-artifact:
  `references/cron-roster-and-delivery-audit.md`.
- "Delete all cron jobs" is three layers: job definitions, run SESSIONS (the WebUI project count),
  execution history. See the teardown reference.

## Models & providers

- `deepseek-chat` / `deepseek-reasoner` retired 2026-07-24. Accepted: **`deepseek-flash`** and
  **`deepseek-v4-pro`**. `deepseek-v4-flash` silently reroutes; bare `deepseek-v4.1-flash`
  hard-fails. Pin `deepseek-flash`.
- Native `deepseek-flash` IS V4.1-Flash → OpenRouter `deepseek/deepseek-v4.1-flash`.
- **Edit config with `hermes config set` where it works, and do not assume the patch tool is
  blocked**, the "agent writes to `config.yaml` are refused" guard is not universal: measured
  2026-12-17, the patch tool wrote `~/.hermes/config.yaml` from a profile session with no refusal.
  Either way, re-read the value afterwards and parse the file, because a write that lands in the
  wrong home (`HERMES_HOME` leak) looks identical to one that landed.
- **A key the registry does not know is not a key nothing reads.** `hermes config set
  agent.reasoning_effort low` writes the correct path and still answers "not a recognized config
  key": the `"agent"` defaults dict in `hermes_cli/config_defaults.py` is behind the code and lacks
  `reasoning_effort` (it carries `reasoning_overrides` and `reasoning_echo`). The value IS read, the
  chokepoint is `resolve_reasoning_config` in `hermes_constants.py`, which every surface goes through
  (CLI, gateway, TUI, cron, `/model`). Settle a suspect key by finding its consumer, not by the warning.
- **A fleet-wide config change is one call per profile, and every file must be read back.** With no
  `-p`, `hermes config set` writes the active profile only. And in a Bot Chat a batch of terminal
  calls can be refused mid-loop by the turn budget, with a refused call returning EMPTY output that
  reads exactly like a write which succeeded quietly: measured 2026-12-20, a ten-profile loop landed
  six files while the remaining four were never attempted. Grep the value back out of all ten files
  afterwards, and treat an empty result inside a loop as a call that did not run.
- **Verify with a one-shot, never a config read:** `hermes -z "reply OK" --usage-file /tmp/u.json`,
  then read `model` / `provider` / `completed` out of the receipt.
- Pipe switching, price asymmetry, stuck session pins, `${env:}` warnings, verifying a model or
  provider fact: `references/models-and-providers.md`.

## Reaching him: where the Mac's banners come from

Every banner this machine has ever posted came from `osascript -e 'display notification'`, which
macOS files under `com.apple.scripteditor2` (Script Editor). It never appears under a Hermes or
Conduit bundle id, so grepping Notification Center for "hermes" finds nothing and proves nothing.
The live store is `~/Library/Group Containers/group.com.apple.usernoted/db2/db` copy the `db`,
`-wal` and `-shm` together, then join `record` to `app` for what was actually delivered; `requests`
holds what was suppressed. `defaults read com.apple.ncprefs` shows the per-app toggles, and an app
absent from it while present in the store means nobody has ever configured it.

`~/.hermes/bin/mac-banner` is the single gate and the single place a banner is posted. The four
bespoke callers that used to hold that osascript inline: `scripts/notify/notify.sh` (its fallback leg),
`scripts/event-notify.sh`, `scripts/disk/disk-guard.sh`, `scripts/notify/notify-push.py` all call it now.
`display.mac_notifications` in `~/.hermes/config.yaml` is the switch: `'off'` suppresses, `'on'`
restores, and an absent key reads as off, because a config rewrite that drops the line must not turn
the banners back on. `mac-banner --force` is the last-resort path for a time-critical alert whose
phone push the relay refused (the second-path obligation in `doctrine.md`); only `disk-guard`
passes it, so the default stays quiet without losing the alert that matters.

- **Prove a notification change without posting a banner at him.** Put a stub `osascript` early on
  `PATH` and read both its exit code and whether it was called; a stub `hermes` makes the phone-CLI
  leg fail fast instead of waiting out its 60s timeout. Then let real traffic run and read the store.
- **A setting read back is not delivery evidence.** The store's `record` table is, and so is a
  caller's own log line: `event-notify.sh` records the wrapper's rc per fire.
- **A banner that fires is often a symptom, not the signal.** When `notify.sh`'s Discord leg times
  out, every notification produces two banners: the intended one and a `command timed out` one from
  `event-notify.sh` reading `events/timeouts.log`. Fix the failing leg; do not quiet the symptom.

## Diagnostics

```bash
hermes doctor && hermes gateway status
lsof -i :8420    # memory gateway
lsof -i :8787    # webui (Hermex)
lsof -i :9119    # dashboard
tail -50 ~/.hermes/logs/gateway.log
```

- **A message the bot "ignored"** is usually an ingest gap: find it on the platform, prove ingestion
  with a state.db time-window query, locate the blind span in `gateway.log`.
  `references/silent-ingest-gaps.md`.
- **Approval questions** ("what did I just approve", "why the nag"): `hermes approvals suggest`;
  `approvals.mode: false` parses as boolean False = full bypass. `references/approval-forensics.md`.
  Google Drive read-free / write-gated policy: `references/drive-approval-policy.md`.
- **Conduit "unable to refresh this conversation"** = a desktop-backend restart dropped its websocket;
  force-quit and reopen. `references/conduit-refresh-failures.md`.
- **Which chat to resume** (live tip vs pre-compression twin): index `~/.hermes/webui/sessions/*.json`
  by `profile`, sort by `updated_at`, hand over the live tip. `references/conversation-resume.md`.
- **WebUI session compression / stale client id** (`session_persistence_failed`):
  `references/webui-session-compression.md`.

## State, config & deletion discipline

```bash
bash ~/.hermes/scripts/mac/system-probe.sh       # launchd, ports, disk, cron, git — live state
python3 ~/.hermes/scripts/checks/fragment-sweep.py  # imports, doc refs, cron scripts, env vars
```

- **A schema-driven config write drops a key the schema no longer declares, and the drop is
  silent.** v1.1.1 retired core's timer-driven reset and handed the policy to
  `hermes-session-reset-policy`, which reads the same top-level `session_reset` block; the 60→61
  migration removed the key, the plugin's reader returned `None`, and idle/daily resets stopped with
  no warning in any log. After every update, diff `config.yaml` against the pre-update copy and
  restore any dropped block a plugin reads (the block, not the plugin's config surface, is the
  documented source). `hermes config set`/`unset` rewrites the file from the schema, so re-check the
  block after any config write, a restore can be undone by the next one.
- If an artifact contradicts the probe, the artifact is stale: say so and act on the probe.
- **Deletion checklist:** grep what references it → delete → fragment-sweep until imports /
  cron_scripts / env_vars are 0 → update docs and manifests → sync the `hermes-infra` mirror →
  rebuild generated output. General protocol: `complete-removal` skill.
- **Five traces beyond the file:** git history (paths AND bytes), derived stores, rendered/published
  output, remote/server-side copies (verify from a fresh clone), other copies (backups, snapshots,
  Trash, a second clone). Full purge recipe: `references/git-history-purge.md`.
- `rm` deletes files, never directories: `find <tree> -type d -empty`, then remove.
- Never regex-patch generated HTML/JSON: patch the source, regenerate, re-grep the output.
- `cmd | tail` reports tail's exit status: `set -o pipefail`, or run the command unpiped.
- Config drift, secret → `${env:NAME}` repair, the MEMORY.md round-trip guard:
  `references/config-drift-secrets-and-memory-md.md`. State verification, fragment discipline, the
  full deletion checklist and the five traces: `references/state-verification-and-deletion.md`.
- Profile isolation migrations (a content domain into its own profile/repo/memory store):
  `references/ttrpg-isolation-and-profile-separation.md`.

## Parking a service and bringing it back

`~/.hermes/bin/low-resource` is this machine's shed path: `status`, `check` (exit 0 nothing to do,
1 a shed is warranted, 2 cannot look), `shed`, `restore`. Tier 1 is bedit-view, gh-ci-watch and
searxng; tier 2 is camofox; gateway, dashboard, webui, tencentdb-gateway, llm-router, foundryvtt
and ttrpg-events are protected and never shed.

- **`launchctl stop` cannot park a KeepAlive job.** It kills the process and launchd starts it again
  at once, because KeepAlive still holds. `launchctl bootout gui/$UID/<label>` removes the definition
  from the domain so KeepAlive has nothing left to keep alive; `launchctl bootstrap gui/$UID
  ~/Library/LaunchAgents/<label>.plist` brings it back. `disable`/`enable` is the wrong mechanism
  here: it persists across boots, so a shed would outlive a restart.
- **The job can still read as loaded for a moment after bootout returns 0.** Poll `launchctl print`
  until it fails (up to ~10s) before calling the stop done, or a successful stop gets recorded as a
  failure.
- **Record every stop you attempted, including the doubtful ones.** Measured 2026-12-20: a stop
  whose verification raced recorded nothing, so `restore` never knew the service was down and it
  stayed down until it was put back by hand. A stop the state file does not name is a service nobody
  will bring back.
- **A guard that cannot look must not read as a pass.** The quiet test is `scripts/checks/fleet-idle.sh`
  (exit 0 idle, 1 busy naming the profile, 2 cannot look); 2 refuses the shed.
- **Do not gate the whole shed on one fleet-wide idle test.** A machine that is always busy then
  never sheds. Gate per service: exact checks (a connected client, a job of its own still running)
  where nothing can reach it silently, plus the idle test only for services a running turn can reach
  with nothing to show for it (a search, a browser call).
- **A shed frees no disk.** Report the `df` pair anyway: it reads flat, and that is the honest
  number. Memory is what it buys, and on this machine the whole shed-able tier measures ~62 MB.
- **Nothing calls it on a schedule, on purpose.** A shed with no paired bring-back parks services
  until someone notices; pair the two before either runs unattended.

## Updaters: prove them by reading, never by running them

- Never kickstart a job to test it: run its non-mutating mode (`stack-update --check`,
  `hermes update --check`). A job whose plist says `--apply` is a deployment wearing a test's clothes:
  45 minutes of real work against the live tree, and afterwards you still only know it ran once, not
  that its schedule is right.
- **`launchctl list` printing `0` with `runs = 0` means loaded-and-never-fired**, not "not loaded".
  Check `launchctl print gui/$UID/<label>` for `runs` and `last exit code` before calling a job absent.
- Stage logging, the detached-child trap and the `--no-gateway-restart` recurrence:
  `references/stack-update-and-stale-processes.md`.

## Known traps

- **The real-home guard refuses a stat exactly like an open, and the harness moves every anchor
  you can reach.** `tests/home_io_guard.py` rejects `is_file()`, `exists()` and `os.stat()` on
  anything under `~/.hermes`, so a reader cannot check-and-skip its way out of a probe, and
  `account_default_hermes_home()` and `get_default_hermes_root()` both honour `HERMES_HOME`, which
  the harness points at a per-test temporary home. Measured 2026-12-20: inside a failing cron test
  the anchor came back as the pytest temp `.hermes` while `HOME`, `Path.home()` and `pwd` all said
  the real home, so the real one went unrecognised and was asked about anyway. The anchor that
  survives is `_platform_default_hermes_home({}, _account_home)`, the passwd home with no
  environment in the way. Fix such a reader by not asking (a tree inside the home is never a sealed
  payload), never by teaching the guard to allow the open.
- **`code-guard` read a staged symlink's link text as file content.** `git show :path` on a
  mode-120000 entry returns the target path, so shellcheck reported SC2148 "add a shebang" against
  line 1 of a script that has one, and blocked a `hermes-infra` mirror commit. `_symlink_in_index()`
  now returns no content for those, which the caller reports as a note. Any new staged-file check
  needs the same guard.
- **`recovery-backup` with no tier prints its usage and exits 0**, which reads exactly like a run:
  no snapshot, no log line. Name the tier (`recovery-backup critical`); a run of config, core,
  critical or state bounds and mirrors by itself, and `recovery-status` is where the new snapshot id
  and age prove it landed.
- Terminal guard must be a total function: NUL-containing paths must never crash it. Case study,
  fix sites, upstream resolution: `references/terminal-guard-nul-byte-crash.md`. Stale in-memory
  modules after patching: `references/patching-running-gateway.md`.
- **launchd exit 78 with 0-byte logs** = missing `WorkingDirectory` (127 = missing binary).
  `references/launchd-exit-78-and-searxng.md`.
- **Web tools absent from the catalog** = no backend configured AND available. Keyless fix:
  `pip install ddgs` + `web.backend` / `web.search_backend` = `ddgs`. Trafilatura must be installed
  into the RUNTIME python the gateway uses, not just the venv: `references/web-provider-stack.md`.
- Context and tool budget: measure with `hermes prompt-size`, trim with `skills.disabled`,
  `hermes skills opt-out`, `tools disable`; re-measure after every trim.
  `references/context-cost-and-compression.md`.
- Full Disk Access / iCloud home: a stale long-running process defeats a fresh grant; a dataless
  file reads as empty bytes (`brctl download <path>`). `references/macos-tcc-and-icloud-disk.md`.
- **A Mac is not screenless because nothing is displayed.** Every Hermes job is a LaunchAgent
  (`LimitLoadToSessionType` defaults to `Aqua`), so it needs a GUI login session; FileVault On plus
  no auto-login parks the whole fleet at the pre-boot unlock after a reboot until someone types the
  the password. **Since macOS 26 that dark Mac is recoverable without walking to it: with Remote
  Login on, an SSH connection before any user logs in takes an administrator password, unlocks the
  volume and finishes the boot.** Verify the preconditions rather than assuming them
  (`systemsetup -getremotelogin`, launchd holding `*:22` for `com.openssh.sshd`, the Mac reachable
  on `:22` from another host over the tailnet), and call the recovery *likely* rather than proven
  until someone reboots deliberately: only a real reboot exercises the pre-boot listener, and
  pre-boot WiFi was flaky before macOS 26.5. What still needs a screen, its headless neighbour, the Linux peer's linger setting, and
  the launchctl+control FDA proof: `references/macos-screenless-fleet.md`.
- The clipboard is unreadable from inside the agent: never retry it, never paste via synthetic
  keys; install the secret with `~/.hermes/bin/key-form <VAR> --bind <tailnet-ip> --port 8899` and have
  the user paste into the page. `references/clipboard-and-secret-install.md`.
- **Inbox capture pipeline is RETIRED** (2026-10-01, user's explicit request): do not rebuild.
  `references/inbox-pipeline-retired.md`.
- **Kanban** board semantics, conversation mining, repo notes: `references/kanban-task-board.md`.
  **Bot Mode** (Desktop multi-agent teams, bundled since v0.20.3): `references/bot-mode.md`. Profile
  wiring: `hermes-profiles-and-models`.

- **A plugin host exiting with `ModuleNotFoundError: No module named 'ruamel'` is an interpreter with no dependencies, not a missing package.** The published launcher (`hermes-agent/.hermes/bin/hermes`) runs the *tools* python with `-I` and pops `PYTHONPATH`, while the install's dependencies live in `~/.hermes/installs/<id>/environments/<id>/venv/lib/python<ver>/site-packages`; the gateway reaches them only through `PYTHONPATH` in its own process env (`ps eww`), so a child it spawns through the launcher (`plugin_host.py` builds `PYTHONPATH = repo_root + inherited`) loses them and dies at `utils -> hermes_yaml`. Symptom: `plugin host [<profile>]` exits every ~60s for the profiles that isolate plugins, and those profiles lose every hosted plugin (memory capture, pushes) with no other error. Fix that is small and reversible: a `.pth` in the tools python's `site-packages` naming the environment's `site-packages`. Prove it red-then-green by running the child's own argv (`PYTHONPATH=<repo> <tools-python> -P -m hermes_cli.plugin_host_child < /dev/null`) with and without the file. The file sits in a PM-managed tree, so a runtime generation bump drops it and the symptom returns; the durable fix belongs upstream.
- **A checker that cannot look must not crash.** `fleet_check.py` read the rail policy into `pol` only inside its success branch, so a declaration naming a policy path this host does not have (the box's `fleet.yaml` named the Mac's absolute home) raised `UnboundLocalError` instead of the intended `rail unreadable` finding. Initialise the container before the branch, and keep `~/` in declarations that ship to both machines.
- **`launchctl` does not exist on Linux.** `fleet-check` on the box died with `launchctl list failed` before reaching any group. A missing probe binary is `cannot check` for its own group (print the reason, keep the other groups, do not change the exit code), never a die: only a probe that exists and fails is a fault.
- **A watch of a crash loop proves nothing unless the loop is still firing.** Measured 2026-12-25: the plugin-host loop had stopped 30 minutes before the fix landed, so "no new failures after the change" was consistent with no fix at all. Force one start and diff it against the same start with the fix removed.

## Local patches must be a series, and the series must be proven on a clean checkout

An update never touches the paths it does not change, so an uncommitted edit surviving a pull proves
nothing, it proves git had no reason to look there. The protection is a patch series in
`~/.hermes/patches/` plus `scripts/update/apply-local-patches.sh`, and the series is only trustworthy when it
has been applied to a *clean* checkout of the exact commit and the tests run there.

- **`git apply --check --reverse` on every patch is the mechanical proof the tree is exactly
  upstream + the series**, and it is the answer to "are these our edits re-applied, or drift?" for
  the whole set at once: it passes only when the tree equals HEAD plus that patch, so a clean
  reverse of the series means nothing else is in there. Pair it with §1 of `post-update-check`,
  which names each modified file that no patch claims. Do not settle the question by reading the
  diffs one at a time, and do not answer it from `git status` counts.
- **Membership is the diff header, application is the marker.** `post-update-check` §1 decides whether
  a modified tracked file is expected by looking for `diff --git a/<path> b/<path>` in the series,
  while the applier proves the patch landed with its `Hermes-Patch-Marker:` needle. A check that
  reports our own restorations as "the update stashed your edits" cries wolf every run.
- **Before updating, diff the working tree against the series: every modified tracked file must be a
  member.** An edit the series does not name carries no marker, so the update can overwrite it with
  nothing left to detect the loss, while a `git status` of "6 modified files" reads as fully covered.
- **The updater parks local edits in an autostash and can leave them parked.** `parked: <sha> (restore
  hit conflicts)` means the edits are in `stash@{0}`; recover by re-applying the series, never by
  popping the stash.
- **`git apply` refuses a patch whose new-file hunks already exist.** Prove byte-identity first, then
  apply with `--exclude=<path>` and let the applier report them as already present.
- **The applier's non-mutating mode is `--dry-run`**, not `--check`, which exits "unknown argument".
- **When upstream moves the function a patch edits, rebase the patch; do not hand-edit the tree.** A
  patch fails with "does not apply" long before it is obsolete, and "the behaviour looks present
  somewhere nearby" is not the same as present. Measured 2026-12-20: `0001-cron-fail-loud.patch`
  failed at `cron/scheduler.py:2145` because v1.0.8 had moved the pre-agent gates into
  `cron/scheduler_pregate.py`; `git apply --3way` isolated it to ONE conflict, resolved by keeping the
  new delegation and putting the failure branch in the gate module while the result type stayed in
  `scheduler.py`. Regenerate the patch from the tree afterwards (`git add -N` the new files, `git diff
  HEAD`, keep the commit message and the marker trailer) and prove it with `git apply --check -R`,
  which passes only if the patch is exactly the tree-vs-HEAD. Prove the behaviour red-then-green: the
  patch's own test file must FAIL with the new branch neutralised, or the port is untested.
- **A canary that greps one fixed file keeps reporting a fix as half-present after a port.** The
  marker must follow the code, and a check that reads only the definition's file cannot see the call
  site: after the port above, probe d read "defined but never returned from a failure branch" forever.
  Read both files, and keep the teeth, require the call to sit behind the NEGATION of the success
  flag (`if not <x>ran_ok`), since accepting the bare flag passes a call that moved into the
  success branch.
- The clean-checkout recipe (why the clone must live outside `~/.hermes`), `--tb=no` when the home guard
  masks the real failure, and proving the code under test came from the checkout:
  `references/local-patch-series.md`.

## A plugin consent gate fails one plugin, not the whole update

`hermes plugins update` refuses, per plugin, any pin that widens that plugin's surface, a new tool,
hook, Python dependency, host capability or Desktop half, and names the one it refused:

    not applied: Updating 'hermes-session-reset-policy' to 45b94a09 adds hooks: pre_llm_call. Confirm to continue.

The rest of the batch still applies. Measured 2026-12-19: `hermes plugins update --yes` applied
conduit_push and hermes-mobile-app-connector and held only hermes-session-reset-policy, so the gate
stopped at that pin rather than aborting the run. Read the message, not the count.

**The widening gate is the one plugin decision no automation can clear, and it should stay that
way.** Its consent prompt needs a terminal: with none it prints `Non-interactive session: update NOT
applied (fail closed)`, and neither `--yes` (the batch prompt) nor `--force` (a caution scan verdict)
satisfies it. What satisfies it is a terminal, so give it one, `{ sleep 3; printf 'y\n'; } | script -q
/dev/null hermes -p <profile> plugins update <name>` — and earn that `y` first: fetch the pin into a
scratch clone and read what it registers. Measured 2026-12-19 on hermes-session-reset-policy 0f2ea5ad
→ 45b94a09: the gate flagged `adds hooks: pre_llm_call`, the hook was a carry-over context note that
reads an in-memory dict and returns `{"context": ...}`, and the session-ending path the name suggests
was a different hook (`pre_gateway_dispatch`) already installed and inert behind an absent
`session_reset` block. A gate on attention is satisfied by attending; a PTY with an unread diff is
just the bypass it was built to stop.

**Chris granted permanent permission to update plugins: always `hermes plugins update --yes`, never
ask, report after.** The permission covers running the updater; it does not waive the widening gate.
Name the plugin that tripped it and say what its new hook does.

**Scope the command to the profiles you mean.** Plugins are per-profile (some real directories, some
symlinks into `~/.hermes/plugins/<name>`), and with no `-p` a `hermes plugins ...` call acts on ONE
profile, the CLI's active one, the profile `hermes profile list` marks with `◆`. Measured
2026-12-19: a `plugins update --yes` with no `-p` updated one profile while nine others stayed
behind. A fleet-wide pass is one call per profile, which is what `stack-update` now does.

`hermes plugins auto-update` takes only `on|off` there is no stricter apply mode to set.
`plugins.auto_apply: true` and `plugins.auto_update_check_hours: 24` are the whole knob set, and the
gateway's unattended tick already applies the non-widening class on its own.
