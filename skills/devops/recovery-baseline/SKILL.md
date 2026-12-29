---
name: recovery-baseline
description: "Use when building or checking an off-machine backup copy."
version: 1.1.0
author: Hermes Agent
license: MIT
tags: [backup, recovery, restic, rclone, restore-drill, exclusions]
metadata:
  hermes:
    tags: [backup, recovery, restic, rclone, restore-drill, exclusions]
    related_skills: [update-storage-reclaim, complete-removal, code-doctrine]
---

# Recovery baseline: an off-machine copy that has been restored once

The runbook is `~/.hermes/runbooks/recovery-baseline.md`; the tools are
`~/.hermes/bin/recovery-{backup,status,drill}`. Read the runbook before changing
any of them. This skill holds only the lessons that are easy to re-learn the hard
way.

## When to Use

- Building, changing or auditing the machine's off-machine recovery copy.
- A backup run finished but the copy's contents or currency are in question.
- Deciding whether a tier can complete locally, or must be bounded.

## Verify an exclusion by counting what landed, never by reading the list

An exclude file is a claim about a copy; the snapshot is the evidence. After a
run, list the snapshot's top-level directories and grep for the paths that were
supposed to be left out. A list of 52 exclusions that match nothing looks
identical to a working one until you count.

Concretely: restic patterns match the **absolute** path, so every path in
`recovery-excludes.txt` must be spelled the way this machine spells it
(`/Users/chriscoon/...`). A `/home/chriscoon/` prefix matches nothing on macOS
and fails silently. Generic patterns (`**/node_modules`, `**/logs`) work
regardless and hide the breakage by dropping some of what was intended.

Count with:

    restic -r ~/.hermes/recovery-repo ls latest | awk -F/ '{print $5}' | sort | uniq -c | sort -rn

## Bound a local repository per tier, not by history

When each backup tier is a superset of the last, appending grows the local copy
without limit. Forget all but the newest snapshot per tier, then prune, before
mirroring: `forget --keep-last 1 --group-by tags --prune`. Grouping by tag is the
part that matters, because without it a small run evicts the large snapshot that
holds the irreplaceable data.

## Price a cadence against the transport, not the machine

A refresh interval is set by the upload path, not by how fast the local snapshot
is. Measure the second snapshot on top of the first, stage by stage, before
proposing any interval. On this machine a warm `critical` run was 240 seconds
wall, of which the local snapshot was 5 and the mirror 234, and the mirror paid a
fixed 37-second remote listing before its first byte whatever the size of the
change. That fixed cost is what a short interval multiplies: a run every 15
minutes would mirror for 6.4 hours a day against a client_id that throttled from
893 KiB/s to 2.5 KiB/s inside one run. The honest interval is the slowest one that
still beats the freshness limit the status tool enforces.

The check that decides whether to run is a different price from the run. A local
`restic snapshots --json --no-lock` took 0.5 seconds and touched no network, so a
refresh can ride a wake-up that already exists and cost it half a second until
the day it fires. Gate on snapshot age; do not run unconditionally on a tick.

## A floor above the space the machine has is an off switch

A pre-flight threshold has to be checked against the actual distribution of the
quantity it gates, not against the good day it was chosen on. A 9 GiB start floor
was set while free space happened to be 11 GiB; the machine then settled at
8.96 GiB, and the tier refused every run with `REFUSED ... below the 9 GiB start
floor` while a warm run's measured net cost was *negative* (8.962 GiB -> 8.994
GiB). A guard that never lets the thing run reads in the log exactly like a guard
that is working.

## restic: `--max-repack-size 0` means "do not repack"

Not "unlimited". A prune dry run with the default cap therefore reports
`to repack: 0 blobs` and proves nothing about the backlog; set an explicitly
large cap to see it. Related: a capped repack leaves the unreclaimed remainder as
unreferenced packs that still occupy the repository and still mirror to the
remote, so `unused size after prune` is a number to watch rather than a number to
trust as already handled.

## An exclusion is only safe if the tier that replaces it actually runs

A file list that drops something on purpose, pointing at another tier that
captures it properly, reads exactly like a working design. Here the critical tier
excluded the live session stores and named the state tier as their home; nothing
ran the state tier, so the off-machine copy held the configuration layer and the
project trees and none of the conversation history. Before trusting an exclusion
that names a replacement, prove the replacement has run at least once. The
half-torn remainder is worse than an obvious gap: nine `state.db-wal` files
landed in the snapshot with no `state.db` beside them, which reads as a captured
database and is not one.

## Stage on the disk the run is guarding, and check the floor first

A tier that materialises its input locally needs the start floor plus its own
staging, and it must check that sum before it stages rather than after: staging
2,229 MB and then being refused spends the space for nothing. When a tier needs
about 11 GiB on a machine whose honest ceiling is 9, the finding is that the tier
cannot run here, and the honest report says that instead of lowering the floor
until it fits. The fix is to stop staging, not to move the line.

## Prove an off-machine copy two ways

Reading the pack list is not proof. Read the bytes back
(`restic check --read-data`) and separately restore from the copy and start
something from it. The first catches corruption, the second catches a repository
that is intact and useless.

## A SQLite tier cannot stream its way out of staging, and `.dump` is the one form that can

`.backup` and `VACUUM INTO` both need a **seekable** destination. Measured
2026-12-25: `sqlite3 "file:$db?mode=ro" ".backup /dev/stdout"` fails with
`Error: cannot open "/dev/stdout"`, and a FIFO fails the same way because the
backup API writes pages at offsets. So a tier that stages a consistent database
copy has no stdout form, and "stop staging" is not available for it as a tweak.

The one streamable form is `.dump`: it runs inside a single transaction, needs no
seekable file, and pipes straight into `restic backup --stdin --stdin-filename
<name>`. Measured here: `machinery/state.db` streamed with the free-space pair
unchanged (7.56 -> 7.56 GiB), the dump ran about 1.1x the database on disk
(121 MB -> 140 MB, 940 MB -> 1026 MB), and restic stored it about 4.8x smaller
(710 KiB -> 147 KiB).

The same reasoning answers "stream it to the other host instead of staging here":
a consistent snapshot still needs a **seekable destination**, so `.backup` cannot
write into a pipe and the destination being remote does not change that. Two
honest forms exist for a cross-host move: stage on the source and push (costs the
source's free space for the size of the database, plus rsync's copy), or
`.dump | ssh dest 'sqlite3 dest.db'` (no staging, SQL text, slower). Measured
2026-12-28: six profile databases, 1.5 GiB, staged on a Mac already at 95% and
4.0 GiB free, which put it under disk-guard's PANIC mark for the length of the
transfer. On a machine near that mark, pick the second form.

That is a **design change, not a floor correction**, and the cost is the reason:
the artifact becomes SQL text, so the restore is `sqlite3 new.db < dump.sql`
rather than a file copy; one `--stdin` invocation is one snapshot, so N stores
become N snapshots and `forget --group-by tags` needs a per-store tag instead of
one tier tag; the stream is single-threaded text generation; and the restore path
must be drilled before it is trusted. Correcting the staging constant instead does
not rescue it: the real staging here measured **1.7 GiB** (not the 3 GiB the
constant assumes), so the tier still wants 9.7 GiB against a container ceiling near
9.5.

## Drive uploads through rclone's shared client_id

Set `--drive-upload-cutoff` **above** the restic pack size so each pack goes up as
one simple POST. A cutoff below it forces resumable uploads whose session POST
dies with `context deadline exceeded`. Measure the rate before promising a
finish time: ~0.5 MB/s up is the observed ceiling, so a 2 GiB mirror is over an
hour, and a long `sleep` costs nothing while a retry loop does.

## Point the producer at the consumer's vocabulary

The reliability page runs `recovery-status` and parses its stdout, so the tool
must emit the page's words (`ok`/`fail`), not its own (`current`/`stale`). Keep
the precise word in a second key rather than bending it, and read the collector's
code to learn the contract instead of trusting a path someone remembered.

## A probe carries the environment of whoever launched it

`recovery-status` must not read `RESTIC_REPOSITORY`, or a stray export in a shell
silently repoints it at the slow mirror and the reliability page times out into
`cannot check`. Read a tool-specific variable instead, and keep the probe's own
timeout inside the caller's budget.
