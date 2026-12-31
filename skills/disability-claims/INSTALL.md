# Installing the Disability Claims Toolkit

This toolkit is self-contained and ships only public US Social Security law, SSA policy,
procedural workflows, and macOS automation patterns — no personal case data.

## What's included

- `skills/disability-claims/` — SSDI/SSI rules, deadline arithmetic, forms, evidence guidance,
  5 cited reference briefs, 53 public-domain eCFR/POMS/HALLEX source texts, and
  `scripts/refresh-sources.sh`
- `skills/disability-case-strategy/` — adversarial case-theory, RFC, and hearing-prep workflow
- `skills/productivity/scheduled-notifications/` — launchd + iMessage recurring notification guide
- `skills/productivity/macos-calendar-automation/` — AppleScript Calendar.app automation pitfalls
- `skills/devops/macos-activity-forensics/` — read-only CallHistoryDB/SQLite/log forensics

## Install into Hermes

Set `HERMES_SKILLS` to your Hermes skills-canonical directory (for example,
`~/.hermes/skills` or a dedicated profile's `~/.hermes/profiles/<profile>/skills`).

### Option A — Symlink from a clone (recommended for easy updates)

```bash
REPO="/path/to/hermes-infra"
HERMES_SKILLS="${HERMES_HOME:-$HOME/.hermes}/skills"

mkdir -p "$HERMES_SKILLS/productivity" "$HERMES_SKILLS/devops"
ln -sfn "$REPO/skills/disability-claims"                      "$HERMES_SKILLS/disability-claims"
ln -sfn "$REPO/skills/disability-case-strategy"               "$HERMES_SKILLS/disability-case-strategy"
ln -sfn "$REPO/skills/productivity/scheduled-notifications"   "$HERMES_SKILLS/productivity/scheduled-notifications"
ln -sfn "$REPO/skills/productivity/macos-calendar-automation" "$HERMES_SKILLS/productivity/macos-calendar-automation"
ln -sfn "$REPO/skills/devops/macos-activity-forensics"        "$HERMES_SKILLS/devops/macos-activity-forensics"
```

### Option B — Copy directly

```bash
REPO="/path/to/hermes-infra"
HERMES_SKILLS="${HERMES_HOME:-$HOME/.hermes}/skills"

mkdir -p "$HERMES_SKILLS/productivity" "$HERMES_SKILLS/devops"
cp -R "$REPO/skills/disability-claims"                      "$HERMES_SKILLS/"
cp -R "$REPO/skills/disability-case-strategy"               "$HERMES_SKILLS/"
cp -R "$REPO/skills/productivity/scheduled-notifications"   "$HERMES_SKILLS/productivity/"
cp -R "$REPO/skills/productivity/macos-calendar-automation" "$HERMES_SKILLS/productivity/"
cp -R "$REPO/skills/devops/macos-activity-forensics"        "$HERMES_SKILLS/devops/"
```

## Optional: keep your case file separate

Store notices, medical records, drafts, and notes outside your Hermes profile (for example,
`~/disability-case/`) so Spotlight/Finder can index them and your private records stay separate
from the reusable skills.

## Refreshing eCFR sources

```bash
cd "$HERMES_SKILLS/disability-claims"
./scripts/refresh-sources.sh            # latest available eCFR date
./scripts/refresh-sources.sh 2026-09-14 # pin a specific issue date
```

Always verify annual dollar thresholds (SGA, TWP, work credits, SSI FBR) against the current
year's SSA COLA fact sheet (`https://www.ssa.gov/news/en/cola/`) before relying on them.

> Not legal advice. Consult a qualified attorney or accredited representative for any live
> appeal, hearing, cessation, or overpayment deadline.
