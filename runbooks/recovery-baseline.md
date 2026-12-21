# Recovery baseline runbook

Written 2026-12-20 by W102 (P1 of the ChatGPT-review projects). Owner: Chris.
One page, meant to be read on a phone while a replacement Mac is downloading.

## 1. The thirty-second version

The copy is a **restic** repository. restic writes it on this Mac first, and
`rclone` mirrors it to Google Drive, so a network failure never costs a snapshot:

    local repository  ~/.hermes/recovery-repo            (what restic writes)
    off-machine copy  gdrive:Hermes-recovery-restic      (the mirror of it)
    password          ~/.hermes/.restic-password          (on the Mac)
                      gdrive:Hermes-recovery-key/RESTIC-PASSWORD.txt  (off it)

restic is one static binary with no dependencies. To restore onto a bare Mac:

    brew install restic rclone
    rclone config          # re-add the "gdrive" remote, see §5 for the scopes
    export RESTIC_REPOSITORY=rclone:gdrive:Hermes-recovery-restic
    export RESTIC_PASSWORD_FILE=~/Downloads/RESTIC-PASSWORD.txt
    restic snapshots                     # what is in there
    restic restore latest --target ~/restore

Everything else in this document is detail behind those six lines.

## 2. What survives, and where it already lives

Three classes. The third is the one the backup exists for.

**Already off-machine in a git remote, nothing to restore by hand.** Every one of
these was verified clean and fully pushed on 2026-12-20:

    ~/ttrpg_gm            github.com/luckrucksack/ttrpg-gm
    ~/workspace/book-editor    github.com/luckrucksack/book-editor
    ~/workspace/dj-set-maker   github.com/luckrucksack/dj-set-maker
    ~/workspace/hermes-infra   github.com/luckrucksack/hermes-infra
    ~/CozyVTT             github.com/CheekyChinchilla/CozyVTT
    ~/hermes-webui        github.com/nesquena/hermes-webui
    ~/.hermes/hermes-agent     the Hermes install itself (upstream clone)
    ~/.hermes/skills-canonical the skills are also in the hermes-infra repo

**Rebuildable from a public source, no local input needed.** Nothing here is in the
backup, on purpose: `~/.hermes/installs`, `~/.hermes/tools`, `~/.hermes/node`,
`~/.hermes/models`, `~/.hermes/lsp`, `~/.hermes/venvs`, `~/.hermes/environments`,
`~/.hermes/camofox-browser`, `~/.hermes/searxng-src`, `~/.hermes/cache`, `~/.cache`,
`~/.local`, `~/.nvm`, `~/.cargo`, `~/Library/Application Support/FoundryClient`,
`~/workspace/dj-set-maker/models` (fetched at runtime, checksum-verified).
Each exclusion in `~/.hermes/recovery-excludes.txt` names where the thing still is.

**Irreplaceable, and only in this copy.** This is the list that matters:

    ~/ssdi_case                 the SSDI case file, evidence and deadlines
    ~/workspace/cratedoctor     git repo with NO remote - local history only
    ~/Coding                    git repo with NO remote
    ~/workspace/electrum-archive, ~/workspace/*.md notes
    ~/ttrpg_gm/campaigns        gitignored: the actual campaigns
    ~/ttrpg_gm/prep, adventures, notes, templates
    ~/CozyVTT, ~/ttrpg_gm       the git dirs themselves, for uncommitted state
    ~/.hermes/                  config.yaml, .env, fleet.yaml, SOUL.md,
                                fleet-rules.md, ARCHITECTURE.md, auth.json,
                                plans, runbooks, transcripts, memories, skills,
                                plugins, cron, scripts, bin, conduit, sessions,
                                secret-vault, profiles/* (per-profile config,
                                .env, memories, skills, cron)
    ~/.config                   rclone.conf, gh, gcloud, opencode, music
    ~/.gemini                   the Gemini desktop app's sign-in
    ~/.memory-tencentdb         the long-term memory store (minus node_modules)
    ~/Library/LaunchAgents      every scheduled job on the machine
    ~/Library/Application Support/FoundryVTT/Config, .../Hermes
    ~/.codex/auth.json          the ChatGPT desktop app's sign-in

The session stores (`~/.hermes/state.db` and each `profiles/*/state.db`) are in the
copy as **consistent SQLite snapshots** taken with `VACUUM INTO`, not as live
files, because a copy of a database that is being written is not a backup. That is
the `state` tier. A second, older copy of the same session state already sits in
Drive as `Hermes-backups-20261220` (312 MiB of pre-update tarballs, 2026-12-19),
and the credentials inside those tarballs are preserved, encrypted, in
`~/.hermes/secret-vault/credentials-20261220.tar.gz.enc`.

## 3. What is NOT in the copy

    ~/.ttrpg_gm/gm-client-profile   a logged-in browser profile; recreate by
                                    signing the GM client in again
    ~/Music, audio corpora          source audio is YouTube Music links
    ~/workspace/dj-set-maker/models re-fetched at runtime
    ~/.hermes/backups               stale pre-update duplicates of the state
                                    above; already in Drive, and their
                                    credentials are in the secret vault
    ~/.hermes/logs, caches          noise
    the iCloud review folder, the source PDF   already in the cloud

## 4. Secrets that must be revoked if the MacBook is lost

The rule is revoke first, restore second: a restore is only safe once the keys
that were on the dead machine can no longer be used. Nothing here is a value;
these are the file and the key name to go revoke.

    ~/.hermes/.env                  OPENROUTER_API_KEY, GEMINI_API_KEY,
                                    GEMINI_API_KEY_2, GROQ_API_KEY,
                                    NVIDIA_API_KEY, DEEPSEEK_API_KEY,
                                    COMPOSIO_API_KEY, DISCORD_BOT_TOKEN,
                                    TELEGRAM_BOT_TOKEN, API_SERVER_KEY,
                                    TDAI_GATEWAY_API_KEY,
                                    MEMORY_TENCENTDB_LLM_API_KEY,
                                    HERMES_DASHBOARD_BASIC_AUTH_SECRET,
                                    HERMES_WEBUI_PASSWORD
    ~/.hermes/profiles/*/.env       the same key names, per profile
    ~/.config/rclone/rclone.conf    the Google OAuth token for gdrive
                                    (revoke at myaccount.google.com >
                                    Data & privacy > Third-party apps)
    ~/.codex/auth.json              the ChatGPT desktop app session
    ~/.gemini/                      the Gemini desktop app session
    ~/.config/gh/ + login keychain  the GitHub token (Settings > Applications >
                                    Authorized OAuth Apps > revoke)
    login keychain                  the whole keychain, if the disk is not
                                    encrypted with FileVault

Rotation path, in order: Google account (revoke rclone), OpenRouter (rotate the
key, it is the fleet's paid pipe), Discord and Telegram bot tokens (regenerate in
each developer portal), then GitHub. The Gemini, Groq, NVIDIA, DeepSeek and
Composio keys are free-tier or fallback legs and rotate last.

## 5. Restoring in priority order

**Step 0 - the ground floor.** `brew install restic rclone`, reconnect the gdrive
remote (`rclone config`, new remote named `gdrive`, type drive, scope drive), pull
`RESTIC-PASSWORD.txt` out of `gdrive:Hermes-recovery-key/`, then restore:

    restic restore latest --target ~/restore

**1. SSDI material and deadlines (do this first).**

    restic restore latest --target ~/restore --include /Users/chriscoon/ssdi_case
    cp -a ~/restore/Users/chriscoon/ssdi_case ~/ssdi_case

Nothing needs to start for this. It is the case file, and it is readable as soon
as it is on disk.

**2. Book editing.**

    restic restore latest --target ~/restore --include /Users/chriscoon/workspace/book-editor
    git clone https://github.com/luckrucksack/book-editor   # then copy back any
                                                            # file the clone lacks

The book repo is public to Chris's account, so the clone is the fast path and the
restore is the safety net for anything uncommitted.

**3. Repositories and the Hermes configuration.**

    brew install --cask hermes        # or: curl -fsSL https://hermes-agent.nousresearch.com/install.sh | sh
    restic restore latest --target ~/restore \
      --include /Users/chriscoon/.hermes --include /Users/chriscoon/.config \
      --include /Users/chriscoon/Library/LaunchAgents
    cp -a ~/restore/Users/chriscoon/.hermes/. ~/.hermes/
    cp -a ~/restore/Users/chriscoon/.config/. ~/.config/
    cp -a ~/restore/Users/chriscoon/Library/LaunchAgents/. ~/Library/LaunchAgents/
    hermes --version
    hermes gateway start

Then re-hook the scheduled jobs: `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/<job>.plist`
for each file just restored, and `hermes config set` anything the wizard overwrote.

**4. Calendar and the morning briefing.** The daily briefing is a launchd job
(`ai.hermes.daily-call-report`) plus the Conduit call path. Restore the
LaunchAgents (done in step 3), then confirm the phone is on the tailnet and that
Conduit has the new machine's address. The calendar source is Google Calendar,
which is not on this machine at all, so nothing to restore.

**5. The rest.** The TTRPG stack (`~/ttrpg_gm`, Foundry on port 30000, node@24),
the music repos, SearXNG, camofox. These are the always-on tenants and the least
urgent; each has its own skill.

**One MacBook is the whole story.** There is no second host to fall back to: the
BOSGAME B100 (Intel N100 class) was never provisioned and is not on the tailnet,
whose only peer is Chris's phone. Every step above therefore has to run on the
replacement machine itself, with no helper box. The plan for bringing that second
host up is `~/.hermes/runbooks/bosgame-b100-provisioning.md`; older notes calling
the machine a "Bmax B1 Pro / Celeron N4000" were a November mis-identification.

## 6. Running and checking the copy

    recovery-backup config     the configuration layer and the priority projects
    recovery-backup core       config plus the larger project trees
    recovery-backup critical   everything irreplaceable, including the session tarballs
    recovery-backup state      the session stores, as consistent SQLite snapshots
    recovery-backup mirror     push the local repository to Drive, nothing else
    recovery-backup verify     compare the local repository with the mirror
    recovery-backup check      restic check plus the snapshot list

    recovery-drill             restore the configuration layer from the off-machine
                               copy into ~/.hermes/cache/scratch/recovery-drill/,
                               start a real service from what came back, and write
                               ~/.hermes/recovery-drill.json
    recovery-status            answer "is the copy current and restore-tested" from
                               the repository and the drill record; prints the answer
                               as JSON and also leaves a copy at
                               ~/.hermes/state/backup-status.json. The reliability
                               page runs this tool and reads its stdout, so the
                               record that page shows is the tool's own output,
                               never a file anyone typed.

**Two measured constraints, both from 2026-12-20.** This machine has 8 GB of RAM
and sits close to the disk guard's 5 GB panic line, and a run against the Drive
backend drove free space from 8.9 GB to 5.25 GB while holding its staging open,
where `du` cannot see it. So restic now writes locally, the Go heap is capped with
`GOMEMLIMIT`, packs are 16 MiB, one connection is used, and a watchdog kills the
run if free space reaches the floor. Second: rclone's shared Google Drive
client_id is rate limited per project, which produced `RATE_LIMIT_EXCEEDED`, 500s
and cancelled HTTP/2 streams; one such failure at the end of a run used to discard
the whole snapshot, which is why the snapshot is committed locally first. A
client_id of Chris's own removes that ceiling, and rclone warns the shared one is
cut back from 2027-04-01.

**The drill, run 2026-12-20 08:23 local, against the off-machine copy.** It
restored snapshot `8615a59d` out of `gdrive:Hermes-recovery-restic` into
`~/.hermes/cache/scratch/recovery-drill/20261220-081540`: 14,780 files, 549 MB,
in 427 seconds. 100 skills and 29 launch agents came back. `config.yaml`,
`fleet-rules.md` and `.env` hashed identical to the live files; `SOUL.md` differs,
which is expected, since it was edited on the live machine after the snapshot was
taken. Two services started from the restored copy: the hermes CLI answered
`config get model`, and `llm-router.py` bound port 8431 and reported its chain.
One did not, on purpose: the messaging gateway, because a second gateway beside
the live one would double-connect to Discord and Telegram. Both started services
were stopped again and the restored tree was deleted.

Before that drill, every pack in the Drive copy was read back and hashed:
`restic check --read-data` reported 74 of 74 packs and no errors, so the bytes on
Drive are the bytes the repository expects.

So what the drill proves is that the copy on Drive restores into a working
configuration layer and starts a real service from it. What it does not prove is
a bare-metal recovery: it ran on this Mac, as this user, with the live services
present, and it did not restore the session databases, the larger project trees
or the credentials. A runbook that has never been run is a claim; this one has
now been run at the `critical` tier, which is the one carrying the irreplaceable
data, and it says what it did not cover.

## 7. What a refresh costs, and the cadence that does not exist yet

**One incremental `critical` run, measured 2026-12-20 08:32.** A second snapshot
laid on top of the one already there, stage by stage:

- local snapshot, 5 seconds. Scanned 21,398 files and 1007 MiB in 2.9 seconds.
  One file was new and 72 had changed, so restic added 17.664 MiB and stored
  5.343 MiB. Deduplication is doing its job; this is not a re-upload.
- bound and prune, 1 second. The superseded snapshot went, and the prune removed
  143 blobs, 53.580 MiB.
- mirror to Drive, 234 seconds. 13.973 MiB uploaded in six files. The first byte
  waited 37 seconds on the remote listing, which is a fixed cost paid by every
  mirror whatever the size of the change.
- total 240 seconds, 4 minutes. `df` pair: 8.962 GiB free before, 8.994 GiB
  after. A refresh returns what it spends, so it costs this machine no space.

**Nothing runs it.** `launchctl list` has no job that calls `recovery-backup`, so
the copy is current because it was run by hand, and it ages from there.
`recovery-status` calls it stale after 48 hours. A run once a day holds that with
room to spare, and the measured price of a day is 4 minutes of machine time and
14 MiB of upload, about 420 MiB a month.

**The Drive ceiling sets the floor on how often, not the machine.** Every mirror
pays a 37-second listing and then uploads through rclone's shared client_id,
which was measured throttling from 893 KiB/s down to 2.5 KiB/s inside one run.
At that rate a run every 15 minutes would spend 6.4 hours a day mirroring and
push about 1.3 GiB a day, against a ceiling that is already the thing that fails.
So the honest interval is the slowest one that still beats the 48-hour limit,
which is a day.

**The freshness check itself is free.** Asking restic for the snapshot list on
the local repository takes 0.5 seconds and touches no network, so a refresh can
ride a wake-up that already exists and cost that wake-up half a second until the
day it actually fires. `com.hermes.disk-guard` already runs every 900 seconds and
already carries one backstop of exactly this kind, the credential pruner, so it
is the host that needs no new surface. That is a proposal, not a setting: nothing
is wired yet.

**The copy carries no session databases at all.** `recovery-excludes.txt` keeps
`~/.hermes/state.db` and every `profiles/*/state.db` out of the `critical` tier on
purpose, pointing at the `state` tier, which is supposed to capture them as
consistent `VACUUM INTO` snapshots rather than torn copies of a database that is
being written. But nothing has ever run `state`, so the copy on Drive holds the
configuration layer and the project trees and none of the conversation history,
which is the part a dead MacBook costs most. The `state` tier cannot run here in
its current shape either: measured 2026-12-20, the ten databases total 2.2 GiB and
vacuum into 2,229 MB, so the tier needs that staging plus the 8 GiB start floor,
about 11 GiB free, on a machine whose honest ceiling is 9. Making it runnable means
not materialising the databases on this disk at all, which is a design change with
a restore-procedure consequence and is Chris's call. The half-measure is worse
than the gap: the snapshot does carry nine `state.db-wal` files with no `state.db`
beside them. The tier now refuses before staging instead of after.

**The local repository is carrying 615 MiB of dead data.** `restic prune` reports
638.809 MiB unused out of 1.083 GiB, and a cap-free dry run says clearing it means
repacking 720.451 MiB to remove 615.020 MiB, which would leave 494.220 MiB. The
`--max-repack-size 64M` cap in `bound_repo` is why it accumulates: each run
forgets a snapshot and repacks only the first 64 MiB of what that freed. Clearing
the backlog returns 615 MiB of local disk and costs about 494 MiB of re-upload
through the same throttled ceiling, so it is worth doing when the upload window
is free rather than in a hurry. A daily run's own dead space, 53.580 MiB measured,
stays under the cap and does not grow.

## Two things a run must not do

**It must not grow the local repository without limit.** Each tier is a superset
of the one before it, so a copy that only ever appended would leave this machine
holding every snapshot ever taken. `recovery-backup` now forgets all but the
newest snapshot per tier and prunes, after every successful backup and before the
mirror, so the local copy holds one snapshot per tier and Drive matches it.
Grouping by tag is what stops a `state` run from evicting the `critical` one.

**It must not carry what can be re-fetched.** The exclude list is the whole of
that rule, and it is matched against absolute paths, so every path in it has to
be written the way this Mac spells it (`/Users/chriscoon/...`). An earlier
version used a `/home/chriscoon/` prefix throughout, so none of its 52 lines
matched anything, and the copy carried 1.5 GB of old config backups plus 1.4 GB
of per-profile caches and node runtimes it had been told to leave out. With the
prefix corrected and the per-profile caches and runtimes added, the same tier
went from 3.440 GiB of source to 1007 MiB, and the local repository from 2.3 GB
to 1.1 GB.
