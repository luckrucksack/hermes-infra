---
name: skill-sharpening
description: "Use when sharpening a skill: split, trim, lint, place it."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [hermes, skills, authoring, tokens, maintenance]
    related_skills: [hermes-tool-load-audit, hermes-maintenance]
---

# Skill sharpening

## When to Use

Use when sharpening a skill: split, trim, lint, place it.

A skill that is too long, a skill corpus that needs a hygiene pass, a skill whose rules no longer
match the system, a new skill that must survive updates. The always-on surfaces and the token
economics are `hermes-tool-load-audit`'s job; this skill is how a skill gets *written and fixed*.

## What a skill is for

A skill is a tool the model loads on demand, so its description is the trigger and its body is what
the model carries for the rest of the session. That gives three costs to watch, all measurable:

- **The description rides every call, forever.** Cap 60 chars (`SKILL_PROMPT_DESC_LIMIT` in
  `hermes-agent/tools/skill_linter.py`); the index clips past it, so an 80-char description spends
  tokens and still loses the tail. Shape: `Use when <trigger>. <behavior>.` never the category
  name, which the index already shows.
- The body is carried once loaded: every rule in it is paid on every later call of that session.
- **A reference is paid only when read**, which is why depth belongs there.

The gate is mechanical: `_BODY_SOFT_BUDGET_CHARS = 24_000`, `_MAX_REFERENCE_FILES = 60`, required
`## When to Use`, no `README.md` in a skill dir, no dangling reference pointer. Run the
linter on any skill you touch (below); a finding you can justify is fine, a finding you didn't look
at is not.

## Structure a procedure as a ladder

A skill that walks a multi-step job hands the model every step at once, including the destructive
ones. Grant capability as the workflow reaches it: order the steps so a delete, a force-push or a
deploy appears only after the checks that justify it, and name what must be true before that step
runs. A fifteen-step job written as one flat list gives the model the delete before it has the
inventory. Same instinct as `hermes-tool-load-audit` (belt vs van) and the core's "capability lives
at the edges": the model should be holding the step it is on, not the whole toolbox.

## Name the layer before you edit

Half of this machine's skills are replaced by the updater. `~/.hermes/bin/skill-layer <name|path>`
answers **update-managed** / **bespoke** / **unknown**:

- update-managed: a name in `~/.hermes/skills/.bundled_manifest`, a hub-installed plugin's
  skill, anything under `~/.hermes/hermes-agent/`. An edit is reverted at the next update and the
  report that said "fixed" becomes false. The fix is an upstream PR (gated, ask first) or a bespoke
  sibling that carries our version of the rule.
- bespoke: `skills-canonical/`, a profile's live skills, our own plugins, `~/.hermes/scripts`,
  `~/.hermes/bin`. Ours to change.

`~/.hermes/skills/` is a symlink farm into `skills-canonical/` (managed by `.links-state.json`), and
the ttrpg skills are symlinks into `~/ttrpg_gm/bot/skills/`. Edit through either path, but never
rename a skill's directory: the farm's links point at the old name and the skill disappears.
Fix a name/dir mismatch by changing the frontmatter `name:` to match the directory.

## Splitting a body: rules stay, depth moves

The rule that keeps a split honest: **the body keeps every rule that must fire in the moment**,
triggers, non-negotiables, ordered procedures, gates, fail-loud checks, the pitfall that changes the
next action. Depth moves: worked examples, format specs, per-topic background, measurement
forensics, provider surveys, incident detail.

- One file per topic, linked from the body at the point of need as `references/<topic>.md`.
- **One level deep.** A reference must not point at another reference: inline what it needs.
- **Nothing is dropped silently.** If a rule looks thin enough to drop, keep it or name it in the
  report. A rule that cannot stand without its story gets the rule, not the story.
- References are a place to *land* a rule, not a place to lose it: after a split, prove reachability.

## The sweep, for a corpus, not a single skill

`scripts/skill-sweep.py` fixes the mechanical findings across every bespoke skill: frontmatter
hygiene (`version`/`author`/`license`/`metadata.hermes.tags`), author-caps (`Hermes` → `Hermes
Agent`), shell-utility prose (naming a shell tool in prose where the native tool is meant), the
missing `## When to Use` section (it
relabels existing trigger prose rather than duplicating it), and name/dir mismatch behind
`--rename-dirs`. Update-managed skills are skipped by manifest name.

```bash
python3 <skill>/scripts/skill-sweep.py              # dry run — read this before applying
python3 <skill>/scripts/skill-sweep.py --apply      # rewrite
```

Snapshot first (`tar czf` the SKILL.md set), apply, then re-lint and compare counts. The first real
run of this pass took the bespoke layer from 240 findings to 50; the rest were the judgement
findings the sweep deliberately does not guess at (over-long descriptions, dangling pointers, bodies
over the gate).

## Verify: three checks, all mechanical

```bash
# 1. the linter, on one skill or the whole bespoke layer
cd ~/.hermes/hermes-agent && python3 -c "import sys; sys.path.insert(0,'.'); from pathlib import Path; from tools.skill_linter import lint_skill; [print(f.severity, f.rule, f.message) for f in lint_skill(Path('<skill>/SKILL.md'))]"

# 2. body size after the frontmatter — must be under 24,000
python3 -c "import re,pathlib; t=pathlib.Path('<skill>/SKILL.md').read_text(); print(len(t.split('---\n',2)[2]))"

# 3. reachability after a split — every bold label/heading from the ORIGINAL still appears in the
#    new body or a reference. Keep a copy of the original, then:
#    extract r'^- \*\*(.+?)\*\*' from it, normalise both sides with re.sub(r'[^a-z0-9]','',s.lower()),
#    and print the bullets whose first four distinctive words are absent. Anything listed is either
#    a real loss (restore it) or a rephrasing (confirm by eye) — never both at once.
```

A split is not done when the body is short; it is done when the linter is clean, the body is under
the gate, and reachability says nothing was lost.

## Test the trigger, not just the linter

Before closing a skill, read its description cold against three phrasings Chris would actually type
and check it is the one that matches; a description that only matches its own title never fires.
When the skill has a verifiable output, run one representative prompt with the skill and one
without it and compare: if the answer is as good without it, the body is not earning its load.
This is Anthropic's `skill-creator` loop (draft, test prompts, compare, rewrite); the linter and
reachability checks cannot see whether the skill triggers or helps.

## Pitfalls

- Don't hand-edit `.bundled_manifest`: it is the updater's integrity list, flat `name:md5`
  text (not JSON; `json.load` on it raises `Expecting value: line 1 column 1`).
- **The linter reads fenced code blocks for dangling pointers** (`_check_body` uses the raw body for
  that rule, not the prose-only view). Example paths in a `bash` block (`./assets/<file>`) get
  flagged as missing skill files. Rewrite the example to use a variable it defines (`ASSETS=./assets`,
  then `$ASSETS/lyrics.txt`) rather than contorting the lesson.
- **Two false-positive classes are the linter's, not the skill's:** a path containing `Preferences/`
  matches the `references/` pattern, and a cross-skill pointer (`other-skill`'s own reference file) is
  read as local. Name the skill in prose instead ("the `hermes-memory-config` skill's `x.md`
  reference"). Do not patch the linter, it is update-managed.
- **A rule moved into a reference is still a rule.** If the reference file is a symlink into a
  project repo, the pointer resolves only while that link exists; recreate it if the link farm is
  ever rebuilt.
- **`## When to Use` is not decoration.** The linter requires it because a loaded skill must open with its trigger; when trigger prose already exists in the first paragraph, insert the heading above it rather than writing a second copy that can drift from the first.
- **A skill that names a tool or log that does not exist is fiction.** The next session hits the missing binary in the middle of the task and cannot tell a real gap from a broken skill; before publishing, run every command and open every file the skill names, build the missing piece to the contract the skill states, and smoke-test it before it ships.
