# Delta Green (`deltagreen` system) — agent creation & actor-data verification

System `deltagreen` v1.7.x on Foundry v13/14; world `deltagreen`. Campaign
context lives in `~/ttrpg_gm/docs/` — read the newest live-session handoff doc
there before supporting a live session.

## Agent creation procedure

1. Actors sidebar → Create Actor → type **Agent**. New agents come with all six
   statistics at 10 ("average adult" placeholders) and Delta Green's standard
   **base skills** preloaded (Accounting 10, Alertness 20, Athletics 30 …
   Unarmed Combat 40). That is the correct blank state — profession points
   layer on top later; never clear it.
2. Statistics: **roll 4D6 drop lowest six times** and assign the six results to
   STR, CON, DEX, INT, POW, CHA (scale 3–18) — the official quick-start method
   ("roll 4D6, drop the lowest … six times, and assign each number to one
   stat"). The base system has **no stat-generation roller**; the sheet only
   rolls tests (tap a stat's name → test vs stat ×5).
3. Entry UI: the small **✎ pen ("Edit Stats")** button beside the stat block
   opens the "Edit statistics form" (`data-action="openStatsEdit"`, template
   `templates/actor/edit-stats.html`); fields commit live as typed.
4. Derived values recompute at render:
   - HP max = ⌈(STR + CON) / 2⌉
   - WP max = POW
   - SAN max = 99 − Unnatural skill
5. Manual finishing pass (none of these auto-follow):
   - current HP → type the max; current WP → type the max (fresh agent = full)
   - **SAN = POW × 5** — set by hand. The system only initializes SAN from POW
     when its value is ≥ 100 (init sentinel) and treats it as manually edited
     afterwards, so it will NOT follow a changed POW.
   - Breaking Point → the Reset control (sets SAN − POW)

## The ×5 display trap

Stats are stored raw; the sheet shows `(NN%)` = value × 5 next to each one — the
d100 test target. Players instinctively pre-multiply ("I rolled 14 so times 5")
and then see the number double when they type 70 in ("350%"). Rule to state up
front: **enter raw values only; the sheet does the ×5.**

## Sheet UI map — verify against the INSTALLED templates first

The system ships two agent-sheet layouts: v1 (`agent-sheet.js`, the registered
default) and a partially refactored v2 (`agent-sheet-v2.js`, registration
commented out in v1.7.0). Controls differ between them, which produced a
wrong-icon instruction once — always grep `Data/systems/deltagreen/templates/`
for the action name and describe what the file actually renders.

- Stats grid (raw value + `(NN%)` + distinguishing feature):
  `partials/attributes-grid-partial.html`, rendered by `parts/physical-tab.html`
  — tab label **"Statistics"**.
- HP / WP / SAN current values: header partials (`health-partial.html`,
  `willpower-partial.html`, `sanity-agent.html`). Current = editable input;
  max = computed display (only `unnatural`-type actors get an editable max).
- Breaking Point: v1 → `parts/motivations-tab.html` (tab label
  **"Psychological"**; small text **Reset** button, action
  `resetBreakingPoint`). v2 layout → `parts/left-bar.html`, ♻ icon. Tab labels
  are historical: "Statistics" = physical-tab, "Psychological" = motivations-tab.
- Derived data runs in the legacy `prepareData()` override
  (`module/actor/actor.js` → `_prepareAgentData`), computed client-side per
  render — values are not persisted by ordinary updates.

## Verifying actor state from the world DB (read-only)

World data = LevelDB per collection under
`Data/worlds/deltagreen/data/<collection>` (actors, journal, users, settings…),
LOCKED while the world runs. Never stop the world or write to inspect — copy,
then read:

1. `cp -R "<data>/worlds/deltagreen/data/actors" ~/.hermes/cache/scratch/actors-copy`
2. `node scripts/read-leveldb-dump.js ../actors-copy` (from a dir with
   `classic-level` installed — e.g. `~/.hermes/cache/scratch/foundry-db/`;
   `npm i classic-level` if scratch was pruned).
3. Actor keys: `!actors!<id>` (the actor) and `!actors!items!<id>.<itemId>`
   (embedded items — filter them out when listing actors).

### Writing actor data (needs the world stopped)

Reads never justify a stop; writes are legitimate when a field the user needs
never persisted (e.g. a manual pass left current HP/WP at the placeholder).
LevelDB unlocks the moment the world deactivates — do writes inside the same
stopped window as any module/`world.json` work (one bounce total; recipe:
`references/world-users-and-admin-auth.md`).

1. `cp -R` the collection dir to scratch with a timestamp (backup first).
2. Patch ONLY the affected doc(s) — `node scripts/leveldb-patch.js <dbdir>
   "!actors!<id>" patch.json` (run from a dir with `classic-level` installed;
   deep-merges a JSON patch, writes, re-reads; `--dry-run` previews). Ad-hoc
   scripts must follow the same shape: drain any iterator BEFORE `db.put()`,
   write only changed docs, re-read via `db.get` to verify.
3. Relaunch and report before/after values from the re-read.

**Stored ≠ displayed.** A copy shows last-PERSISTED values only. Derived fields
(HP/WP max, x5) are computed at render and NOT written back on ordinary
updates — a dump can read `max: 10` while the user's screen correctly shows the
computed value. Audit persistence for the fields the user types (statistics,
current HP/WP, SAN, breaking point); judge derived fields by the formulas and
never report a stale dump as a bug. After each milestone, report back which
fields saved and which still hold their old values.

## Chargen wizard module (installed + activated)

**Delta Green Character Creation Wizard** (`delta-green-agent-wizard`, from
`github.com/pigeon-labs-stack` releases; installed via the `/setup` API — flow:
`references/setup-api.md`). Declares Foundry v13 minimum; installs and loads on
14.365 (any "unverified for this version" notice is cosmetic; the user waived
pre-verification — handle issues live). **Enabling it for the world goes
through the `core.moduleConfiguration` setting, NOT `world.json` — the v14
activation trap (`references/setup-api.md`; re-runnable:
`scripts/enable-module-in-world.js`).** Client delivery is provable with the
`/game` script-tag check (setup-api.md); if the bar does not appear for the
user after a FULL page reload, read the browser console for module errors
before doubting the install. The bar injects into the sheet's `.window-content`
(top of the sheet body) via hooks on BOTH sheet classes (`renderDGAgentSheet`,
`renderDGAgentSheetV2`): **Agent Wizard** + Export PDF (DD Form 315) +
Export JSON + Import JSON (+ collapse toggle).

- Flow: Statistics → Profession → Skills → Bonus Skills → Bonds → Biography →
  Equipment → Review → **Apply to Sheet** (nothing lands until Apply).
- Stats step: the six rolls are already on the sheet — re-enter the same raw
  values (or skip); never re-roll.
- Profession data ships in the module's `scripts/professions.js` — read it for
  exact packages instead of recalling the book. E.g. **Federal Agent**:
  Alertness 50, Bureaucracy 40, Criminology 50, Drive 50, Firearms 50,
  Forensics 30, HUMINT 60, Law 30, Persuade 50, Search 50, Unarmed Combat 60;
  choose one of Accounting 60 / Computer Science 50 / Foreign Language 50 /
  Heavy Weapons 50 / Pharmacy 50; 3 bonds. Recommended for this user's solo
  play (the briefing is natively FBI-framed).
- Do the Skills/Bonus steps WITH the user — bonus-point placement is the
  solo-survivability decision.

## Reporting rules during chargen (user-facing)

- **Disambiguate current vs max.** HP/WP rows read `[current] / [max]`. When
  the user reports "HP still says ten", establish which of the two numbers he
  is reading before explaining anything; do not re-assert behavior the screen
  appears to contradict — check the code path first, then answer.
- **Check the installed templates before naming any control.** Sheet layouts
  differ between system versions (the ♻ seen in one layout is a "Reset" text
  button on the "Psychological" tab in the default one). Grep the installed
  `Data/systems/deltagreen/templates/` for the action name and describe what
  actually renders — never describe a control from memory of a sibling
  layout.
- **Verify from a COPY of the world DB** — reads never justify a stop; never
  stop a live world merely to peek, and don't drive his live screen mid-build
  to inspect (play/GMing still follows the visible-screen directive in
  `references/user-preferences.md`). WRITES (LevelDB patches, `world.json`
  edits, module installs) need the world stopped; batch every stopped-state
  task into ONE announced window — every bounce drops all live sessions
  (recipe: `references/world-users-and-admin-auth.md`, install flow:
  `references/setup-api.md`). Back up before writing; verify by re-read.
- After each milestone report which fields SAVED and which still hold old
  values; that readback is what he expects.
- Beware stored-vs-displayed: derived fields (HP/WP max) compute at render and
  read stale in a dump — judge them by their formulas, never call a stale copy
  a bug.

## Related tooling

- DB tools: `scripts/read-leveldb-dump.js` (read a copy),
  `scripts/leveldb-patch.js` (one-doc patch while stopped).
- System compendium `deltagreen.pregens` ships ready-made agents — known-good
  actors for sanity-checking derived values.
