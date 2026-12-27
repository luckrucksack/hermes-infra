---
name: external-coding-agent-orchestration
description: "Delegate coding to external CLIs: briefs, auth, verify."
---

# External Coding Agent Orchestration

Class-level guide for delegating coding work to external CLI agents (OpenCode, Codex, Claude Code, etc.) orchestrated from Hermes. The bundled per-CLI skills (`opencode`, `codex`, `claude-code`) cover each tool's commands; THIS skill covers the orchestration patterns that apply to all of them — including lessons that can't live in the bundled skills (protected from curator edits).

## When to use

- Delegating a coding task to an external agent CLI instead of doing it inside Hermes context.
- Pilot/evaluation of a coding agent (try → evaluate → keep or cut).
- OSS contribution: picking an upstream issue, fixing it in a fork, preparing a PR.

## Core patterns

### 1. Context isolation is the point, not the bug

External agents have ZERO conversation context — the prompt/brief IS the spec. This is the same wall as their token isolation: their burn never enters Hermes context. Don't fight it; write briefs. Planning stays in Hermes (where the memory is), execution goes to the agent (where the repo is).

### 2. Self-contained BRIEF.md (in the workdir)

- Bug chain with exact file:line pointers (verify by reading the code yourself FIRST).
- Requirements + constraints — including what must NOT change.
- Regression-test requirement mirroring the repo's existing test patterns.
- Environment notes (supported Python versions, test runner invocation, "do NOT run the full suite").
- A Deliverable/report section; tell it NOT to commit.

### 3. Single-key-source auth

Export the provider key from `~/.hermes/.env` at runtime; do NOT `auth login` and duplicate the key unless the user asks:

```bash
export DEEPSEEK_API_KEY=$(grep -E '^DEEPSEEK_API_KEY=' ~/.hermes/.env | head -1 | cut -d= -f2- | tr -d '"' | tr -d "'")
```

### 4. Isolated workdirs

Clone the fork to `/tmp/oc-pilot-<repo>`, branch off upstream/master (`git fetch upstream master --depth 1`). Never work in `~/.hermes` or repos containing secrets.

### 5. Run, monitor, VERIFY

- Run background=true + notify_on_complete; monitor with process poll/log.
- A recon phase first (reading AGENTS.md, tests, conventions) is correct behavior, not stalling.
- **Never trust the agent's self-report** — read the diff yourself, re-run targeted tests yourself, then present to the user.
- **Snapshot pilot work BEFORE cleanup — /tmp is ephemeral.** Immediately after verification, push the branch to the fork or `git bundle` it into ~/workspace/ (or another durable path). The 2026-08-05 OpenCode pilot lost its full +143-line patch + tests when /tmp was wiped (macOS cleanup/reboot) before it was ever pushed or PR'd (verified 2026-08-15: workdir was an empty .venv, no branch, no PR, issue #6753 still open). A pilot whose output lives only in /tmp is throwaway by design.

### 6. Flag-order pitfalls

- OpenCode: prompt FIRST, flags after: `opencode run "prompt" -f BRIEF.md`. `opencode run -f BRIEF.md "prompt"` fails with `Error: File not found: <prompt>` (verified 2026-08-05).

## Pilot / OSS contribution recipe

Full validated recipe (issue triage incl. the issue-vs-PR trap, fork-parent resolution, brief, run, verify): `references/oss-contribution-pilot.md`.

## Pitfalls

- The GitHub issues endpoint returns PRs too — check `has("pull_request")` before treating an item as an open task; an open PR means someone's already working it.
- Resolve the real upstream from the fork: `gh api repos/<fork> --jq '.parent.full_name'` — do not guess the org (hermes-webui's parent is `nesquena`, not NousResearch; block/goose → aaif-goose/goose; sst/opencode → anomalyco/opencode).
- Cost: on cheap models (deepseek-v4-flash) a meaty task runs well under $1 — pilot freely.
