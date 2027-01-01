---
name: foundry-vtt-gm-operations
description: "Run/verify a Foundry VTT world as GM via foundryvtt-mcp."
version: 1.0.0
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [foundry, vtt, ttrpg, mcp, ai-gm, deltagreen, bridge]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# Foundry VTT GM Operations

Driving or verifying a Foundry VTT world through the `foundryvtt-mcp` MCP
server (the bridge wired into a Hermes profile). Covers connection
verification, the tool set, content provisioning, and the failure modes that
cost real time. Project conventions live in the campaign repo's `AGENTS.md` —
read and follow them; do not restate them here.

## Standing rules (always on)

1. **Verify the bridge before trusting it.** Run the repo's bridge check
   (`bash bridge/check.sh`) — it proves, in order: Foundry answers on its port →
   the password secret is present → credentials authenticate → the MCP server
   registers its tools. A "configured" bridge and an "authenticated" one look
   identical in config; only the check tells them apart. Run it after any
   Foundry, credential, or config change.
2. **Never invent game state.** Foundry is the source of truth for mechanics,
   stats, and tokens; campaign memory is the truth for narrative history. On
   conflict, Foundry wins for state, memory wins for narrative. If the
   `mcp_foundry_*` tools are absent, diagnose the cause (rule 3) before
   telling the user anything about the bridge — absence in one session does
   not mean the bridge itself failed.
3. **Zero `mcp_foundry_*` tools has two very different causes — separate them
   before reacting.**
   - *Bridge-level:* Foundry down or credentials wrong ⇒ the server exits and
     every surface loses the tools. Prove it with `bash bridge/check.sh` (a
     one-shot run of this profile spawns its own server and is a second probe).
   - *Session-level (WebUI/Hermex especially):* the bridge is green — check
     passes, a one-shot sees the full set — but *this session's* toolset was
     built without it. Serving backends hold MCP registrations process-wide; a
     registration left stale by earlier world bounces makes later sessions in
     that process skip the re-spawn. Cure ladder: the user types `/reload-mcp`
     in the WebUI chat (endpoint auth-gated — not callable from the shell;
     confirm the surface actually intercepts it — some builds pass the text
     through to the agent as a plain message and nothing fires) → a fresh
     chat seats the tools (a live session may not rebuild its
     snapshot mid-conversation) → restart the serving backend only with
     explicit user consent.
   Check tool presence before any GM logic that assumes it. A bridge-level
   failure ⇒ say so plainly and run narrative-only. For a session-level seat
   that will not heal, gather evidence before claiming anything: the
   profile's `logs/mcp-stderr.log` records every bridge spawn, and the
   Foundry log runs `Created client session` → `User authentication
   successful` → `Vended World data` only on completed connections — a
   client-session line with no auth line behind it is a spawn that stalled
   or died mid-handshake. If the owner then elects to play anyway, run
   narrative-first: resolve actions in chat, coach sheet changes as exact
   player taps, keep a running ledger, reconcile once a heal lands — never
   fabricate Foundry state to cover the gap. And never rebuild MCP
   machinery — the reconnect command already exists.
4. **Ask before touching the world.** Creating/launching/deleting worlds and
   modifying the Foundry `Config/` directory require explicit approval. Reading
   `Data/` (worlds, modules, systems) is fine.
5. **Never print secrets.** The bridge user's password lives only in the
   profile `.env` as `MCP_FOUNDRY_PASSWORD`; config references it as
   `${MCP_FOUNDRY_PASSWORD}`. A license/API key pasted into chat is exposed —
   say so and do not echo it.
6. **No tables in replies — hard rule.** The user dislikes tables (wide ones
   overflow their iPhone). Use prose or short bullet lists. Session reports:
   what changed, what is verified, what is left — and when a choice leaves two
   copies of anything (a repo file plus a world journal, a file plus a profile),
   state plainly which copy is actually read and by what. The user treats a copy
   nothing consumes as a defect: declaring it up front is required; leaving him
   to discover it later is the failure.
7. **The campaign repo owns the narrative and table doctrines — read them
   before narrating, never regenerate them.** Start from the core:
   `bot/skills/ttrpg-ai-gm.md` — identity, doctrine index, and the owner's
   feedback ledger; it routes to the rest. `bot/skills/ttrpg-prep.md` is the
   Pre-Game Protocol, and it runs before the first scene of any campaign: read
   the entire adventure and write the GM's own prep notes, start the in-game
   clock and the offscreen world on day one, confirm the table contract, and
   check the Foundry setup. The doctrine files —
   `bot/skills/ttrpg-voice.md` (prose, dialogue, the "Prohibited Clichés"
   registry) and `ttrpg-campaign-tools.md` — carry the owner's standing
   preferences
   (novel-like interiority; relationships paramount; dialogue-first scenes
   with filled-in conversation; crunchy mechanics with active coaching; the player rolls
   their own checks and reports the number, the GM never rolls them; GM rolls
   (NPCs, reactions, offscreen events) from real RNG, shown openly; every called
   check names the skill, quotes the player's current value from the
   campaign sheet-mirror JSON rather than memory, and states modifiers; when
   a   roll lands on matching digits, verify them digit by digit before
   speaking: doubles are only equal digits (11, 22 … 99); any roll
   containing a zero (01–09, 10, 20, 40, 90…) is never a double, and a
   model's pattern-matching will misread a trailing zero as a repeat —
   check the actual numerals. Say outright that doubles make it a
   critical under the table rule — under target = crit success, over =
   crit failure, 100 always fails — never assume the player has internalized
   the house rule). The same doctrine carries the offscreen-ledger routine: the
   campaign's `engine.json` is the offscreen state (in-game clock, event table,
   convergence queue) and `offscreen-ledger.md` is its narrative mirror,
   appended from the tick block. Operate the engine through the
   `ttrpg-world-engine` skill; `ttrpg-campaign-tools.md` owns the session
   hooks. They are living
   documents: the owner dictates new items and they are appended in place,
   often verbatim. Extend them the same way — never paraphrase, merge,
   deduplicate, or "clean up" their items. One owner-directed exception:
   when he asks the guide's own register to change — e.g. drop absolutist
   "always/never" phrasing outside the prohibitions — rewrite that guide
   prose in place; dictated items and registry lines keep their exact
   words.
8. **Owner feedback is doctrine work — same pass, never deferred.** When the
   owner gives GMing feedback — any session, any campaign, any system — it
   lands before the pass closes: fold the item into the doctrine file that
   owns it (append;
   verbatim where he dictates wording), and log a dated line in the AI GM
   core's ledger (`bot/skills/ttrpg-ai-gm.md`). Feedback left in conversation
   does not survive into future sessions; the files are the GM's memory.
   When the ruling is bigger than one file (a writing ban, a format rule),
   the pass is not done at the owning file: sweep the doctrine set, the
   running adventure's outline journal, and the roster surfaces the sweep
   pitfall below enumerates, fixing mis-stated lines in place; every text
   you author for the project while doing it (doctrine, docs, STATUS,
   commits, replies) obeys the same bans, because these files seed future
   sessions' prose; and close by saying plainly what was swept and what was
   deliberately left as record. The hard style bans are canonical in
   `ttrpg-voice.md`; the current ones include: no em dashes anywhere
   in the writing, no staccato runs, no artificial "not X, it's Y"
   contrasts, and no reach for "sophisticated" register.

9. **Keep the running adventure's outline on hand.** Each running adventure
   gets a GM-only world journal, `Adventure Outline: <Campaign> (GM)`: a
   distilled steer-by map of the adventure's shape, its clocks, what the
   story needs, and where the natural nudges sit (distilled from the module
   text; extract recipe in Pitfalls). Read it like a dossier before running
   play and keep it in view. When the player drifts outside the adventure's
   scope or skips a beat the story needs, make the executive decision that
   nudges play back inside: natural, patched over blank spots, never
   permanently outside the parameters, stitched into the narrative when
   missed information arrives through an NPC. When the campaign moves to a
   new adventure, distill the new outline the same way and swap it in:
   create the replacement, read it back, then delete the old, with every id
   and name reference updated in the same pass.

10. **Combat, creature description, and stall beats follow table rules the
   first time they fire.** On a first combat, teach the round structure
   (initiative order, one action, Dodge as a reaction, armor math) before the
   player commits; put the board on the page with open GM dice. Honor a
   player-requested retcon of a narrated fight into real turn-by-turn combat:
   rewind and play it out. Describe creatures fully in-fiction on first
   sight, game terms kept out of the prose. When the player stalls and asks
   for the notebook to be continued, write numbered notes in player voice:
   real clues buried among peripheral facts and open questions, never the
   solution. Recipes and the house acid-weapon numbers:
   `references/table-and-combat.md`.

## Workflow

0. **Arrive oriented — read the recorded trail in full, first.** What
   happened between sessions is already recorded (ops thread, handoff doc,
   STATUS). Read it before deriving anything; the user expects no
   re-derivation and will call out wheel-reinvention. Sources, queries, and
   read recipes: `references/session-orientation.md`.
1. **Health check** — `bridge/check.sh` (or `get_health_status`). A "stale"
   marker means the cached world snapshot stopped following live changes; call
   `refresh_world_data()`.
2. **Orient** — `get_world_summary`, `get_scene_info`, and the `foundry://`
   resources for the current world.
3. **Confirm content is actually present** — a fresh world has `"modules": []`
   and zero actors/items/journals. Nothing to GM until a content module is
   installed AND enabled. Do not assume the bridge can reach adventure content
   just because the bridge is live.
4. **Drive state only through the documented tools** — see
   `references/mcp-bridge.md` for the tool set, exact parameter names, and the
   stubs to avoid.
5. **Deploy or repair through the installer, then prove it.**
   `scripts/install.sh --profile <p>` creates or refreshes the profile,
   registers the skills, sets the model, and writes the bridge config. It
   creates no campaign and writes no journal cap: limits stay opt-in and
   scaffolds wait for an adventure. `scripts/new-campaign.sh NAME` creates the
   campaign folder when one exists to run. `scripts/doctor.sh` is the gate:
   every line passes or the install is not done. Test install changes on a
   throwaway profile, never the owner's live one. Recipe:
   `references/install-and-profiles.md`.

## Pitfalls that cost time

- A stray `.env` in the server's working directory kills it at startup with an
  opaque "Connection closed" — the server's `dotenv.config()` reads `.env` from
  its *cwd*. Pin the cwd and keep its values valid.
- Pin the bridge package version and copy parameter names verbatim from the
  installed server; a float-up to latest can rename parameters silently.
- Diagnostics and compendium search return nothing without the **local REST
  API module** + `FOUNDRY_API_KEY` — that is a provisioning gap, not a broken
  tool. Install recipe in `references/mcp-bridge.md`.
- A purchased module's **license key is redeemed outside the world** and cannot
  be used through the bridge — see `references/content-provisioning.md`.
- Before diagnosing a bridge or seat failure, clear defunct `foundryvtt-mcp`
  leaves (`pgrep -fl foundryvtt-mcp`, then sweep ppid-1 strays — recipe in
  `hermes-profile-services`) so the process list shows only the live attempt;
  lingering strays read as active connections and mislead.
- Never coach or adjudicate rules from memory — the installed system is
  greppable ground truth: `lang/en.json` holds skill tooltips, and
  `module/roll/roll.js` defines crit/fumble behavior (matching digits =
  critical success/failure on the under/over side; 100 always fails) and the
  modifier steps (±20/±40). Check before stating odds.
- Reading adventure/module content when the session's MCP tools are absent:
  try raw bytes first — `strings` the pack's `.ldb` files and especially its
  `.log` (the LevelDB write-ahead log carries whole records as plaintext
  JSON) and grep for keywords; that alone usually recovers module prose, stat
  blocks, and journal text. Opening the pack as a database stays a
  copy-then-read job: copy the pack directory, read the copy, never in
  place. Scratch dumps from prior passes may exist (check first) but scratch
  prunes idle entries — re-derive rather than count on them. Module maps and
  handouts (`*.webp` under the module folder) read directly with vision for
  street and building labels.
- **Check what a read tool actually returns before designing content around
  it, and never bake a cap in to be safe.** Upstream `get_journal` hard-codes a
  500-char page cap; the vendored build removes it, returning each page in
  full, with `FOUNDRY_JOURNAL_TEXT_LIMIT` left as an optional operator cap
  (unset or invalid means uncapped). Do not author around a limit or set one
  "for safety" — a number becomes the permanent ceiling for every future read.
  On a stock server, long pages still truncate mid-sentence; read full text
  from a copy of the world data with `bridge/foundry/read-journals.py`.
- **A hard limit or a missing tool in the bridge is patchable — patch the tool,
  don't reshape the content around it.** The profile runs a vendored build
  (`bridge/vendor/setup.sh` regenerates it from the pinned npm package and
  prints the delta); upstream's hard-coded journal page cap and the missing
  journal delete were both fixed there with a handful of exact-match swaps.
  Read the installed `dist/` source first to confirm the limit is real and find
  its line — never assume from symptoms — then extend `setup.sh`. Authoring
  content to dodge a limit taxes every future decision (e.g. "keep pages under
  450 chars forever") to avoid a few auditable lines of patch. Recipe:
  `references/vendored-patch.md`.
- **Retiring a subsystem means grepping the world's *content* too.** Repo
  files, docs, and doctrine get cleaned first; journal pages, actor bios, and
  other in-world documents are forgotten and keep referring to machinery that
  no longer exists. Grep every artifact class that can reference it
  (`search_journals` matches page content), and plan the content pass as
  delete + recreate per entry — scriptable with the patched bridge
  (`foundry-call.py --file`), no UI required.
- Driving the Foundry UI in the browser (the operator surface): join with the
  passwordless GM seat. The page's own JS objects (`game`, `ui`) are NOT
  reachable from the browser tool's page evaluation — it runs in an isolated
  world; drive the DOM instead (e.g.
  `document.querySelector('#sidebar-tabs [data-tab="journal"]').click()`),
  which also switches sidebar tabs where the accessibility snapshot's refs
  fail to. If the canvas renders blank (WebGL unavailable in the default
  browser flow), journals, sheets, directories, and forms all still work via
  the DOM — don't burn time chasing map visuals.
- **Verify every new doctrine file actually loads as a skill.** Files in
  `bot/skills/` load by name in the owner's profile through external dirs; a
  fresh profile gets them only through the installer's copy step. An unquoted
  colon in the
  frontmatter `description` breaks the YAML parse, and the fallback parser
  then misreads `platforms`, so `skill_view` refuses the file with a
  misleading "not supported on this platform" while its siblings load fine.
  Quote scalars containing colons; after adding, renaming, or editing any
  file there, check `skill_view(name)` → `readiness_status: available`. The
  CLI `hermes skills list` does not enumerate these external files — loading
  by name is the check.
- **An upgrade is a one-way migration, and the licence signature covers the
  hostname.** Back up the world data and the old system tree before installing
  a new system version; read the log for the migration-success line; when
  Foundry refuses to start with a licence error, compare `license.json`'s
  `host` to `scutil --get LocalHostName` before assuming corruption. Recipe:
  `references/upgrades-and-license.md`.
- **Actor stat paths move between system majors.** On Delta Green 2.x the
  stats sit at `system.health`, `system.wp`, `system.sanity`, `system.skills`,
  not D&D's `system.attributes`; the vendored bridge patch maps the first
  three so `get_actor_details` reports them, and the rest need the actor JSON.
  Re-probe after every upgrade instead of trusting an old field map.
- **A fresh profile needs its skills copied in, not merely pointed at.**
  `skills.external_dirs` does not enumerate in `hermes skills list`, and a new
  profile inherits nothing. Register by copying each skill to
  `profiles/<p>/skills/ttrpg/<name>/SKILL.md`, then verify with a live turn.
  `hermes config set` accepts dotted keys and parses JSON values, which is how
  the MCP server block is written without the interactive `hermes mcp add`.
- **Profiles install skills in two modes — detect the mode before writing.**
  A profile's `skills/ttrpg/<name>/` may be plain copies or a symlink farm
  pointing into the repo (`ls -l` shows it instantly). Copy-based sync over a
  symlinked tree fails with bare "Permission denied" on every file, and a
  copy-oriented drift check misreads a healthy symlink install as drift —
  both look like tooling bugs but are the wrong mode. Treat a symlink farm as
  the better state: the profile reads the repo directly, so editing a skill
  through the profile IS a repo edit, and the sync tooling must handle both
  modes (skip-or-relink on symlinks, compare-through on reads) instead of
  forcing copies. Recipe: `references/install-and-profiles.md`.
- **A cloned bot profile also needs its roster entry and its `Bot Chat`
  session.** `hermes profile create --clone-from` copies config but not the
  `ui_meta.hermes-bots` block or the canonical session titled exactly
  `Bot Chat`; without both, Hermex reports the bot cannot load. Same file.
- **Adding a doctrine file is a sweep, not a single write.** The set is
  enumerated by hand in `README.md`, `bot/README.md`, `docs/index.md`,
  `docs/status.md`, and the current architecture doc (older dated snapshots stay
  as history), and it is wired into this skill's rules 7–8, the core's
  doctrine index, and `references/session-orientation.md` — refresh them all
  in the same pass (grep the old count phrasing, e.g. "four skills", to
  catch every list) or stale rosters linger; land the pass as a
  `docs+doctrine:` commit and push.
- **Foundry runs on this host; a dead port is not evidence it lives somewhere
  else.** `:30000` not answering means the Foundry host job is restarting and
  nothing more. Check `pgrep -fl 'app/main.js'` and the `com.hermes.foundryvtt`
  launchd job before saying anything about where Foundry is. Never restate a
  failed probe as "the host is another machine", even when older notes name
  one: a migration plan is not the live setup, and a wrong location reads to
  the user exactly like a real outage.
- **Printed module text never enters the public repo.** A pack assembled from a
  purchased adventure is the publisher's paid text. Packs live in a campaign's
  `prep/` (gitignored), and the repo-root `prep/` is gated the same way so an
  ad-hoc `--out` cannot land one there. Before committing anything derived from
  a module, prove where it will go with `git check-ignore -v <path>`; the leak
  shape is an ordinary-looking markdown blob under a scratch path.

## References

- `references/mcp-bridge.md` — connection/auth, the check, the tool inventory
  (with exact param names and stubs), failure modes, the local-REST-module fix,
  and the Foundry data-dir layout.
- `references/vendored-patch.md` — rebuilding and extending the vendored
  patched bridge: npm-pack vendoring, exact-match swaps with pristine diffs,
  the `--ignore-scripts` trap, config wiring, and the verify/upgrade ritual.
- `references/content-provisioning.md` — getting real adventure content into a
  world: purchased modules, license-key redemption, PDF pipeline, and the
  system-installed-vs-module-enabled distinction.
- `references/session-orientation.md` — arriving briefed: where the ops trail,
  handoff docs, and campaign memory live; how to read them (state-DB queries,
  full-read discipline, long-line wrapping).
- `references/install-and-profiles.md` — one-command install, the no-cap and
  no-seeded-campaign rules, doctor checks, skill registration layout,
  `hermes config set` semantics, bot-profile cloning, the throwaway-profile
  test ritual, the uncapped-journal proof, and the MkDocs colon trap.
- `references/upgrades-and-license.md` — backing up before a game-system
  upgrade, the one-way migration, the hostname licence trap and its fix, and
  versioned actor data paths.
- `references/table-and-combat.md` — turn-by-turn combat ritual (initiative
  board, reactions, armor math, acid-weapon house numbers), creature
  description on first sight, the stall-and-notes protocol, weapon-model
  pinning to sheet stats, NPC confessions under pressure.
- `bridge/foundry/foundry-call.py` — call any bridge tool from a plain shell (same
  stdio server the GM uses) when the session's toolset lacks `mcp_foundry_*`.
- `bridge/foundry/read-journals.py` — dump the FULL text of every journal from a copy
  of the world's data; bypasses the 500-char page cap (see Pitfalls).
