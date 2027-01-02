---
name: ask-chatgpt-gemini
description: "Use when asking ChatGPT or Gemini a question from the CLI."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [chatgpt, gemini, cli, plan-billed, ask]
metadata:
  hermes:
    tags: [chatgpt, gemini, cli, plan-billed, ask]
    related_skills: [gemini-app-door, hermes-model-routing, codex]
---

# Asking ChatGPT or Gemini a question

**Route first.** This door is one of the fleet's paid surfaces. `paid-surfaces-first`
decides when to use it against `codex exec` (a repository read) and `agy-run`
(repo-scale change), and keeps interactive chat and tool loops on the meter.

## When to Use

A question needs an answer from ChatGPT or from Gemini, and the fleet has to ask
it without a metered API key: a second opinion, a research pass, a cross-check of
something another bot said. Both doors ride plans Chris already pays for. A single
question is one call; a conversation is `--continue NAME`, which keeps the
transcript locally and replays it. For reading his own conversations instead of
asking a question, use the same command's history subcommands:
`ask chatgpt list|read` and `ask gemini list|read|page` (the old
`chatgpt-door`, `gemini-door` and `gemini-page` names remain as shims).

## The door

```
ask chatgpt "question"                     # ChatGPT plan, ~2 s, no history entry
ask gemini  "question"                     # AI Pro plan, ~1.6 s, no history entry
ask chatgpt --json "question"              # provider, path, model, answer, usage, seconds
ask gemini --model gemini-3.8-flash-tiered "hard question"
ask gemini --stream "question"             # answer printed as it arrives
ask chatgpt --model gpt-6 "question"
echo "a long prompt" | ask gemini
ask chatgpt --continue design "and the second question?"   # carry a conversation
ask gemini  --continue research "what follows from that?"
ask threads                                # local threads: name, providers, turns
ask threads show design                    # print one thread's transcript
ask threads forget design                  # delete one
ask doors                                  # status of both doors + plan quota, exit 0 or 2
ask models                                 # model ids the ChatGPT account offers
ask models gemini                          # model ids the AI Pro plan offers
```

Exit codes: `0` answered, `2` the door is not available (CLI missing, app signed
out) or a thread name is unusable, `3` the door failed, `4` timed out. The answer
is the whole of stdout, so `$(ask gemini "...")` is safe in a script; errors go to
stderr. `--continue` adds `thread`, `thread_turns` and `thread_file` to `--json`
and nothing to plain stdout.

## Chatting: a thread kept locally

`--continue NAME` turns a one-shot ask into a conversation. The transcript lives at
`~/.local/share/ask/threads/<name>.json` (directory `0700`, file `0600`) and is
replayed with every call: the whole thread goes into the request, so nothing is
asked of the provider and nothing lands in his accounts.

Neither plan backend offers an id route to thread on. The ChatGPT plan endpoint
answers `400 Unsupported parameter: previous_response_id`, and the same for
`conversation`; it also refuses `store:true` with `400 Store must be set to false`,
so `store:false` is mandatory there and is not a threading tradeoff. Gemini's plan
endpoint accepts `request.sessionId` and ignores it, answering the next turn under
the same id as if nothing had been said, and rejects `previousInteractionId`,
`conversationId` and `chatId` as unknown fields. The public OpenAI and Google APIs
document id routes; these plan backends implement neither. The probes and their
answers are in `references/threading-routes.md`.

What replay costs, on a four-turn test whose last turn could only be answered from
the first three: ChatGPT 26/48/69/104 input tokens at 1.1 to 2.1 s a turn, Gemini
53/75/96/131 prompt tokens at 1.0 to 1.8 s a turn. `cached_tokens` stays 0
throughout, so input grows linearly with the thread and nothing hides it: 60 turns is
about 9,000 input tokens, 400 turns about 60,000, and a synthetic 900-turn
transcript of 135,028 input tokens was accepted in 2.75 s. Trimming or summarising is
work for a thread in the hundreds of turns, not something to build before then.

`--continue` creates the thread on first use, and the turn is appended only after
the answer arrives, so a failed call leaves the transcript untouched. A thread is
not bound to one provider: with Gemini down, `ask chatgpt --continue <same name>`
carries the same transcript onward, and `ask threads` then lists both providers for
that name.

An answer he will read more than once is worth saving as a markdown file under
`~/.hermes/transcripts/`, then numbering so he can point at a part of it: run
`~/.hermes/bin/inline-comments render <file.md>` and open the page, or number the
answer's own items from 1 when you write it out. The contract is in the
`inline-replies` skill.

Both fallback CLIs do keep threads of their own: `codex exec resume --last`
(sessions under `~/.codex/sessions/`) and `agy --conversation <ID>`
(`~/.gemini/antigravity-cli/conversations/`, 29 conversations and 25.8 MB already).
The door does not use them for chat, because each turn drags the CLI's whole agent
harness: about 12,000 to 13,000 input tokens and 4.4 to 6.9 s a turn, against 26 to
131 tokens and 1 to 2 s for replay. When a backend refuses, the door falls back
anyway and flattens the transcript into the single prompt it hands the CLI, so
continuity survives; `--ephemeral` keeps the Codex call out of the session store,
and `agy` records its usual conversation exactly as it always did.


## ChatGPT: the app's own endpoint

`POST https://chatgpt.com/backend-api/codex/responses`, streamed as SSE, with the
bearer and account id read from `~/.codex/auth.json` at call time:

```
body    {model, instructions, input:[{type:message, role:user,
         content:[{type:input_text, text:<prompt>}]}], stream:true, store:false}
headers Authorization: Bearer <tokens.access_token>
        chatgpt-account-id: <tokens.account_id>
        originator: codex_cli_rs, User-Agent: codex-cli/<cli --version>
```

Text arrives as `response.output_text.delta` events, the model and token usage in
`response.completed`. `store:false` is required by this endpoint, and it is what
keeps the question out of his chat history: the conversation list read before and
after a call is identical, newest id unchanged, and identical again after a threaded
call.

`auth_mode` in that file must be `chatgpt`; that is what makes this the plan
rather than a metered API key. There is no `OPENAI_API_KEY` on this machine.

If the endpoint refuses, the door falls back to the Codex CLI shipped inside the
app (`/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex exec
--sandbox read-only --skip-git-repo-check --ephemeral -C <scratch> "<prompt>"`),
whose stdout is the final message alone. A failure message names both attempts,
so a broken chain is visible in one line.

## Gemini: the plan's own backend, not an agent

The primary path sends a plain prompt to the backend the Antigravity CLI itself
talks to, with a token minted from the sign-in the CLI already holds. No agent
harness, no workspace, no sandbox, and nothing stored.

Step one, mint a short-lived token at call time from the refresh token in
`~/.gemini/jetski-standalone-oauth-token` (`token.refresh_token`):

```
POST https://oauth2.googleapis.com/token
  grant_type=refresh_token&client_id=<antigravity installed-app id>
  &client_secret=<its secret>&refresh_token=<from that file>
```

Step two, send the question:

```
POST https://daily-cloudcode-pa.googleapis.com/v1internal:streamGenerateContent?alt=sse
  Authorization: Bearer <minted token>
body {model, project:"aicode-consumers",
      request:{systemInstruction:{parts:[{text}]}, contents:[{role:user,parts:[{text}]}]}}
```

Text arrives as `data: {"response":{"candidates":[{"content":{"parts":[{"text":...}]}}]}}`
lines, with `usageMetadata` alongside. Measured against the CLI on the same
one-word question: 54 input tokens and 1.6 s here, 12,062 input tokens and 3.8 s
through `agy`. The conversation list is identical before and after a call, which
is the same no-trace property the ChatGPT path has.

Model ids for this endpoint are **not** the CLI's names. `ask models gemini` lists
them (`v1internal:fetchAvailableModels` with `{"project":"aicode-consumers"}`);
they look like `gemini-4-hydrogen-sonar`, `gemini-3.8-flash-tiered`, `gemini-3-flash`.
The CLI's `gemini-4-hydrogen-high` answers 404 here, and a 404 on a model walks the
ladder in `GEMINI_MODEL_LADDER` rather than failing.

The client id and secret are Google's own installed-app credentials for
Antigravity. They ship inside the `agy` binary, they are not Chris's secrets, and
they are what the refresh needs; both live in `~/.hermes/bin/ask`. If a refresh
starts answering `invalid_client` after an `agy` update, re-extract them:

```
python3 - <<'PY'
import re, os
b = open(os.path.expanduser('~/.local/bin/agy'), 'rb').read()
print(sorted(set(re.findall(rb'[0-9]{10,}-[a-z0-9]{20,}\.apps\.googleusercontent\.com', b))))
print(sorted(set(re.findall(rb'GOCSPX-[A-Za-z0-9_\-]{28}', b))))
PY
```

Then try the pairs against the token endpoint with the refresh token until one
returns an `access_token`. Read the secret at its true 35-character length:
a looser pattern runs past the end of the string and glues the next string in the
binary onto it, which is what a wrong secret looks like.

If the endpoint itself moves, `agy`'s own log names the URL it uses:
`grep -h streamGenerateContent ~/.gemini/antigravity-cli/log/*.log`. That is how
this one was found, and it is the first thing to check after an update.

## Gemini: the fallback, the Antigravity CLI

```
agy -p "<prompt>" --output-format json --sandbox --disable-slash-commands \
    --model gemini-4-hydrogen --effort medium
```

It answers in JSON: `status` (`SUCCESS`), `response`, `usage`, `duration_seconds`,
`conversation_id`. It is signed in to the AI Pro plan, so a question costs plan
quota and no dollars. Three things to know: the agent harness sends about 12,000
input tokens with every call whatever the question's size, every call creates a
conversation in his Antigravity list, and `agy` self-updates, so a version bump is
normal rather than a fault. Reasoning effort is `none|low|medium|high|xhigh|max`,
and a model id that already ends in an effort (`gemini-4-hydrogen-high`) conflicts
with `--effort`; the door strips the suffix and passes the flag instead.

`--sandbox` is deliberate: the CLI is an agent, and the sandbox plus a scratch
working directory is what keeps an agent turn out of his repositories. The same
is true of the Codex CLI's `--sandbox read-only`.

The metered path (`GEMINI_API_KEY` through the `google` plugin, on the $10/mo
promotional credits) exists and is a fallback for the day the plan path is down,
not the default. On 2026-12-20 it answered 429 `RESOURCE_EXHAUSTED` on most models
and took 38 s on the one it did answer, against 97% of plan quota remaining, which
is why the plan paths are the ones wired in. Prefer the plan: it is the thing he
already pays for.

## Failure modes

- The door is `2` when `~/.codex/auth.json` is missing or its `auth_mode` is not
  `chatgpt`, or when `agy` cannot be found. The fix is a sign-in in the app, which
  only he can do.
- A `3` on ChatGPT usually means an app update moved the endpoint or the model
  slug. `ask models` shows what the account offers today; `ask chatgpt --model`
  then takes one of those ids.
- An app update or a reinstall moves the bundled CLI. The script searches
  `/Applications/ChatGPT*.app/Contents/Resources/codex-cli/bin/codex` and
  `codex` on PATH, and `CODEX_BIN` / `AGY_BIN` override both lookups.
- A plan that lapses or a rate limit answers with an HTTP status in the message
  rather than a silent empty answer; the exit code is still `3`.
- Gemini's direct path failing does not fail the ask: it falls back to `agy` and
  the JSON carries `fell_back_because`. A `429 RESOURCE_EXHAUSTED` from
  `daily-cloudcode-pa` is plan quota, so the fallback will usually hit the same
  wall; the message says which.
- Never print the token, never copy `auth.json` or the minted token into a report,
  a log or a commit. The door reads credentials in place at call time and keeps the
  minted token in memory only, so no copy of it lands on disk.
- A thread that outgrows the model's context answers with an HTTP 400 naming the
  request; `ask threads forget NAME` clears it and the next turn starts clean.
- A thread name is sanitized to `[A-Za-z0-9._-]`, so `--continue ../x` writes
  inside `~/.local/share/ask/threads` and nowhere else. A name with nothing usable
  in it is refused with exit 2.
- Any other script reaching HTTPS from `/usr/local/bin/python3` dies with
  `CERTIFICATE_VERIFY_FAILED`: the python.org 3.14 on this machine ships no CA
  bundle. Resolve one explicitly (`certifi`, else `/etc/ssl/cert.pem`), which is
  what the door does. It reads like a network outage and is not one.

## What it will not do

It asks and answers. It does not touch his files (sandbox, scratch directory), it
does not write into his ChatGPT or Gemini history, it is not a fallback leg for the
fleet's model routing, and it does not replace the read doors for pulling up his
earlier conversations. The one thing it writes is its own thread file, and only
when `--continue` asks for one.
