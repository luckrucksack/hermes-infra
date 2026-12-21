---
name: secret-rotation
description: "Rotate an API key: set, prove live, purge old copies"
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [secrets, credentials, hygiene, sqlite]
    related_skills: [complete-removal, hermes-maintenance]
---

# Secret rotation (Hermes on macOS)

## When to Use

Use when a user pastes a new API key or asks to rotate one, and again whenever a
leaked/expired key must be confirmed gone from the machine. Also use before reporting
a rotation "done" — the purge half is where it usually fails.

Rotating a key is three jobs: install the new one, prove it works, and purge every
copy of the old one. Skipping the purge is the normal failure: the key keeps living in
state.db, FTS shadow tables, per-profile `.env` files, pre-update snapshots, and event logs.

## 1. Install
- `~/.hermes/bin/set-key VAR` reads the clipboard, writes one line, backs up `.env`.
- **The clipboard is often unreadable from the agent.** On macOS 27 `pbpaste` and
  `osascript -e 'the clipboard as text'` both return empty (exit 0) for the gateway's
  process tree — TCC gates pasteboard reads. An empty read is indistinguishable from an
  empty clipboard, so check `pbpaste | wc -c` first; if 0, don't ask the user to re-copy.
- Fallback: `~/.hermes/bin/key-form VAR` serves a localhost page (one-shot, nonce in the
  form) — the user pastes there and the value never enters a transcript. Bind it to the
  Tailscale IP (`--host 100.x.y.z`) when the user is on a phone; 127.0.0.1 is unreachable.
- Never ask for the secret in chat. A pasted key lands in `state.db`, in every hook
  output, and is re-sent to the model provider on every later turn — it is burned the
  moment it is pasted. If it happens, install it to keep the stack alive, then have them
  rotate again through the clipboard or the form.
- Other profiles keep their own `~/.hermes/profiles/<name>/.env` — a rotation in the
  root `.env` does not reach them. Check every profile's `.env` for the same var with
  `search_files` (pattern `^VAR=`, path `~/.hermes/profiles`).
- Backups land as `.env.bak-<ts>` / `.env.pre-update-<ts>`; they hold the OLD secret.

## 2. Prove it live
- Hit the provider with the key read from `.env` (never from memory):
  `x-goog-api-key` header for Google, `Authorization: Bearer` elsewhere. HTTP 200 = live.
- Probe the OLD key too. 401 means revoked; 200 means rotation did not revoke it — say so.
- Restart the gateway AFTER the write; then check the process start time is later than the
  `.env` mtime. `ps eww` does not show launchd-spawned env, so start-time ordering is the proof.

## 3. Purge (state.db)
- Count first: regex `AQ\.[A-Za-z0-9_.-]{40,}` (Google) or the provider's shape, scanning
  EVERY table and column, not just `messages.content`.
- Set `PRAGMA secure_delete=ON` on the scrubbing connection, then `UPDATE ... SET c=replace(c,?,?)`
  per column. Same connection is what zeroes the freed cells.
- `messages` FTS triggers re-index changed `content`, so no manual FTS work is needed — but
  `messages_fts_content` / `messages_fts_trigram_content` shadow tables must be re-checked.
- Finish with `PRAGMA wal_checkpoint(TRUNCATE)`; then verify at BYTE level:
  `open('state.db','rb').read().count(key.encode()) == 0`. Row-count checks lie.
- Same pass over every other `*.db` (profiles, state-snapshots, cron) — snapshots are full
  copies of old state and are the usual hiding place.

## 4. Purge (files)
- Walk the tree in Python with the key bytes, not a shell `search_files` (keeps the secret out of
  `ps` and shell history). Skip node_modules/.git/__pycache__.
- Files ≥1MB are skipped by naive scans; scan them chunked or they stay dirty.
- Redact recent rollback copies (`.env.pre-update-*`, `state-snapshots/*/.env`,
  `events/archive/*.json`); delete stale ones older than ~a week only after confirming
  their variable set is fully covered by the live `.env`.
- Clear the clipboard when the key came from it: `pbcopy < /dev/null`.

## Pitfalls
- "scrubbed N, remaining N" means the scrubber and the counter disagreed — usually the
  counter scans columns the scrubber skipped, or the write never committed. Never accept
  a scrub that reports remaining > 0; find the gap. One cause that looks like a failed
  write but isn't: the **live gateway rewrites session rows from memory**, restoring the
  key after the commit. Scrub with the gateway stopped, or accept it and rely on revoking
  the key at the provider — revocation, not DB surgery, is what actually neutralizes a
  burned secret.
- VACUUM is not needed when `secure_delete=ON` was used; it costs a full DB rewrite on a
  live gateway for no gain.
- Do not redact a key inside a backup that rollback tooling may restore silently: a
  `VAR=[REDACTED]` restore fails loudly, which is what you want, but say so.
