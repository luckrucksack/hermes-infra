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

- Adding, changing or deleting a rule in `~/.hermes/doctrine.md`, a profile `BOT.md` or `SOUL.md`, or a
  memory file (`MEMORY.md` / `USER.md`).
- A smell-test pass over the corpus: the procedure below.
- A rule that keeps being re-explained, or an always-on file that has grown past what it was.

The always-on instruction files are the most expensive surface on the machine: they load into every
session of every profile, so every line is paid on every task whether or not it applies. This skill
is how that surface is kept small and honest. Skill *bodies* are `skill-sharpening`'s job; the token
economics of the whole tool load is `hermes-tool-load-audit`'s.

## The layer map: route every instruction to the one place it loads

| the instruction | where it lives | how it loads |
|---|---|---|
| a law that must hold every time | the check itself (a tool/script), named in a `check:` line | runs, or refuses |
| a universal behavior or style rule | `doctrine.md` (composed into every profile's `SOUL.md` by `gen-architecture.py`) | always-on |
| a bot's identity, job, or domain rules | that profile's `BOT.md` (composed into its `SOUL.md`) | always-on, that bot |
| a durable fact about the user or the box | `MEMORY.md` / `USER.md` | always-on |
| a procedure, doctrine, or depth | a skill | on-demand |
| a preference the model should weigh, not obey | memory, phrased as a fact | always-on, soft |
| a rule a delegated subagent must obey | a repo `AGENTS.md` in the child's workspace | into the child's prompt |

Two rules fall out of the table. **A domain rule does not belong in the fleet block**, the fleet
block reaches ten profiles with wildly different jobs, so a rule only one of them needs is dead
weight in the other nine. **A law that must hold every time is not prose**, write the check, name
it in a `check:` line, and delete the prose asking for the same thing wherever the check runs.

## The litmus test

Before a line goes in, ask: *does this change behavior it should, and does it live where it
actually gets read?* If the model would do the right thing without it, the line is dead weight.
If it belongs to a domain, it is in the wrong file. If it is a preference dressed as a law, soften
it or move it to memory.

## Lifecycle: add when it breaks twice, delete when it is learned

- Add a rule on evidence: the mistake happened twice, a review caught what the file should have
  held, or the same correction was typed in two sessions. One mistake is the task; two is a gap.
- Write the directive for unambiguous execution: a complete sentence that names the condition it
  applies to and the concrete action to take. Do not lean on a metaphor, a slogan, a rhetorical
  contrast or an unexplained shorthand, and do not treat a human's ability to infer the intended
  meaning as proof the instruction is specified. An instruction set written in a compressed register
  teaches the model that register, so the style feeds itself into later rules.
- Write the rule and the reason, in one line, in the section it belongs to. A rule with its reason
  gets applied to cases you did not foresee.
- Re-test without it after a model upgrade: delete the line, run the same kind of task, and if the
  model gets it right the line was dead weight.
- Scope a rule to the case that produced it. Name the configuration it was measured in; say plainly
  when it has never been tested outside it. A later disagreeing case re-scopes the rule in place.
- Duplication is allowed only when the two copies have different load contexts (always-on vs
  on-demand), different readers, or one is a safety floor. Otherwise it is a drift risk: pick one
  home and point the other at it.

## Procedure: the smell-test pass

1. **Inventory.** List every surface and how it loads: `doctrine.md` and its section sizes, each
   profile's `BOT.md` head, every `MEMORY.md`/`USER.md`, the runtime
   injectors (`grep -rn '"context"' ~/.hermes/plugins/*/`), cron prompts, and the style checkers.
2. **Smell-test each item** on five axes: load-bearing or decoration; duplicated, and if so is the
   duplication justified; contradictory; stale (does it name a tool, file or machine that still
   exists, test every `check:` target); over-rigid (hard law where a preference or judgement
   belongs); over-optimized (machinery for something judgement covers, a checker wired into
   nothing is the tell).
3. **Classify** every item: law (needs a check) / preference (soft, memory) / procedure (skill) /
   fact (memory). Anything that is a law with no check, or a preference written as a law, is the
   finding.
4. **Propose** the leaner shape with exact text for anything gated, and a ranked cut-next list.
5. **Apply what is safe** (skills, drafts) and leave `doctrine.md`, `SOUL.md` and memory files as
   proposals, those writes are gated. A workstream reports the exact wording; the bot that started
   it lands it.

## The measured cost, and how to re-measure

`hermes prompt-size --json` builds a real inspection agent offline (no network call) and prints the
fixed prompt budget for a fresh session; `hermes -p <profile> prompt-size --json` does it for one
profile. Two measurements, both worth keeping because the share moved as the rail shrank. Measured
2026-12-20 across all ten profiles, with the fleet block at 29,386 characters:

- The fleet block was 54.6% to 60.5% of the system prompt (mean 56.7%), and 34.3% to 39.1% of the
  fixed prompt once the tool schemas are counted (mean 36.9%).
- A profile's SOUL.md, which is the fleet block plus that profile's own identity head, averaged 60.0%
  of the system prompt.
- A profile's `BOT.md` head ran from 178 characters (book-editor) to 3,921 (ssdi), so the
  block is the corpus; the heads are not where the weight is.

Re-measured 2026-12-22 on `bosgame-b1` after both diet passes, with the rail at 10,353 characters:
`doctrine.md` is 30.1% of the 34,379-character system prompt and 16.8% of the 61,493-character fixed
prompt (19 tools, 27,152 bytes of schemas). The tool schemas are now the larger half of the fixed
prompt, which is the reason a rule that must survive context load cannot rely on being at the top.

To test a candidate rules file without touching the live one, run the real validator against the
candidate text (exactly one `check:` or `prose:` per section, and every `check:` target must exist and
be executable). It is how a proposal is proven landable before the coordinator lands it:

```
python3 - <<'EOF'
import importlib.machinery, importlib.util
l = importlib.machinery.SourceFileLoader("ga", "/Users/chriscoon/.hermes/scripts/arch/gen-architecture.py")
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("ga", l)); l.exec_module(m)
print("\n".join(m.doctrine_problems(open("/path/to/candidate.md").read())) or "ok")
EOF
```

`doctrine_problems` was `fleet-sync`'s gate and moved here with the join. `gen-architecture.py` has no
dry-run flag, so importing the function is the way to check a candidate without writing a SOUL.md.

## What the diet moved, and where

Two passes, both measured. The 2026-12-20 pass took the rail from 29,386 characters in 21 sections to
20,278 in 19. The 2026-12-21/22 pass renamed it `doctrine.md`, moved the join into `gen-architecture.py`
and merged further: 12 sections, 10,353 characters, 1,645 words, six `check:` lines and six `prose:`
lines (measured 2026-12-22). The pattern to copy is that the rule stays in one line and the depth moves
to the skill that loads when that kind of work is on the table.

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
  `wants_soul = load_soul_identity or not skip_context_files` both false for a normal spawn, so
  the child gets `DEFAULT_AGENT_IDENTITY` and none of the rail. What does reach it: the
  workspace `AGENTS.md`/`CLAUDE.md` (loaded with `skip_soul=True`) and the child prompt appended as
  `ephemeral_system_prompt` (appended, not a replacement). A rule that must bind delegated work
  goes in a repo `AGENTS.md`; the child-prompt route lives in an update-managed core file, so it is
  an upstream change rather than a local edit. A rule written into `doctrine.md` to bind
  subagents silently binds nobody, and the report that claims otherwise reads as verified.

- **The ban cluster.** Rules about how to write rules accrete fastest and read as rigor while
  costing every profile. Collapse them to one short principle in the fleet block and move the
  mechanism (the tool names, the measured examples) into a skill.
- **`check:` must name something real.** `gen-architecture.py`'s `doctrine_problems` refuses a section whose `check:` target does not exist, and every section must end in exactly one `check:` or `prose:` line. A `check:` that names a tool nothing ever runs is a false claim of enforcement, either wire it into a loop or demote it to `prose:`.

- **A shared fleet file is edited by read-modify-write.** Hand another actor a diff against the live file, or have it read the file in the same pass. A whole-section or whole-file replacement composed from an earlier read silently reverts whatever landed in between, and nothing flags it.
- **Write a directive so it can be executed, not just understood.** State the behavior, its scope and its exceptions in complete sentences, with concrete actions; no metaphor, slogan, rhetorical contrast or unexplained shorthand. A rule whose intent a human can infer is not yet specified for the model that has to apply it later. The test: a model given only the rule, plus one scenario, can say what it would do.
- **Do not fork the rail per profile.** One generated source is the point; per-profile forks reintroduce the drift the generation prevents. Shrink the block and move domain clusters to skills.
- **A `SOUL.md` is generated, not edited.** `gen-architecture.py` composes every profile's `SOUL.md` from `doctrine.md` plus that profile's `BOT.md` and the ARCH pointer, on every change, so a hand edit is overwritten. `fleet-sync`, `fleet-rules.md` and their launchd job are retired: the file survives on disk, nothing reads it, and naming it as the always-on home is how a dead file gets cited as authority.
