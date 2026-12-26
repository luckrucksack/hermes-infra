---
name: opencode-delegation
description: Use when a code task is repo-scale. Delegate to OpenCode.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [opencode, delegation, coding, workflow]
    related_skills: [subagent-driven-development]
---

# OpenCode Delegation

**Route before you delegate.** `paid-surfaces-first` sends bulk, batched and
repo-scale work to a surface Chris already pays for first (`codex exec`,
`bin/agy-run`, `bin/ask`). OpenCode runs on the OpenRouter meter, so reach for
it only when those cannot take the job.

## When to Use

Any task matching one of the triggers below, repo-scale code change,
unfamiliar codebase, long iteration loop, mechanical sweep, or an explicit
user request to use opencode. The default for small, clear-spec, or
conversation-dependent work stays in-session (see When NOT to delegate).

User directive (2026-11-04): proactively hand repo-scale code work to the
OpenCode CLI instead of doing it in-session by default. The binary IS wired:
opencode holds its own OpenRouter credential (see Commands) and the config
pins an OpenRouter model, so an invocation needs no key handling at all.
Triggers below are the agreed firing conditions.

## Triggers: hand off when ANY of these is true

1. Repo-scale change: a refactor/migration/cross-cutting edit touching
   3+ files or a whole module area.
2. Unfamiliar codebase: first time working in a repo where repo-aware
   exploration (trees, tests, history) pays off.
3. Long iteration loop: many compile/test cycles that would flood chat
   context turn after turn.
4. Mechanical sweep: renames, migrations, large formulaic edits.
5. Separate workstream wanted: the task deserves its own working tree,
   commits, and diff, independent of this conversation.
6. **User explicitly says** "use opencode" / "hand it to opencode".

## When NOT to delegate (do it directly: proven faster and cheaper)

- Single-file changes with a clear spec (~<300 lines): done a third faster
  in-session with zero handoff overhead.
- Anything whose requirements live in THIS conversation (decisions,
  preferences, history), opencode sees none of it unless the brief says so.
- Live infrastructure ops (launchd, ports, gateways, memory stores): session
  verification matters and context is the point.

## Commands (verified 2026-12-16, opencode 1.19.6)

Binary: `/opt/homebrew/bin/opencode` (Homebrew). Config
`~/.config/opencode/opencode.json` pins model
`openrouter/deepseek/deepseek-v4.1-flash`, so every request leaves through
OpenRouter and matches the routing constitution. The direct `deepseek/*`
provider path is banned; `-0731`-suffixed ids are not in opencode's catalog
(`ProviderModelNotFoundError`).

Auth lives in opencode's own store, `~/.local/share/opencode/auth.json`
(mode 600), written once from the key in `~/.hermes/.env`. Nothing needs
sourcing per invocation and no key is ever printed. Confirm with
`opencode auth list`.

```bash
cd <repo> && /opt/homebrew/bin/opencode run -m openrouter/deepseek/deepseek-v4.1-flash "<brief>" </dev/null
```

**Redirect stdin or the run hangs.** Without `</dev/null` opencode blocks
waiting on a stdin that never closes, a 300 s attempt timed out with no
output, and the identical command returned in seconds with the redirect.
This is the most expensive pitfall in this skill; put the redirect in every
scripted invocation.

Prove the traffic went to OpenRouter rather than a fallback:
`grep 'llm.provider' ~/.local/share/opencode/log/opencode.log | tail -1` →
`llm.provider=openrouter`. The `providerID=` and `llm.runtime=` fields in the
same log state it from the other side.

Headless (default): `opencode run --dir <repo> "<self-contained brief>"`.
Interactive: run `opencode` in a background pty terminal and drive it via
process_manage write/submit.

Useful flags: `-m provider/model` pin model; `-f file` attach files;
`--format json` machine-readable events; `-c/--continue -s <id>` session
continuity (cross-session handoffs); `--agent`; `--print-logs` for
diagnostics (server log: `~/.local/share/opencode/log/opencode.log`).
`opencode models` lists only what the current auth can reach, so an empty
OpenRouter list means the auth store is missing, not that the model id is
wrong.

## Rules of engagement

- Shared memory loop: before delegating, read
  `~/workspace/shared-agent-memory.md`; the brief must tell opencode to read
  that file and append a dated entry when done. After verifying results,
  append the outcome entry yourself. If `~/.config/opencode/AGENTS.md` (the
  global instruction that mandates opencode's side) is missing, the brief
  carries the requirement instead, and flag it in the report.
- Brief discipline: opencode knows nothing of this conversation. The
  brief must be self-contained: repo path, exact change, files touched,
  acceptance criteria, verification command. Same rule as subagents.
- Verify before reporting: opencode's summary is a self-report. Inspect
  `git diff`, run `~/.hermes/bin/code-guard --staged` on it, run the
  verification command, then report. Failed run → read `--print-logs` output,
  fix, retry; never claim unverified success. A delegated diff is the one most
  likely to arrive carrying a comment that justifies a shortcut, because the
  agent that wrote it is not the one who has to live with it: `code-guard` exit 1
  is a finding to fix or track, exit 2 means it could not look (not a pass), and
  `nothing to look at — 0 added line(s) scanned` means the diff held no source
  lines (also not a pass).
- Dirty tree: don't hand a working tree with uncommitted Hermes edits to
  opencode; commit/stash first so its diff stays its own.
- Cost: the OpenRouter key the main chain uses, but a delegated task can
  run many tool-calling turns, scope briefs tightly ("one pass, then stop")
  and prefer a verification command over open-ended iteration.
- **Cross-agent memory for opencode** (agentmemory shared store): parked;
  do not build unless a real forgetting pain appears.
