# Reclaiming space for a Hermes stack update

The agent stack is usually the sleeper in a space sweep, not the browser. This is
the Hermes-side half of `update-storage-reclaim`; the classes and the `df`-pair
discipline are the same as the macOS side.

## What the stack weighs, and what regrows

Measured here; re-measure before acting, because versions move.

- `~/.hermes` total **17 GB**, `~/Library` **16 GB**, `~/.local` 3.8 GB.
- `~/.hermes/cache` 2.5 GB: prunes itself, but the scratch subdirectory
  (24-hour retention) and the pruned-output store are the bulk.
- `~/.hermes/installs` 3.6 GB: interpreter environments. **Check
  `.leases`**: if a lease was touched today it is live, so leave it alone.
  Two generations can sit side by side with **conflicting mtimes** (a real case:
  `af0d65123bd3787d`, 750 MB, created Nov 24 but with content written 20 minutes
  before the check, against `53cd25ebe1881a7b`, 443 MB, created Dec 27 and
  untouched since), and `tools/facts.json` lists *both* in the `owners` array of
  the same live artifacts, alongside generations already deleted. Neither reads as
  dead, and directory mtime is not a death test. `installs` is in `protected()`
  besides, so withdraw such an item rather than re-aiming it at the other
  generation.
- `~/.hermes/hermes-agent/node_modules` 1.2 GB: **dev-only** deps. Confirm
  `lsof | grep -c node_modules` is 0 first, and restore with `pnpm install`.
- `~/.hermes/hermes-agent/apps/desktop/{build,release}` **658 MB** of Electron
  build artifacts. A rebuild restores them, so they are fair game for an update
  that needs headroom.
- `~/.hermes/hermes-agent/apps/desktop/dist-webapp` the webapp bundle, **985 MB
  on 2026-12-15**, deleted by the update itself when it ran out of room. It
  regenerates on demand.
- `~/.hermes/tools/chromium-<n>` 330 MB: Playwright Chromium for
  `agent-browser`. Re-downloads on demand, but check that browser tools do not
  resolve to it first.
- `~/.hermes/embedding-server` a local FastAPI embed-server venv, ~845 MB.
  **Check whether anything is wired to it before keeping it.** All three
  TencentDB gateways (`~/.memory-tencentdb/*/tdai-gateway.yaml`) were configured
  `provider: openrouter` with a hosted embedding model, no process was
  listening, and no config referenced the local server. Deleting its `lib/` and
  `bin/` while keeping `server.py` and `pyvenv.cfg` as the rebuild recipe freed
  845 MB with zero loss. Search for `embedding-server` across
  `~/.hermes/{scripts,skills,cron}` and the gateway yamls before deciding.
- `~/.npm/_npx` (~122 MB), `~/.npm/_cacache`, `~/.local/share/uv`,
  `~/Library/Caches/Homebrew`, `~/.hermes/profiles/*/logs`, old
  `~/.hermes/state-snapshots/`.

## The secrets-bearing backup pile

`~/.hermes/config.yaml.pre-*`, `.bak-*`, `.env.bak-*` and the same under
`~/.hermes/profiles/*/` accumulate on every update. Keep the **two newest** of each
family and delete the rest; this is a security improvement as much as a space one.
Same for `~/Library/LaunchAgents/*.plist.bak-*`.

The space argument is nearly nothing; the exposure argument is the whole thing.
Measured 2026-12-16: 90 candidates across eleven families, 66 deleted, **1.08 MB**
recovered. A pile like that is not bloat, it is a set of credential files sitting in
the home directory, some of them three months old, each one a copy of a live secret
that no rotation reaches.

Keep one more than the rule says when a copy holds a key the live file dropped.
The two newest of a family can both be missing a credential the live file no longer
carries, and then the simple rule deletes its last copy. Measured the same day: the
newest `.env` copies had dropped `HERMES_DASHBOARD_BASIC_AUTH_USERNAME` and
`..._PASSWORD`, which only an older copy still held, and the ttrpg profile's newest
copies had dropped `TELEGRAM_BOT_TOKEN`. So the rule is: the two newest, plus the
newest copy carrying a key name the live file lacks. Keep that copy, name it in the
report, and let a human decide when to retire it.

**Never prune a family whose live file is missing.** Then a copy may be the only copy,
and the family is left alone with that reason in the log.

**Never echo a secret** while doing this, not a token, not a password, not even to
compare two copies. Compare `sha256`. To find the dropped-key case without reading a
value, compare the *key names* on the left of `=` (or the keys before `:` in a YAML
copy) against the live file's names; that answers the question with no value in play.
An audit manifest of path, size, mtime and hash is enough to review a deletion
afterwards, and carries nothing worth leaking. The mechanical form of all of it is
`~/.hermes/bin/prune-credential-backups`: a dry run by default, `--apply` to delete,
and one manifest written per applying run and none for a dry run. `--only PATH` scopes
a run to one family (a directory, or a live file such as `~/.hermes/.env`), `--quiet`
prints the one summary line, and `--no-manifest` suppresses the manifest for a caller
that runs on a schedule and keeps its own record of the line.

**A pile like this should not exist.** The fleet rule is that a backup taken for a
specific event is deleted by the step that confirms the event succeeded, these were
event-scoped copies (`.pre-update`, `.bak-trafilatura-move`, `.bak-w7-fleet`) whose
events were long confirmed. Fix the producer and the sweep becomes rare instead of
routine, which is the point: a credential copy on a schedule is a credential copy
nobody has read.

**The producers, as of 2026-12-20.** Both of ours prune their own family the moment
the write is done: `~/.hermes/bin/set-key` right after the write, and
`~/.hermes/bin/key-form` after the live check, each calling `prune-credential-backups
--apply --quiet --no-manifest --only ~/.hermes/.env`. Neither carries its own copy of
the retention order. The writer we do not own (Hermes core mints a per-profile
`config.yaml` copy on a config write) cannot be reached, so `disk-guard.sh` runs the
same tool on the tick it already has, right after the spend check, and logs one
`COPIES` line carrying the counts. `--no-manifest` there on purpose: a manifest per
deleted copy would build the pile it exists to prevent, so the guard's line is the
record and an interactive run still writes the full manifest. Measured 2026-12-20: a
real tick logged `COPIES --apply kept 33, deleted 9, 150523 bytes`. A pruner that
cannot run logs `COPIES-CANNOT` with the reason and deletes nothing, so an unreadable
tree never reads as a clean one.

## The floor that forces a reclaim

On 2026-12-15 a `hermes update` ran the volume down to a **1.11 GiB low-water
mark**, and the sweep had to delete **985 MB of build staging** to get clear. That
is the real gate: an update plus a Desktop rebuild wants a few GiB of headroom,
and below ~2 GiB it starts consuming its own artifacts to finish. Target
**≥ 15 GiB free** before an update and the question never arises.

## `disk-guard` is the backstop, not the plan

`~/.hermes/scripts/disk/disk-guard.sh` measures free space, purges what it can, and
logs to `~/.hermes/logs/disk-guard.log`. Read the log to learn what the floor
looked like, then fix the producer rather than relying on the guard.

It runs in three gears on the existing 900 s launchd job. Every tick does
age-based housekeeping and rung 0, the orphaned-mount check and the
deleted-but-open report, the space no listing and no `du` can see. Below 15 GB
it takes only the rungs that cost nothing to rebuild. Below 5 GB it walks the
full Class A/B/C ladder and keeps walking until free space reaches the target
(default 15 GB), so it cannot stop at "barely over the trigger".

The alert path reads the Conduit relay's answer: `delivered: false` is a failure
line, and the macOS notification centre is the fallback. A critical alert is
sent `time-sensitive`, repeats at most every 6 h, and clears only once free
space is back over the target, an alert per tick is how thirty of them went
unnoticed. `--dry-run` lists every candidate with its size and deletes nothing;
`--force` runs the whole ladder for a proof.

Its existence is not permission to skip the first five rules of the parent
skill. Prefer: the producer cleans up after itself, then a lifetime on the
artifact, then an existing periodic job, a new timer for cleanup is the last
resort.

## Before an update, in order

1. `df -k /System/Volumes/Data` and write the number down.
2. Delete Class A and Class B from `reclaim-inventory.md` outright.
3. Climb into Class C as needed; only Class D gets a question.
4. Stop as soon as free space is above the target. Do not over-collect.
5. Run the update, then read the receipt at
   `~/.hermes/logs/update_receipts/latest.json` rather than trusting the exit
   code: `hermes-maintenance` owns that rule and the restart order.
