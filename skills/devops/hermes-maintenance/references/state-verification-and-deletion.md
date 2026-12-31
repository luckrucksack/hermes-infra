# State verification & deletion discipline

Verified 2026-08-10. Artifacts are point-in-time; the live system is truth, and a delete is not
done until every trace is gone.

**Artifacts are point-in-time; the live system is truth.** Surveys, analysis
docs, memory, and notes describe the system as it was WHEN WRITTEN. Never
report an artifact's claims as current facts. Before acting on anything an
artifact asserts, run the probe and diff:

```bash
~/.hermes/bin/fleet-check                           # live services, ports, cron vs declarations
python3 ~/.hermes/scripts/arch/gen-architecture.py  # rewrite ARCHITECTURE.md from live state
```

fleet-check compares live state against the declarations; gen-architecture writes the
architecture doc from it. If an artifact contradicts live state, the artifact is stale,
say so and act on the live reading.

**Deletions must include a fragment sweep.** Bulk deletion without reference
cleanup is haphazard and leaves landmines: broken imports (scripts importing
removed packages), docs pointing at nothing, stale claims. After ANY bulk
delete / refactor / prune:

```bash
python3 ~/.hermes/scripts/checks/fragment-sweep.py   # imports, doc refs, cron scripts, env vars
```

Fix everything it finds; re-run until `imports` / `cron_scripts` /
`env_vars` are 0. Known-benign `doc_refs` residue (do NOT chase): date-stamped
eval/review notes referencing files from their era (e.g.
`opencode-eval-2026-08-05.md` → CLAUDE.md/opencode.json/BRIEF.md,
`memory-hygiene-2026-08-03.md` → persona.md/reindex-memory-store.ts), those
are records of what existed then, not claims about now. If you edit a doc
that the sweep flags, include a skip-word ("deleted"/"removed"/"pruned") in
the edited line.

**Deletion checklist (every non-trivial delete):** 1) grep what references
the thing being deleted (scripts, configs, docs, cron) 2) delete 3) run
fragment-sweep and fix 4) update docs/manifests that mention it (stamp
snapshots as SUPERSEDED when reality moves on) 5) sync the `hermes-infra`
repo mirror if the file was committed 6) REBUILD generated output (docs
sites, search indexes) from the cleaned sources, rendered copies keep naming
the deleted thing until regenerated. General protocol:
`complete-removal` skill.

Traces live beyond the file: sweep these five before calling a delete
done; each has a different removal technique:

1. **Git history: paths AND bytes.** Two separate problems: the filename can
   be gone while the content survives inside files that still exist (a script
   that *generates* the thing, a menu that lists it, a doc that describes it)
   and inside older revisions of tracked files. Path probe:
   `git log --all --name-only --pretty=format: | sort -u | grep -i <name>`.
   Byte probe: scan every blob's content
   (`git cat-file --batch-all-objects --batch-check`), a successful path purge
   is NOT a content purge. Full recipe: `references/git-history-purge.md`
   (copied here from `github-push-and-backup`).
2. **Derived stores.** Memory/vector DBs, search indexes, session journals,
   exports: `grep -rla <marker> ~/.memory-tencentdb/<store> ~/.hermes/profiles/<p>/`.
3. **Rendered/published output.** A generated site keeps serving deleted text
   until it is rebuilt AND redeployed, check the live URL with a cache-buster
   (`curl -s "https://<site>/?v=$(date +%s)"`) after CI finishes, not the local
   build dir.
4. **Remote/server-side copies.** Verify from a FRESH CLONE, never from your
   local rewrite or working tree; plus CI artifacts of pre-deletion builds,
   and any forks.
5. **Other copies.** Backups and state snapshots, Trash,
   `tmutil listlocalsnapshots /`, exported chat/ticket histories, a second clone.

Rules that keep these sweeps honest:
- **Names are not content.** A filename grep proves nothing; scan bytes and
  re-scan after each pass, the first "clean" report is usually
  clean-for-paths only.
- **`rm` deletes files, never directories.** An empty dir keeps advertising the
  deleted thing by name: `find <tree> -type d -empty`, then remove.
- **A deletion request is executed, not reported on.** If the user asks again
  for something they asked about before, the earlier session answered with a
  status report instead of deleting, the artifact's survival is the evidence.
  Search history/exports for the earlier request, say so, then finish it.
- **Scrub with precise patterns, not the bare phrase.** Matching the filename
  form or the quoted title avoids hitting the rules file that PROHIBITS the
  thing ("never create sample adventures…"), whose removal loses the guard rail
  rather than the content.

Two traps that keep costing round trips:
- **Never regex-patch generated HTML/JSON.** A non-greedy
  `<li>…<needle>.*?</li>` pattern can anchor at the FIRST `<li>` in the file
  and swallow everything up to the match, silently destroying content. Patch
  SOURCES; regenerate output (`uvx --with mkdocs-material mkdocs build`
  ephemeral tool env; do not install build themes into other projects'
  venvs), then re-grep the output to confirm the scrub survived.
- **`cmd | tail` reports TAIL's exit status.** A `||` fallback after a
  pipeline never fires even when the real command failed (a rejected flag
  reads as success). Add `set -o pipefail`, or run the fallible command
  unpiped and check its status directly.

**Profile isolation migrations** (moving a content domain, e.g. TTRPG, out
of the default profile into its own profile/repo/memory store: ttrpg-side
layout facts, scene-block moves between TencentDB stores + scene_index.json
edits, cron repointing, sweep verification):
`references/ttrpg-isolation-and-profile-separation.md`

**`fleet.yaml` is an artifact too, and a small one.** It holds intent only: the jobs
that must be running and their ports, the profiles that should exist, retired labels,
and the aux rail pointer. Skills, env keys, model chains and plugin lists are not in it
and are not read from it, because they have their own owners (`skills-register.json`,
each profile's `.env` and `config.yaml`). fleet-check reads every fact from its own
authority and applies rules, so it can find drift a hand-copied declaration would have
hidden. When the two disagree, decide which side is authoritative BEFORE editing either,
and never settle it by copying live into the declaration to make a checker go green:
that produces a document that agrees with the drift and hides the thing the check exists
to find. Two outcomes are both legitimate: live is right and the intent is stale
(declare it), or the live thing is junk and the intent should not name it (delete the
live thing instead).

The catch-up path, in order:

1. `fleet-check` (no flags) for the findings, then `--only <group>` for one group
   (`profile|skill|service|rail`, plural also accepted).
2. Settle every ambiguous item before touching anything: a skill you cannot tell is
   ours or upstream's, a leftover whose provenance you cannot establish. A guess written
   into a declaration cannot be told apart from a decision.
3. Prove the junk is junk, then remove it. A `*.bak` beside a live skill may be a
   symlink to the same canonical target as its twin: `diff -rq` FOLLOWS symlinks, so
   "identical" describes the shared target and says nothing about two copies. Check
   `islink`/`readlink`; `skills-links.py --fix` already treats exactly this shape as
   `stray-bak` and its own action is `unlink`.
4. Make the decision where the fact lives. Services go in `fleet.yaml` under the
   profile's `services:` (the label, and the port if it answers one). A skill's
   classification goes in `skills-register.json`: `shared` with its canonical `rel`, or
   `local[<profile>]` if it belongs to one profile, or `external` with its target.
   `--propose` prints loaded-but-undeclared jobs and the counts without writing.
5. There is no `--adopt`, deliberately: it regenerated the declaration from the machine,
   which is the drift this checker exists to catch. If you want it, you are choosing to
   bless a drift; write the decision instead.
6. Re-run `fleet-check` for 0 findings, and check the header: declared profiles and
   services should equal the observed ones. If you changed the checker itself, run
   `fleet-drift-test.py` too, so the fail path is still proven.
7. Env keys are observed from each profile's `.env`, not declared. Never add an env key
   to `fleet.yaml` to silence a finding: no rule reads one.
