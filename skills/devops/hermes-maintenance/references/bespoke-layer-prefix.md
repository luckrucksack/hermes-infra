# Pre-fixing the bespoke layer against a new Hermes source

An update restores core and none of the hand-built surface — plugins, launchd jobs, `~/.hermes/bin`,
`~/.hermes/scripts`, the memory gateway's env wiring. Fix the hand-built surface against the new
source *before* the update runs, so the update lands on already-compatible code.

## Read the target tree without installing it

`git show <tag>:path` is cheaper than a worktree and always available; use it to see what the new
version does to a file you patch or import from.

`git worktree add ~/.hermes/cache/<tag>-src <tag>` when you need to grep the whole tree or run
something from it.

## Core symbols move between modules — make imports dual-path, new path first

```python
try:                                    # the new location
    from approval.gate import ...
except ImportError:                     # the old one
except ImportError:
    from tools.approval import ...
```

Prove BOTH sides. The old path by importing the plugin on the current install; the new path by
AST-parsing the target tag for the exact symbol. An import that is guarded but whose new path lacks
the symbol is worse than no guard at all: both branches fail, and it fails only after the update
lands.

## A config key the installed version does not know needs `--force`

`hermes config set dashboard.sessions legacy --force` writes it anyway. Older versions ignore
unknown keys; newer ones read it. Without `--force` the write is refused and the knob silently
never lands.

## `export HERMES_HOME=...` leaks into later terminal calls

The terminal session is persistent, so a config write after that export lands in the throwaway home
and *looks* successful. `unset HERMES_HOME` before touching the real one, and read the key back
from the real home to prove it.

## `venv/bin/python script.py` re-launches under the managed runtime

It can lose the venv's packages — a missing `ruamel`, or a `ModuleNotFoundError` from a file that
works fine via `-c`. Probe with `-c "exec(compile(open(p).read(),p,'exec'))"` or from the
`execute_code` kernel instead of trusting the interpreter path.

## `gen-architecture.py` probes the bespoke layer

Preload + marker, scripts/bin inventory with purpose, our plugins and their enabled state, the
Gemini aux rail, the patch series and its markers, desktop clients, plugin installs and their pins.
Extend its probes and re-run it; never hand-edit `ARCHITECTURE.md`. Its own probe traps (symlinks,
stale verdicts, dated facts) are in `probe-pitfalls.md`.

## A rebuilt Electron bundle is not a running one

The change is in the artifact the moment `dist` / `dist-webapp` / the packaged app are built, and
that is provable by grepping the built code. A Desktop process keeps executing the bundle it started
with until quit-and-reopen, so say plainly that it reaches the user at the next relaunch — and do not
relaunch for him when the reason he cares is draft durability, because the relaunch is what kills a
parked draft.

The packaged app keeps its renderer chunks unpacked: the fix lives in
`Contents/Resources/app.asar.unpacked/dist/`, and grepping `app.asar` returns nothing — a false
negative that reads as "the build dropped it".

## A constraint that preserves an artifact has to name the tool that owns its lifecycle

"Leave that pre-update snapshot alone" and an ordered "run post-update-check" could not both hold:
the check's own last step archives every `*-pre-update` tree and removes it, so the constraint
quietly lost to the tool. Say "leave it alone *and* do not run the tool that archives it", or name the
tool. A bare "preserve X" is read by whoever runs next as a request to skip that tool.

## Ordering: patches land before the build

The build stage of an update runs against whatever is in the tree at that moment. If the patch series
comes back *after* the build, the bundles were compiled without it and the fix is on disk but not in
the artifact the user runs. Rebuild (`apps/desktop`, `pnpm run builder --dir --publish never` for the
packaged app) and prove the ordering from mtimes: the renderer chunk must be older than the app
bundle that contains it.
