# The reclaim inventory, in payoff order

Work down this list, measuring each class before acting on it. The sizes are what
these classes actually turned up at on this machine, use them to calibrate
expectations, never as a substitute for measuring.

1. **Held space: orphaned mounts and unlinked-but-open files.** Always first.
   Often the single biggest win and it costs no data. See the mount section of
   `macos-os-update-space.md`.

2. **Per-user temp: `/private/var/folders/*/*/T`.** The largest *real* consumer
   found here: 7.4 GB, of which **6.1 GB was 341 leftover `pytest-of-chriscoon`
   session trees** and 905 MB a stale test `state.db` directory. This directory
   is where a producer's cleanup *failed to run*, and the shape is worth knowing
   before hunting for a bigger culprit:

   - **`TMPDIR` in every Hermes child is this directory, not
     `~/.hermes/cache/scratch`, and that is deliberate.**
     `hermes_constants.apply_scratch_tmp_env` changes nothing when any of
     `TMPDIR`/`TMP`/`TEMP` is already set to something other than its own marker,
     and macOS exports `TMPDIR` to every process, so on macOS the scratch dir is
     never `TMPDIR`. Measured 2026-12-15 in the terminal tool *and* an
     `execute_code` kernel: `TMPDIR` = the system temp dir, `HERMES_SCRATCH_DIR`
     unset in both. The rule "prefer scratch over the system temp dir" therefore
     cannot be met by config here; it takes code that calls `get_scratch_dir()`
     explicitly or a runner that passes its own temp root.
   - The volume driver is pytest's basetemp: one
     `$TMPDIR/pytest-of-<user>/pytest-NNNN` directory per pytest *process*, and
     the parallel runner spawns one process per test file. The retention pin
     (`tmp_path_retention_policy = none`) deletes a session's directory **at
     exit**, so a run killed by a tool timeout or a stray `pkill` leaves its
     directory behind and nothing else is obliged to sweep it. Upstream's own
     `scripts/run_tests_parallel.py::_sweep_killed_run_roots` records the same
     failure from the producer's side: "983 of them (3.4 GB) accumulated on one
     host in three days."
   - **Fixes, in this order.** (a) Pin `tmp_path_retention_policy = "none"` in
     every repo we run pytest in; in the Hermes checkout that pin is a local
     patch under `~/.hermes/patches/` carrying a `Hermes-Patch-Marker:` trailer,
     because `hermes update` resets `pyproject.toml`. (b) hermes-agent's parallel
     runner already puts its own per-run roots on disk at
     `/var/tmp/hermes-pytest-<uid>` and sweeps them at 24 h idle. (c)
     `~/.hermes/scripts/disk/disk-guard.sh` sweeps an allowlist of known producers
     at 24 h idle on every tick: the children of `$TMPDIR/pytest-of-<user>`,
     `hermes_kernel_*`, `hermes-completion-*`, `hermes-snap-*.sh`,
     `playwright_firefoxdev_profile-*` and `hermes-webui-test-server-*.log`.
     An allowlist, not a sweep of the directory: `$TMPDIR` also holds live
     Apple daemon state and a running browser's profile. Age is not enough on
     its own, a candidate whose path appears in a live process's command line
     is kept, because an execute_code kernel keeps its own runner script inside
     its temp directory and a quiet-but-alive kernel would otherwise have it
     deleted underneath. A killed process cannot own its own cleanup, so the
     idle sweep is the backstop, and it belongs on an existing job, never a
     new timer.
   - A known unfixed leak: the hermes-webui harness writes
     `hermes-webui-test-server-<port>.log` into `tempfile.gettempdir()` and never
     removes it (`tests/conftest.py`, the `_server_log` line), 85 files / 18 MB
     by 2026-12-15. Its test *state* directories are `rmtree`d at teardown, so
     only the log leaks.

   Delete the accumulated trees with a `df` pair around the removal.

3. **Code-sign clones: `/private/var/folders/*/*/X/com.*.code_sign_clone`.**
   Read the two cases in `measurement-traps.md` first: the directory *accounts
   for* a number `du` cannot be trusted for, and what removal returns depends on
   whether the bundle the clone was made from is still installed. Same build
   still installed: about nothing (0.55 MiB per clone, 2026-12-15). Build gone:
   about a sixth of the `du` reading (**165 MB per clone**; nine orphans
   returned **1.47 GiB** by `df`, 2026-12-28). Sweep it either way and quote only
   the pair. Leave alone any clone currently held open by the app that owns it (a
   running Chrome holds exactly one, and the `diskimages`/`securityd` handles
   are visible in `lsof`).

4. **Apps in `/Applications`** (~5 GB class). `du -sh /Applications/* | sort -h`.
   Removing an app means removing its whole stray family, use `complete-removal`
   for the sweep list rather than improvising it.

5. `~/Library/Caches`: the outer layer only. Every Chromium/Firefox-family
   app keeps a **second** cache set inside its profile under
   `~/Library/Application Support/<vendor>/...`: `Cache`, `Code Cache`,
   `GPUCache`, `DawnGraphiteCache`, `DawnWebGPUCache`, `GrShaderCache`,
   `ShaderCache`, `Service Worker` (its `CacheStorage` holds the bulk),
   Chromium `component_crx_cache`, Firefox `cache2` / `startupCache`.
   Clearing these loses no logins, bookmarks or passwords. Enumerate with a
   recursive walk and `du -sk` each hit.

   Two piles in that tree are version history rather than caches, and they are the
   largest single win in this class. Chromium's **`CertificateRevocation/`** keeps one
   directory per downloaded CRLSet version and prunes only occasionally: measured
   2026-12-16, Brave held **578 MB across 63 versions** while Chrome held 27.7 MB
   across 3, so this is one component updater that never prunes. Keep the newest
   version directory and delete the rest, nothing is re-downloaded, because the
   newest stays, and revocation checking keeps working. The CRX caches
   (`component_crx_cache`, `extensions_crx_cache`) are downloaded packages: 52 + 10 MB
   on Brave, 42 + 176 MB on Chrome. Deleting one costs a refetch and nothing else.

6. Derived system indexes and model caches: large, regenerable, and
   invisible to most cleanup tools:
   - `~/Library/Metadata/CoreSpotlight` (Spotlight index, ~1.4 GB here; it
     rebuilds itself, but expect a reindex and CPU burn)
   - `~/Library/Biome/streams` (~165 MB here) and
     `~/Library/DuetExpertCenter/streams` (~143 MB) are **not** caches, whatever the
     directory suggests. They hold on-device behavioural event stores, Siri's
     proactive context, the notification-ranking experts, Bluetooth and Safari
     performance streams, as numbered blobs, 251 and 51 files respectively. They are
     derived, but they are re-accumulated only by watching usage again, so deleting
     them is a slow invisible loss rather than a rebuild. Leave them alone.
   - `~/Library/Containers/com.apple.mediaanalysisd/Data/Library/Caches` (~410 MB
     measured 2026-12-16: 323 MB of analysis cache, 84 MB
     `PFSceneGeographyData.index`, 2 MB `PFSceneTaxonomyData_*.index`). The two
     indexes are Apple downloads; the analysis cache is rebuilt by re-reading the
     Photo library, so the cost is local CPU and heat rather than network, and no
     original photo is touched. Escalation tier only, it is the wrong rung to fire
     on a machine that is warm or on battery.
   - `~/Library/Daemon Containers/<UUID>/Data/CompiledModels` map the UUID to
     its daemon before deciding, because the UUID tells you nothing:
     `sudo plutil -extract MCMMetadataIdentifier raw ~/Library/Daemon\ Containers/<UUID>/.com.apple.containermanagerd.metadata.plist`
     Real hits: `com.apple.naturallanguaged` 601 MB of compiled NLP models,
     `com.apple.appplaceholdersyncd` 232 MB.
   - `~/Library/Group Containers/group.com.apple.SiriTTS/BNNSModels` (~484 MB;
     Siri neural voices, re-downloaded when Siri next speaks).

7. **Stale `~/.hermes` weight.** The agent stack is usually the sleeper rather
   than the browser. Full list in `hermes-stack-reclaim.md`.

8. **Stale backups: also a security win.** Superseded
   `~/.hermes/config.yaml.pre-*` / `.bak-*` and `.env.bak-*` (and the same under
   `~/.hermes/profiles/*/`) pile up, and the `.env` copies are nothing but
   credentials, 14-15 `KEY=value` lines each. Keep the **two newest** of each family
   and delete the rest, plus the newest copy carrying a key the live file has dropped,
   because the two newest can both be missing it. Never prune a family whose live file
   is missing. The measured space is trivial (66 copies, 1.08 MB on 2026-12-16); the
   reason to do it is the count of credential files sitting in the home directory.
   Method and the value-free audit in `hermes-stack-reclaim.md`. Same for
   `~/Library/LaunchAgents/*.plist.bak-*`.

9. **Orphaned support dirs for apps that are gone.** For every app already
   removed, sweep `~/Library/Application Support`, `Caches`, `Containers`,
   `Group Containers`, `Saved Application State`, `Preferences`, `Logs`,
   `HTTPStorages`, `WebKit`. Cheap proof the app is gone:
   `ls -d /Applications/<App>.app` fails. Real hits: `Application Support/Code`
   (23 MB, VS Code not installed), `Application Support/GitKrakenCLI` (28 MB,
   app and `gk` binary both absent).

10. Duplicate app installs: the same app twice under near-identical names
    (real case: `FoundryVTT.app` and `Foundry Virtual Tabletop.app`). Flag both
    before deleting either.

11. Xcode / simulator runtimes: `du -sh /Library/Developer/*` and
    `~/Library/Developer`. On this machine `/Library/Developer` is 1.9 GB of
    CommandLineTools: a toolchain, not a cache. **Do not delete it**:
    Homebrew, `git` and every compiler depend on it. Report it and move on.

12. Stale `.dmg`/`.pkg`/`.iso` installers
    `find ~ -maxdepth 5 \( -name '*.dmg' -o -name '*.pkg' -o -name '*.iso' \) -size +30M`.
    Installers for already-installed apps are pure junk (two 208 MB
    `Antigravity.dmg` copies turned up in `~/Downloads`).

## What NOT to delete, and the reason (so it can be adapted)

- **`/System/Volumes/Preboot`** (~10.8 GB by `diskutil apfs list`; `du` reads
  35 GB because the images are clones). Per-OS boot images and cryptexes.
  Never hand-delete: boot risk. macOS reclaims it **only when the next OS
  update installs**, which is why the actionable move is "make room for the
  update", not "remove the images", and why a nearly-full disk can jump tens of
  GB free within hours of a point update landing.
- `/Library/Updates`: holds the **pending** update's payload, not
  leftovers. Deleting it only forces a re-download, and on current macOS it is
  SIP-protected: `sudo rm -rf` fails with `Operation not permitted` even as
  root. Classify against `softwareupdate --history` (a version absent from
  history is pending), report it, and move on.
- `~/Library/Caches/ms-playwright`: browser automation runs off those
  Chromium binaries. Deleting breaks it.
- `~/Library/Caches/camoufox`: despite the `Caches` path this holds the
  actual browser binary (`Camoufox.app`) plus `version.json`. Deleting it breaks
  the stealth browser and forces a re-download. Check before you act.
- `~/.hermes/{config.yaml,.env,skills,plugins,profiles,state.db}`: agent
  state and secrets. Never part of a space sweep.
- All user data: `~/ssdi_case`, `~/ttrpg_gm`, `~/workspace`, `~/Documents`,
  `~/Desktop`, the Photos library, `~/Library/Messages` and its `Attachments`,
  and `~/Library/Group Containers/group.com.apple.VoiceMemos.shared/Recordings`.
  Voice Memos and Messages attachments are the two elephants that look like
  caches; they are personal recordings and photos. **Report their size and ask**;
  never delete them on your own judgment.
- **Chrome / Brave profiles.** Their *profile-internal cache subdirs* are fair
  game (item 5); the profiles themselves are not.
- `/private/var/vm`: swap and sleepimage. `sleepimage` regenerates on the
  next sleep if it is removed; the swap files do not shrink by deletion. Treat
  the directory as system-managed and do not chase it.
- `~/Library/Keychains`: credentials. Never.
- `~/.hermes/installs/*`: check `.leases`; if it was touched today it is
  live, so leave it alone.

## Safe execution notes

- Root-owned apps in `/Applications` cannot be deleted as the user.
  `rm -rf` emits thousands of `Permission denied` lines and **exits 0 having
  removed nothing**. Check `ls -ldO /Applications/<App>.app` first; if it is
  `root:wheel`, stop and tell the user (or use Finder drag-to-Trash).
- **Never use `set -x` in a cleanup script.** One root-owned app produced 273k
  characters of `rm:` noise that swamped the output and hid the real result.
  Redirect anticipated errors (`2>/dev/null`) and echo your own markers.
- **macOS has no GNU `timeout`.** The shim is `~/.hermes/bin/timeout` (it exits
  124 and logs to `~/.hermes/events`). Never use a bare `timeout` in a pipeline:
  it silently returns 0 for every directory and reads as "nothing there".
- Check for open handles before removing a temp tree. `sudo lsof +D <path>`
  returning nothing is the green light; a live process holding 96 handles is a
  running browser, and the directory is its working state, not residue. Remove
  the tree only when the owner is gone, or when the owner recreates it per run.
- **Batch a tier, then re-measure.** Do not delete the whole list blind. Delete
  a tier, read `df`, and stop as soon as the target is met, over-deleting for a
  number you already hit is how something wanted gets lost.
- **Deleting a running browser's cache dirs is safe** (they re-create). Do not
  close the user's browser to clean its cache.
- **`rm -rf` may trigger a command-approval prompt.** Expected.
- **Never bound an OS update with a timeout shim.** See
  `macos-os-update-space.md`.

## Cadence: this is not a one-time job

Caches regrow on a monthly-ish cadence. Browser caches alone returned to ~3 GB
inside a month; `~/Library/Caches` came back to 4.5 GB and `~/.hermes/cache` to
1.6 GB within four days of heavy agent use, and free space fell from 37 GiB to
25.7 GiB in four days of ordinary use. Say so in the report ("expect to repeat
this in four to six weeks") and prefer folding the sweep into an existing
periodic job over a heroic one-off purge.
