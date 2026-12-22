# Pitfalls that cost time

Operational failures, each with the fix. Read this when the bridge misbehaves,
not before every call.

## Pitfalls that cost time

- **A stray `.env` in the server's working directory kills it at startup** with
  an opaque "Connection closed." The server's `dotenv.config()` reads `.env`
  from its cwd. Pin the cwd and keep its values valid.
- **Pin the bridge package version** and copy parameter names verbatim from the
  installed server; a float-up to latest can rename parameters silently.
- **Diagnostics and compendium search return nothing without the local REST API
  module** plus `FOUNDRY_API_KEY`. That is a provisioning gap, not a broken
  tool. Install recipe in `docs/foundry-operations/mcp-bridge.md`.
- **A purchased module's license key is redeemed outside the world** and cannot
  be used through the bridge. See `docs/foundry-operations/content-provisioning.md`.
- **Adventure packs with `locked: true` block `importAll()` silently.** The
  pack returns empty success and writes zero documents; only the Adventure
  folder shell appears. Unlock first (ownership dialog or the Compendium
  context menu), then import. The `pack.locked = false` assignment is in-memory
  only and does not persist.
- **Before diagnosing a bridge or seat failure, clear defunct `foundryvtt-mcp`
  leaves** (`pgrep -fl foundryvtt-mcp`, then sweep ppid-1 strays). Lingering
  strays read as active connections and mislead.
- **Never coach or adjudicate rules from memory.** The installed system is
  greppable ground truth: `lang/en.json` holds skill tooltips, and
  `module/roll/roll.js` defines crit and fumble behavior. Check before stating
  odds.
- **The bridge's cached snapshot lies in BOTH directions.** A successful write
  is not proof; a failed read is not absence. Observed: `create_journal_entry`
  returned an ID, `get_journal` on that ID said "not found," and three deletes
  returned success while the entries still read back intact. Every one was the
  stale cache; the writes had all applied. Ground truth comes from a fresh
  server spawn: `python3 bridge/foundry/foundry-call.py <tool> '<json>'` (or
  `--file calls.json`). Re-read through that script before reporting any write
  as failed or any delete as a no-op. `refresh_world_data` timing out proves
  nothing.
- **Check what a read tool actually returns for your content shape before
  designing content around it.** Upstream `get_journal` hard-codes a 500-char
  page cap. The vendored build returns pages in full; the env var is only an
  optional operator cap. On a stock server, long pages truncate mid-sentence;
  author under ~450 chars per page, or read full text from a copy of the world
  data with `bridge/foundry/read-journals.py`.
- **The printed module is the only authority for module canon; secondary
  sources garble names.** Actual-play episodes, recaps and reviews mishear
  proper nouns constantly. Derive cast, dating and structure from the pack
  text, not from a podcast, a video, or your own earlier notes.
- **Run a published adventure from its own text, or expect to reset it.**
  Filling a published module's front end with invented NPCs and a parallel plot
  because the printed opening felt slow is the expensive mistake: the invention
  reads fine in play and then cannot be reconciled with the module's clock,
  cast, or ending. Read the module's pages before scene one, write prep notes
  from them, and mark homebrew as gap-filler in the campaign notes.
- **Campaign content is gitignored by design; doctrine is what gets tracked.**
  `campaigns/*` is excluded in the repo. A clean `git status` right after
  "committing" campaign files means they were never staged, not that they went
  up. Check with `git ls-files <path>` or `git check-ignore -v <path>`, and say
  plainly which copy is durable when a change spans both trees.
- **A hard limit or a missing tool in the bridge is patchable.** Patch the tool,
  don't reshape the content around it. The vendored build
  (`bridge/vendor/setup.sh`) regenerates from the pinned npm package and prints
  the delta; the journal page cap and the missing journal delete were both
  fixed there. Read the installed `dist/` source first to confirm the limit is
  real, then extend `setup.sh`. Recipe:
  `docs/foundry-operations/vendored-patch.md`.
- **Retiring a subsystem means grepping the world's content too.** Repo files,
  docs, and doctrine get cleaned first; journal pages, actor bios, and other
  in-world documents are forgotten and keep referring to machinery that no
  longer exists. Grep every artifact class that can reference it
  (`search_journals` matches page content), and plan the content pass as
  delete plus recreate per entry.
- **Driving the Foundry UI in the browser:** join with the passwordless GM
  seat. The page's own JS objects (`game`, `ui`) are not reachable from the
  browser tool's page evaluation; drive the DOM instead (for example
  `document.querySelector('#sidebar-tabs [data-tab="journal"]').click()`). If
  the canvas renders blank (WebGL unavailable), journals, sheets, directories,
  and forms still work via the DOM; do not burn time chasing map visuals.
- **Verify every new doctrine file actually loads as a skill.** Files in
  `bot/skills/` load by name. An unquoted colon in the frontmatter
  `description` breaks the YAML parse, and the fallback parser then misreads
  `platforms`. Quote scalars containing colons; after adding, renaming, or
  editing any file there, check `skill_view(name)` returns
  `readiness_status: available`. The CLI `hermes skills list` does not
  enumerate these external files; loading by name is the check.
- **Adding a doctrine file is a sweep, not a single write.** The set is
  enumerated by hand in `README.md`, `bot/README.md`, `docs/index.md`,
  `docs/status.md`, and the current architecture doc; refresh them all in the same
  pass, or stale rosters linger.
