# Tool Evaluation Workflow

Evaluating a third-party tool/software/service for potential use in the user's stack.
The constraint: evaluate thoroughly against the existing stack BEFORE installing.
Only install on explicit user approval.

## When to Use

- User asks about, shares, or expresses interest in a new tool/software/library
- User asks "what do you think of X?" — evaluate, don't just opine
- Evaluating whether to replace or supplement an existing component
- The user links a Reddit post / HN thread / blog about a tool and asks your take

## Prerequisites

- The tool's public-facing GitHub repo, docs site, and package registry entry
- Knowledge of the user's existing stack for the same domain (comparison target)
- `temporal-anchor` skill for date-verifying claims; `grounded-citations` for citation ledger

## Workflow

1. **Do NOT install yet.** The evaluation phase is read-only. Installing before the
   user approves creates cleanup waste and violates trust. Wait for explicit go-ahead.

2. **Primary-source triage.** Extract the GitHub README (ground truth), check the
   license and repo health via the GitHub API (stars, pushed_at, open_issues_count,
   forks). Check the package registry entry (npm/PyPI/crates.io). Look at the
   Cargo.toml / package.json for dependencies and build toolchain depth.

3. **Security & maintenance audit.** Read the CHANGELOG for recent fix notes
   (security patches, crash fixes, breaking changes). Check for CI config, test
   structure, and fuzzing. Note the dependency tree depth and build dependencies
   (Go, NASM, CMake, Clang, etc. for Rust projects — these are unusual dependencies
   that may not be available).

4. **Test a basic operation.** If the tool has a CLI or demo, run one smoke test
   to verify it actually works and produces output matching the README claims.
   For MCP tools: test the MCP server startup and a tool call.

5. **Feature comparison against existing stack.** Map each claimed feature to what
   the user already has in that domain. Identify genuinely NEW capabilities the
   user's stack doesn't cover vs features that are already handled. Be honest about
   downgrades too — a tool might be worse at something the user already does well.

6. **Failure-mode analysis before recommending.** When a technique/feature looks
   promising, enumerate what can go wrong before suggesting adoption. Consider:
   false negatives, false positives, token cost inversion, edge cases where the
   shortcut produces worse results than the full path. The user would rather
   over-research than under-research — never shortcut to "this saves tokens"
   without considering the costs of being wrong.

7. **Get a verdict.** Based on the comparison, decide: (a) clear upgrade —
   present with reasoning, (b) incremental win in specific areas — present with
   caveats, (c) not compelling — explain why existing stack wins, (d) interesting
   ideas but not as a replacement — note the patterns worth borrowing.

8. **Install only on explicit approval.** If the user says "install it", go ahead.
   If they haven't said yes, leave it alone. If you already installed prematurely,
   own the mistake and clean up immediately (see Cleanup below).

## Cleanup after premature install

If you installed without approval and the verdict is "don't keep":

1. Uninstall via the tool's own method (`npm uninstall -g`, `pip uninstall`, etc.)
2. Check for leftover cache dirs (`~/.cache/<tool>`, `~/.local/share/<tool>`)
3. Check for config references (grep in `~/.hermes/`, `~/.hermes/config.yaml`)
4. Check for state files, ghost profiles, persisted data directories
5. Remove any fetched research cache files (from `~/.hermes/cache/web/`)
6. Verify all traces are gone — `which <tool>`, `npm ls -g`, `find ~ -maxdepth 5
   -iname "*<tool>*" 2>/dev/null`
   See the `complete-removal` skill for the full protocol.

## Pitfalls

- **Installing before the verdict.** This is the most common mistake. The evaluation
  phase is READ-ONLY. Every tool added to the stack creates a maintenance burden
  (updates, cache files, config drift, deprecation tracking) even if unused.
- **Treating "open source" as "already better."** Compare against the specific
  stack, not against "nothing." The user's existing solution may be more mature,
  better integrated, or more performant for their use case.
- **Skipping the comparison step.** Don't evaluate a tool in isolation — always
  benchmark it against what the user already has. A tool that's good in general
  may not be an upgrade for THIS setup.
- **Recommending a technique without analyzing failure modes.** The user wants
  to hear what can go wrong — false negatives, cost inversion, edge cases —
  before agreeing to adopt something. Present risks alongside benefits.
- **Leaving cache droppings after uninstall.** npm leaves node_modules; pip
  leaves site-packages entries; most tools leave cache dirs. The `complete-removal`
  protocol applies after every uninstall.
- **Confusing "interesting architecture" with "useful addition."** A tool can be
  technically impressive (custom TLS stack, novel solve-and-bounce pattern) without
  being a net improvement over the user's existing setup. Engineering quality and
  fitness-to-stack are separate evaluations.
- **npm install is not free.** `npm install -g` can pull in 130+ transitive
  packages and 30+ MB of binary. Evaluate the footprint before installing.