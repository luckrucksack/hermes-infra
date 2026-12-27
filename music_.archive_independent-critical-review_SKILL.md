---
name: independent-critical-review
description: "Review work you didn't author OR your own analysis: verify claims against evidence, code, or logic."
---

# Independent Critical Review

Use when asked to act as an independent/skeptical reviewer of work you did NOT author: a bug-fix PR, a security/crash fix, an ops watchdog, a subagent's deliverable. The deliverable is a severity-ranked findings document with a verdict — not inline comments, not rubber-stamping. Assume the work contains serious errors until each claim is verified against the actual code. Be firm but fair: no rubber-stamping, no gratuitous negativity.

## Core stance

- Treat every statement in the task/PR body as a CLAIM. Verify each against code, diffs, git history, and live process state. Evidence is `file:line` — not "the author said so".
- The author's framing of the bug and the fix is often subtly wrong (wrong trigger condition, wrong "only writer", stale timeline). Finding where the framing is wrong is usually where the real findings are.
- Never run tests you're not allowed to run, and never fabricate test results. Reason through red-without-fix by construction instead, and say explicitly what you could not verify.
- **Self-critique of analysis/architecture is governed by the same stance**: your own research findings, architecture proposals, and written analysis are CLAIMS until verified against evidence. The format below differs from code review because the evidence base is different (logic, consistency, completeness rather than code paths).

## Workflow

1. **Enumerate the claims, then verify branch reality first.** Claimed commit hashes go stale after rebases/force-pushes — check `git log --oneline origin/master..HEAD` and `git diff origin/master...HEAD` yourself. Also check `git status` for uncommitted work (a "committed fix" that's actually uncommitted is a deployment-critical fact).
2. **Hunt the failure classes** (see `references/verification-playbook.md` for recipes):
   - Fail-open paths inside fail-closed logic: walk EVERY branch of the new error handling. Is there any path from the guarded condition to the action it was meant to prevent?
   - The trigger condition: is the flag/state the fix keys on actually SET for the scenario the fix claims to address? Grep ALL writers of the flag, not just the one the author mentions. (Classic miss: flag written only by the in-process path; gateway/remote path never stamps it → fix inert for the exact scenario in the PR body.)
   - Sibling call sites: grep for other callers of the shared function the fix guards. If the fix lives in one handler but a sibling entry point calls the same turn-start/run function unguarded, that's a class-fix gap — MAJOR per most contribution guidelines unless named out of scope.
   - Fast-path vs fallback: if the logic reads from an index AND a full scan, verify BOTH carry every field the logic depends on (e.g. `session_source` in index entries). A fast path that drops a field silently bypasses the new logic.
   - Sub-claims: "X is the only writer of Y" — grep for all writers; this claim is frequently false and the second writer usually changes the semantics of the exclusion logic.
3. **Review tests you cannot run.** For each test: what does the code do PRE-fix, and would the assertion fail? Tests that pass both with and without the fix are pin tests — legitimate, but they don't prove the fix; say so. Check harness fidelity: does the error helper the code actually calls reach the fake? (e.g. `bad()` delegates to `helpers.j`, not the patched `routes.j` — the status assertion only works because `helpers.j` calls `handler.send_response(status)` first). Check which code path the fixtures actually exercise (memory vs index vs sidecar) — the docstring's claim about the harness may be wrong.
4. **Verify ops/process claims with process evidence.** "The running service still executes old code" → compare `ps -p <pid> -o lstart=` against file mtimes (`stat -f '%Sm %N' -t ...`). Claimed timelines ("updated at 01:29") almost never match artifacts — compare against git commit times (`git log -1 --format=%ct`), process starts, cron outputs. Run ops scripts in DRY_RUN mode when safe and verify healthy-silent paths.
5. **Check process/compliance:** repo AGENTS.md / CONTRIBUTING.md / GUIDELINES.md rules (one-logical-change, docs updates, CHANGELOG ownership, "fix the class, name the siblings"). A PR body that still describes the rejected round-1 behavior after a force-push is a real finding — the maintainer's re-read will be confused by it.
6. **Write the findings doc** (format below) and a compact summary for the caller: lead with outcomes, bullets, don't replay your process.

## Findings doc format

Severity-ranked: **BLOCKER / MAJOR / MINOR / NIT**. Each finding: what, evidence (`file:line`), why it matters, recommended action. End with:
- a **verdict paragraph** (is the work sound? what must change before re-review / before deployment — list deployment prerequisites explicitly, e.g. "commit the fix, then restart X; the watchdog only restarts Y"),
- a **verified-claims list** (what checks out — say it plainly, fairness matters),
- an explicit **"could not verify" list** with the reason for each (test ban, no repo access, no telemetry).

## Severity calibration (worked examples)

- Behavior that matches an EXPLICIT maintainer/reviewer ask, even with awkward edge consequences → MINOR (flag it, don't inflate it).
- A class-fix gap with unnamed siblings → MAJOR (per contribution guidelines, siblings must be fixed or named).
- A watchdog/guard that covers only half of the failure mode it exists to prevent (e.g. only forward git moves, blind to reverts) → MAJOR.
- A correct fail-closed behavior with a misleading comment or error message → MINOR.
- A true positive you cannot trigger safely (crash-class fix where reproducing = crashing your own tool) → verify by code reasoning and say so.

## Analysis/architecture self-critique format (THIS USER's preference)

When asked to critique your OWN analysis, architecture, or research output (not code review — that's the workflow above), use this format. The user has explicitly rejected two common failure modes:

**REJECTED:**
- "I said X, Y, and Z with too much confidence" enumeration (performative self-flagellation)
- Emulating what a critique looks like rather than doing the actual thinking
- Leading with agreement or praise before burying the issues

**REQUIRED:**
- Lead directly with what's wrong, what was overconfident, what was missing
- Show you actually thought about it: trace the implications, follow the contradictions
- Each finding must be specific: what was claimed, what the actual evidence/constraint is, and the gap between them
- End with what's still solid (it's not all wrong — fairness matters)
- No framing it as "I said X but really it was Y" — that's the same contrastive cop-out the prohibitions skill bans in narrative

Do NOT write:
```
1. I was too confident about Familiar's relevance.
2. I presented the MCP server as largely complete.
3. I ignored the PDF conversion path.
```
This is a label, not a critique. It names a topic and asserts it was wrong, with zero reasoning. The user sees through this instantly.

Instead, write findings like:
```
[Finding] The MCP server was presented as covering the needed surface.
  Claim: It handles 25+ tools for Foundry CRUD.
  Missing: It has NO journal update, no campaign memory, no NPC auto-pilot,
  no headless operation. The missing set is larger than the present set.
  Impact: The architecture doc understates the gap between the bridge
  and a working game session. Someone reading the doc would think we're
  80% done; we're ~30%.
```

This format proves the thinking happened. It shows you traced from claim → reality → consequence. That's what the user means by "take the time and thought to do it correctly, not performatively."

## Pitfalls

- **Compound terminal commands with command substitution** (`grep -n "X" f && sed -n "$(grep -n ...)"`) can trip the user's terminal lifecycle guard ("command parser limit / malformed executable payload", blocked unconditionally). Use `read_file` / `search_files` for inspection instead; reserve terminal for git and read-only process queries. If a command is blocked, do NOT retry the same shape — switch tools.
- **Constraints can be load-bearing evidence**: if the reviewer is forbidden from executing slash-path programs because the live gateway runs the old vulnerable guard, that itself proves the "old code still live" claim — cite it.
- Don't trust the task's claimed commit hashes, timelines, "only writer" claims, or "tests are green" counts — each is a claim like any other.
- A stale PR body is not just cosmetics: it actively misleads the next reviewer about what the code does.
- **Self-review applies the same stance.** Your own README, commit messages, and completion narration are claims too. Before critiquing or reporting on a repo you pushed: verify LICENSE exists, tests/ exists and passes, claimed handlers/classes exist in code (grep), smoke test actually runs, and `ls-remote` matches local HEAD. "I pushed it" is a claim until verified.
- **Ground a dependency's interface in the INSTALLED artifact, not its docs.**
  When reviewing work that wraps a third-party package, READMEs / skill notes /
  prior summaries drift from the shipped schema: wrong parameter casing, a
  documented tool that does not exist, an undocumented one that does. Extract
  the real surface from the installed package (e.g. Node: import the package's
  tool-definitions module and dump `getAllTools()`) and diff it against both
  the docs AND what the code actually calls. Verified 2026-09-09 on
  `foundryvtt-mcp@1.5.2`: 9 wrong parameter names plus 1 phantom tool in the
  repo's own bridge docs, all invisible to a read-only doc review. Doc drift
  from a pinned dependency is silent and total — the docs read plausibly.
- **"Configured" ≠ "working" — probe the real entry point.** Valid config plus
  an installed package can still be a 0% success path. Launch the thing (stdio
  handshake, HTTP call, dry-run) and report the observed error rather than the
  config's intent. Corollary: check what the component does on failure — some
  servers exit the process instead of degrading, so the blast radius of a
  config error is "zero capability", not "one failed call".
- **Deliver a re-runnable check, not just a fix.** When a review finds a broken
  integration, the durable output is a script that proves each link in the
  chain in order (dependency up → secret present → auth works → capability
  registered) and fails naming the missing link. A one-time fix tells you it
  works today; a check tells you when it breaks.

## Repo claims-vs-reality audit (honesty pass)

Same stance, applied to DOCS and repos instead of code fixes: when the user asks to
"clean up the docs", "fix the performative bullshit", or "compare what's written vs GitHub",
every sentence in README/STATUS/docs/arch-diagrams is a claim. Verify against the live
system (git state, `gh` metadata, CI run history, upstream dependency docs) before editing,
then prove the fixes by running the actual CI build locally. Flagship traps found in the
field: AI-generated modules implementing non-existent tools over non-existent transports,
CI failing silently since a dependency change (stale Pages), and root-level status docs
contradicting the repo's real contents. Full recipe in
`references/repo-claims-vs-reality-audit.md`.

## Support files

- `references/verification-playbook.md` — concrete check recipes (scan-path coverage, red-without-fix reasoning, harness fidelity, process evidence) with the worked example anatomy.
- `references/repo-claims-vs-reality-audit.md` — repo/doc honesty audit: verification vectors (git/gh/curl), performative-code detection, CI-staleness diagnosis, mkdocs gotchas, fix-verify loop, worked on ttrpg-gm 2026-09-04.
