# Pitfalls found by regenerating the CMDB (`gen-architecture.py`)

Each one produced a wrong reading on the real machine, not a theoretical risk.

## A count that does not follow symlinks reads a relink as data loss

Most skills on this machine are symlinks into `~/.hermes/skills-canonical`, and a
linker pass rewrites them. `pathlib.rglob()` does **not** descend a linked
directory, so a probe counting `SKILL.md` under a profile reports skills vanishing
whenever the linker touches them: `machinery` read 1 skill and `research` read 0
while the truth was 50 and 49. Any count of files under `skills/` (or any other
symlinked tree) must walk with `os.scandir` + `is_dir(follow_symlinks=True)`, keep
a `realpath` seen-set against cycles, and cap the depth.

## Never assert a design the fleet deliberately left

A check that some aux slot still names `gemini` kept passing a configuration that
was abandoned on purpose (the rail moved to `z-ai/glm-5.3-flash` for cost), and
then warned on every run afterwards — a false alarm that trains the reader to
ignore warnings. Probe the configuration that exists (which providers the slots
use) and flag only what is actually broken.

## A dated fact beats a live claim the probe cannot make

The generator runs on every config save, so it must not call a registry. Plugin
currency therefore comes from the last **recorded** `hermes plugins check` receipt
(`~/.hermes/logs/update_receipts/pm_*-plugin-check-*.json`, written by the update
pipeline, not by the bare command) and is rendered with its timestamp. Without the
timestamp, a stale `update-available` reads as current — which is how
`conduit_push update-available` outlived the update that landed it.

## A patch's marker is its applied-check

Every patch in `~/.hermes/patches` carries `Hermes-Patch-Marker: <path>:<needle>`,
and the applier hard-fails without it. The same needle answers "is this fix in the
tree?" for free: search the named file for the needle. That turns the most
update-fragile part of the bespoke layer (an update can stash the whole series)
into a line in the document and a drift line when it changes.

## Report the client, not just the service

A third-party desktop client (`/Applications/Conduit.app`) carries its own version
and update path, so nothing else notices it appearing, being replaced or going
missing. Probe `/Applications/*.app` against a small table of clients we run and
read the version from `Contents/Info.plist`.

## A stored verdict is a claim about the machine when it ran

`stack-update`'s state file is the generator's only source for "is there an update",
and it is written once per run. A verdict that predates an install therefore sits in
the document contradicting the probe standing next to it: `installed v1.0.4 · latest
v1.0.4 · update available`, rendered from a check taken three hours before the update
landed. The document dated the inventory at the top, which is not enough — the reader
scanning for "do I need to update anything" sees the verdict, not the date.

Two rules, and they apply to every component, not just the one that bit:

- **Never print a stale verdict bare, and never silently coerce it either.** When the
  probe contradicts the stored verdict, render `re-check needed` and name why in the
  same line (the verdict predates the install, and what it read when it ran). Coercing
  it to `current` hides that the verdict is old and drags its stale detail along
  ("stable release published").
- **Compare like with like, or not at all.** The version probe returns
  `v1.0.4 (2026.9.24)` while the verdict records `v1.0.4`, so exact-string equality
  never fires; normalize to the version token. Compare a dotted version against a
  dotted version, a git short-hash against a short-hash, and a summary string
  (`7 outdated`, `11 installed`) against a summary of the same kind — a summary
  compared to a version, or to `current`, is noise. camofox probes as
  `v1.19.0 (31376c2)` while its verdict records `31376c2`; a version-to-hash compare
  reads as drift when nothing moved.

The same pass caught Homebrew (`7 outdated` in the verdict, `6 outdated` live), which
is the point: the fix belongs at the render site for every row, not at the row that
reported it.
