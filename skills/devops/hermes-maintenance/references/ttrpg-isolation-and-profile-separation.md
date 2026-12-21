# Profile isolation migration (TTRPG separation) — verified 2026-08-10

Policy: TTRPG/campaign content belongs ONLY in the `ttrpg` profile. It is a
separate product from the general Hermes architecture work — GM prompts must
never mix with the default workflow. This reference records the ttrpg-side
layout and the migration procedure used to separate the two profiles.

## ttrpg-side layout (facts)

- **Profile home:** `~/.hermes/profiles/ttrpg/` — own `config.yaml`, `.env`,
  `cron/`, `scripts/`, `memories/`, `workspace/`, `state.db`.
- **Memory store:** `~/.memory-tencentdb/ttrpg-memory/` (own `vectors.db`,
  `scene_blocks/`, `records/`, `conversations/`); the default store is
  `~/.memory-tencentdb/memory-tdai/`. Two gateways: :8420 default, :8421 ttrpg.
- **Project + git repo:** `~/ttrpg_gm/` (local git, `main`). `.gitignore`
  excludes `.env`, `adventures/` (licensed DriveThruRPG PDFs — never push to
  GitHub even private), `characters/` (campaign data), `venv/`, `logs/`.

## Migration procedure (what actually worked)

1. **Inventory first** — find every ttrpg asset in the default profile:
   workspace `*.md` (grep
   `noodlr|foundry|ai-dm|ttrpg|dnd|dungeon|gm-prompt|vtt|dm-|tabletop|campaign|GM`),
   scripts dir, inbox items, scene blocks, repo mirrors. **Widen the grep
   beyond obvious terms** — on 2026-08-10 the narrower pattern missed
   `dm-research-prompt.md` and `vtt-landscape-2026-08-05.md`, both TTRPG
   content, sitting in the workspace since before the migration. Check
   `~/Library/Application Support/` too (app-data stragglers like
   `GhostDownloader/`).
2. **Move docs** → `~/ttrpg_gm/docs/`; commit to the ttrpg repo.
3. **Repoint cron** — if a ttrpg-owned script lives in the default scripts
   dir, `cp` it to `~/.hermes/profiles/ttrpg/scripts/`, update the cron
   prompt to the new absolute path
   (`hermes --profile ttrpg cron edit <id> --prompt '...'`), then delete the
   default copy.
4. **Scene block migration** — `cp` the block `.md` from
   `memory-tdai/scene_blocks/` → `ttrpg-memory/scene_blocks/`, `rm` the
   default copy, and remove its entry from
   `memory-tdai/.metadata/scene_index.json` (a plain JSON list of
   {filename, summary, heat, created, updated}); mirror the entry into the
   ttrpg store's index if present (it builds on scan otherwise).
5. **Strip the default inbox** (`~/workspace/inbox.md`) of ttrpg items → move
   them to `~/ttrpg_gm/docs/backlog.md`; sync the `hermes-infra` repo mirror
   (`docs/inbox.md`).
6. **Prove it with the fragment sweep** — `python3
   ~/.hermes/scripts/fragment-sweep.py` caught two ttrpg docs that the manual
   inventory missed (`noodlr-vs-foundryai-2026-08-06.md`,
   `foundry-modules-review-2026-08-06.md`). Re-run until imports/cron/env are
   0 and doc_refs are only the known-benign historical set.
7. **Verify** — `ls ~/workspace/*.md | grep -iE
   'noodlr|foundry|ai-dm|ttrpg|dnd|dungeon|gm-prompt|vtt|dm-|tabletop|campaign'`
   empty; `git -C ~/ttrpg_gm ls-files | grep -cE '(^|/)\\.env$|adventures|venv'`
   → 0. **The fragment sweep does NOT catch orphan files** — it flags
   imports/doc-refs/cron/env references, so an unreferenced TTRPG doc sitting
   in the workspace reports clean. The `ls + grep` check above is the only
   gate for orphans; use the widened pattern (verified 2026-08-10 when
   `dm-research-prompt.md` + `vtt-landscape-2026-08-05.md` escaped a narrower
   grep).

## Known limits (say these plainly)

- L0/L1 embedded vectors already in the default store cannot be hand-scrubbed
  (they live in `memory-tdai` embeddings). Going forward, ttrpg work must run
  in ttrpg-profile sessions so conversation capture routes to the ttrpg
  store. The migration is one-time; the routing rule is the durable fix.
- The ttrpg repo is local-only by default (licensing). A private GitHub push
  of code+docs is possible on request, never the adventure PDFs.
