---
name: hermes-profile-management
description: "Switch Hermes models and back up profile state to git."
version: 0.1.0
author: Chris Coon, Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [hermes, profiles, models, config, backup, git]
    related_skills: [ssdi-advocacy]
---

# Hermes Profile Management

How to switch models/providers across Hermes profiles and back up the full state of a profile
(config, skills, memories, cron, launch agents) to git so it can be revived later.

## When to Use
- Switching the default model or provider for one or more Hermes profiles (e.g. to a cheaper or newer model).
- Backing up a profile's full state so it can be revived later.
- Restoring or auditing what a profile contains.

Don't use for: SSDI case substance (ssdi-advocacy), calendar automation (macos-calendar-automation), or general software work.

## Profile layout
Each profile lives in `~/.hermes/profiles/<name>/`:
- `config.yaml` — the live routing config. `model.default` is the model ID; `openrouter.approval.model` is what the UI pill reads for the router gate; `openrouter.provider` pins the provider.
- `.env` — `LLM_ROUTER_CHAIN` (fallback chain, e.g. `"openrouter:openrouter/free,deepseek:deepseek-flash"`) and API keys. **Never commit .env to git.**
- `skills/` — skill/plugin configs and their templates.
- `memories/` — persistent memory files.
- `cron/` — scheduled jobs.
- `SOUL.md` / `BOT.md` / `ARCHITECTURE.md` — personality and behavior rules.

## Switching a model across profiles
1. List profiles to confirm names: `ls ~/.hermes/profiles`. The @hermes teammate maps to `ai-study-research-and-tutoring`; there is no profile literally named "Hermina" — verify before assuming.
2. For each target profile, edit `~/.hermes/profiles/<name>/config.yaml`:
   - `model.default: deepseek/deepseek-v4.1-flash` (the model ID)
   - `openrouter.approval.model: deepseek/deepseek-v4.1-flash`
   - `openrouter.provider: openrouter` (if the pill still shows the raw model name instead of the provider)
3. **The running desktop app does not pick this up.** The app caches config.yaml in memory; the model pill in a live chat stays on the old model. Fully quit and reopen the Hermes app before the pill reflects the change: `osascript -e 'tell application "Hermes" to quit'` then `open -a Hermes`. Verify the pill after restart — do not report success from the file edit alone.
4. If the user reports the pill is still wrong, check both `model.default` and `openrouter.approval.model`; a mismatch between them is what produces a pill like "Deepseek/Deepseek" instead of "Deepseek/openrouter".

## Backing up a profile to git
1. Create/point to a repo (e.g. `~/hermes-infra`).
2. Copy the profile's non-secret files: `config.yaml`, `SOUL.md`, `BOT.md`, `ARCHITECTURE.md`, `skills/`, `memories/`, `cron/`, and any launchd/launch-agent files. Rename with a `<profile>_` prefix to avoid collisions.
3. **Do not copy `.env`** — it holds API keys and GitHub push protection rejects the commit (GH013). Keep secrets out of the repo; document where they live instead.
4. Commit and push. If the push is rejected for a divergent branch, `git pull --rebase origin main` then push; plain `git pull` leaves the branch divergent and the push refused.
5. Verify with `git log` that the commit landed and the remote has it.

## Pitfalls
- Editing config.yaml and telling the user it's fixed while the app is still running — the pill won't change until restart. This is the most common failure.
- Quitting/relaunching a Mac app by telling the user you can't do it: you can, via `osascript -e 'tell application "Hermes" to quit'` and `open -a Hermes`. Attempt the action and report what you did, not what you can't. (Mechanism: `osascript` and `open` control GUI apps directly; quitting an app the user owns needs no permission.)
- Advising a Hermes install when `/Applications/Hermes.app` already exists: check `ls /Applications/Hermes.app` and `system_profiler SPApplicationsDataType | grep -i hermes` first. The Hermes Agent website's 'Install Hermes →' button downloads for the website, not the desktop app; the app may already be present (often v0.0.1 with quarantine attributes from a browser download). Don't recommend an install that isn't needed.
- Committing .env to a public repo: GitHub blocks the push (push protection on secrets) and leaks keys if it ever succeeds.
- Removing .env from git tracking (`git rm --cached`) is NOT enough to get a push through: GitHub secret scanning scans all tracked files and blocks the push (GH013) if ANY tracked file contains key/token patterns. You must search every tracked file for secret patterns (`grep -rE 'sk-[A-Za-z0-9]{20,}|AQ\.[A-Za-z0-9]{20,}|xoxb-[A-Za-z0-9]+'`) and redact or remove them before the push will pass. `--force` and `--no-verify` do not bypass this — the block is enforced at GitHub's layer, not the client's. When the push is blocked, the local repo still represents the saved profile state; the push is optional for preservation.
- Assuming `git rm --cached .env` resolves push protection: it does not. Secret scanning flags any tracked file with secret-shaped content, including config templates, archived reference docs, and plugin backups. If the push is rejected, check for secret patterns in non-.env files first — the .env files are rarely the only trigger.
- Advising a push is complete when only the local commit succeeded: verify the remote actually has the commit (`git log origin/main --oneline -1` after fetch). A local commit that never reached the remote leaves the profile unrecoverable from GitHub; the local repo is the only save.
- Assuming a profile name from a teammate's nickname — "Hermski" is `ai-study-research-and-tutoring`; "Hermina" doesn't exist.
- Relying on `git pull` (not `--rebase`) when the remote has commits you don't — it fails with a divergent-branch error and leaves you unsure.

## References
- `references/profile-backup-to-git.md` — the exact copy/commit/push sequence with file naming and the .env exclusion, ready to run.
