# Google Drive approval policy (Chris, 2026-08-07)

## Standing policy

1. **READS / access to Google Drive: NO approval prompt.** "You don't have
   to ask before getting into Google Drive." The nag Chris kept seeing is
   the shell-approval prompt that shows the venv python3.11 binary path
   (`~/.hermes/hermes-agent/venv/bin/python3.11 ...`) when the bridge script
   runs, cosmetic path, confusing UX. He wants it gone for reads.
2. DESTRUCTIVE ops (delete / trash / empty-trash / remove): ALWAYS prompt.
   "You do always have to ask before delisting shit from Google Drive."

## Levers discovered (config surface, not yet fully wired as of 2026-08-07)

Implementation was interrupted by an unrelated user request; the levers
below are the verified mechanism landscape, NOT a done configuration.

- **MCP `trust: untrusted`** on the composio server entry in
  `mcp_servers.composio` (config.yaml): every write-capable tool call (any
  tool without a `readOnlyHint: true` annotation from the server) requires
  user approval through the standard approval surface before it runs.
  Read-only tools pass. Unrecognized trust values fail closed. This is the
  closest native lever to "reads free, writes gated" but it gates ALL
  writes (create/update/upload too), not just deletes.
- **Plugin `pre_tool_call` hook → `request_tool_approval`** in
  `tools/approval.py`: a plugin hook returning `{"action": "approve",
  "message": ...}` escalates THAT tool call to the same human gate as
  Tier-2 dangerous commands. Per-rule grain via `rule_key`; `[o]nce /
  [s]ession / [a]lways / [d]eny` persistence. This is the surgical path if
  only GOOGLEDRIVE_DELETE_* / TRASH / EMPTY_TRASH should always ask.
- **`approvals.mode` YAML gotcha:** `approvals.mode: false` parses as
  boolean False, and `_normalize_approval_mode(False)` returns `"off"`
  (bypass). Bare `mode: off` ALSO parses as False → "off". If prompting is
  wanted, use `mode: smart` or `mode: manual` (quoted or not).
  `approvals.mode: false` in a config that looks like it should prompt is
  actually full bypass.
- **`command_allowlist`** in config.yaml auto-approves exact shell-command
  patterns (the bridge script runs through the terminal tool, so its
  commands hit the shell approval layer; native MCP tools are gated only by
  trust tier or plugin hooks, not the command allowlist).

## Why the "python 3.11" text appears

`python3` on this Mac resolves to Apple's system Python 3.14; the Hermes
venv is uv-managed Python 3.11.15. Approval prompts for commands run with the
venv interpreter (the Composio bridge used to be the example, retired
2026-12-31; Drive now goes through `rclone gdrive:`, see
`~/.hermes/scripts/README-drive.md`) show the venv path. It is cosmetic, the
venv path, not a version mismatch.

## Storage bucket auth behavior (observed 2026-08-07)

`storage.mtls.cloud.google.com` (e.g. `.../disco-public-release/Disco.dmg`)
returns HTTP 302 → `accounts.google.com/ServiceLogin` for unauthenticated
requests, a private, auth-gated bucket. A "password" prompt on such a URL
is the Google account password of whichever account holds access; with a
no-profile browser (Chrome for Testing) it asks from scratch. Diagnose with
`curl -sI <url> | grep -i location` a 302 to accounts.google.com means
auth-gated, not "server down", even when the browser shows ERR_TIMED_OUT.

### mtls domain = client-certificate gate, not just sign-in

The `mtls` subdomain means **mutual TLS**: Safari (and browsers with a
client cert installed) shows a *client-certificate picker*, "The website
'...mtls...' requires a client certificate", NOT a password box. The cert
list may offer an unrelated identity (e.g. "Remote for Mac" from the Remote
for Mac app). Sending the wrong cert fails; click **Cancel** on the picker,
the request then proceeds without a cert and hits the normal
302 → ServiceLogin flow (confirmed: `curl -sI` without any cert gets the
302, so the cert is optional-at-TLS, auth-gated-at-HTTP). Sequence that
works: Cancel cert dialog → sign in with the account that holds bucket
access → download proceeds.

Distinguishing "password box" from "cert picker" without seeing the screen:
`curl -sI <url> | head` a 302 to accounts.google.com/ServiceLogin means
plain sign-in is the real gate and any cert dialog can be cancelled; a TLS
handshake failure at the curl level means the cert is genuinely required.

### Don't type user passwords into the agent

When the user reveals a password in chat ("It should be X!!"), do NOT echo
it, store it, or type it into any field, that is a hard invariant. Get the
user to the exact input and have them type it. Note that the password is
now in the session transcript and should be rotated.
