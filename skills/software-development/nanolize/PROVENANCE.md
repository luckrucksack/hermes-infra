# Where this skill came from

Written here, not vendored. It documents the nanolize CLI installed on this Mac,
which is the tool from [NVlabs/nanolize](https://github.com/NVlabs/nanolize)
(Apache-2.0), pinned to upstream git commit `d40c586f`.

The always-on half of nanolize (`nano-skill/nano-coding/SKILL.md`) is the separate
skill `nano-coding` beside this one, which is a verbatim copy of upstream. This
skill is the harness half: how to run the CLI, what works on macOS, and what does
not.

## The installed tool

```
command  ~/.local/bin/nanolize          (uv tool, v1.1)
venv     ~/.local/share/uv/tools/nanolize/  (python 3.12)
pin      git+https://github.com/NVlabs/nanolize.git@d40c586f
```

Reinstall or move the pin:

```bash
uv tool install --python 3.12 "git+https://github.com/NVlabs/nanolize.git"
uv tool upgrade nanolize        # moves to the newest upstream commit
```

The uv tool lives outside `~/.hermes/hermes-agent/`, so Hermes updates do not
touch it. This skill lives in `skills-canonical/` and is symlinked into every
profile, so it is bespoke and ours to edit.

## What was decided, and why

The CLI is installed; the MCP server is not registered. `nanolize serve` works
(verified by a real MCP handshake), but registering it would put roughly thirty
tools plus a long instructions block into every API call on every turn. The CLI
plus this skill reaches the same capability at no per-turn cost, which is the
footprint ladder the Hermes repo itself prescribes (CLI command + skill above an
MCP server). The rewrite runner on macOS is codex, which works; the Antigravity
and video paths need Linux bubblewrap and are unavailable here.
