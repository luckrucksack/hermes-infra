---
name: update-storage-reclaim
description: "Use when disk space is needed or free space keeps falling."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [disk-space, update, macos, hermes, reclaim, caches, bloat, df]
    related_skills: [macos-major-upgrade, hermes-maintenance, complete-removal]
---

# Reclaiming disk space for an update

One procedure for both kinds of update on this machine: a macOS installer (point
release or major version) and the Hermes stack (`hermes update`, `stack-update`,
a Desktop/Electron rebuild). The instrument is the same either way, a `df`
reading before and after, one measured delta, and nothing quoted from `du`.

## When to Use

- An update refused to start, or is about to start, against a free-space gate:
  `softwareupdate` printing "Not enough free disk space: a total of N GB is
  required", the macOS installer saying "need N more GB", a `hermes update` or
  `stack-update` run, a Desktop rebuild.
- The user says free up space, clear the disk, or that the machine is full.
- A disk low-water warning fired: `disk-guard` in PANIC, or any surface
  reporting the volume is nearly full.
- Before a known-large operation (a major OS upgrade, a full reinstall) even
  when nothing has complained yet.
- **Before you quote any size to the user.** A `du` total is a lead, not a
  number to say out loud; take the `df` pair first. Measured 2026-12-28: a 14.7
  GB `du` reading on Chrome's code-sign clones was reported to him as 14 GB
  before the pair was taken, and freeing them returned 1.47 GiB.

This is the space playbook only. Removing a whole application, sweeping every
stray support directory and verifying the removal, is `complete-removal`. The
macOS upgrade runbook itself, catalog, GUI handoff, the prepare phase, is
`macos-major-upgrade`, which hands its reclaim step to this skill.

## The rules that transfer

1. **Compute the target before deleting anything.** "Free some space" is not a
   target; a number is.
2. **Read the free-space number off either path: they agree.** On APFS both
   `/` and `/System/Volumes/Data` report the *container's* available space, so
   `df -k /` is not wrong about free space and reading the sealed system volume
   costs nothing. What differs per volume is *usage*: `/` reports the sealed
   snapshot's own 12.7 GiB and never moves when user files go, so never quote
   `/`'s `used` column as the disk's usage. Measured 2026-12-18: `df -k /` and
   `df -k /System/Volumes/Data` printed an identical `$4`.
3. **`df` is the instrument; `du` is a lead.** `du` reports what a name accounts
   for. Only a `df` pair says what removal returned, and on APFS the two can
   differ by tens of gigabytes in either direction. See
   `references/measurement-traps.md` before you believe any size.
4. **Detach before deleting.** A mounted disk image whose backing file is
   already gone pins its full size and no deletion can free it. Check this
   first; it is often the single biggest win and it costs no data.
5. **Classify by class of file, and rediscover the members every run.** App
   names rot, versions move, vendors rename their caches. The classes do not.
6. **Verify a candidate's size before removing it.** A remembered 3 GB cache
   that is really 18 MB is normal, and a cache cleaned four days ago reading 0 B
   is information rather than a failure.
7. **Batch a tier, re-measure, stop when the target is met.** Do not delete the
   whole list blind, and do not over-collect for a number you already have.
8. **Never bound an update, a download or an installer with a timeout.** They
   outlive their own CLI; a short wrapper starts the real work and throws away
   the only process reporting on it.
9. Close with the measured delta, what is still hidden, and the refill rate.
10. **Write the number so it needs no lookup.** Every space figure names its
   instrument and its unit where it is used: a `df` pair reads "disk free X -> Y
   KB, change +Z MB"; a `du` figure reads "measured N MB on disk" and is never
   called freed. Spell out an initialism on first use in anything he reads
   (garbage collection, package manager, APFS, `df`, `du`), and name a
   workstream instead of its number ("W94" tells him nothing). Short labels
   inside the guard's log (`POOL-SPENT`, `PURGED-NOGAIN`) stay as they are; they
   are for us, not for him.
11. **A check that only prints is not a gate.** If a pre-delete probe produces a
   verdict, the deletion must be conditioned on that verdict in the same
   command. Measured 2026-12-20: a probe printed `refs to Python.framework in
   live scripts: 1` and the `rm -rf` ran unconditionally on the next line, so a
   live interpreter's user site-packages went away. Put the condition in the
   shell (`&&`), not in the narration, and prefer a probe that exits non-zero
   over one that prints a number a human has to read.
12. **Capture the full listing before deleting, because it is the only record
   you get.** A truncated inventory (`| head -12`) cannot restore what it left
   out, and a partial restore is a state that reads as complete. Measured
   2026-12-20: a 312 MB user site-packages was deleted from a 12-entry listing
   of an alphabetical tree, so only 122 MB of it could be named and put back.
   If you cannot enumerate a tree, do not delete it.

## Before the ladder: is this a leak?

Free space that keeps falling while nothing new is being added is a leak, and a leak
is cheaper to find than to out-run. The ladder frees space that something else
refills; the leak is the thing doing the refilling. Run this check before the reclaim
steps, and run it whenever the disk falls during ordinary work.

`~/.hermes/bin/leak-scan` answers it in one run with no model in the loop: growth
against its own previous run, files large in classes that have no cap, files held open
after deletion, and processes older than the work that started them. State lives in
`~/.hermes/state/leak-scan.tsv`, so the second run shows a slope rather than a
snapshot. Measured 2026-12-20: the first run found 107 MB held in deleted inodes by
three live services, and a 34.6 MB error log no directory listing showed.

The four tells, in the order they pay: space no listing can see (`lsof +L1`, deduped by
inode, because one dead file held by five file descriptors is one file); a log replaced
rather than truncated, which hands the writer a dead inode it fills forever; a
directory that grows with every run and is never pruned; and reasoning or process
records kept past their usefulness.

## Step 0: the target, in the unit the gate speaks

**macOS point update.** The free-space gate is roughly **2.2x the download
size**, not 1x: a 17.9 GB download was refused at a demand of 38.62 GB (2.16x).
Read the payload size off `softwareupdate --list` and multiply before touching a
single file. If you free only the naive 1x you will run the whole sweep twice.

**macOS major version.** A full installer is a different mechanism and its own
number. Let the installer state its requirement instead of modelling it; the
working target before the download is **~40 GiB free**, and the install-time
need is ~28 GiB free *with* the ~17 GiB app on disk.

**Hermes.** The gate is the volume itself. A `hermes update` plus the Desktop
rebuild wants a few GiB of headroom, and the observed floor here is under 2 GiB
free, at which point the update starts deleting its own build staging to finish.
15 GiB was the old standing target and it is **unreachable on this container**,
use the measured ceiling in "The ceiling" below instead of a wished-for number.

```bash
df -k /System/Volumes/Data | awk 'NR==2{printf "%.2f GiB free = %.2f GB (decimal)\n", $4/1048576, $4*1024/1e9}'
```

Write the start number down; it is the baseline the delta is measured against.
`df` speaks GiB, while `diskutil apfs list` and the `softwareupdate` error speak
decimal GB, a 1.4 GB shortfall is a 1.4 **decimal** GB shortfall, so convert
before concluding the measurement is wrong.

## Step 1: check for held space before deleting anything

A deleted-but-still-mounted disk image, and a deleted-but-open file, both pin
blocks that no amount of `rm` will return. This step beats every deletion and
costs nothing.

```bash
hdiutil info                                              # image-path + attached /dev/disk*
mount | grep -v '/System/Volumes/'                        # stray volumes
sudo lsof +L1 | awk 'NR==1 || ($7+0) > 52428800'          # unlinked but open, >50 MB
```

Release a held image by detaching, not deleting: `hdiutil detach /dev/diskN`.
Real case: a deleted macOS installer `.dmg` stayed mounted and pinned **17.1
GiB** of an already-unlinked file; detaching freed 17 GB and deleted nothing.
The same check finds an app holding its own deleted temp files, which free
themselves when it quits, note those, but do not kill a live app for them.

## Step 2: find what is big right now

```bash
sudo du -h -d 1 /System/Volumes/Data 2>/dev/null | sort -rh | head -15
du -h -d 1 ~ 2>/dev/null | sort -rh | head -15
du -h -d 1 ~/Library/Caches 2>/dev/null | sort -rh | head -15
sudo du -h -d 1 /private/var 2>/dev/null | sort -rh | head -10
sudo diskutil apfs list | grep -E 'APFS Volume|Capacity Consumed'
```

The per-volume "Capacity Consumed" lines are the honest split when `du` totals
more than the volume holds, which they usually do.

## Step 3: delete by class

Full inventory in payoff order, with the sizes each class actually turned up at,
is `references/reclaim-inventory.md`. The classes:

- **Class A: always disposable, no discovery, no user impact.** Per-user temp,
  code-sign clones, already-installed update payloads, logs, crash reports, the
  Trash. Just do it; never ask permission to delete a cache. **Check the owner
  first, though**, a temp path can be a running process's working state rather
  than residue. The headless browser keeps its live profile at
  `$TMPDIR/playwright_firefoxdev_profile-*` (camoufox is launched with
  `-profile` pointing straight at it), so that directory regrows the moment it
  is deleted and belongs to a process that is still running.
- **Class B: package and build caches.** Discover the current members, then
  delete anything over ~100 MB. The cost is re-download time only; content
  addressed stores are hardlinked, so installed packages survive.
- **Class C: re-downloadable artifacts under `~/Library/Caches` and inside app
  profiles.** Browser bundles, updater payloads, Electron and font caches.
  Deleting one costs a re-download on next use, never data.
- Class D: real data or live services. Ask, or offload instead of delete.
  Messages, Photos, Voice Memos, anything you cannot confidently classify.

Hermes-side targets, the stack is usually the sleeper, not the browser, are
`references/hermes-stack-reclaim.md`.

## Step 4: verify, stop, and close with measurement

```bash
df -k /System/Volumes/Data | tail -1 | awk '{printf "%.2f GiB free\n", $4/1048576}'
```

Stop as soon as the target from Step 0 is met. Then report:

- **the exact GiB freed** (end minus start) and the decimal GB figure the gate
  speaks, both from the `df` pair;
- whether the gate now passes: read it from the daemon rather than
  invoking a download to test it (`references/macos-os-update-space.md`);
- **what is still hidden** behind TCC, which `du` undercounts, and which
  candidates you deliberately did not delete, with sizes, so the user can decide;
- **the refill rate**, so the next run is not a surprise.

Do **not** run the install and do **not** restart the machine unless the user
asks. He wants to trigger the update himself.

## What caused the bloat here, and what we did about it

Measured on this machine, and the numbers are the point, every one of them
came from a `df` pair, not from `du`.

**The single biggest apparent hog was a phantom.** Chrome's code-sign clone
directory (`/private/var/folders/*/*/X/com.google.Chrome.code_sign_clone`) held
46 clones of the same `Google Chrome.app`, each 1.5 GB, and `du` read **67 GB**.
Deleting them returned **0.55 MiB per clone**, five clones read as 7.5 GB by
`du` freed 2.38 MiB. The blocks are APFS clones shared with the running
`Chrome.app`, so they are counted at every name that holds them and freed only
when the last one goes. The honest reading is that the directory *accounts for*
67 GB and, with that build still installed, deleting it returned almost nothing.
Any earlier note that lists it as free space is wrong; so is any note that says
it is *always* worth nothing (see the next paragraph). Only the clone the
running Chrome holds open must be left alone; the rest are Chrome's own residue
and can go.

**How much it returns depends on whether the build is still installed.** The
clones are copies of one `Google Chrome.app` build, so N of them are N names for
one block set. While that build is still installed the set has a live holder and
deleting the clones returns about nothing; once Chrome has updated past it, the
clones are the last holder and deleting all of them returns that one build's
blocks. Measured 2026-12-28: nine clones, 14.7 GB by `du`, in a tree with zero
open handles and nothing touched in eight days, returned **1.47 GiB** as a `df`
pair (free 6,575,804 → 8,118,968 KB) while the tree went 15 G → 329 M. So the
size to expect from a sweep is one copy of Chrome, not the sum of the names, and
it earns a rung only because the residue is dead rather than rebuilt. Report the
`df` pair, never the `du` total.

**What was actually filling the disk**, from `diskutil apfs list` on a 115.4 GB
container at 96% used: the Data volume 79.2 GB, the sealed System volume
13.7 GB, **Preboot 10.8 GB**, swap 5.4 GB, Recovery 1.5 GB. Inside Data, the
biggest real consumers were `~/.hermes` (17 GB), `~/Library` (16 GB) and
`/private/var` where the real content was **7.4 GB of per-user temp**, of which
**6.1 GB was 341 leftover `pytest-of-chriscoon` session trees** and 905 MB a
stale test `state.db` directory. That temp alone is a genuine **7.30 GiB**.

**What produced it.** One `$TMPDIR/pytest-of-<user>/pytest-NNNN` directory per
pytest *process*, left by runs that were killed before pytest could delete its
own session directory, the retention pin only fires at exit, and the parallel
runner spawns one process per test file. Upstream's own sweep comment records
983 leaked roots / 3.4 GB in three days on one host. `TMPDIR` is the system temp
dir in every Hermes child, so nothing prunes the residue. Reproduced on the real
basetemp 2026-12-15: four clean unpinned runs leave four directories, one clean
pinned run leaves zero, a pinned run SIGKILLed mid-test leaves its directory, the
next clean run sweeps it. The fixes and the backstop are in
`reclaim-inventory.md`.

**What we did.** Deleted the 341 pytest trees, the stale test state directory,
and the browser-profile temp (7.30 GiB measured by `df`: 4.28 GiB free → 11.59
GiB), plus the 44 stale Chrome clones for cleanliness at no measurable gain.
Preboot's 10.8 GB is not hand-freeable, macOS reclaims it only when the next OS
update installs, which is the whole reason "make room for the update" is the
move rather than "delete the images".

**Why it comes back.** Caches regrow on a monthly-ish cadence. Browser caches
alone returned to ~3 GB inside a month; `~/Library/Caches` came back to 4.5 GB
and `~/.hermes/cache` to 1.6 GB within four days of heavy agent use, and free
space fell from 37 GiB to 25.7 GiB in four days of ordinary use. A reclaim is a
repeated chore, not a fix, say so, and prefer folding it into an existing
periodic job over a heroic one-off purge.

## Automation: what runs where, when, how to read it, and how to stop it

Both machines run the **same OS-portable scripts** (macOS `Hermes` and Linux `Hermina`), with OS-specific thresholds and paths selected at runtime via `uname -s`.

### Fleet storage schedule

| Machine | Component | Schedule / trigger | Script | Log / report | Thresholds (GiB free) |
|---|---|---|---|---|---|
| Mac (`Hermes`) | Guard + leak slope | `com.hermes.disk-guard` launchd job, `RunAtLoad` only (no `StartInterval`); `on_session_start` shell hook `~/.hermes/agent-hooks/disk-guard-trigger.sh` wakes it when a session opens (debounced 300 s, detached) | `~/.hermes/scripts/disk/disk-guard.sh` | `~/.hermes/logs/disk-guard.log`, `~/.hermes/state/disk-free-history.tsv` | light < 15, panic < 5, target 8, leak > 50 MB/h (6h+ span) |
| Mac (`Hermes`) | Deeper sweep | Rides the guard wake-up when `~/.hermes/state/storage-sweep.last` is 7 days old (`sweep_if_due`), plus the existing weekly `memory-dream` cron (`weekly-maintenance.sh`, Sunday 06:00) | `~/.hermes/scripts/disk/storage-sweep.sh` | `~/.hermes/reports/storage-sweep-latest.md`, `~/.hermes/logs/storage-sweep.log` | safe apply (gc when garbage > 0, `pnpm store prune`, stale build staging > 5d, stale test caches > 14d, logs > 64 MB) |
| Hermina (`box`) | Guard + leak slope | `hermes-disk-guard.service` (`systemd --user`, oneshot, `WantedBy=default.target` = boot run) plus the same `on_session_start` hook (path `/home/chriscoon/.hermes/agent-hooks/disk-guard-trigger.sh`) | `~/.hermes/scripts/disk/disk-guard.sh` | `~/.hermes/logs/disk-guard.log`, `~/.hermes/state/disk-free-history.tsv` | light < 50, panic < 20, target 35, leak > 100 MB/h (6h+ span) |
| Hermina (`box`) | Deeper sweep | Rides the guard wake-up when the 7-day `storage-sweep.last` stamp is due (`sweep_if_due`); the `hermes-storage-sweep.timer` was removed 2026-12-31 | `~/.hermes/scripts/disk/storage-sweep.sh` | `~/.hermes/reports/storage-sweep-latest.md`, `~/.hermes/logs/storage-sweep.log` | same safe apply; also reports `/var/cache/apt` and systemd journal (sudo required) |
| Both | Cross-machine leak check | On demand (and local snapshot refreshed after each `storage-sweep.sh` run) | `~/.hermes/bin/leak-scan --both` | stdout / `~/.hermes/state/leak-scan.tsv` | slope, growth diff, unbounded files, inode-deduped deleted-open files, long-lived procs |

No timer on either machine since 2026-12-31: the 15-minute launchd `StartInterval` and the Hermina `hermes-disk-guard.timer` + `hermes-storage-sweep.timer` were removed. The guard wakes on a session start (shell hook) and at boot/login; the weekly sweep rides the same wake-up. The only user timer left on Hermina is `launchpadlib-cache-clean.timer` (apt, not ours). Doctrine: "A clock is the last resort".

### How to read the outputs

- **Guard log:** `tail -n 30 ~/.hermes/logs/disk-guard.log`
  - `OK` / `BELOW-THRESHOLD` / `SUMMARY`: every line carries a `df` pair (`disk free X -> Y KB`).
  - `RATE` / `LEAK-RATE`: 6h and 24h free-space slope (MB/hr) from `~/.hermes/state/disk-free-history.tsv` (retains ~3 days).
  - `HIDDEN`: deleted-but-open files **deduped by inode** (fixed 2026-12-30; before that, `disk-guard.sh` counted multi-fd files once per descriptor, reporting 5,348 MB when the true unique total was 837 MB).
  - `NOTIFY` / `NOTIFY-FAILED`: reads the Conduit relay's answer verbatim. Note: on Hermina, if the `default` profile is not paired with Conduit, pushes log `NOTIFY-FAILED` honestly rather than claiming success.
- **Sweep report:** `cat ~/.hermes/reports/storage-sweep-latest.md` (12 dated copies retained). Section 7 lists every deletion with its `df` pair; Section 8 lists every skipped item with its `du` size ("measured on disk, NOT freed") and reason.
- **Leak check across both machines:** `~/.hermes/bin/leak-scan --both` (tries LAN `192.168.86.181`, falls back to Tailscale `100.93.246.24`; prints `cannot check` if unreachable).

### How to run manually or stop it

- Dry run: `~/.hermes/scripts/disk/disk-guard.sh --dry-run` or `~/.hermes/scripts/disk/storage-sweep.sh --dry-run`
- Real run on Mac: `~/.hermes/scripts/disk/storage-sweep.sh`
- Real run on Hermina: `systemctl --user start hermes-disk-guard.service` / `systemctl --user start hermes-storage-sweep.service`
- Stop on Mac: `launchctl bootout gui/$(id -u)/com.hermes.disk-guard` and remove the `hooks.on_session_start` entry in `~/.hermes/config.yaml` (the sweep also rides `weekly-maintenance.sh`).
- Stop on Hermina: `systemctl --user disable --now hermes-disk-guard.service` and remove the `hooks.on_session_start` entry in `~/.hermes/config.yaml`.

### Reclaim protection list (enforced in code)

Both `disk-guard.sh` and `storage-sweep.sh` refuse to delete: `~/.cache/codex-runtimes`, `~/.hermes/models/whisper` (and `~/models`), `~/.hermes/searxng-src`, `profiles/*/sessions`, `profiles/*/memories`, `.env*`, `state.db*`, `config.yaml`, `backups/`, `installs/`, `cache/pruned`, and `~/Library/Caches/camoufox`.

### The spend floor rides the same tick

`disk-guard.sh --spend-check` reads the prepaid OpenRouter balance on the tick the guard
already had, so the alert costs no new job and no second timer. Two lines are the policy:
`SPEND_FLOOR_USD` (4.00) and `SPEND_PARK_USD` (2.00), both overridable by environment so a
threshold can be forced for a proof.

- **Once per episode.** Each level pushes once, and both re-arm only when a top-up lifts the
  balance back over the floor, so a balance parked under the line cannot nag.
- **A cannot-check is not a zero.** An unreachable endpoint logs BALANCE-CANNOT with the
  reason and pushes nothing, because a false zero sends him topping up an account that was
  never empty.
- **A test writes its own episode keys.** `SPEND_ALERT_TEST=1` marks the message as a test
  and files its episode under `spend_fired_*_test`, so proving the path can never spend the
  real episode and leave him unalerted the night the balance really falls.
- The floor is written into the guard's state file and the reliability page reads it there,
  so the number that fires is the number shown.

### The standing order, as doctrine

These four rules are the reason the guard exists, and they outlive any implementation of it.
The script's header carries them too, so they travel with the code.

1. **Notify once per episode when space runs low, never once per tick.** An alert that repeats
   every fifteen minutes for hours is noise, and noise is what makes the one that matters
   invisible. Thirty pushes nobody saw is the measured failure that produced this rule.
2. **At the low trigger, run the whole protocol, not the convenient part of it.** A sweep that
   takes the easy rungs and stops is a sweep that leaves the disk exactly as full as it was.
3. **Walk to a stated target.** The trigger says when to start; the target says when to stop.
   A run that stops because the trigger cleared has not finished.
4. **Never stop merely because it is barely above the line.** If the ladder is exhausted and
   the disk is still tight, the log says `SHORT` with the honest number and names what is still
   hidden, and the alert says the same thing. A green line over a nearly full disk is the
   failure this whole design exists to prevent.

### The gears

- **Every tick:** age-based housekeeping (logs, scratch, temp residue from killed runs, orphaned browser code-sign clones under `/private/var/folders/*/*/X/`),
then rung 0, the orphaned-mount check and the deleted-but-open report, because that is the
  space no directory listing shows and no `du` can see.
- **Below 15 GB** (`DISK_GUARD_THRESHOLD_GB`): the free-to-reclaim rungs only.
- **Below 5 GB** (`DISK_GUARD_PANIC_GB`): the full ladder, Class A, B, C, walking rungs until
  free space reaches `DISK_GUARD_TARGET_GB` (default **8 GB**, the measured ceiling on this
  container, see "The ceiling" below) or the ladder is exhausted. The reading has to hold
  across two samples (`DISK_GUARD_PANIC_CONFIRM_S`, default 20 s) before the ladder runs, see
  "A panic trigger has to confirm before it acts".
- **`--force`** runs the whole ladder regardless (proof runs); **`--dry-run`** lists every
  candidate with its size and deletes nothing; **`--test-notify`** exercises the alert path.

### Naming what ate it

Free space can fall several GB and come back on its own between two ticks, and a guard that
only reports "it is gone again" has answered nothing, measured 2026-12-15, an 8 GB fall that
released by itself with no line explaining it. So the guard remembers the free-space reading
from the end of the previous tick, and when the next tick sees a fall of `DISK_GUARD_DROP_REPORT_MB`
(default 500 MB) or more it logs a `DROP` line and then walks `$HOME -xdev` for files over
200 MB touched in the last 20 minutes, naming the top five by size under a `GROWTH` line.

The walk is gated on a real fall for a measured reason: a full `$HOME` walk costs about 30 s,
which is far too slow to run on every guard wake-up and entirely fine once an episode.

### A rung that never fires is pointed at the wrong path

`SKIP absent` does not mean the machine has no cache of that kind. It means the rung is
looking somewhere the cache is not, and the rung is silently dead. Verify every rung's
target against the live machine and find where that class of data actually lives, a rung
that has logged `SKIP absent` for weeks is not a rung with nothing to do.

Measured 2026-12-17: three rungs had never fired while **3.13 GB** of exactly the cache
they name sat under different paths.

| rung target (absent) | where the data really was | size |
|---|---|---|
| `~/Library/pnpm/store` | `$HH/cache/pnpm/store/v11` | 1.77 GB |
| `~/Library/Caches/Firefox` | `~/Library/Caches/Mozilla` | 0.58 GB |
| `…/Google/Chrome/component_crx_cache` | `…/Google/GoogleUpdater/crx_cache` | 0.78 GB |

The uv rung had the same defect before its own fix, so this is a recurring shape rather
than three coincidences: **a vendor moves its cache root and the rung keeps naming the old
one.** Add the real path beside the old one rather than replacing it, the old path is
correct on a machine that has the vendor's older layout.

### The treadmill: a warm cache is not free space

The ladder's two effective rungs here were `~/.cache/huggingface` (a model cache, ~3 GB)
and `~/.cache/uv` (a package cache, ~1 GB). The guard freed them three times in one hour
(+3074, +3000, +1539 MB; +1057, +961 MB) and each time the owning work re-downloaded them
before the next run. **Deleting a cache that the machine's own work rebuilds is churn, not
reclaim**: it returns the blocks for ~20 minutes and charges a multi-gigabyte download each
cycle. Repairing the three dead rungs above was what gave the ladder real dead weight to
burn first. Before adding a model or package cache to a ladder, ask whether anything on the
machine consumes it, if something does, its deletion is a loan, and the ladder should reach
it only after every genuinely dead rung is exhausted.

### A rung's own df pair can read negative

The `reclaim` pair is taken immediately before and after `rm -rf`, and a large store takes
long enough to delete that unrelated writes land inside the window: the pnpm rung measured
delta **−937 MB** while deleting 1.77 GB. **Quote the run's `SUMMARY` pair, not the rung's
pair**, when a rung's delta disagrees with its apparent size.

### What the guard never sweeps

Every rung logs a `df` pair, and a rung that freed nothing logs `PURGED-NOGAIN` rather than
claiming a win. When the ladder stops short the log says `SHORT` with the honest number and the
alert names what is still hidden. The alert path reads the relay's answer and treats
`delivered: false` as a failure, see `references/reclaim-automation.md`.

Credential copies are the one class with no rung at all. A sweeper that deletes credentials can
delete the only copy of a live key, and a stale copy may hold a key the live file no longer
carries, so `.env.bak-*`, `.env.pre-update*` and `config.yaml.*` copies are pruned by hand, by
the rule in `references/hermes-stack-reclaim.md`, never by this job.

## The ceiling: what this container can actually hold

Free space has a hard maximum, and a target set above it is not an aspiration,
it is a bug, because the alert's clear condition and the ladder's stop condition
are the same number.

Compute it from the container, not from taste:

```bash
diskutil apfs list | grep -E 'Capacity (Ceiling|In Use|Not Allocated)|APFS Volume|Capacity Consumed'
tmutil listlocalsnapshots /            # local Time Machine snapshots, if any
```

Measured 2026-12-18 on this 107.5 GiB (115.44 GB) container:

| volume | consumed | reclaimable |
|---|---|---|
| System (sealed OS snapshot) | 12.7 GiB | none |
| Preboot | 10.1 GiB | none by hand; macOS reclaims it at the next OS install |
| Recovery | 1.4 GiB | none |
| VM (live swap) | 5.0 GiB | none |
| Data | 69.0 GiB | see below |
| **free** | **~9.2 GiB** | — |

The volumes sum to 98.2 GiB and the container reports 98.4 GiB in use; add the
9.1 GiB not allocated and it lands on 107.5 GiB. **When the numbers add up there
is no hidden consumer**, and this is the check to run before hunting one: if
`Capacity In Use By Volumes + Capacity Not Allocated = Capacity Ceiling`, the
space is accounted for and the search is over. A container with no local
snapshots and no Time Machine destination has no purgeable pool either, and the
wobble that pool would explain did not appear when it was measured, see "A dip is
real bytes or it is accounting" above.

**Neither Preboot nor VM holds a reclaimable slice.** Preboot's 10.8 GB is
Cryptexes and a staging tree that only the next OS install reclaims, and the VM
volume's 4.3 GB is four live swapfiles: `swapfile0`–`swapfile3`, one per GiB,
touched as memory pressure moves them. Trimming either by hand is not a thing the
OS supports, and both grow back. The two paths that do move the ceiling are the
ones no cleanup can take: a reboot releases the ~1.9 GiB of deleted-but-open files
and clears swap, and Chrome's code-sign clones are removable only with Chrome
closed for almost no gain. **Together they reach about 14 GiB, still short of 15,
so 15 GB cannot be reached on this machine without deleting live data.**

Inside Data the 69 GiB is: the user tree 41 (of which `~/.hermes` 17 and
`~/Library` 14), `/private/var` 8.0, `/Applications` 5.4, the data-side
`System/Library` 4.4, Homebrew `/opt` 2.8, `/Library` 2.3. Nearly all of it is
live: the update-managed agent tree, installed applications, Homebrew, the
CoreSpotlight index (written continuously, check it, do not assume it is
stale), Messages, Voice Memos, browser profiles, and the user's project trees.
**There is no remaining pool of several GiB of disposable cache.** The honest
ceiling here is ~9.2 GiB free; the guard's target was re-scoped from 15 to 8.

The only paths past that ceiling are the two no cleanup can take: a reboot
releases the ~1.9 GiB of deleted-but-open files, and Chrome's code-sign clones
are removable only with Chrome closed and free almost nothing anyway. Both
together reach ~14 GiB, still short of 15. Say that plainly rather than shaving
the number quietly.

## A target above the ceiling makes the alert permanently uncleaable

The alert clears only when free space is back over the target. Set the target
above what the machine can reach and the alert latches on forever, re-firing
every `NOTIFY_REPEAT_S`. Measured 2026-12-18: the guard had been suppressing
`reclaimed-short` at 1245s / 2312s / 3376s / 4562s past a 21600s repeat window,
and had delivered `Disk guard freed space, still short` twice, ~46 h apart, with
no path to clear, clearing needed 15 GiB and the container tops out at 9.2.
Dropping the target to 8 GiB cleared it on the next tick
(`ALERT-CLEARED reclaimed-short`).

The symptom to grep for is a run of `NOTIFY-SUPPRESSED` with no `ALERT-CLEARED`
anywhere after the `NOTIFY` that started it:

```bash
grep -E 'ALERT|NOTIFY' ~/.hermes/logs/disk-guard.log | tail -20
cat ~/.hermes/state/disk-guard.state     # alert_active non-empty and stuck
```

## A dip is real bytes or it is accounting: measure both series

A fall in `df` has two possible sources needing opposite responses: bytes actually
allocated, or a reading moving while the container's own accounting does not. Do
not pick a mechanism that fits the direction, sample both series and read the
share (`references/reclaim-automation.md` §8 carries the loop and the table).

If `Capacity In Use By Volumes` stays flat while `df` falls, the fall is
accounting. If it moves by the same amount, the bytes are real. Measured
2026-12-18 over 180 s: `df` fell 187 MiB and the container's in-use figure rose
the same 187 MiB, while the eleven WAL files the two gateways hold did not change
by a byte, so the dip was real, and WAL growth explained none of it. A plausible
mechanism with no measurement behind it is a story.

Name the writer with `ps` and a timestamped `find`, not `fs_usage`: `fs_usage`
printed nothing over 100 KB across 25 s of that fill, because the burst is over by
the time it runs.

## A panic trigger has to confirm before it acts

A ladder that purges caches is an actuator, and an actuator fired by one
instantaneous reading is fired by noise. The guard requires the low reading to
hold across two samples (`confirm_panic()`, `DISK_GUARD_PANIC_CONFIRM_S`, default
20 s); a dip that has recovered logs `PANIC-PHANTOM … ladder held` and nothing is
deleted. The wait is spent only when the first reading is already below the mark,
and `--dry-run` and `--force` short-circuit it.

Confirmation is the right fix **only because the two-series test showed the dip
was real bytes**, there was no purgeable pool to exclude, so a
"purgeable-excluding reading" would have fixed nothing. Run that test first; if
the container's in-use figure really does hold flat while `df` swings, exclude the
accounting instead. Keep the exit status on the raw reading: it is a report to
launchd, not an action.

## Check the dispatch before calling a model dead weight

A model that nothing in the *code* loads can still be the file the *config*
dispatches to. Measured 2026-12-18: a 547 MB whisper model was deleted as dead
weight after tracing the STT code path to faster-whisper, but `config.yaml` had
`stt.provider: metal` pointing at a wrapper whose `MODEL=` was that exact path,
and the file came back over the network twelve minutes later. The check order is
the dispatch config, then that provider's command or module, then `lsof`. The
The guard now refuses `$HH/models` in `protected()`. The full protected set is `$HH/cache/pruned` (the dropped tool results a session's rolling context ledger names as `get it back: <key>`, so a swept archive would break a promise already made to the model), `$HH/installs`, `$HH/backups`, `state.db*`, `.env` and `config.yaml`. `protected()` is consulted at the rung dispatch, so a rung aimed at one of them logs `REFUSED ... protected path` and deletes nothing. Verified 2026-12-25: the guard ran its full ladder, returned 47 MB and logged `SHORT` at 6.21 GiB against an 8 GiB target, and every `$PRUNED` candidate was refused.

The same shape decides an interpreter. A python.org build's user site-packages
is a separate tree from that build's own `site-packages`, and `which python3`
plus the launchd plists are what say whether it is live; the service you happen
to be debugging is not the whole audience. Measured 2026-12-20: nothing live
imported from `~/Library/Python/3.14`, the interpreter's own `sys.path` did not
name it, and two named packages broke anyway, because `/usr/local/bin/python3`
was that interpreter and a launchd job ran it (stdlib-only, which is why nothing
looked broken).

### Where the bytes land, and why a run's output is not the cost

A process can be the pressure that moves the space without writing the bytes.
Measured 2026-12-18: a `whisper-cli` run on 120 s of audio (734 MB peak RSS) wrote
**1,691 bytes**, and its entire scratch directory held 12 KB, while free space
fell 5.37 GiB across the run and did not come back. Per-volume accounting named
the landing places: the **VM volume grew 2.15 GB** (two new 1 GB swapfiles,
created 17:28:49 and 17:29:06, both still there an hour later) and the **Data
volume grew 2.93 GB** (Apple Intelligence bundle caches, Spotlight embedding and
index stores, Biome, Keychain, `agy` rewriting itself, and four Hermes profile
`state.db` files). Neither came back.

**Probe the swap path correctly.** On this build `/private/var/vm` holds only
`sleepimage`; the swapfiles are at `/System/Volumes/VM`. A probe that lists
`/private/var/vm/swapfile*` finds nothing and reports a false zero, the same "a
check run in the wrong place is a false verdict" failure as running a TCC-granted
binary from the wrong session.

Causality is not established by one run. The identical command ran repeatedly for
85 minutes earlier the same evening (15:50–17:15, a `-mc` sweep) and created **no**
swapfile; swapfile3 was four days old. Then two appeared inside a single run. The
coherent reading is memory pressure tipping a threshold that the earlier runs had
headroom above, the compressor was already holding 397,733 pages, which is a
mechanism, not a measurement. What *is* measured is that the run's output accounts
for none of the space and the machine's response to the load accounts for all of
it. State it that way.

## The guard's "deleted-but-open" figure is a floor, not a total

`deleted_open_stats()` runs `lsof +L1` **without root** and counts only entries
over 1 MiB, so root-owned holders are invisible to it and the sub-megabyte tail
is excluded, the `HIDDEN` line understates the real figure. Measured
2026-12-18: the guard logged a steady `1475 MB, largest 25 MB held by
Siri\x20A` while `sudo lsof +L1` showed **1.9 GiB across 938–984 files**, and
rising. The largest single file really was 25 MB; the rest is a long tail held
by Apple daemons (`modelmanagerd`, `linkd` rebuilding its LaunchServices store,
`chronod`, `Wallpaper`, Siri), LaunchServices csstore generations and
`DocumentRevisions` chunks. It fluctuates rather than draining, and only a
reboot or killing a specific daemon returns it.

## A live database is checkpointed, never vacuumed

The gateway holds connections to `~/.hermes/state.db` and to every profile's own
`state.db` while agents write. `PRAGMA wal_checkpoint(TRUNCATE)` is safe on a live store
and returns the write-ahead log to the filesystem. `VACUUM` is not: it needs an exclusive
lock and rewrites the whole file, so it blocks writers and can fail them outright.
Measured 2026-12-21: vacuuming the live `state.db` during a workstream's turn made session
storage unavailable and killed that turn (`No reply: session storage was busy`); the vacuum
returned about 100 MB and cost the work. Checkpoint a live store; vacuum one nothing is
using, or not at all.

Checkpoint every store, not just the main one. The same run returned 86 MB across seven
stores (64 MB of it the main store's log) with no row touched, measured as a `df` pair,
9.8 to 9.9 GiB free. This is a free rung and it belongs in the ladder ahead of anything
that deletes data, because it never does.

## A service's own log is the space no sweep can reach

A launchd service's `StandardOutPath` is opened once, at process start. Replace
that path (a fresh file created at the same name) and the service keeps writing
to the orphaned inode, while every path-based sweep — the guard's `truncate_log`
and the `truncate-hermes-logs.sh` cron — truncates a file nobody writes. The
orphan is invisible to `du`, to a directory listing, and to any size gate on the
path. Measured 2026-12-24: the TencentDB gateway's log path was recreated on
2026-12-19 and its node held the old inode, which reached **563 MB in five days**
(about 113 MB a day) while the live path sat at 1.9 MB. Only closing the fd
returns the blocks, so the service is restarted: `launchctl kickstart -k
gui/$UID/<label>` freed it in one call.

The same restart releases everything else a long-lived service is holding open
after deletion, and that can dwarf the log. Measured the same day: restarting
the headless browser (camofox) returned **2.3 GB** (a `df` pair, 7.88 -> 10.14
GiB free) of deleted profile files its process tree had accumulated, none of it
in any listing and only 30 MB of it the log. **A service restart is the largest
reclaim on this machine and it costs no data.**

Two traps in measuring it:

- **`lsof -p <pid>` is not a filter.** When the pid cannot be matched, lsof
  silently lists the whole machine: a first cut of the guard rung read 734 MB
  for a service holding none. Filter the full `lsof +L1` by pid instead.
- **The holder is the process tree, not one pid.** The launchd pid is a shell
  wrapper; the writers are its children, and the browser's profile files are
  held by its helper processes. Expand to the tree before summing, and dedup by
  inode — one dead file on two descriptors is one file.

`disk-guard.sh` carries this as rung `restart_orphan_log_holders`: for the two
services whose stdout is a large always-open file
(`com.hermes.tencentdb-gateway`, `com.hermes.camofox`), a held total over
`DISK_GUARD_ORPHAN_HELD_MB` (512) is released by a kickstart, with a
`DISK_GUARD_ORPHAN_RESTART_S` (6 h) floor so a producer that refills is not
bounced every tick.

## The session store's real bloat is its search index

`state.db` grows without bound and most of it is not conversation. On the legacy
inline FTS5 layout the two search indexes each keep a private copy of the
message text, and the trigram index also covers tool output. Measured
2026-12-24 on a 1.7 GB store, 89,348 messages: `messages` 579 MB but
`messages_fts_trigram_data` 575 MB, `messages_fts_trigram_content` 195 MB,
`messages_fts_content` 195 MB and `messages_fts_data` 86 MB, about **1.5 GB of
index over 0.58 GB of messages**. `hermes sessions optimize-storage` rebuilds
them in the compact v23 external-content layout with tool rows dropped from the
trigram index; after it the index measured 106 + 78 MB. No message changes.

- It refuses while any Hermes process holds `state.db`. `--force` runs it paced
  under a live gateway (it kept the turn responsive here) and is the right call
  when stopping every writer is not possible; it is resumable and Ctrl-C safe.
- It needs free space about equal to the current file (the new index is built
  before the old is torn down, and VACUUM writes a second copy). `--no-vacuum`
  needs about 30% but returns nothing to the filesystem.
- **Under a live holder the final VACUUM is skipped**, so the file grew
  1,704 -> 1,871 MB with the freed pages on the freelist (measured: 259,417 free
  pages, 1,013 MB). SQLite reuses those pages, so the store stops growing, but
  the space is not returned until `hermes sessions optimize` runs with every
  writer stopped. Say that plainly instead of reporting the file as shrunk.
- `sessions.auto_prune` decides whether anything ever prunes. Off here, so the
  store only grows; the upstream default is on at 90 days.

## After the index: the carried duplicates compaction leaves behind

`messages` keeps a soft-archive copy of every carried row: a compaction re-inserts
the whole carried transcript as fresh rows (`compacted=1`) and flags the old ones
`active=0, compacted=0`. A row that is byte-identical to a visible twin (every
payload column, same role and timestamp, same `message_uid` in the same session)
is a superseded copy and is dead. A row whose content differs from the twin holds
the original and stays; a row with no visible twin is a rewound turn and stays.

`~/.hermes/scripts/disk/prune-state-db.py` does the prune (dry run by default,
`--apply` to write). It recomputes the dead set inside one `BEGIN IMMEDIATE`,
skips every id a surviving `state_meta` value mentions (admission results keep
`persisted_turn` row ids, receipts keep request rows), repoints
`tool_attempts.request_row` and `message_rare_rows.id` to the twin, archives the
deleted rows to `~/.hermes/backups/state-db-prune-<date>/dead-message-rows.jsonl.gz`,
and prints counts before/after. `hermes sessions prune --max-messages 0 --yes`
clears ended empty shells first. Measured 2026-12-31: 26,406 rows and 840 orphan
`gateway.local_policy.v1:*` receipts deleted, 214 MB left on the freelist, then
`reclaim-state-db.sh` took the file 1.06 GiB -> 828 MiB.

What stays, and why: active and compacted transcripts, the reasoning columns
(replay reads `reasoning`, `reasoning_content` and `reasoning_details` back into
the assistant message, so clearing one changes what is sent), the trigram index,
`worker_receipts` (idempotency for live worker executions). After the prune the
largest slice left is assistant reasoning text, ~260 MB of 828 MB; dropping it
for ended sessions is Chris's call, not a cleanup.

Checks that prove the prune: `PRAGMA quick_check`, then
`INSERT INTO messages_fts(messages_fts, rank) VALUES('integrity-check', 1)` and the
same on `messages_fts_trigram` (both pass in ~5-12 s), plus counts of `messages`,
`active=1` rows and the live session's own rows unchanged. Run the script on a
`.backup` copy first; the rehearsal is what catches a column the archive cannot
serialize (`display_identity` is a BLOB).

## Where the depth lives

- `references/reclaim-automation.md` the guard's design and the evidence under it: which
  free-space number is real on APFS, what each location costs to rebuild, rung 0, and how a
  background job alerts a phone without spamming.
- `references/macos-os-update-space.md` the `softwareupdate` and installer
  specifics: the 2.2x rule, the daemon traps, the silent-success trap, how to
  read the gate from `softwareupdated`, and what is never freeable.
- `references/reclaim-inventory.md` the inventory in payoff order with the
  measured sizes, the safe-execution notes, and the never-delete list with the
  reason attached to each entry so it can be adapted rather than memorized.
- `references/measurement-traps.md` the traps that make a reclaim report
  wrong: TCC, iCloud and dataless files, APFS clones and firmlinks, snapshots,
  a git directory that looks guilty and is not, and a running daemon's
  container.
- `references/hermes-stack-reclaim.md` the Hermes-side targets: what regrows
  under `~/.hermes`, the secrets-bearing backup pile, and the `disk-guard`
  backstop.
