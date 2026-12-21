---
name: antigravity-delegation
description: Use when handing repo-scale work to Antigravity (agy).
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [delegation, antigravity, agy, coding, credits]
    related_skills: [opencode-delegation, subagent-driven-development]
---

# Antigravity Delegation

Hand repo-scale work to Google Antigravity's CLI so it spends Google credits
instead of OpenRouter credit. Verified 2026-12-21 against agy 1.6.1.

## When to use

Same triggers as `opencode-delegation`: repo-scale change, mechanical sweep,
multi-file migration, long iteration loop, or the user says to use Antigravity
or its credits. Do NOT delegate conversation-dependent decisions: agy sees none
of this chat.

## How the two are connected (and what is impossible)

There is no protocol bridge. Hermes is an MCP **client** and an ACP **server**;
`agy` is an MCP **client** and an ACP **server** (`agy acp` is a stdio ACP
server). Neither can attach to the other. `agy mcp add` lets agy consume MCP
servers, but Hermes does not serve MCP, so the only working seam is process
invocation through `~/.hermes/bin/agy-run`. Do not try to build an MCP or ACP
bridge for this.

## Commands

```bash
~/.hermes/bin/agy-run --quota                     # weekly + five-hour credit remaining
~/.hermes/bin/agy-run --dir /path/to/repo --prompt "self-contained brief"
~/.hermes/bin/agy-run --dir A --dir B --brief-file /tmp/brief.md \
    --mode auto --yolo --timeout 1800
```

The wrapper logs every run to `~/.hermes/logs/agy-runs.log` with
`turns=`, `tokens=`, `dur=`, so credit is accountable like OpenRouter spend.
Raw form when the wrapper is wrong: `agy -p "brief" --output-format json
--add-dir <dir> --mode plan --dangerously-skip-permissions </dev/null`.

Default mode is `accept-edits`; `plan` is read-only and the right mode for
audits. `--effort none|low|medium|high|xhigh|max` and `--model
gemini-helium-high` (also `-medium`, `-low`, `-xhigh`, `gemini-4-hydrogen-*`)
are passed through.

`agy usage` answers in one line each: weekly limit remaining and five-hour
limit remaining with reset timestamps. Check it before a big sweep and after
one, rather than trusting a monthly total.

## Pitfalls (all measured)

- **Headless auto-denies tools.** Without `--yolo` (or an allow-rule in the
  agy `settings.json`) every tool that would need a permission prompt is
  refused, and the run still returns `status: SUCCESS` with an empty
  `response` plus a `denied_actions` list. A SUCCESS is not a result: check
  `response` and `denied_actions`. The wrapper prints a DENIED block; treat it
  as a failure.
- **`</dev/null` on every invocation.** Same trap as opencode: agy blocks
  waiting on stdin and the run looks hung.
- **No apostrophes in a brief piped through `python3 -c '...'`.** A single
  quote in the text ends the shell string; the failure surfaces as
  `unexpected EOF while looking for matching` many lines later.
- **`~/.hermes/bin/timeout`, not `~/bin/timeout`.** The latter does not exist,
  and a command wrapped in a missing timeout binary returns exit 0 with no
  output, which reads exactly like a clean negative result. Use the wrapper,
  which has the right path baked in.
- **Work is scoped by `--add-dir`, not by the caller's cwd.**
- Files the run touches outside the added dirs are refused.

## Brief discipline

Same as any delegated agent: path, exact change, acceptance criteria,
verification command, and "one pass, then stop". Add the privacy clause
explicitly when the target repos are public: never commit secrets, `.env`,
`state.db`, session or memory stores, caches, model weights, or third-party
copyrighted content. Ask for a written inventory of what it pushed and what it
left out before trusting the result.

## Verify before reporting

agy reports on itself. After a run: `git -C <repo> log --oneline -5`,
`git -C <repo> status`, and a secrets scan of what was added. A pushed commit is
not a correct commit.
