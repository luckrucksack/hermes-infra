## Profile backup to git (runnable sequence)

Run from the repo root (e.g. `~/hermes-infra`).

```bash
PROFILE="ssdi"
REPO="$HOME/.hermes/hermes-infra"
mkdir -p "$REPO"
cd "$REPO"

# Non-secret files only. Never copy .env (API keys; GitHub push protection blocks it).
for f in config.yaml SOUL.md BOT.md ARCHITECTURE.md; do
  [ -f "$HOME/.hermes/profiles/$PROFILE/$f" ] && cp "$HOME/.hermes/profiles/$PROFILE/$f" "${REPO}/${PROFILE}_${f}"
done

# Subdirectories: skills/, memories/, cron/ — copy recursively, prefix with profile name
for d in skills memories cron; do
  if [ -d "$HOME/.hermes/profiles/$PROFILE/$d" ]; then
    cp -r "$HOME/.hermes/profiles/$PROFILE/$d" "${REPO}/${PROFILE}_${d}"
  fi
done

# Any launchd/launch-agent files
find "$HOME/.hermes/profiles/$PROFILE" -maxdepth 1 -type f \( -iname '*launch*' -o -iname '*agent*' -o -iname '*gd*' \) -exec cp {} "${REPO}/${PROFILE}_"{} \;

git add -A
git commit -m "Save profile state: $PROFILE (config, SOUL/BOT/ARCH, skills, memories, cron, launchd)"

# If push is rejected for a divergent branch:
#   git pull --rebase origin main && git push -u origin main
git push -u origin main
```

## What NOT to include
- `.env` — API keys and tokens. GitHub push protection (GH013) rejects commits containing
  secrets; a leaked key on a public repo is unrecoverable without rotation.
- The profile's `logs/` directory — transient runtime noise, not state.

## If the push is rejected with GH013 (push protection on secrets)
Removing `.env` from git tracking (`git rm --cached .env`) is necessary but NOT sufficient.
GitHub secret scanning scans ALL tracked files and blocks the push if ANY file contains
key-shaped content. Before re-pushing, search every tracked file for secret patterns:

```bash
grep -rlE 'sk-[A-Za-z0-9]{20,}|AQ\.[A-Za-z0-9]{20,}|xoxb-[A-Za-z0-9]+|TOKEN=[^ ]+|PASSWORD=[^ ]+' \
  --include='*' . | grep -v '.git/' | sort -u
```

Redact or remove flagged files (or move them to .gitignore), then re-push. `--force` and
`--no-verify` do not bypass push protection — it is enforced server-side. When the push
is blocked, the local repo still represents the saved profile state; the push is optional
for preservation, not required for the backup to be useful.

## Verification after push
- `git log --oneline -3` shows the new commit on your machine.
- `git status` is clean (or shows only expected untracked files).
- On GitHub, the profile directory listing shows the prefixed files.

## Reviving later
- Clone the repo, then copy each `<profile>_*` file back to `~/.hermes/profiles/<name>/`
  (strip the prefix), restoring directories for `skills/`, `memories/`, `cron/`.
- Restored `config.yaml` sets model routing; restored `memories/` restores the profile's
  persistent context. `.env` must be re-entered manually — it is never in the repo.
