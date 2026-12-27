# Repo claims-vs-reality audit (honesty pass)

Use when the user asks to "clean up the docs", "fix the performative bullshit",
"compare what's written vs GitHub", sanity-check a public repo, or when auditing
a project that may contain AI-generated artifacts that LOOK done but aren't.
Same stance as the parent skill: every sentence in README/STATUS/docs/arch-diagrams
is a CLAIM; the live system, git state, and upstream dependencies are ground truth.
Docs describe intent — the green CI run is the only proof a public repo is healthy.
Worked in full: ttrpg-gm repo, 2026-09-04.

## Verification vectors (read-only, fast — run in parallel)

- Git reality: `git status --short --branch` (uncommitted drift), `git ls-files | sort`
  (what's actually published vs what exists on disk), `git remote -v`, `git log --oneline -15`.
- GitHub metadata: `gh repo view <owner>/<repo> --json visibility,description,homepageUrl,repositoryTopics,isArchived,updatedAt`
  (note: `hasPages` is NOT a valid gh JSON field — use the pages API instead).
- CI health: `gh api "repos/<owner>/<repo>/actions/runs?per_page=5"` and compare conclusions.
  A stale Pages site almost always = failing runs since the last success.
- Failed-run root cause: `gh run list --workflow <name> --limit 1 --json databaseId`
  then `gh run view <id> --log-failed` (greps for ERROR lines, not the warning noise).
- Pages liveness: `curl -s -o /dev/null -w "HTTP %{http_code}\n" https://<owner>.github.io/<repo>/`
- Pages build mode: `gh api repos/<owner>/<repo>/pages -q '.build_type'` (workflow vs legacy).
- Upstream/dependency reality: `curl -s https://registry.npmjs.org/<pkg>` (get the real version),
  and fetch the package's GitHub README — verify env-var names, tool names, tool lists against
  upstream, never from memory or from what the project's own docs claim.

## Performative-code detection pattern

AI-generated modules often "look done": docstring, CLI, pretty `--dry-run` output —
but call APIs that don't exist over transports that don't exist. Detection:

1. For every external call in the code, verify BOTH the transport and the target:
   - transport: is there really an HTTP endpoint here? (MCP servers are stdio —
     an HTTP POST to the VTT's web port can never work)
   - target: does the upstream server actually expose that tool? (e.g. foundryvtt-mcp
     has NO `create_actor` tool and no roll-table tools — actors/roll tables are manual;
     `lookup_rule` and `diagnose_errors` are stubs upstream)
2. The dry-run path prints nicely; the real path was never runnable. Prove the real path
   can execute (or rewrite it to something honest) — the pretty output is not evidence.
3. Check that install/verify steps don't hang: `npx <mcp-server> --version` is a trap —
   MCP stdio servers ignore `--version` and just start a session waiting on stdin.
4. Cross-check every env var the code/config uses against the upstream README's table
   (e.g. FOUNDRY_URL / FOUNDRY_USERNAME / FOUNDRY_PASSWORD / FOUNDRY_WRITE_ENABLED are real;
   a config block quoting invented vars would silently fail).

## Typical stale-doc findings (all seen 2026-09-04 in ttrpg-gm)

- Root STATUS.md claims "no executable code" while pipeline/ + scripts/ exist → rewrite to
  current reality; split explicit "verified" vs "not yet done" lists.
- READMEs referencing deleted modules after a purge (gm_core, DATA_DIR, .env.template) → rewrite
  as decision record with Status: superseded + the date.
- Cost claims contradicted by the repo's own cost model ("no fees" vs model API costs) → fix to
  the honest range with a pointer to the cost doc.
- "Auto-publishing works" while every CI run fails → the doc was intent, not fact.
- Docs describing planned work as implemented → rephrase to "Not yet done: ...".

## Fix + verify loop (edits are not done until proven)

- After edits run the ACTUAL build CI runs: `mkdocs build --strict --site-dir /tmp/x`,
  `python3 -m py_compile <files>`, `bash -n script.sh`.
- Live-test rewritten tools against a fixture (create /tmp/adventure JSONs, run the CLI,
  inspect the output) — don't just compile-check.
- Review `git diff --stat` + the full diff end-to-end before committing.
- Commit locally; NEVER push without the user's explicit OK (user rule — present approval
  points via clarify). After push, watch the Actions run to confirm green.

## mkdocs-specific gotchas (bite every time)

- `theme: material` in mkdocs.yml fails if the workflow only installs `mkdocs`:
  `ERROR - Config value 'theme': Unrecognised theme name: 'material'`.
  Fix: `pip install mkdocs mkdocs-material` in the workflow.
- `mkdocs build --strict` warns about orphan docs ("pages exist ... not included in the nav")
  — add them to the nav; it's free completeness.
- nav entries pointing OUTSIDE docs_dir (e.g. `../STATUS.md`) are fragile — keep such
  root-level status files out of the nav (they still render on GitHub); the site builds
  its own home page.

## Tooling pitfalls

- `json.load(path_obj)` fails in Python 3.14 — Path has no `.read()`; use `json.loads(p.read_text())`.
- The patch tool can mangle multi-line `echo` blocks in shell scripts (trailing `+` artifacts) —
  re-read the patched region before committing scripts.
- Profile config edits: back up first (`cp config.yaml /tmp/<name>-backup-<date>.yaml`),
  and state the restart requirement when done.
