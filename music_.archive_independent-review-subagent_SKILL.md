---
name: independent-review-subagent
description: Use when fresh-eyes adversarial review of work is wanted.
---

# Independent Review Subagent

## When to use
- User asks for a second opinion, fresh perspective, critical eye, "firm but fair" review, or independent audit of work (PRs, fixes, infra changes, decisions).
- As a checkpoint after a big push of work, before shipping/merging.
- This user asks for it by name ("spin up another agent with a fresh perspective") — treat it as a standard workflow, not a one-off.

## Why isolation is the mechanism
A `delegate_task` child has ZERO shared history. That is the point: it cannot confirm your blind spots because it never saw your reasoning. Give it the CLAIMS and the PROOF LOCATIONS, not your conclusions — then instruct it to verify every claim against the actual artifacts. Never write your conclusions into the brief expecting agreement.

## The charter (what goes in the brief)
1. **Stance line**: "You are an independent reviewer with NO prior involvement. Assume the work contains serious errors until you verify otherwise. Everything below is CLAIMED."
2. **Verify list**: exact repo paths, git commands (`git diff origin/master...HEAD`, `git show <sha>`, `git log`), files to read, live process evidence to check.
3. **Hunt list**: what to attack specifically — edge cases in every branch of the logic, sibling paths with the same defect class, vacuous tests (do they fail-without-fix by construction?), false claims in your own writeups, over-engineering, process compliance with the repo's own AGENTS.md/GUIDELINES.md, and "what the work missed entirely".
4. **Constraints**: what it must NOT do and why (test suites that crash the tool layer, network calls, installs, slash-path executables under a live gateway). Read-only unless the review genuinely needs a side effect.
5. **Output contract**: severity-ranked findings (BLOCKER / MAJOR / MINOR / NIT), each with what / evidence (file:line) / why it matters / recommended action; an explicit "could not verify" list; a verdict paragraph. Full doc written as an artifact (this user: ~/workspace/), compact summary returned.

## Cost bounding (hard requirement for this user)
- Read-only briefs; targeted reads over whole-file dumps.
- The child inherits your model — cheap model = cheap review. Report actual calls/duration to the user.
- Monitor the live transcript (path from the delegate result: `~/.hermes/cache/delegation/live/<id>/task-0.log`). Tail it once mid-run; looping or re-reading the same files = pull the plug.
- A bounded review costs far less than the work it audits — say so when the user worries about spend, with the transcript as receipts.

## User-facing flow (this user's preferences)
- Explain the reviewer's design FIRST (skills, abilities, framework, why isolation matters) before spawning — the user explicitly wants the rationale, not just the action.
- After the review lands: relay findings with YOUR independent assessment of each (agree/disagree + why) — never parrot. Act on actionable findings immediately (fix, verify, commit). Correct the public record when the review disproves a claim you made (PR threads included).
- The reviewer's findings are CLAIMS too: verify the MAJORs yourself before acting. In one session the reviewer missed that a re-added regression test would fail on current upstream code; the catch came from running the verification the reviewer couldn't run.

## Pitfalls
- Reviewer may overstate severity — weigh against the actual deployment (e.g., "fail-open upstream" vs "safe on this deployment") and say so in the relay.
- Don't let the reviewer's constraints block your own verification — if it couldn't run tests, run them yourself (or direct module-level verification) once the environment allows.
- The review doc is the durable artifact; keep it in ~/workspace/ per the artifact-first convention.
- A good reviewer will find real mistakes in your work. That is success, not failure — the user's standard is evidence over ego.

## Brief skeleton (expand per task)
```
You are an independent reviewer with NO prior involvement... Assume the work contains serious errors until you verify otherwise.
## Background (claimed) — story + claims, labeled as claims
## Your review protocol — verify list (paths, git commands), hunt list
## Constraints — must-NOT list + concrete reason for each
## Output — severity-ranked doc at <path>, verdict paragraph, could-not-verify list, compact summary return
```
