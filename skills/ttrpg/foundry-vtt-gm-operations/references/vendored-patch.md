# Vendoring + patching the Foundry bridge

**When to use this file:** rebuilding the vendored bridge
(`bridge/vendor/setup.sh`), adding another local patch to it, or diagnosing why
the patched build differs from what a session expects. For day-to-day tool use,
see `mcp-bridge.md`.

The ttrpg profile does **not** run stock `npm install foundryvtt-mcp`:
`~/ttrpg_gm/bridge/vendor/setup.sh` npm-packs the pinned version, extracts it,
applies the local patch, and installs the runtime deps. The vendored tree
(`bridge/vendor/foundryvtt-mcp/`) is gitignored — the script is the source of
truth, and re-running it *is* the rebuild. It prints `diff -u` against a
`.pristine` copy of every touched file on each run, so the delta stays
auditable and a version bump fails loudly when upstream moved the code.

## Why patch instead of fork / reshape

Upstream hard-codes things a live GM workflow needs to vary (a 500-char cap on
`get_journal` page text) and ships no journal delete. The order that worked:

1. **Read the installed `dist/` source to confirm the limit is real** and find
   the exact line (`grep -rn "slice(0, 500)" dist/`). Never infer a hard limit
   from symptoms alone — it may be configurable or version-dependent.
2. **Vendored patch with a printed delta.** Small, auditable, and content keeps
   its natural shape.
3. Reshaping content to fit the stock tool is the last resort — it taxes every
   future authoring decision to avoid a few lines of patch.

## Patch mechanics that matter

- Apply edits as **exact-match replacements with `assert count == 1`** (the
  same convention as `.env` edits) — never `sed`. The assert is the tripwire:
  it names the anchor that moved when upstream changes.
- A new tool needs three registration points, all under `dist/`: the handler
  (`tools/handlers/`), the router (`tools/router.js`), and the definition
  (`tools/definitions.js`). Reuse the existing handlers' shape — the journal
  create handler is the write-tool template, and the client's
  `modifyDocument(type, action, operation)` is the socket primitive (a delete
  is `('JournalEntry', 'delete', {ids: [id]})`, the same protocol as create).
- A **mapping patch** (no new tool) needs no registration — one file, one swap.
  The Delta Green vitals delta lives in `dist/foundry/client.js`
  (`worldActorToFoundry`: `system.health` as the HP fallback, `system.wp`,
  `system.sanity`) plus one card line in `tools/handlers/actors.js`. Prove it
  with a real `get_actor_details` call; `check.sh`'s tool count does not change.
- **`npm install --omit=dev` still runs lifecycle scripts.** A dev-only
  `prepare` hook (`husky`) fails the install with `command not found` — always
  add `--ignore-scripts` when vendoring for runtime. And the extracted tarball
  has **no `node_modules`** (npx normally provisions them), so the deps install
  step is mandatory or every spawn dies with `ERR_MODULE_NOT_FOUND`.

## Wiring the vendored build into the profile

- Point `mcp_servers.foundry` at `node <vendored>/dist/index.js` with an
  **absolute node path** (`~/.local/bin/node`) — the spawn may not carry an
  interactive PATH.
- `config.yaml` is file-tool-shielded; wire it with `hermes -p <profile>
  config set …` and mind the string-env trap (see `hermes-profile-services`).
- The patched server reads `FOUNDRY_JOURNAL_TEXT_LIMIT` for the page-text
  budget — set it to 20000 in the profile env so long dossiers come back whole.

## Verify (all three, in order)

1. `bash bridge/check.sh` — prints the server command it used plus the tool
   count; must PASS with the new count (34 here: 33 upstream + the added
   `delete_journal_entry`).
2. `hermes mcp test foundry --profile ttrpg` — proves the *profile's own*
   spawn (config + env) connects: `✓ Connected`, tool count shown.
3. One real call through the changed tool — e.g. `get_journal` on the longest
   page and confirm the tail text arrives. A successful spawn is not proof the
   patch took effect; the output is.

## Upgrade ritual

Bump the version argument → `bash bridge/vendor/setup.sh` (asserts pass or name
what moved — re-derive the swap, never blind-force it) → `check.sh` →
`hermes mcp test`. setup.sh fails before writing when an anchor is missing, so
a half-applied patch is not a state you can land in accidentally.
