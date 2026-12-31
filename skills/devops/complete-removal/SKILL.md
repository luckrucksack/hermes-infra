---
name: complete-removal
description: "Use when deleting anything: remove every trace, verify zero."
author: Hermes Agent
license: MIT
version: 1.0.0
platforms: [macos]
metadata:
  hermes:
    tags: [deletion, cleanup, uninstall, sweep, verification]
    category: devops
---

# Complete Removal (delete = zero traces)

The user's standing rule: **"whenever I ask you to delete something, all traces of it are gone."**
Partial deletion is a failure. After every removal, verify with real commands that no trace exists,
never report "done" from memory or assumption.

## When to Use

- Any "delete", "remove", "uninstall", "get rid of", "clean out" request
- Removing apps, CLI tools, projects, clones, scripts, data dirs, or config entries

## The Protocol (memorize the shape, execute all phases)

### Phase 1: Inventory (before deleting ANYTHING)

Map every possible home of the target. Name variants matter: `GhostDownloader`,
`Ghost-Downloader`, `ghost-downloader`, `goed2kd`, short bundle ids, etc.

```bash
# main locations
ls -d ~/workspace/<name>* ~/Library/Application\ Support/<name>* 2>/dev/null
# standard macOS scatter zones
for loc in ~/Library/Caches ~/Library/Preferences ~/Library/Logs \
  ~/Library/Containers ~/Library/Group\ Containers ~/Library/HTTPStorages \
  ~/Library/WebKit ~/Library/Saved\ Application\ State \
  ~/Library/Application\ Scripts ~/Library/LaunchAgents ~/Library/LaunchDaemons \
  ~/Library/Internet\ Plug-Ins ~/Library/Application\ Support; do
  find "$loc" -maxdepth 2 \( -iname "*<name>*" -o -iname "*<variant>*" \) 2>/dev/null
done
# binaries on PATH
which <name> 2>/dev/null; ls /usr/local/bin /opt/homebrew/bin 2>/dev/null | grep -i <name>
# browser extensions (Chrome/Brave/Firefox profiles)
grep -rli "<name>" ~/Library/Application\ Support/Google/Chrome/Default/Extensions/ \
  ~/Library/Application\ Support/BraveSoftware/Brave-Browser/Default/Extensions/ \
  ~/Library/Application\ Support/Firefox/Profiles/*/extensions/ 2>/dev/null
# config/cron/launchd references
grep -rln "<name>" ~/Library/LaunchAgents/*.plist ~/.hermes/scripts/ ~/.hermes/config.yaml 2>/dev/null
hermes cron list 2>&1 | grep -i <name>
# full-home sweep for stragglers
find ~ -maxdepth 5 \( -iname "*<name>*" \) 2>/dev/null | grep -v "/.git/" | head -20
```

Also check: running processes (`ps aux | grep -i <name>`), launchd services
(`launchctl list | grep -i <name>`), and `launchctl` plists referencing the path.
If the target is a launchd-managed service, unload it FIRST (`launchctl bootout
gui/$(id -u)/<label>` or `launchctl unload ~/Library/LaunchAgents/<label>.plist`).

### Phase 2: Delete everything found

```bash
rm -rf <each inventoried path>
# launchd plists if the service is being removed entirely
rm -f ~/Library/LaunchAgents/<label>.plist
```

### Phase 3: Verify to ZERO (non-negotiable)

```bash
ls -d <each deleted path> 2>&1          # expect "No such file or directory"
find ~ -maxdepth 5 -iname "*<name>*" 2>/dev/null | head -10   # expect empty
grep -rli "<name>" <config dirs> 2>/dev/null                  # expect empty
launchctl list | grep -i <name>        # expect empty
```

Report the exact command output. Only say "gone" when every check returns zero.
If any trace remains: delete it, re-verify, repeat until zero.

## Deleting a Hermes profile (the derived-registry shape)

`hermes profile delete <name> -y` removes the profile directory and stops its
gateway, but the profile is woven into derived registries, so the delete is one
step of six. This order works:

1. `hermes profile use <other>` first when `~/.hermes/active_profile` names the
   doomed profile, or the CLI keeps a sticky default that no longer exists.
   `use default` deletes the file instead of writing it.
2. `hermes profile delete <name> -y`, then `hermes profile purge-identity <name>`.
   The delete does not clear session/routing identity; purge-identity prints
   `Session/routing identity purged` when there was something left to clear.
3. Remove the profile's block from `~/.hermes/fleet.yaml` by line range (each
   block runs from `  <name>:` to its `tailored:` line, plus the blank line after
   it), then confirm the YAML still parses and the profile count dropped.
4. `python3 ~/.hermes/scripts/sync/skills-links.py --fix` drops the profile from
   `skills-canonical/.links-state.json` on its own, because `profile_roots()`
   counts only directories that still have a `skills/` subdir. Expect
   `0 action(s)`; hand-editing the state file is unnecessary and the doctor
   rewrites those lists every run.
5. `python3 ~/.hermes/scripts/sync/skills-links.py --emit-plist`, `plutil -lint`, then
   `launchctl bootout` + `bootstrap`, and check the watched-path count fell by the
   profile's share.
6. `python3 ~/.hermes/scripts/arch/gen-architecture.py` regenerates the CMDB, the
   digest, `architecture-state.json` and every profile's copy.

Registries that do not self-heal and need a hand: `conduit-rooms/looks.json`,
keyed at `own.agents.<profile>` (the Conduit room surface list the phone shows),
and any other profile's live doc that names the profile as an example. Refresh
`run/fleet-check/last.txt` through its own writer (`launchctl kickstart` the
arch-watch job) so the stale record does not report a finding that is gone.

Prove the shared tree survived: count files and links under `skills-canonical/`
before and after. `hermes profile delete` removes links, never the canonical
targets, and the count is the cheap proof.

Report the space as a `df` pair read immediately before and immediately after
the delete. The profile's `du` figure is a weaker, separate number.

A running process may still hold the profile in its argv (a dashboard started
with `--open-profile <name>`, recorded in `~/.hermes/spawn-ledger.json`). Before
restarting it to clear the flag, check whether that process is an ancestor of
your own tool kernel (`ps -o ppid=`): kill your own parent and the turn dies with
the job half done. The flag, the ledger entry and the profile's log file still
held open by that process all clear at the process's next restart.

Two more classes survive because they were written before the delete and nothing
re-reads them, so sweep both in the zero-traces check:
`~/.hermes/doctrine-forks/<name>/` (link-doctrine.py's backups of the profile's
skill copies; their contents mirror the repo doctrine, so removing them once the
profile is gone is safe) and `~/.hermes/installs/<install>/bootstrap/<name>.json`
(an install-time record inside the never-touch `installs/` fence: report it, do
not remove it).

## Pitfalls

- **Triage a search-result list before deleting from it.** A Finder/Spotlight
  ("This Mac") hit list is mostly app payload, not clutter: a Foundry query
  returned 344 hits with 297 inside the app's own `Application Support` install.
  Split matches into "live app/data dir" vs "user files", then judge only the
  user-file side. Confirm the live app dir from the running process args
  (`ps aux | grep -i <app>`), the running `--dataPath` is the keeper.
- **Installer in Downloads whose version equals the installed app is pure
  redundancy.** Compare the DMG/pkg name against
  `<App>.app/Contents/Resources/app/package.json` version before deleting.
- **Superseded/second npx or package-manager caches:** keep the cache dir the
  *running* process actually uses (`ps aux` shows the `_npx/<hash>` path), delete
  the other hashes. Same for stale `Config/*.bak` credential files, a `.bak` of
  a password file is a stale secret, delete it.
- **A content-addressed cache does not shrink when you delete a repo dir.**
  Removing `~/.cache/huggingface/hub/models--<org>--<model>` deletes symlinks only:
  the weights live in `blobs/`, named by hash and shared between repos, so `du`
  stays flat (5.1 GB before and after deleting three models). Collect the blobs the
  kept models still reference (`find <model-dir> -type l -exec readlink -f {} \;`),
  delete every file under `blobs/` not in that set, and remove the matching
  `.locks/<repo>` directories. Verify with a `df` pair, an empty name search, and by
  loading a kept model.
- **Don't stop at the obvious dir.** App Support, Caches, Preferences, Logs,
  Containers, HTTPStorages, WebKit, Saved State, browser extensions, PATH
  binaries, launchd, cron, config files, ALL are checked. Apps scatter across
  a dozen locations.
- Don't rely on `du`-style recursion for the inventory: some dirs hang
  (iCloud/Documents). Use `search_files (target='files')` with `-maxdepth` and `ls -d` first.
- **Don't delete live data without asking.** If a target has runtime data
  (task queues, configs, creds) and you're unsure it's unused, ask. The user
  prefers a question over a wrong delete. If the user first says "keep" then
  later says "delete", the later instruction wins, execute it fully.
- **Update memory after the deletion.** If memory says "KEEP: X" and the user
  later deletes X, remove the keep note in the same turn, stale memory will
  resurrect the "keep" and confuse future sessions.
- Shell cwd: if the shell was inside the deleted dir, `cd ~` may fail
  with getcwd errors, just `cd /Users/<user>` and continue.
- **Renamed projects carry a FAMILY of names: search all of them.** OpenClaw has
  been `clawdbot` → `moltbot` → `openclaw`, and the machine also held a sibling
  `claw-code` (`~/.claw`, `~/claw-code`, a `claw` symlink). `mdfind -name` each
  variant; treat the shared brand stem as one target. The user says one name and
  means the cluster.
- **Sweep rc files by SUBSTRING, never by comment prefix.** A cleanup filter that
  matches `# Tool-Name …` and `export TOOL_KEY=` misses the bare
  `export PATH="$HOME/tool/rust/target/release:$PATH"` line sitting further down,
  it survives, silently re-exporting a dead path on every new shell. Grep the stem
  across the whole file, edit, then `zsh -n ~/.zshrc` to prove the file still parses,
  and re-grep to prove zero. That PATH export was also the origin of a dead segment
  fossilised inside a generated launchd plist (`grep <stem> ~/Library/LaunchAgents/*.plist`).
- Shell history is the fastest install-method discovery. `grep -i <name> ~/.zsh_history`
  revealed the tool's own CLI vocabulary (`gateway start`, `update --yes`, `doctor`,
  `plugins update <x>`) and its data dir (`~/.openclaw/…`) long after that dir was gone,
  far quicker than filesystem archaeology. Leave history itself alone unless asked:
  it is a record of the user's actions, not a trace of the deleted tool.
- **A memory/persona entry that says "removed X" is a historical record, not an
  install trace.** Leave it: it usually explains WHY a later decision was made
  ("used OpenClaw, disliked the character limits, replaced it with Hermes") and
  deleting it destroys the rationale, not the leftover.
- **macOS `pgrep` has no `-E`.** Use `ps axo pid,command | grep -iE "a|b" | grep -v grep`.
- **No tables in chat responses** (iPhone rendering). Report deletions as
  compact bullet lists.
- Report what was actually freed (sizes from Phase 1 inventory) so the user
  sees the value.
