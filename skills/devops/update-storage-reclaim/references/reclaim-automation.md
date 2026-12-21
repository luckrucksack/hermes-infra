# Reclaim automation — the disk guard's design, and why

Decision doc for `~/.hermes/scripts/disk-guard.sh`, written 2026-12-16 after the guard was
found firing every 900 s with its ladder exhausted, logging 262 `PURGED ... delta +0 MB` lines
and 30 `NOTIFY ok Disk critically low` lines that nobody saw.

Every number here was measured on this machine on 2026-12-16. Sources are named at the end.

## 1. Which free-space number is the real one

Four instruments, read at the same instant:

| instrument | reads | avail |
| --- | --- | --- |
| `df -k /System/Volumes/Data` | 1K blocks | 11,100,340 KB = 10.59 GiB |
| `diskutil info /System/Volumes/Data` | bytes | Container Free Space 11,363,520,512 B = 10.58 GiB |
| `df -k /` (sealed System volume) | 1K blocks | 11,099,308 KB = 10.59 GiB |
| `statvfs("/System/Volumes/Data")` | `f_frsize` units | `f_bfree == f_bavail` = 10.35 GiB (a minute later) |

What that says:

- **`df`'s Avail and `diskutil`'s Container Free Space agree** (11.37 GB vs 11.36 GB at the same
  instant; the residue is the seconds between the two calls). The disagreement people report
  between `df` and Finder is a units artefact — `df -H` prints 10^9 bytes as "G" — plus purgeable
  space that Finder counts as available. On this build `diskutil info` has no purgeable field at
  all, so there is no purgeable gap to chase.
- **Free space belongs to the container, not the volume.** `df /` and `df /System/Volumes/Data`
  report the same Avail because they are two volumes in one APFS container; only *used* differs
  (13.3 GB vs 69.7 GB). Watching either is equivalent for free space.
- **Never compute free as total − used.** Measured: container 107.51 GiB, Data volume used
  66.5 GiB, System volume used 12.7 GiB — arithmetic says 28 GiB free, the filesystem says 10.6.
  The difference is the other volumes (Preboot, VM, Recovery) and the OS snapshot.
- **`statvfs` traps.** `f_frsize` is 4096 on this volume, not 512: a probe that multiplies
  `f_bfree` by 512 reads the number eight times too small (measured: 1.32 GiB vs the true
  10.35 GiB). And `f_bfree == f_bavail`, so APFS has no reserved-block reserve — the "root keeps
  5%" arithmetic from UFS/ext4 does not apply.
- **No local Time Machine snapshots** (`tmutil listlocalsnapshots /` → 0 today). The System
  volume is read-only, sealed, and mounted from an `com.apple.os.update-…` snapshot: it is not a
  reclaim target and cannot be written to at all.

**Decision:** gate on `f_bavail` of `/System/Volumes/Data` — what `df -k` prints as Avail. Rejected:
`total − used` (ignores the container's other volumes), purgeable-space tooling (nothing to gain on
this build), and `diskutil`-only accounting (no advantage over `df`, and `df` is already the
instrument every other script here uses).

## 2. What is safe to reclaim, ordered by what it costs to rebuild

The axis that matters is not size, it is cost. A 700 MB cache that refills itself is cheaper than
a 70 MB directory a person will have to re-create.

**Free to reclaim — nothing to rebuild:**

- an orphaned mount (backing file already gone; see §3)
- superseded snapshot trees, only when a verified archive exists beside them
- log truncation: keep the descriptor, keep the tail, drop the middle
- `$TMPDIR` residue from runs that were killed and can no longer clean up after themselves
- scratch entries older than three days

**A re-download, so only under real pressure:** pip/npm/pnpm caches, Homebrew's download cache,
cargo's crate cache, Electron's shared download cache, browser HTTP caches, torch and HuggingFace
model caches.

**Never:** the live session store, `.env`, `config.yaml`, `~/.hermes/installs`,
`~/.hermes/backups`, `~/.hermes/cache/pruned`, the newest snapshot, any snapshot without an
archive — and `~/Library/Caches/camoufox`, which is *named* a cache but is the running browser
bundle (2.4 GB). Names are not content.

**Measured, and the reason `du` never appears in a reclaim claim:** `~/.hermes/cache/uv` measured
0.65 GB by `du -sk`; `uv cache clean --force` on it returned **+56 MB** by `df`. uv hardlinks
cached entries into the environments that used them, so most of the apparent size was never
exclusive to the cache. Same shape as the Chrome code-sign clones: 67 GB by `du`, 0.55 MiB
returned per clone.

**Rejected:** emptying the Trash (that is his data, and it was empty anyway); `/Library/Logs`
(11 MB, Apple rotates it); `~/Library/Application Support/CrashReporter` (0.08 MB); a blanket
`~/Library/Caches/*` sweep — that is how an installer's working directory and a running app's
state get eaten.

- **Component version stores are the best value in the browser caches.** Chromium's
  `CertificateRevocation/` keeps one directory per downloaded CRLSet version: Brave measured 578 MB
  across 63 versions, Chrome 27.7 MB across 3. Keeping the newest and deleting the rest returned
  569 MB and 18 MB respectively in one run, and the newest directory stays, so revocation checking
  keeps working and nothing is re-downloaded. The CRX caches returned 51 + 9 MB (Brave) and
  42 + 176 MB (Chrome).
- **Two Apple stores look reclaimable and are not.** `~/Library/Biome/streams` (165 MB) and
  `~/Library/DuetExpertCenter/streams` (143 MB) hold on-device behavioural event stores — Siri's
  proactive context, the notification-ranking experts — as numbered blobs. They are re-accumulated
  only by watching usage again, so deleting them is a slow invisible loss rather than a rebuild.
- **A clone is not a deletion.** The 84.4 MB `PFSceneGeographyData.index` deleted for real and
  returned 0 MB, because the blocks were shared; the run logged `PURGED-NOGAIN … apparent was
  84.4 MB`. The media analysis cache beside it returned 134 MB of 323 MB apparent, same reason.

## 3. Rung 0 — the space no directory listing shows

Checked before anything is deleted, every tick.

**Orphaned mounts.** Measured live 2026-12-16: `~/.hermes/cache/scratch/conduit-desktop/Conduit-mac.dmg`
was deleted by the scratch prune while still attached as `/dev/disk4`. An orphaned
`diskimages-helper` (reparented to launchd, ppid 1) held 293,341,279 bytes open. It appears in no
directory listing, `du` cannot see it, and deleting anything cannot free it — the kernel holds the
blocks until the image is detached. `diskutil eject /dev/disk4` returned **+281 MB**
(`df` pair 11,392,308 → 11,680,688 KB, helper gone). The old ladder had no rung that could see
this at all.

**Deleted but still open.** 1,528 MB at that instant: largest 25 MB held by `Siri`, the bulk of the
rest `linkd` rebuilding its LaunchServices store. Reported, never killed — the holder is not ours
to kill, and it is the honest answer to "why is the disk still full".

**Decision:** report both every tick; eject only an image under our own home whose backing file is
gone. Rejected: `lsof`-driven killing (someone else's processes), and ejecting any image whose
backing file still exists (that is a deliberate mount).

## 4. How a background job alerts a phone without spamming

The failure this fixes: the guard called `client.send_now()` and threw the answer away, so it
logged `NOTIFY ok` while the relay's actual verdict — `{"accepted": true, "delivered": true}`,
reproduced independently — was never read. Thirty alerts, none seen.

Rules adopted from Alertmanager's model (grouping, inhibition, `repeat_interval`, dedup by
fingerprint):

- one notification per condition per tick, never one per rung — the critical message carries what
  was freed, so a sweep cannot produce two pushes;
- the severe condition inhibits the lesser one (critical suppresses "reclaimed, still short");
- `repeat_interval`: an alert that is still true re-sends at most every 6 h;
- a *failed* send retries on the next tick rather than waiting out the repeat window — a notifier
  that failed must keep trying, loudly;
- the alert clears only once free space is back over the recovery mark (`DISK_GUARD_RECOVER_GB`,
  default 8 GB), which is deliberately *not* the walk target. Tied to the target, a target the
  machine cannot hold makes the alert un-clearable, and it re-fires every 6 h forever — that
  coupling is the only reason the walk target ever looked stuck at 8;
- `level: time-sensitive` on the critical alert — the Conduit relay maps it to the iOS interruption
  level, so a Focus mode does not swallow it (relay 0.20+; an older relay ignores the field);
- `delivered: false` is a failure line in the log, and the macOS notification centre is the
  fallback path when the relay refuses.

**Decision:** two identities (`critical`, `reclaimed-short`), one plain-text state file at
`~/.hermes/state/disk-guard.state`, and every message carrying `df`-measured text.
Rejected: a separate notifier process (the guard already runs every 15 min); an email or webhook
path (new credentials for no gain); pushing on every tick (that is what made 30 alerts meaningless).

## 5. Trigger, escalation, target

- **Below 15 GB** — the light pass: the free-to-reclaim rungs only.
- **Below 5 GB** — the full ladder: Class A, Class B, Class C, walking rungs until free space
  reaches the target (default **8 GB**, `DISK_GUARD_TARGET_GB`) or the ladder is genuinely
  exhausted. The low reading must hold across two samples (`DISK_GUARD_PANIC_CONFIRM_S`,
  default 20 s) before the ladder runs — see §8.

  The 15 GB standing order is *not* the walk target, and this is the one number in the guard
  that was changed away from it. The original justification was wrong: a "~9.2 GB ceiling"
  computed from the container's fixed volumes, which counted only caches. A pass has since
  reached 12.37 GiB free from 2.48 GiB (2026-12-20). The reason that survives is measured in §10:
  the machine holds 8.5 to 10 GiB with the fleet up, so a walk target of 15 is a target it is
  always below, and the full ladder would run on every tick. 15 stays as `THRESHOLD_GB`, the
  light-pass trigger, where an unreachable number costs nothing. Raising the walk target is the
  user's call, and the alert's clear mark no longer blocks it. Note the units: every figure the
  guard prints is binary (GiB, 1024 MB), while the order and the OS gates speak decimal GB, which
  is about 7% larger.

Why the split: cleaning a cache at 11 GB free buys room with a re-download that was not needed.
Why a target rather than a trigger: the old design stopped the moment it was barely over the
trigger, which is how the disk sat at 3–5 GB for hours while the guard fired every 15 minutes and
freed just enough to fire again.

`--force` runs the whole ladder regardless (proof runs); `--dry-run` lists every candidate with its
size and deletes nothing.

## 6. Naming what ate it

A guard that reports "it is gone again" has answered nothing. Measured 2026-12-15: free space sat
between 3.17 and 4.59 GB through the evening, and between the 23:41 tick (4.02 GB) and the 23:56
tick (11.50 GB) about 7.5 GB came back — with no line in the log saying what had taken it or what
released it. That episode turned out to be this project's own manual cleanup of 341 leaked pytest
temp trees, which is the point: the log could not tell you, so the question stayed open until
someone read the session history.

So the guard remembers the free-space reading from the end of the previous tick, and when the next
tick sees a fall of `DISK_GUARD_DROP_REPORT_MB` (default 500 MB) or more it writes a `DROP` line and
then walks `$HOME -xdev` for files over 200 MB touched in the last 20 minutes, naming the top five by
size:

```
2026-12-16T01:15:32Z  DROP    free space fell 2048 MB since the previous tick    free now 10.61 GB
2026-12-16T01:16:03Z  GROWTH  1071.0 MB  ~/.hermes/state.db
2026-12-16T01:16:03Z  GROWTH   513.8 MB  ~/Library/Metadata/CoreSpotlight/SpotlightKnowledge/index.V2/KG/kg
2026-12-16T01:16:03Z  GROWTH   272.1 MB  ~/.local/bin/agy
2026-12-16T01:16:03Z  GROWTH-PROBE  walked ~ in 31s, files over 200 MB touched in the last 20 minutes
```

Three design points, each from a measurement:

- **Gated on a real fall, never every tick.** The walk costs 30-31 s on this machine (two runs), so
  it is affordable once an episode and absurd every 900 s.
- **It names files, not deltas.** The first real run named `state.db` (1,071 MB), the Spotlight
  knowledge index (514 MB) and `~/.local/bin/agy` (272 MB, a self-updating binary that rewrites
  itself whole) — three different kinds of grower, each with a different answer to "can this be
  stopped".
- **It runs before the ladder, not after.** The question is what took the space, and by the time the
  ladder has reclaimed, the answer is contaminated by the reclaim.

## 7. What the guard cannot fix, said out loud

- The session store grows on its own: `~/.hermes/state.db` measured 1,055 MB with a 54 MB WAL, and
  it was the largest writer on the volume during the measurement window. It is data, not residue.
- Apple Intelligence writes its own bundles under `~/Library/Caches/com.apple.intelligenceflowd`
  (~46 MB bundles). Apple's to manage, not ours.
- Deleted-but-open files held by Apple daemons (1.5 GB at last measurement) are freed only when
  the holder exits.
- When the ladder stops short, the log says `SHORT` with the honest number and the alert names
  what is still hidden. There is no green line over a nearly-full disk.

## 8. A dip is real or it is accounting — the 2026-12-18 measurement

A fall in `df` has two sources needing opposite responses. Sample both series:

```bash
for i in $(seq 1 19); do
    date -u +%H:%M:%S
    df -k / | awk 'NR==2{print "df_avail_kb="$4}'
    diskutil apfs list disk3 | awk '/Capacity In Use By Volumes/{print "container_inuse_b="$6}'
    cat "$HOME"/.hermes/state.db-wal "$HOME"/.hermes/profiles/*/state.db-wal 2>/dev/null | wc -c
    sleep 10
done
```

Nineteen samples over 180 s, three series side by side:

| sample | df avail KB | container in-use B | WAL bytes (11 files) |
| --- | --- | --- | --- |
| 00:57:48 | 8,048,696 | 107,197,976,576 | 94,570,832 |
| 00:59:26 | 8,047,748 | 107,199,082,496 | 94,570,832 |
| 00:59:37 | 8,042,832 | 107,203,956,736 | 94,570,832 |
| 00:59:47 | 7,917,248 | 107,332,567,040 | 94,570,832 |
| 01:00:52 | 7,857,504 | 107,393,785,856 | 94,570,832 |
| 01:01:03 | 7,857,152 | 107,394,105,344 | 94,570,832 |

- **`df` fell 191,544 KB (187 MiB).**
- **Container in-use rose 196,128,768 B (187 MiB).** The two series track each other, so the
  bytes are real allocation, not a reading artefact. If the in-use figure had held flat, the
  fall would have been accounting.
- **The WAL total did not change by one byte across all nineteen samples** (94,570,832 B, 11
  files: `state.db-wal` plus one per profile plus the TencentDB `vectors.db-wal`). SQLite WAL
  growth is not a disk-space story on this machine — the WALs sit in the tens of megabytes and
  hold steady. Blaming them was wrong, and so was calling the dip phantom: the mechanism was
  wrong in both directions at once.

### Naming the writer

`fs_usage` is the wrong first instrument — nothing over 100 KB across 25 s of a 187 MiB fill,
because the burst is over before it runs. `ps` plus a timestamped `find` is what names the
process:

```bash
ps -eo pid,ppid,etime,rss,command | grep -Ei 'whisper|pip|brew|npm' | grep -v grep
sudo find /System/Volumes/Data -xdev -type f -newermt '-8 minutes' -size +1M 2>/dev/null \
  | while read -r f; do printf '%s  %s\n' "$(stat -f '%z %Sm' -t '%H:%M:%S' "$f")" "$f"; done | sort -rn | head -30
```

That pair found, on this machine: `whisper-cli -m
~/.hermes/models/whisper/ggml-large-v3-turbo-q5_0.bin -f note120.wav` running back-to-back over
several wav files at 730 MB RSS (a Hermes agent turn), and a pip install into
`~/.hermes/tools/python-3.14.9+20261021-darwin-arm64/`. Both ours.

### Confirmation, not a purgeable-excluding reading

The trigger hardening follows from the measurement: the dip was real, so there was no purgeable
pool to exclude and a "stable figure" would have fixed nothing. `confirm_panic()` in
`disk-guard.sh` requires the reading to hold across `DISK_GUARD_PANIC_CONFIRM_S` (default 20 s)
and logs `PANIC-PHANTOM … ladder held` when it recovers. Verified against five cases: not low (no
sleep, rc 1), low and holding (rc 0, confirmed), low then recovered (rc 1, `PANIC-PHANTOM`),
`--dry-run` (no sleep, no action), `--force --dry-run` (no sleep, 2 s wall). The `exit 1` at the
foot of the script stays on the raw `at_panic` reading — it is a report to launchd, not an
action, and exiting 0 over a genuinely low disk is the silent-wrongness failure the script
exists to prevent.

### A model file's dispatch beats its code path

`~/.hermes/models/whisper/ggml-large-v3-turbo-q5_0.bin` (547 MB) was deleted as dead weight after
tracing the STT implementation to faster-whisper. But `~/.hermes/config.yaml` carried
`stt.provider: metal` with `stt.providers.metal.command: ~/.hermes/bin/hermes-voice-stt`, and that
wrapper's `MODEL=` is exactly the deleted path — it refuses to run without it and prints the
`curl` line to fetch it. The file came back at 574,041,195 bytes twelve minutes later (deleted
00:26Z, re-created 00:37:59Z). The reclaim cost a 547 MB download and bought nothing.

Check order for a model file: the **dispatch** config, then that provider's command or module,
then `lsof`. Reading the implementation path alone finds the model the code *can* load, not the
one the machine *does* load. The guard now refuses `$HH/models` in `protected()`.

## 9. Does a run's cost come back when the process exits? 2026-12-18

Book Editor's question: do the bytes return when `whisper-cli` exits, or where did
they land? Answer: **they do not return, and they landed in the VM volume and the
Data volume, not in the run's output.**

The controlled run: `whisper-cli -m ~/.hermes/models/whisper/ggml-large-v3-turbo-q5_0.bin
-f note120.wav -l en -t 8 -nt --prompt … -mc 192 -otxt -of probe`, on 120.0 s of
audio, the same command the live `stt.providers.metal.command` wrapper issues.

| leg | time (UTC) | df avail KB | container in-use B | VM GB | swapfiles |
| --- | --- | --- | --- | --- | --- |
| before | 01:28:44 | 7,214,232 | 108,052,475,904 | 4.3 | 4 |
| peak (rss 734,544 KB) | 01:29:37 | 3,958,524 | 111,386,484,736 | — | — |
| exit 0 | 01:29:56 | 2,118,304 | 113,270,669,312 | — | — |
| exit + 60 s | 01:30:57 | 1,588,132 | 113,813,585,920 | 6.4 | 6 |
| exit + 2 min | 01:31:47 | 2,582,024 | — | — | — |

- **df fell 5,626,100 KB (5.37 GiB) and about 4.4 GiB of it stayed gone.** Roughly
  0.95 GiB returned by 01:31:47.
- **The run's output: 1,691 bytes.** Its scratch directory: 12 KB.
- **VM volume +2.15 GB**: `swapfile4` created 17:28:49 local (5 s into the run) and
  `swapfile5` at 17:29:06. `swapfile3` was dated Dec 13 — four days of nothing, and
  85 minutes of identical runs that evening (15:50–17:15) had created none.
- **Data volume +2.93 GB**: `mediaanalysisd` e5bundlecache bundle 172.7 MB,
  `intelligenceflowd` bundle 48.0 MB, Biome `App.Intents.IndexedEntity/Set.db`
  152.5 MB, Spotlight `embedding_store.db` 88.2 MB (a clone pair with its dotted
  twin), Spotlight `.store.db`/`store.db` 50.3 MB, Keychain `keychain-2.db`
  44.8 MB, `~/.local/bin/agy` 297.8 MB, `Photos.sqlite` 28.6 MB,
  `ids-query.db` 23.7 MB, and `state.db` for the music (250.7 MB),
  extremophilia-actual-play (40.1 MB), case-support (23.0 MB) and book-editor profiles.

**The swap path on this build is `/System/Volumes/VM`, not `/private/var/vm`.**
`/private/var/vm` contains only `sleepimage` (2 GiB); listing `swapfile*` there
returns nothing. A probe written against the wrong path reports a false zero, and
"no swapfiles" reads as "swap is not the cause".

**Ownable reclaim found in the same window:** `agy` self-updates by renaming its
previous binary to `agy.<epoch>.old` beside it. The Dec 15 generation was still
sitting there at 285,299,280 bytes; nothing held it open, and deleting it returned
**+272 MiB** (df pair 2,577,228 → 2,855,644 KB). Worth a rung or a periodic sweep —
but check the owner first, as ever.

## 10. A spent pool is not swept again — 2026-12-20

The failure: `at_panic()` (free < 5 GB, held across two samples) was the whole escalation rule.
It has no memory of what the last pass achieved, so it re-fires every tick and the ladder is
swept again. Measured 2026-12-20: **twelve full passes between 03:15Z and 06:07Z**, the last nine
returning 17–58 MB each and every one ending below the target, while free space sat at 2.4–3.9 GB.
Five of the six passes in the 04:50–06:07 stretch swept every Class A/B/C rung to win nothing. The
script's own header condemns exactly this ("stopping at the trigger is how a disk sits at 5 GB for
hours while the guard fires every 15 minutes and frees just enough to fire again"); the rule that
triggers the ladder was committing it.

**The rule now:** a pass that returned less than `DISK_GUARD_POOL_FLOOR_MB` (default 256 MB) did not
fail, it found the pool empty. It leaves a mark at the free-space level it ended on
(`pool_spent_kb` in the state file) and the ladder is held while free space sits at or above that
level less `DISK_GUARD_POOL_REFILL_MB` (default 512 MB). Falling past it means something new is
filling, so the ladder runs again. Leaving the panic band clears the mark outright, because the
pressure that emptied the pool has ended and the next low reading is a new episode.

Three constraints, each from a measurement:

- **Only a pass that walked every class can declare the pool empty.** A pass that stopped after
  Class B stopped because it reached the target, which means it found room and there may be more
  below. `LADDER_FULL` guards the mark.
- **`--force` neither skips nor marks.** The weekly maintenance pass runs `--force`; a look is not
  a state change, and a forced sweep that wins nothing must not latch the ladder shut.
- **A dry run never marks** — it deletes nothing, so its gain is zero by construction.

The floor sits between the treadmill passes (17–58 MB) and the passes doing real work the same
night (431, 623 and 1,001 MB). The refill margin sits above tick-to-tick drift (under 100 MB while
the pool was empty) and below a real fill (500 MB, 1.2 GB, 1.4 GB and 4.3 GB were measured on this
machine).

**Logged and said out loud:** `POOL-EMPTY` when a pass latches the ladder, `POOL-SPENT` and a
`SHORT` line that says the ladder was *held* (not that it ran) when the latch is hit, `POOL-RESTOCKED`
when free space leaves the panic band. The phone alert for a spent pool says the ladder is spent, so
the next move reads as the user's rather than as more reclaiming.

**Verified by execution, 2026-12-20:** pass 1 ran the full ladder, returned +41 MB, set the mark at
10.02 GB; pass 2 immediately after, same free level, logged `POOL-SPENT` and **no rung lines at
all**; a real launchd tick 2 s later logged `POOL-RESTOCKED` and cleared the mark because free space
(10.5 GB) is above the real 5 GB panic mark.

### What actually refills this disk

Directly relevant to any walk target above ~10 GiB. The 06:22 reclaim that morning reached
12.37 GiB, and **fourteen minutes later free space had fallen 3,612 MB to 8.84 GiB.** The guard's
own growth probe named the files: `~/.hermes/state.db` 1,334 MB, `~/.hermes/backups/pre-update-2026-12-19-221619.zip`
1,113 MB, `hermes-agent/.git/objects/pack/*.pack` 432 MB, `~/.local/bin/agy` 287 MB,
`profiles/music/state.db` 239 MB. That is 3.4 GB of the fleet's own live data, not caches, and no
rung can touch any of it. A target the machine reaches only to lose again inside a quarter hour is a
target the ladder would chase on every tick.

**The honest band with the fleet running: about 8.5 to 10 GiB free**, touching ~12.4 GiB
immediately after a reclaim. Higher readings exist (21.79 GiB on 2026-12-13) but only when
something large has left the machine. Unit trap: the guard prints binary GiB; the user's order and
the OS gates speak decimal GB, which is ~7% larger, so 15 GB is about 14 GiB.

## Sources

- eclecticlight.co, "Aren't snapshots purgeable?" (2026-08-24) and "Explainer: snapshots"
  (2021-07-31) — APFS snapshots, purgeable space, and why `df` and Finder disagree.
- cindori.com and mole.fit purgeable-space explainers — the Finder/`df` gap and what purgeable
  space actually is.
- Apple, "Free up storage space on Mac" — the locations Apple itself treats as safe to clear.
- prometheus.io Alertmanager documentation — grouping, inhibition, `repeat_interval`, dedup by
  fingerprint.
- Everything numeric above: measured on this machine 2026-12-16, in the session that wrote this
  file. The commands are `df`, `diskutil info`, `statvfs`, `tmutil listlocalsnapshots`,
  `hdiutil info`, `lsof +L1`, `du -sk`, `fs_usage`.
