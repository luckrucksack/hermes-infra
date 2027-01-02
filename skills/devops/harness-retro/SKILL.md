---
name: harness-retro
description: "Use for retros: propose, land, evaluate harness changes."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [retro, self-improvement, harness, sessions, evaluation, ledger]
metadata:
  hermes:
    tags: [retro, self-improvement, harness, sessions, evaluation, ledger]
    related_skills: [instruction-hygiene, code-doctrine, skill-sharpening, memory-dream, broken-first-then-fix]
---

# Harness retro: turn session friction into evaluated changes

The harness is everything an agent runs inside: SOUL and the doctrine rail, skills, scripts, configs, hooks, launchd gates, and each repo's own AGENTS.md / CI / lint setup. A retro reviews real sessions, proposes harness changes from what actually happened, lands them through the normal gates, and evaluates each landed change on later sessions, removing what does not help.

Origin: Matt Pocock's `/retro` skill (github.com/mattpocock/skills, MIT), studied by Treude & Baltes in "How Do Coding-Agent Harnesses Self-Evolve?" (arXiv:2610.34938, 2026). Their finding shapes this skill: of seven evaluated changes, two eliminated the targeted problem, one reduced it, four changed nothing, and some added work on unrelated tasks. Proposing changes is easy; knowing they helped is the hard part. Numbers and study design: `references/paper-notes.md`.

## When to use

- The user says "run a retro", or a large session or workstream closes.
- Friction recurs: the same mistake or correction happens a second time. This skill is the operating loop for the fleet rule "Rules are earned and enforced" the second occurrence is the trigger, and the change it produces carries its evidence and its re-test date.
- Before a retro, run `~/.hermes/bin/complaint-check`. It reads `~/.hermes/retros/complaints.jsonl` and prints every key seen twice or more, exiting 1 when one is found and 2 when the log cannot be read. Record a complaint whenever Chris corrects or complains, even when no retro is running: `~/.hermes/bin/complaint-check add --key "short normalized phrase" --quote "his exact words"` (adds the line and says when the key has repeated). Write the key as the kind of thing, not the instance; a key on its second line is this skill's trigger.
- Before minting a new rule, gate or skill from a hunch: run it through this loop instead of adding prose directly.
- First check the ledger: evaluations may be due (step 5).

## The loop

### 1 · Gather evidence (the agent does everything here)

Before the work starts, smoke-test every tool and log the loop names: an empty complaints log exits 0, a repeated key exits 1, an unreadable log exits 2. A skill that names a missing tool is a gap in the loop, not a blocker: build it to the contract the skills state, test that contract, and land it on every machine the loop runs on.

Work from primary records, never from memory of the session: session history (`session_search`), workstream reports (`work_read`), hook outputs, `hermes logs errors`, pruned tool results under `~/.hermes/cache/pruned/`. For each candidate finding, capture the exact event: what was tried, what failed or repeated, what it cost (attempts, minutes, tokens), and where in the record it lives (session id plus the quote). A finding with no session event is not a finding.

### 2 · Propose

Numbered proposals, most severe first. Each carries:

- What happened: the session event, one line, with its session reference.
- Change: the concrete edit (file path or area), in the mechanism class that fits:
  - *navigation pointer*: a signpost so the right file or tool is found first;
  - *executable check*: an alarm that fires on the mistake (script, gate, lint, test, launchd hook);
  - *instruction*: a rule for judgment calls no check can enforce;
  - *information access*: a view the agent lacked (a log, a permission, a config);
  - *tool/config*: a small change that makes the path cheaper.
- Recurrence criterion: the observable action this change should prevent, written so a later session can be checked against it ("session runs X without first checking Y"). No criterion, no proposal.
- Cost: what it adds (run time, tokens, attention), honestly.

Rules that bind the proposals:

- **Experience-driven only.** A proposal justified without a session event (a "good practice regardless") is marked *prior-driven*, listed last, and does not land on its own: it waits for a real occurrence. In the study, 18 of 19 such proposals were generic lint advice, and the one implemented was never read by later sessions.
- **A check must be able to fail.** Before keeping any executable check, fire it once against a real case and watch it fail. If its tools are absent or it can never fire, it is dead weight (only 9 of 38 studied checks could fire as written).
- **Prefer a check over an instruction** when the violation is mechanical; keep instructions for genuine judgment calls.
- **Scope the knowledge to what travels.** A pointer to the test runner travels across tasks; a list of one environment's failing tests does not cover later ones (every no-effect case in the study was an incomplete list).
- **Measure, do not assume.** The studied change that removed a failed command also bundled a second instruction; median session time rose from 88 to 156 seconds, with no consistent task-success gain.

### 3 · The user's part (hold their hand)

They read a plain-language report, not this skill. Format for them:

1. What I found: one line per item, in their terms, no mechanism jargon.
2. What I will change, what it prevents, what it costs, my recommendation.
3. Only where a real fork exists (their taste, their priorities, anything visible in their workflow): one question with the recommended option first. Everything safe, reversible and host-local lands without asking, that is the standing rule.

They never run commands, edit files, read diffs, or debug. If a proposal would need any of that from them, it is not finished, finish it or drop it. Plain-words mapping for the report: navigation pointer → "a signpost so I stop hunting"; executable check → "an automatic alarm when this happens"; instruction → "a rule for cases an alarm can't catch"; information access → "showing myself a file I couldn't see"; tool/config → "a small tool change that makes this cheaper".

Gated files: `doctrine.md` and any `SOUL.md` are landed by the coordinator through the landing process (backup, gated script, verification), a workstream proposes, never writes them. Same for anything irreversible, cross-machine, or credential-touching.

### 4 · Land, then ledger

Land accepted changes the way the fleet already lands things: dry-run when a script exists, prove the check can fail, verify after. Record every proposal in the ledger, landed or not:

`~/.hermes/retros/ledger.jsonl` append-only, one JSON object per line, never rewrite a line (corrections are new lines):

```
{"ts": "2026-12-17T08:00:00-08:00", "id": "R-20261217-01", "event": "proposed", "proposal": "one line", "mechanism": "check", "evidence": "session 20261216_215435 — <quote>", "criterion": "observable action", "where": "path or area"}
{"ts": "...", "id": "R-20261217-01", "event": "landed", "where": "path", "how": "one line"}
{"ts": "...", "id": "R-20261217-01", "event": "rejected", "where": "path or area", "why": "one line — why it did not land"}
{"ts": "...", "id": "R-20261217-01", "event": "evaluated", "verdict": "eliminated|reduced|no-change|added-work|not-encountered", "sessions": ["..."], "notes": "one line"}
{"ts": "...", "id": "R-20261217-01", "event": "kept|revised|removed", "notes": "one line"}
```

Not-landed proposals get `rejected` with the reason, the reason matters, it stops re-proposing. Full retro reports: `~/.hermes/retros/YYYYMMDD-<slug>.md` numbered proposals, decisions, evidence refs.

Prove it where it runs. On a two-machine fleet `sync-defining.sh --apply` publishes skills and the repo in one command, but not `bin/` or `retros/`; copy those to the peer and run the new tool's check there before you report. A tool that exists on one machine only is a tool the other machine cannot use.

## Backward pass: revisit what a change made stale

A rule or mechanism changes in the present; artifacts written earlier still describe the old way. Run this after landing a rule change, a mechanism or config-key change, or a retirement (trigger on that event, never on a clock), and before step 5 of a retro.

1. Write the change as concrete search strings: the old key, flag, command, path, version or rule wording, and the replacement. Intent is not searchable.
2. Search the artifacts we author, not just the file that changed: `skills-canonical/`, `bin/`, `scripts/`, `cron/`, profile configs, `BOT.md`, `hermes-infra/docs/`, and each project's `AGENTS.md`.
3. Classify every hit: **stale** (still calls or states the old way: edit), **contradiction** (states the opposite of the current rule: edit), **historical** (a ledger, retro report, changelog or quotation that keeps the old wording on purpose: leave). Name file and line for each.
4. Propose each edit as a numbered proposal, same shape as step 2: what it says now, what it should say, why the current rule makes it wrong. Land host-local reversible edits in one focused commit per artifact.
5. Verify: re-grep the old strings, confirm no live hit remains (historical hits listed by path with the reason), and that each edited artifact still loads (skill frontmatter parses, script's check runs).
6. Report strings searched, files edited, and hits left as historical. A pass that found nothing says so with the strings it searched; it adds no rule about backward passes.

### 5 · Evaluate, then keep / revise / remove

Every retro starts by checking the ledger for evaluations due. A landed change is evaluated when later sessions meet its criterion:

- Find later sessions where the targeted problem could arise. Check three things: did the problem occur; did the session consult the change; did the action still happen.
- If the problem never arose in later sessions, the evaluation is *not informative*: record `not-encountered` and keep it open. No data is not success (5 of 13 studied evaluations were uninformative this way).
- Where cheap and safe, compare with and without the change (the same task on a copy, change disabled); never on live work.
- Verdicts: `eliminated` / `reduced` / `no-change` / `added-work`. A change that makes unrelated sessions do extra work is a failure even if it sometimes helps: the study caught exactly that.
- No-effect changes are removed by default, and the removal is recorded. "It doesn't hurt" is not a keep reason; standing text costs every session.
- A model change is an evaluation trigger for everything in the ledger, the same as the fleet rule's re-test after upgrades: delete and re-test; if the problem does not come back, the change was dead weight.

The loop is the point: propose → land → evaluate → remove. A retro that only adds things is not running this skill.

## Pitfalls

- **A ledger entry whose target is gone is not an open proposal: close it as rejected/superseded.** A proposal pointing at a file or rule that was retired should be closed with that reason the same sitting; left open it gets re-proposed or re-evaluated against a target that no longer exists, and the next retro burns evidence time re-reading it.

## Scope honesty

The study ran on Claude Code with SWE-bench issues; this fleet is a different harness. What transfers is the loop's shape and the failure modes, not the numbers. Per the fleet's anti-over-generalization rule, treat every finding here as evidence about the configuration measured, and re-scope when this fleet's own ledger disagrees.

## Related

- `instruction-hygiene` where additions to the instruction corpus go; this skill decides whether a change is earned.
- `code-doctrine` the code standard any code change here must follow.
- `skill-sharpening` the authoring standard when a proposal creates or edits a skill.
- `memory-dream` memory consolidation; this skill is the same idea for the harness.
- `broken-first-then-fix` report before working around; a retro is how the report becomes durable.
