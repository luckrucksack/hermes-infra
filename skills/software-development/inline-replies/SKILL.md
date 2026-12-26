---
name: inline-replies
description: "Use when he comments on part of what he reads, or you hand him something to read."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [comments, anchors, artifacts, reports, plans, review]
    related_skills: [ai-writing-tells, plan, writing-plans]
---

# Inline replies

He comments on any part of what he is reading, wherever he is reading it, and the comment lands on that part alone. This skill is the contract for that, plus the tool that makes a markdown artifact commentable in place.

## The anchor rule

- Every artifact you produce numbers its items from one, so he can point at one by its number: "item 3".
- A number he has already seen keeps meaning the same item. On a revision, keep the numbers and append new items at the end. Never renumber to tidy the list: that silently moves every comment he already wrote.
- The number is the handle. The item's words can change; the number does not.

## Making an artifact commentable

`~/.hermes/bin/inline-comments render <file.md> --session <chat id>` numbers the file and writes `<file>.comment.html` beside it. Every list item, paragraph and table row gets a numbered badge and a comment field. Numbers are stored in `<file.md>.anchors.json`, and that sidecar is what keeps them stable when the artifact is revised.

- Open the page with `desktop_preview action=open`, or embed it in a chat reply as `::preview{file="/abs/path.html"}` on its own line.
- `inline-comments anchors <file.md>` prints the numbered table.
- `inline-comments resolve "<comment string>"` turns a comment back into the item it means.
- `inline-comments apply <file.md> --item N (--note TEXT | --replace TEXT)` changes item N alone and prints the diff. It backs the file up beside itself first.

- A rendered page carries the endpoint's guard token in its HTML (`var ENDPOINT = "http://127.0.0.1:8788/comment?t=…"`); it cannot ask for one on load. So the page is a secret-bearing artefact: never commit it to a repository or copy it into a public survey. The same token is why an untokened POST is refused. Render it from the same root the server runs under: a page built from a profile session with a different `HERMES_HOME` carries a token the server never issued, and every send comes back 401.

## Getting the comment back without the widget

The app installs its send bridge (`window.hermes.send`) only in the `::preview` widget, so a page opened in the preview pane, in a plain browser, or on a phone has no bridge. Close that loop from outside the app:

```
inline-comments render <file.md> --session <chat id>     # bakes the target chat into the page
inline-comments render <file.md> --session <chat id> --publish   # copies the page out and prints the phone URL
inline-comments serve                                   # the always-on form is the launchd job, ai.hermes.inline-comments
```

`ai.hermes.inline-comments` is the endpoint: it listens on loopback `127.0.0.1:8788`, holds the guard token at `~/.hermes/cache/inline-comments/token` (mode 600), and delivers through the gateway owner's `prompt.submit` (the API server refuses a chat another surface owns). It replaces patching the desktop app, which an update reverts.

The phone reaches it through Tailscale Serve, not through a second listener: `tailscale serve --bg --https=8788 http://127.0.0.1:8788`, so the page opens at `https://<machine>.<tailnet>.ts.net:8788/p/<file>.html` and the comment posts over HTTPS to the same process. Keep the listener on loopback. Binding it to the tailnet address instead takes the port the proxy needs and leaves the phone path hanging on the Mac's firewall allowing an inbound connection to a script; the daemon is already allowed to accept one and a script is not. The tool prints the phone URL, not the loopback one.

Sessions are per profile, so the endpoint finds a chat in the store of whichever profile owns it and delivers through that profile's gateway. A chat in another profile's store comes back `unknown_session`. A `session_read_only` refusal has two causes and they need different fixes: a chat that is mid-turn (the guard working, so a send during a live reply is refused rather than queued into it), and a stored chat that is simply not open (a closed web UI conversation, which the gateway reads but will not continue). Same code, different reason, different fix. The second is the one that bites: a page rendered against an old `--session` 502s on every send and looks like a tool bug when the remedy is re-rendering against a chat that is open. See [references/comment-delivery.md](references/comment-delivery.md) for telling them apart and for testing the loop end to end.

- **Batch is the default control.** "Comment on all" sends every item he has typed on as ONE message: `artifact <path>`, then one `item <n>: <words>` per line, in item order. A note's own backslash and line breaks are escaped, so a note may contain a semicolon, a colon or a newline and still round-trip byte for byte. Each item's own Comment still sends just that one. One message is one turn: never make him pay a turn per item.
- `resolve` resolves a comment string as a comment whether or not `--artifact` is given, and every refusal exits non-zero. Never let a parse failure look like a resolved comment.
- `--session` is the chat that **shows** the page, never the chat that merely produced the content. `render` defaults it to the chat it is running in and warns when the two differ. `serve` takes the page's chat, else `--session`, else the profile's Bot Chat.
- A click either sends or says why, in the page, next to the item, and keeps his note. A control that looks live and does nothing is the worst failure this tool can hand him.
- `render` runs `node --check` on the page's script and refuses to write a page that would not run.
- A guard that must run before the request line is parsed goes in `handle_one_request` and peeks: `self.rfile.peek(1)[:1]`. Never `readline` first. `readline` blocks until it sees a newline, a TLS ClientHello contains none, so a check placed after it never runs and the client gets no reply at all, which is the reported freeze reproduced from the host. With the peek first, a ClientHello (first byte `0x16`) can be answered with a 308 to the Serve name instead of falling through to a 400 that reads like a hang.

## When he comments

A comment from the page arrives as `artifact <path> item <n>: <his words>`, or as a batch: `artifact <path>`, then one `item <n>: <words>` per line. In chat it is his own words, or the same shape.

Classify before you write: a comment asks for a change, asks a question, or reports state. Only the first is written to the artifact. A note that proves a path, reports that something worked, or asks something gets an answer in the chat and no edit at all; writing to the file to accommodate a note that needed no change is a wrong answer dressed as compliance.

1. Find the items. A number is the item. A vague reference ("the NAT one", "the second option") gets named back before you act: run `inline-comments resolve --artifact <file.md> "the NAT one"`. One match, say which and go. Two fit equally well, list them and ask. Never guess between two.
2. Change those items only. Every other item stays byte-identical. Never answer a comment about one item by rewriting the whole artifact.
3. A batch is one change, not one per item: `inline-comments apply --comment "<the string>"` applies every note in it and prints one diff. Use `--item N --note TEXT` for a single one.
4. Say which items you matched and what changed on each, in his terms: "item 3, the stealth browser one: added the two config keys".

## Which surfaces carry anchors today

| Surface | Anchors | Comment field |
|---|---|---|
| Rendered artifact page, embedded in a chat reply as `::preview` | yes | yes, and Comment sends it back |
| Rendered artifact page, opened in the preview pane | yes | yes: the pane has no bridge, so Comment posts to the loopback endpoint when `serve` is running, and copies when it is not |
| A chat reply or a workstream report (plain text) | yes, when you number the items yourself | his next message is the comment |
| A phone, from a rendered page over the tailnet | yes, when the page is rendered and reachable | yes: Comment posts over the tailnet, and you check it landed by reading the receiving session |
| A phone or Discord message, typed | yes, when you number the items yourself | his next message is the comment |
| A conduit card, a terminal, a PDF | no | no |

The loop closes by itself in the `::preview` widget (the app's bridge) and, with `serve` running, in any surface that can reach loopback: the preview pane, a plain browser, a popped-out window. Where neither is available the number in his message is enough, which is why the numbering rule carries more weight than the field does.

## Where the box is

Handing him a link to a second copy of the same reply is a hassle, not the
feature. The feature is a box at the bottom of the thing he can comment on, and
every reply worth commenting on gets one without anyone remembering to render it
(the `reply-comments` plugin's hook records the last reply's numbered items for
the chat).

| Surface | Where the box is | A bare reply means |
|---|---|---|
| Desktop chat | the pane docked under the conversation, one box per item of the last reply | n/a: the boxes are the input |
| Phone (Conduit), Discord, Telegram, any surface with one message field | that field | a comment on the message above it |
| An artifact page (plan, report, transcript) | a box on every item | the page's own Comment button |
| A plain browser, the desktop preview pane | the same page over the endpoint | the page's own Comment button |

**A bare reply is not about the world in general.** On a surface with one field,
when his message directly follows something you said, read it as a comment on
that message; if it opens with `2:` (or `item 2:`) it is a comment on item 2 of
it, not on item 2 of some artifact. Resolve it rather than guessing:

```
inline-comments resolve-reply --session <chat id> "2: do it the other way"
inline-comments last-reply    --session <chat id>   # the numbers he can point at
```

`last-reply` reads the record the hook wrote for that chat: two or more
paragraphs, or a list of two or more items. No record means the previous reply
had nothing to point at, and a bare reply is about it whole. On a chat whose
record exists, quote the item you matched before you act on it, so he can see
which one you took him to mean.

## Keeping it honest

- Never invent an item number. If the number he gave is past the end of the artifact, say so and list what is there.
- A report that is one flowing paragraph has nothing to point at. Number its parts.
- An admission is not a delivery. A POST that answers `ok` with an `admission_id` and `status: queued` means the endpoint took the comment, not that a turn ran. Check it in the receiving session: read its messages and match his words there. A message count that moves while his text is absent means the comment went somewhere else or was dropped.
