# Changelog — the bespoke Hermes layer

Scope: what we own and maintain by hand under `~/.hermes` — `skills-canonical/`, `scripts/`,
`bin/`, `fleet.yaml`, `fleet-rules.md`, the rail policy, the profiles' own skills and cron.
The Hermes agent itself is a source install with its own upstream changelog; the live inventory of
services, ports and jobs is `ARCHITECTURE.md` (regenerated, never hand-edited). Entries here are
newest-first and say what changed, why, and what was deliberately left alone.

## 2026-12-15 (later) — fleet.yaml caught up with the machine

The rail group went to zero, which left the declaration describing a machine that no
longer existed: 36 findings across profiles, skills, env and services. The coordinator's
rule settled each one — the live system is what exists, `fleet.yaml` is the declaration
that should describe it, and where the live thing is junk the live thing goes.

- Three real bots were undeclared (`ai-study-research-and-tutoring`, `book-editor`,
  `extremophilia-actual-play`); declared from live, blocks complete.
- Eight bespoke skills were undeclared; declared in the profile that holds them.
- Eight env keys (`GEMINI_API_KEY` in seven profiles, `GEMINI_API_KEY_2` in default) were
  undeclared; the names are declared and no value is written anywhere, not even masked.
- Four loaded launchd jobs were undeclared (`com.hermes.gh-ci-discover`, `-handle`,
  `-watch`, `com.hermes.skills-links`); declared under `default`, which is where the file
  already keeps the other host-level `com.hermes.*` jobs. Adoption preserves `services`
  by design, so these were written by hand rather than observed.
- Six `*.bak` skill entries in `machinery` and `research` were junk: each was a symlink to
  the same canonical target as its live twin, dated from a flattening update. Provenance
  established, then removed — which is what `skills-links.py --fix` does with its own
  `stray-bak` finding. Backup of the six links: `cache/scratch/bak-dirs-20261215/`.

The declaration was rewritten with `fleet-check --adopt` (its own sanctioned path, guarded
by a skills-tree consistency check), and its delta printout is the proof that nothing else
was blessed: 19 changes, all of them the items above. Result: `fleet-check` reports 0
findings with 10 profiles and 21 services declared against 10 observed profiles and 21
observed agents.

## 2026-12-15 — tool-set pass: skill corpus swept, aux rail declared, Gemini rail retired

**Skill corpus (the bespoke layer: 129 skills, update-managed ones skipped by name).**
`skill-sweep.py` took 240 linter findings to 50 without touching a rule: frontmatter hygiene,
author caps, shell-utility prose, missing `## When to Use` sections, name/dir mismatches. Then by
hand: 28 over-long descriptions cut to the 60-char index limit (the index clips past it, so the
tokens were spent and the routing signal lost), 11 dangling pointers fixed — four of which were
reference files filed under the *wrong* skill (`memory-dream` and `hermes-memory-config` held ttrpg
research) and are now linked into `ttrpg-ai-gm`, `ttrpg-vtt-table` and `ttrpg-screen-ops` — and
three oversized bodies split (see below). New skill: `skill-sharpening`, which owns the authoring
standard and `scripts/skill-sweep.py`.

**Splits.** `hermes-model-routing` 37.4k → 21.9k body + two new references
(`fallback-legs-outside-openrouter.md`, `gemini-ai-pro-credits.md`), all rules reachable.
`ttrpg-campaign-tools` (31.4k) and `ttrpg-foundry-bridge` (26.0k) split the same way by subagents.

**Aux rail.** The declared rail now lives in `aux-rail-policy.json` (authority: the 2026-12-14
routing constitution — one pipe through OpenRouter, aux slots on `z-ai/glm-5.3-flash`, NVIDIA and
Nous fallback-only). `fleet_check.py`'s rail check was generalized from "is it gemini-first?" to
"does every live slot match the declared rail?" — 74 rail-drift findings to 0 — and it now also
polices the fallback *legs*, which is how 84 aux slots carrying a `groq` leg (not a sanctioned leg)
were found and rewritten to nvidia → nous. `fleet.yaml` points at the policy file instead of
repeating per-profile counts.

**Gemini rail retired.** The 2026-12-07 Gemini-allowance exception is superseded. The music
profile's machinery was repurposed rather than deleted blind: `gemini_fleet.py`/`gemini_drift.py`
now check the one live Gemini dependency (the embedding key in `.env` + L1 vector coverage ≥90%),
`gemini_policy.json` and `GEMINI-RAIL.md` are gone with their knowledge preserved in
`hermes-model-routing/references/gemini-ai-pro-credits.md`, and the two cron jobs were retitled to
what they now measure. `gen-architecture.py`'s "Gemini aux rail" line reports the live rail.

**Fleet rules.** Two new fleet-wide rules, written in `fleet-rules.md` and propagated to all ten
`SOUL.md` files by `fleet-sync --apply`: *Know which layer a tool lives in* (update-managed vs
bespoke, checked by the new `bin/skill-layer`) and *Authority first, then make the other side match*.

**Left alone, named on purpose.** `fleet-check` still reports 13 undeclared skills, 8 undeclared env
keys, 6 `.bak` duplicates, 4 undeclared services and 3 undeclared profiles; five linter findings
remain that are the linter's own false-positive classes (example paths inside fenced code, a
`Preferences/` path matching the `references/` pattern) or skills owned by a hub-installed plugin.

**Re-run any of it:** `python3 ~/.hermes/skills/devops/skill-sharpening/scripts/skill-sweep.py`
(dry run first), `~/.hermes/bin/fleet-check`, `~/.hermes/bin/fleet-sync --check`,
`python3 ~/.hermes/scripts/gen-architecture.py`.
