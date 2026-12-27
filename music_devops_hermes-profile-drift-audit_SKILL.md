---
name: hermes-profile-drift-audit
description: Use when a profile may be missing another's skills or docs.
version: 1.0.0
author: Music
license: MIT
metadata:
  hermes:
    tags: [hermes, profiles, skills, audit, drift]
    related_skills: [hermes-tool-load-audit, complete-removal]
---

# Hermes profile drift audit

## When to Use

- The user says "don't lose stuff", "is X still installed", or "make sure this bot has
  what the other one has".
- A Hermes upgrade migrated or recreated profiles.
- A skill you expected to load returns `Skill '<name>' not found`.
- After restoring anything, to confirm nothing else drifted the same way.

A profile is not a copy of `default` — it is a separate tree that silently drifts.
Run this when the user says "don't lose stuff", "is X still installed", or after any
Hermes upgrade that migrated profiles.

## The rule that prevents false alarms

**Compare against EVERY profile root, never two.** A skill missing from the profile you
are in is usually living in another profile, or is provided by a plugin, or is in
`.archive/` on purpose. Reporting it as "lost" is wrong and destroys trust.

Roots to union before concluding anything is gone:

```
~/.hermes/skills                      # default profile
~/.hermes/profiles/*/skills           # every named profile
~/.hermes/plugins/*/skills/*          # plugin-provided skills
~/.hermes/profiles/*/plugins/*/skills/*
```

Plugin skills never appear in a profile's `skills/` dir, so a naive directory diff
reports the whole plugin skill set as missing.

## What to compare, in order

1. **Skills** — union all roots above. Split results into `.archive/` (deliberate),
   plugin-provided, and genuinely absent.
2. **Plugins** — list both `plugins/` dirs with `search_files (target='files')`; also read
   the `plugins:` block in each `config.yaml` (`enabled:` / `disabled:`). A dir on disk is
   not an enabled plugin.
3. **`.env` key NAMES only, never values.** Compare name sets and flag keys present in
   one and not the other, and keys present-but-empty. Print lengths, not contents.
4. **`config.yaml` top-level sections** — names only, then diff. Missing
   `telegram`/`discord`/`slack`/`platforms` is usually correct: most bots are not wired
   to chat platforms. Check other profiles before calling it drift.
5. **`mcp_servers`** — parse and compare; empty on both sides is normal.
6. **Docs** — `ARCHITECTURE.md`, `api_keys_reference.md`, and anything else at the
   profile root. These are the highest-value losses and the easiest to miss, because
   nothing breaks when they are gone.
7. **Cron** — `cron/jobs.json`. A profile with no file simply has no jobs of its own;
   check `profile` fields in the default roster before assuming jobs were dropped.

## Recovering deleted skills

The pre-update archive is the real backup:

```
~/.hermes/backups/pre-update-<date>.zip
unzip -l "$Z" | awk '{print $4}' | grep -E 'skills/.*/SKILL\.md$'
```

Diff that inventory against today's union. Then extract and install:

```
unzip -q -o "$Z" "<prefix>skills/<name>*" -d /tmp/restore
cp -R /tmp/restore/<...>/<name> ~/.hermes/skills/<name>
```

`~/.hermes/.curator_backups/blobs/` holds content-addressed version history — grep
`^name:` in each blob to identify it. It stores *versions*, not deleted skills, so it
will not recover a removal.

## Stale docs are a bug, not a nuisance

`ARCHITECTURE.md` opens with "everything here is current and real. Read it, then act."
When it is stale, every LLM that reads it acts on wrong facts. Re-verify at minimum:
Hermes version + commit, the profile roster, memory char limits, the cron roster with
enabled/disabled state, and which ports are actually listening. Then fix it in the
source profile too — a stale doc left in `default` keeps poisoning the fleet.

## Pitfalls

- Broken symlinks under `~/.hermes` crash naive `os.walk` size loops. Wrap
  `os.path.getsize` in try/except.
- `~/.hermes` contains shared runtime (`bin`, `node`, `tools`, `installs`, `searxng`,
  `gateway`, logs). Those are not per-profile content — skip them or the diff is noise.
- Do not copy `.env` values between profiles to "sync" them. Shared model keys are
  already in both; the differences are per-bot channel credentials that belong to
  whichever bot was actually connected.
