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

**Route first.** `paid-surfaces-first` is the map: a repository read goes to
`codex exec`, a one-off question to `bin/ask chatgpt|gemini`, and repo-scale
change to `agy-run`, which is this skill.

Hand repo-scale work to Google Antigravity's CLI so it spends Google credits
instead of OpenRouter credit. Verified 2026-12-21 against agy 1.6.1; the read
scope re-verified 2026-12-28 against agy 1.6.4.

## When to use

Same triggers as `opencode-delegation`: repo-scale change, mechanical sweep,
multi-file migration, long iteration loop, or the user says to use Antigravity
or its credits. Conversation-dependent decisions are possible now, but indirect:
agy reads redacted exports of recent sessions rather than the live chat, so it can
miss the last few turns. Brief it with what matters instead of assuming it knows.

## How the two are connected (and what is impossible)

There is no protocol bridge. Hermes is an MCP **client** and an ACP **server**;
`agy` is an MCP **client** and an ACP **server** (`agy acp` is a stdio ACP
server). Neither can attach to the other. `agy mcp add` lets agy consume MCP
servers, but Hermes does not serve MCP, so the only working seam is process
invocation through `~/.hermes/bin/agy-run`. Do not try to build an MCP or ACP
bridge for this.

Wiring a third-party MCP server into agy fails on agy's side. Measured
2026-12-22 under agy 1.6.1: with CodeGraph registered, the server answered
`initialize` and `tools/list` correctly over raw JSON-RPC while the agent's turn
hung at the tool call, twice, to the wrapper's 600 s timeout, and the empty
response still billed (55,106 tokens on one run). So a registered server that
proves itself from the shell is not evidence the agent can call it. Test one
call end to end before trusting any MCP wiring here, and prefer a brief through
`agy-run`.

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

## The default read scope

`agy-run` reads the whole fleet without being told to. Every run adds the roots in
`FLEET_ROOTS` (`~/.hermes/skills`, `skills-canonical`, `docs`, `bin`, `scripts`,
`profiles`, `logs`, `reports`, `retros`, `research`, `runbooks`, `hermes-infra`,
`exports`, `~/Transcripts`, `~/workspace`, and the rest) and prepends a preamble
naming `~/.hermes/ARCHITECTURE.md` and `~/.hermes/doctrine.md` as the first reads.
`--no-fleet` drops the scope; `--no-context` keeps it but skips the conversation
refresh.

Conversations are readable too. agy cannot see a live chat, so
`~/.hermes/scripts/agy-context-sync.py` exports the ten most recent sessions into
`~/.hermes/exports/conversations/` as markdown through `hermes sessions export`,
which redacts by default (measured on a 651-message session: 25 `[REDACTED]`
markers, zero surviving keys). The newest session is re-exported every run because
it is still growing; the rest are written once. The directory sits outside
`hermes-infra` and is not in the mirror's copy list, so it cannot be pushed.

## Pitfalls (all measured)

- **Plan mode cannot deliver a file.** With `--mode plan --yolo`, agy runs read-only
  commands and withholds writes (verified: it refused a `touch` and asked instead), so it
  inspects honestly but cannot produce an artifact. A phase whose deliverable is a
  document must ask for that document in the reply and have the caller write it. Without
  `--yolo`, every tool is denied and the run still reports SUCCESS with an empty response.
- **A probe run costs 35k-47k Gemini tokens.** Batch every question into one run rather
  than looping one probe per question; four probes cost more than the work they checked.
- **The Hermes checkout's git hooks need `source ./activate` first.** lefthook's
  pre-commit and pre-push abort with "git hook needs the Hermes dev environment", and the
  commit or push fails while the shell prints hook warnings and exits 0 through a pipe.
  Always confirm with `git log --oneline -1` and the remote sha, never with the command's
  apparent success. Pushing a personal fork past a pre-existing-failure gate is
  legitimate with `--no-verify`, but say which checks failed and which of them are yours.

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
- **`--add-dir` scopes what a run is told about, not what it can open.** Measured
  2026-12-28 on agy 1.6.4: a run read `~/.hermes/agy-scope-canary.txt`, which is in
  no added dir, and returned its contents. The boundary the 2026-12-21 measurement
  saw is gone, because `nonWorkspaceFileAccessPolicy` is `ALLOW` in
  `~/.gemini/config/config.json`. That setting takes `ALLOW`, `ASK` or `DENY`
  (`AGENT_SETTING_POLICY_*` in the binary, with an
  `adminControls.outsideWorkspaceFileAccessPolicy` override). `ASK` restores the old
  behaviour and makes the added dirs a real boundary again, at the cost of a prompt
  in interactive use. Until it is set, treat `--add-dir` as a convenience and every
  readable file on the machine as in scope.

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
