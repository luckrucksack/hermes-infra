---
name: paid-surfaces-first
description: "Use when work is bulk or repo-scale: route off the meter."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [routing, cost, chatgpt, gemini, antigravity, codex, delegation]
    related_skills: [codex, antigravity-delegation, opencode-delegation, ask-chatgpt-gemini]
---

# Paid surfaces before the meter

Chris pays for ChatGPT, Gemini and Antigravity already. Work that is bulk,
batched or repo-scale goes to one of those surfaces; the OpenRouter meter is
for interactive turns and tool loops those surfaces cannot serve. The rule is
in `doctrine.md` (`## Paid surfaces before the meter`); this skill is the
commands. A fleet turn averages $0.0025 and 10,584 input tokens (7-day average
over 16,680 calls), and roughly half the fleet's meter spend is work one of
these three surfaces could have done for nothing in dollars.

## The rule in one line

Before a read-heavy, bulk or repo-scale job, name the surface and what it costs
him there: nothing in dollars. If you cannot name the surface, the job is
interactive and stays on the meter.

## Which surface

| The work | Surface | Costs |
|----------|---------|-------|
| Read a repo and answer a question about it | `codex exec` (read-only) | ChatGPT plan |
| Review a diff, a branch or a PR | `codex exec review` | ChatGPT plan |
| Repo-scale change, migration, sweep | `~/.hermes/bin/agy-run` | Gemini plan |
| One-off analysis, summary or draft | `~/.hermes/bin/ask chatgpt\|gemini` | ChatGPT / Gemini plan |

## codex exec: a repo read or review

The binary lives inside the ChatGPT app, not on PATH:
`/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex`
(codex-cli 0.179.0-alpha). It bills the ChatGPT plan. There is no
`OPENAI_API_KEY` on this machine, so an API-key install is not the path here.

```bash
CX=/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex
$CX exec --sandbox read-only --skip-git-repo-check --ephemeral \
    -C /path/to/repo \
    "Read src/foo.py. List every failure mode it handles, with line numbers." \
    </dev/null > /path/to/answer.md 2>/path/to/codex.err
```

- `--sandbox read-only` (`-s read-only`): the agent cannot write, so the tree
  is safe whatever the prompt says. Use `workspace-write` only when the task is
  to change the repo, and then check the diff.
- `-C DIR` (`--cd`): the working root. Codex does not inherit your cwd.
- `--skip-git-repo-check`: needed when the target is not a git repository.
- `--ephemeral`: no session file is left behind.
- `</dev/null`: the same stdin trap as opencode and agy. Without the redirect
  the run can block on a stdin that never closes.
- The answer is the whole of stdout. Codex's progress goes to stderr. `-o FILE`
  (`--output-last-message`) writes the final message to a file instead.
- Tokens used: codex prints `tokens used` and a number on stderr when it ends.
- Keep the answer: redirect stdout to a file under `~/.hermes/transcripts/` or
  the workstream's scratch, then read it. It is a document he can point at.

**Check the tree is unchanged afterwards.** In a git repo:
`git -C DIR status --porcelain` (empty means clean). Outside git, snapshot
first and compare: `find DIR -newermt '-10 minutes'` should list nothing you
did not expect, or hash the files you care about before and after.

For a diff or a PR review, `codex exec review` is the purpose-built form:

```bash
$CX exec review --base origin/main            # review against a branch
$CX exec review --uncommitted                 # staged, unstaged and untracked
```

## agy-run: repo-scale change

Antigravity's CLI (`~/.local/bin/agy`, 1.6.3) spends the Gemini plan. Drive it
through the wrapper, which logs every run.

```bash
~/.hermes/bin/agy-run --quota                 # weekly + five-hour limits first
~/.hermes/bin/agy-run --dir /repo --mode plan --prompt "audit X; report only"
~/.hermes/bin/agy-run --dir /repo --brief-file /tmp/brief.md \
    --mode auto --yolo --timeout 1800
```

- Default mode is `accept-edits`. `plan` is read-only and the right mode for an
  audit. Plan mode cannot deliver a file: ask for the document in the reply and
  write it yourself.
- `--yolo` is required headless. Without it every tool that needs a permission
  prompt is auto-denied and the run still reports `status: SUCCESS` with an
  empty response. A SUCCESS is not a result: read `response` and
  `denied_actions`.
- Every run appends to `~/.hermes/logs/agy-runs.log` with `turns=`, `tokens=`
  and `dur=`, so Gemini credit is accountable like OpenRouter spend.
- The brief: path, the exact change, acceptance criteria, the verification
  command, and "one pass, then stop". agy sees nothing of this conversation.

## ask chatgpt and ask gemini: one-off analysis and drafting

For a question, a summary or a draft with no file changes, the door is lighter
than either agent harness and leaves no trace in his accounts.

```bash
~/.hermes/bin/ask chatgpt "question"              # ChatGPT plan, ~2 s
~/.hermes/bin/ask gemini  --json "question"       # Gemini plan; --json gives usage
~/.hermes/bin/ask chatgpt --continue design "and the second question?"
~/.hermes/bin/ask doors                            # status of both doors + quota
```

stdout is the answer, so `$(ask gemini "...")` is safe in a script. `--json`
adds `provider`, `model`, `usage` and `seconds`. Neither door writes into his
ChatGPT or Gemini history.

## What these cannot do: keep it on the meter

- None of them can hold a conversation with the fleet's tools. No `read_file`,
  no `state.db`, no `work_*` protocol, no fleet context, no memory. A chat or a
  tool loop stays on the meter.
- `codex exec` and `agy` are agents: they read the files you point them at and
  nothing else. A decision that lives in this chat does not travel with them.
- agy stalls at MCP tool calls. Measured: with a server registered, the turn
  hung to the wrapper's timeout and still billed. No MCP for agy; pass a brief
  through `agy-run` instead.
- Neither can drive the fleet's own services, restart a gateway, or run the
  Hermes CLI. Live infrastructure ops stay in-session.

## What a hang costs

- `codex exec`: plan quota, not dollars. Bound any long run with
  `~/.hermes/bin/timeout`.
- `agy`: a stalled turn still bills Gemini tokens (a probe cost 35k to 47k).
  Check `agy usage` before a big sweep, and batch every question into one run
  rather than looping one probe per question.
- Both: put `</dev/null` on every invocation.
- Quota checks: `agy usage` (Gemini weekly and five-hour limits) and
  `ask doors` (both doors plus Gemini quota). Check before leaning on one.

## Measured, 2026-12-23

One genuine read-heavy task both ways: audit `~/.hermes/bin/ask` (670 lines)
for its exit codes and silent-failure paths.

| Path | Tokens | Wall | Cost to him |
|------|--------|------|-------------|
| OpenRouter meter, `deepseek-v4.1-flash` | 7,277 in / 4,000 out | 11.1 s | $0.0033, and still cut off |
| `codex exec` read-only | 12,527 | 16.7 s | $0.00 |
| `ask gemini` | 7,941 in / 532 out / 752 thoughts | 6.7 s | $0.00 |
| `ask chatgpt` | 6,802 in / 809 out | 20.7 s | $0.00 |

The plan surfaces answered in full; the meter call spent its whole output
budget on reasoning and hit the cap without a visible answer (two smaller caps
behaved the same). The meter is faster on a warm call and costs on every one;
the fleet's real path is not one call but a tool loop that re-sends its context
each turn (10,584 input tokens and $0.0025 on average), which is why it adds up.

## The check

`~/.hermes/bin/paid-surface-check` reads the last N days across every profile,
finds the coordinator-written workstream briefs (they open with "You're working
on a task for ..."), and reports the ones that name no surface. `--brief FILE`
lints one brief before it is sent. Exit 0 clean, 1 findings, 2 cannot check.
Measured 2026-12-23: 47 of the 49 workstream briefs over $0.10 in the last seven
days named no surface, $18.64 of the week's spend.

The literal rule ("the first ten tool calls are all reads") was measured and
rejected: it fires on 0 of 156 sessions in a week, because `terminal` and
`execute_code` dominate every sequence and are neither read nor write. The
missing surface line is the signal with a real ceiling.
