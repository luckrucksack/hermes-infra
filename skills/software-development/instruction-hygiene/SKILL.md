---
name: instruction-hygiene
description: "Use when adding to or pruning the instruction corpus."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [instructions, fleet-rules, soul, context-budget, lifecycle, maintenance]
    related_skills: [skill-sharpening, hermes-tool-load-audit, hermes-maintenance]
---

# Instruction hygiene

## When to Use

- Adding, changing or deleting a rule in `~/.hermes/fleet-rules.md`, a profile `SOUL.md`, or a
  memory file (`MEMORY.md` / `USER.md`).
- A smell-test pass over the corpus — the procedure below.
- A rule that keeps being re-explained, or an always-on file that has grown past what it was.

The always-on instruction files are the most expensive surface on the machine: they load into every
session of every profile, so every line is paid on every task whether or not it applies. This skill
is how that surface is kept small and honest. Skill *bodies* are `skill-sharpening`'s job; the token
economics of the whole tool load is `hermes-tool-load-audit`'s.

## The layer map — route every instruction to the one place it loads

| the instruction | where it lives | how it loads |
|---|---|---|
| a law that must hold every time | the check itself (a tool/script), named in a `check:` line | runs, or refuses |
| a universal behavior or style rule | `fleet-rules.md` (synced into every SOUL.md) | always-on |
| a bot's identity, job, or domain rules | that profile's SOUL.md, above the markers | always-on, that bot |
| a durable fact about the user or the box | `MEMORY.md` / `USER.md` | always-on |
| a procedure, doctrine, or depth | a skill | on-demand |
| a preference the model should weigh, not obey | memory, phrased as a fact | always-on, soft |
| a rule a delegated subagent must obey | a repo `AGENTS.md` in the child's workspace | into the child's prompt |

Two rules fall out of the table. **A domain rule does not belong in the fleet block** — the fleet
block reaches ten profiles with wildly different jobs, so a rule only one of them needs is dead
weight in the other nine. **A law that must hold every time is not prose** — write the check, name
it in a `check:` line, and delete the prose asking for the same thing wherever the check runs.

## The litmus test

Before a line goes in, ask: *does this change behavior it should, and does it live where it
actually gets read?* If the model would do the right thing without it, the line is dead weight.
If it belongs to a domain, it is in the wrong file. If it is a preference dressed as a law, soften
it or move it to memory.

## Lifecycle — add when it breaks twice, delete when it is learned

- Add a rule on evidence: the mistake happened twice, a review caught what the file should have
  held, or the same correction was typed in two sessions. One mistake is the task; two is a gap.
- Write the rule and the reason, in one line, in the section it belongs to. A rule with its reason
  gets applied to cases you did not foresee.
- Re-test without it after a model upgrade: delete the line, run the same kind of task, and if the
  model gets it right the line was dead weight.
- Scope a rule to the case that produced it. Name the configuration it was measured in; say plainly
  when it has never been tested outside it. A later disagreeing case re-scopes the rule in place.
- Duplication is allowed only when the two copies have different load contexts (always-on vs
  on-demand), different readers, or one is a safety floor. Otherwise it is a drift risk: pick one
  home and point the other at it.

## Procedure — the smell-test pass

1. **Inventory.** List every surface and how it loads: `fleet-rules.md` and its section sizes, each
   SOUL.md (inside vs outside the FLEET-RULES markers), every `MEMORY.md`/`USER.md`, the runtime
   injectors (`grep -rn '"context"' ~/.hermes/plugins/*/`), cron prompts, and the style checkers.
2. **Smell-test each item** on five axes: load-bearing or decoration; duplicated, and if so is the
   duplication justified; contradictory; stale (does it name a tool, file or machine that still
   exists — test every `check:` target); over-rigid (hard law where a preference or judgement
   belongs); over-optimized (machinery for something judgement covers — a checker wired into
   nothing is the tell).
3. **Classify** every item: law (needs a check) / preference (soft, memory) / procedure (skill) /
   fact (memory). Anything that is a law with no check, or a preference written as a law, is the
   finding.
4. **Propose** the leaner shape with exact text for anything gated, and a ranked cut-next list.
5. **Apply what is safe** (skills, drafts) and leave `fleet-rules.md`, SOUL.md and memory files as
   proposals — those writes are gated. A workstream reports the exact wording; the bot that started
   it lands it.

## The measured cost, and how to re-measure

`hermes prompt-size --json` builds a real inspection agent offline (no network call) and prints the
fixed prompt budget for a fresh session; `hermes -p <profile> prompt-size --json` does it for one
profile. Measured 2026-12-20 across all ten profiles, with the fleet block at 29,386 characters:

- The fleet block was 54.6% to 60.5% of the system prompt (mean 56.7%), and 34.3% to 39.1% of the
  fixed prompt once the tool schemas are counted (mean 36.9%).
- A profile's SOUL.md, which is the fleet block plus that profile's own identity head, averaged 60.0%
  of the system prompt.
- The identity head outside the markers ran from 392 characters (book-editor) to 4,174 (case-support), so the
  block is the corpus; the heads are not where the weight is.

To test a candidate rules file without touching the live one:

```
FLEET_RULES=/path/to/candidate.md ~/.hermes/bin/fleet-sync --check
```

That runs the real validator (exactly one `check:` or `prose:` per section, and every `check:` target
must exist and be executable) against all ten SOUL.md files and writes nothing. It is how a proposal
is proven landable before the coordinator lands it.

## What the 2026-12-20 diet moved, and where

The rail went from 29,386 characters in 21 sections to 20,278 in 19, with nothing that must bind
removed. The pattern to copy is that the rule stays in one line and the depth moves to the skill that
loads when that kind of work is on the table.

- Writing: three sections ("Write like a person", "Describe the thing rather than defining it by what
  it is not", "Show the honesty rather than announcing it") became one. The depth was already in
  `ai-writing-tells`, so the rail keeps the register target, the four tells by name, the em-dash ban
  and the announced-honesty ban.
- Storage: "Disappearing space is a leak until proven otherwise" and "Disk numbers carry a df pair"
  keep their principle and their check, because the four tells and the procedure were already in
  `update-storage-reclaim`.
- Verification: "A check run in the wrong place is a false verdict" keeps the three outcomes, the
  right-context rule and the timeout ban, with the measured cases now in `code-doctrine`.
- Method: the three disciplines keep their statements; the worked cases (the 1.2 dB ceiling, the
  chance floor, the record with an absent key) moved to `code-doctrine`.
- Rule-writing: "Rules are earned and enforced" keeps the lifecycle and points at `harness-retro`.
- The consent rule ("The screen belongs to the user") and the layer rule stay in the rail, shortened,
  because the violation happens inside a turn and no static check can see it.

## Pitfalls

- **`SOUL.md` does not reach a plain subagent, so neither does the fleet block.** Every child is
  built with `skip_context_files=True` and `load_soul_identity` is passed only on a profile route
  (`agent/subagents/spawn.py`), while `agent/system_prompt.py::_identity_parts` computes
  `wants_soul = load_soul_identity or not skip_context_files` — both false for a normal spawn, so
  the child gets `DEFAULT_AGENT_IDENTITY` and none of `fleet-rules.md`. What does reach it: the
  workspace `AGENTS.md`/`CLAUDE.md` (loaded with `skip_soul=True`) and the child prompt appended as
  `ephemeral_system_prompt` (appended, not a replacement). A rule that must bind delegated work
  goes in a repo `AGENTS.md`; the child-prompt route lives in an update-managed core file, so it is
  an upstream change rather than a local edit. A rule written into `fleet-rules.md` to bind
  subagents silently binds nobody, and the report that claims otherwise reads as verified.

- **The ban cluster.** Rules about how to write rules accrete fastest and read as rigor while
  costing every profile. Collapse them to one short principle in the fleet block and move the
  mechanism (the tool names, the measured examples) into a skill.
- **`check:` must name something real.** `fleet-sync` refuses a section whose `check:` target does
  not exist, and every section must end in exactly one `check:` or `prose:` line. A `check:` that
  names a tool nothing ever runs is a false claim of enforcement — either wire it into a loop or
  demote it to `prose:`.
- **Do not fork the fleet block per profile.** One synced source is the point; per-profile forks
  reintroduce the drift the sync prevents. Shrink the block and move domain clusters to skills.
- **`fleet-sync` touches only the region between the markers.** Everything else in each SOUL.md —
  the identity head, any standing rules above the markers — is left alone, so a standing-rule block
  duplicated across profiles is unmanaged and can drift.
