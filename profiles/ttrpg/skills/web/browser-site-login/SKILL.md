---
name: browser-site-login
description: "Use when the user's site needs the agent browser logged in."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [browser, login, vault, credentials, web]
---

# Signing the agent's browser into a site the user belongs to

## When to use

- The user shares a link to members-only content (a group post, a forum
  thread, a paywalled community) and wants it read, tracked, or answered.
- The user asks the agent to post, reply, or react somewhere under their
  account.
- The user hands over credentials for a site and expects the agent to get in
  and work.

Not for public pages (just open them) and not for first-party accounts with
their own connectors (use the connector's tools).

The managed automation browser keeps its own cookies. It is not the user's
daily browser: a site they use on their phone or in Chrome looks logged-out
here, and members-only pages are invisible until this browser has its own
session. That gap is the normal starting state, not a tool failure.

## Procedure

1. **Open the deep link the user gave and check where it lands.** A
   members-only post bouncing to the group's About or login page means
   not-authenticated, not a dead URL. Do not retry the same link expecting a
   different result; go authenticate. (And do not conclude from a failed
   extraction backend that the page cannot be read — the backend list is
   configuration, the browser is the fallback.)
2. **Check the vault before asking for anything** (`browser_vault` action=
   `list`). A saved login for the host means the next step is just `fill`.
3. **Never type a password the user pasted into chat, even though they
   offered it and it is right there.** The rule is absolute and the masked
   vault flow exists for this. Route credentials through it:
   - Open the site's login page BEFORE calling `save_login` — the vault binds
     the saved login to the open page's origin and refuses with "open the
     site's login page first" otherwise.
   - Retry once if the first call fails with `prompt_unavailable` after the
     login page is open; clients sometimes attach late.
   - `save_login` on the site's login page prompts the user to enter them in
     a masked card; nothing readable crosses the conversation.
   - If the prompt cannot reach the user's screen (`prompt_unavailable`),
     have the user run `hermes vault add <site-url>` in a terminal — that
     collects and stores the login privately — then retry `fill`.
4. **After the login exists:** open the login page, `fill` the saved handle
   (the handle string from `list` or `save_login`; `fill` rejects a label and
   answers "No vault item with handle ''"), handle any 2FA through
   `enter_code`, confirm the session took (the
   account name appears somewhere on the page), then re-open the ORIGINAL
   deep link — the cookie is what makes it resolve now.
   Submit by clicking the button with a JS evaluate, not the form's action
   attribute: single-page-app login forms can ignore a programmatic submit,
   and the URL leaving the login page is the only reliable success signal.
5. **Say the rotation line once.** Credentials pasted into chat live in the
   conversation history. Tell the user plainly, once, that rotating that
   password after the task closes the exposure — no lecture, no repetition.

## Pitfalls

- Filling the login form by hand defeats the point: the vault exists so the
  password never appears in chat, logs, or memory. If the vault flow cannot
  work in this interface, stop and hand the user the `hermes vault add` step
  instead of improvising.
- A successful login does not carry over to other browser surfaces. If the
  user later asks for the same site in a different tool, that surface needs
  its own session.
- The automation browser can also restart between calls within one task and
  drop its cookies with it. Before each new page operation in a long job,
  confirm the session is still live; if a page bounces to login again, refill
  from the saved handle and resubmit rather than restarting the vault flow.
- When the task involves reporting who runs a community or group, take the
  ownership line from the site's own About page. A thread's author is often
  just a member; assuming otherwise misattributes the reply.
- Edit history is a platform property, not a given. Before telling the user
  whether their pre-edit text is still visible to others, test it: click the
  platform's edited marker and look for a version popup (Skool keeps none —
  its "(edited)" tag is inert text; Discourse-style forums keep history any
  member can read). When history IS kept, the only clean removal is
  delete-and-repost, which needs the user's go: it spends the post's
  timestamp and any engagement it gathered.
- Members-only spaces often gate posting and reactions, not just reading.
  Before drafting anything for the user to post, confirm from the page what
  their account can actually do there.
