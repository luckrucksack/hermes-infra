---
name: nanolize
description: Use when shrinking a repo or sizing its agent token cost.
---

# nanolize

nanolize (NVlabs, Apache-2.0) rewrites a repository into a smaller one that keeps
selected behavior, and it measures what a repo costs an agent to read. This skill
covers the installed CLI on this Mac: what runs here, what does not, and the
read-only-first method. The sibling skill `nano-coding` is the always-on half
(write lean code from the start); this one is the harness that shrinks a repo that
already exists.

## What is installed, and where

`nanolize` v1.1 is a uv tool: the command at `~/.local/bin/nanolize`, its own venv
under `~/.local/share/uv/tools/nanolize/`, pinned to upstream git commit `d40c586f`.
It sits outside the Hermes update path, so a Hermes update cannot drop it. Reinstall
or re-pin with:

```bash
uv tool install --python 3.12 "git+https://github.com/NVlabs/nanolize.git"
```

`nanolize --help` lists about eighty subcommands; the ones that matter are below.

## Start read-only

The analysis stages need no runner and no sandbox, and they never touch the
checkout. Run them first on any repo:

```bash
cd /path/to/repo
nanolize count-tokens .        # total tokens, source vs configuration, per file
nanolize inspect .             # complexity candidates with file:line, and a review count
nanolize discover .            # source evidence for a capability map
```

`count-tokens` answers "what does this repo cost an agent to read", which is the
cheapest useful thing here. `inspect` names the functions worth a look. Both are
read-only, and `git status --short` is empty afterwards (verified on cratedoctor:
31 files, 7,134 lines, 66 candidates).

## The rewrite half

A rewrite needs a runner (the coding agent that does the work) and frozen checks
that prove behavior was kept. On this Mac:

- The default runner is **codex**, and it works. Codex is not on `PATH`; it ships
  inside the ChatGPT app at
  `/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex`. Put that
  directory on `PATH` and `nanolize doctor` reports `agent_runner: ready`. It
  reuses the existing ChatGPT login, so no API key is needed.
- The **agy** (Antigravity/Gemini) runner and **product=video** renders want
  `bwrap` (bubblewrap), a Linux program that is not installed here. Checks fall
  back to an unconfined mode without it, but the docs tie those two runner paths
  to it, so treat them as unavailable on this machine.
- `pi` and `claude` are not installed.

A full rewrite is therefore possible through codex, and it is a real, expensive,
repo-mutating action. Point it at a repo only with the owner's word, and prefer a
small disposable repo before any repo that matters. A repo with a large test suite
and byte-exact outputs (djset is the example here) is the worst first target,
because nobody can review a 45% rewrite of it.

## The MCP server: works, deliberately not registered

`nanolize serve` runs an MCP server on stdio and answers a proper handshake
(verified here). It is deliberately **not** registered in `~/.hermes/config.yaml`,
because Hermes injects every MCP tool into every conversation: nanolize's server
exposes about thirty tools and a very long instructions block, which would sit on
every API call for a capability used rarely. The CLI plus this skill reaches the
same capability and loads only when the work is on the table. If a Hermes-native
route is ever wanted, add this and restart:

```yaml
mcp_servers:
  nanolize:
    command: "/Users/chriscoon/.local/bin/nanolize"
    args: ["serve"]
```

## Two traps

- **The leaked PYTHONPATH.** Run from an agent terminal or code kernel, `nanolize
  serve` and any command that imports `mcp` dies with an ImportError: the
  environment leaks a `PYTHONPATH` aimed at the managed Python 3.14
  site-packages, and nanolize's 3.12 venv loads the 3.14 build of `pydantic_core`.
  Run it as `env -u PYTHONPATH nanolize ...`. From a plain shell it is fine. This
  is a host quirk, not a nanolize defect, so do not "repair" nanolize over it.
- **The workspace must be a git repo.** `nanolize` refuses to start otherwise
  (`source_inventory: blocked`, `git_head: null`). Name a real checkout, not a
  scratch directory.
