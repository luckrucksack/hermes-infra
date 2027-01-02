---
name: chatgpt-door
description: "Use when reading the user's ChatGPT chats from the CLI."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [chatgpt, conversations, read-only, plan-token, cli]
metadata:
  hermes:
    tags: [chatgpt, conversations, read-only, plan-token, cli]
    related_skills: [ask-chatgpt-gemini, gemini-app-door]
---

# Reading the user's ChatGPT conversations from the command line

## When to Use

The user refers to something he discussed with ChatGPT and wants it read: a
critique, a review, a research answer, an argument he wants carried into the
fleet. Also for "find that thread where ChatGPT said X".

Not for asking ChatGPT a new question: that is `~/.hermes/bin/ask chatgpt`, which
sends through the same account with `store=false`, so a one-shot question never
appears in this door's list.

Never read, list, sample or count his conversations to size, scope or schedule a
job, or to build a backlog. His chats are his, and a workload he did not ask for
is not a reason to read them. `list` reaches as far as `read` does. If a bulk job
would help, ask him first and name what it would cost him; the account total is a
fact about the account, never a work queue.

The door is `ask chatgpt list|read` (`~/.hermes/bin/ask`; the old
`~/.hermes/bin/chatgpt-door` name is a shim that execs it). It reads the account
`/Applications/ChatGPT.app` (the Codex build, bundle `com.openai.codex`) is signed
into, using the plan token the app keeps in `~/.codex/auth.json`, against
`https://chatgpt.com/backend-api`. It is plain HTTPS: no app, no browser, no
accessibility tree, no cookie jar, no window, no cursor.

```
ask chatgpt list                    # every conversation, newest first
ask chatgpt list --limit 20
ask chatgpt list --search prose     # filter on the title
ask chatgpt list --json
ask chatgpt read 0                  # newest conversation, full transcript
ask chatgpt read 6b2b45f8-9834-83e8-a205-bba35a279c2d
ask chatgpt read "Generic Prose"    # title substring, must be unambiguous
ask chatgpt read 0 --json           # {requested, id, title, create_time, update_time, blocks}
```

The implementation lives in `~/.hermes/bin/doors/chatgpt.py`.

Exit codes: `0` ok, `2` cannot check (no `auth.json`, no plan sign-in, token
refused, endpoint unreachable), `3` no match or more than one title match, `4` the
conversation would not open.

Read-only. Every call is a GET. Nothing is sent to ChatGPT, nothing is written,
no setting is changed, and the token is never printed: it lives in the process's
memory and goes only into the `Authorization` header.

## Finding the thread

Titles are auto-generated from the conversation's first message, so a thread that
drifted names where it started, not where it went. The writing-guide discussion of
2026-12-22 is titled "Troubleshooting Protocol Design", from last night's
installer work it began with. Search titles first, then confirm by reading.

Reading a whole thread costs one request and can be 200 KB. To triage several
candidates cheaply, fetch the list once and read the first and last user message of
each candidate rather than the whole transcript.

## The route, and the two doors that look like this one and are not

- **The app's local stores are not the history.** `~/.codex/state_5.sqlite` and
  `~/.codex/thread_history_1.sqlite` hold Codex CLI and VS Code threads (13 of
  them on 2026-12-22, all install/review work). They never hold ChatGPT chats.
- **A browser cookie jar can lie with a 200.** The camofox profile
  `~/.hermes/camofox-profiles/library-fetch` carries chatgpt.com cookies exported
  from Safari on 2026-12-19, and requests through it succeed: `/backend-api/me`
  answers 200 and the conversation list answers 200 with
  `{"items":[],"total":0}`. That is a dead session, not an empty account. The
  tell is `plan_type: "guest"` and no `email` in `/me`; a signed-in account returns
  a name and an email. Check that before believing any empty list.

## Pitfalls that cost time

- **`chatgpt-account-id` is required.** Without the account id from
  `auth.json`, the list is answered for the wrong scope. The door sends it on every
  call.
- **Two time formats.** The list endpoint returns ISO strings; the conversation
  object returns float epoch seconds. `fmt_time` handles both, and prints local
  time, so a 03:54Z message reads as 19:54 PST the day before.
- **Pagination.** 100 per page, 1,174 conversations on 2026-12-22. The door walks
  every page; `--limit` applies after the walk.
- **A re-rendered answer.** When the user says the reply did not appear, ChatGPT
  regenerates it, so a thread can hold two near-identical long answers. Report both
  or say which one you are quoting.
- **The token expires about seven days after the app's last refresh** (the one on
  disk runs 2026-12-19 22:15 to 2026-12-29 14:15 UTC). On HTTP 401 the door exits 2
  and says so. Opening the ChatGPT/Codex app, or letting the Codex CLI run,
  refreshes `auth.json`; `ask chatgpt` only reads it and does not. Never copy the
  token anywhere to work around a stale one.
- **A long conversation is a parent chain as deep as its message count.** The
  node walk recursed once per message, so a long thread died with a
  `RecursionError` traceback instead of the documented exit 4. The walk is
  iterative now; keep it that way. Found on the 304-message thread "Review Hermes
  Fleet", which is 2.4 MB read whole: slice the region you need (`sed -n`) before
  putting a big thread into any context.

## Report shape

Give the thread's title, its id, the date the last message was sent, the number of
messages, and the content with the user's own words kept as quotations. Write the
full transcript to `~/.hermes/transcripts/<date>/<slug>.md` when another bot needs
the text, and say the path. Never present a summary as the transcript.
