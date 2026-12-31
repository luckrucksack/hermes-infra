# The local patch series: membership, application, and the checkout that proves it

An update never touches the paths it does not change, so an uncommitted edit surviving a pull proves
nothing, it proves git had no reason to look there. The protection is a patch series in
`~/.hermes/patches/` plus `scripts/update/apply-local-patches.sh`, and the series is only trustworthy when it
has been applied to a *clean* checkout of the exact commit and the tests run there.

## Membership is the diff header, application is the marker

One patch may touch several files, so `post-update-check` §1 decides whether a modified tracked file is
expected by looking for `diff --git a/<path> b/<path>` in the series, while the applier proves the
patch landed with its `Hermes-Patch-Marker:` needle. A check that reports our own restorations as
"the update stashed your edits" cries wolf every run and trains the reader to skip it.

The same needle answers "is this fix in the tree?" for free, which is how `gen-architecture.py`
renders the patch series with an applied/not-applied verdict per patch.

## Diff the working tree against the series before updating

Every modified tracked file must be a member. A local edit the series does not name carries no
`Hermes-Patch-Marker` needle, so the update can overwrite it with nothing left to detect the loss: two
composer-draft files sat outside the series and v1.0.4's own copy of them would have replaced the iOS
flush silently, while a `git status` of "6 modified files" read as fully covered.

Compare `git status --short` against the series' `diff --git` headers, and write the missing patch
against the *target* commit's version of each file (`git show <tag>:<path>`) rather than the old one, or
it will not apply.

## The updater parks local edits in an autostash and can leave them parked

A `local_changes_stash` step reporting `parked: <sha> (restore hit conflicts)` means the tree came back
clean and the edits are sitting in `stash@{0}` as `hermes-update-autostash-<stamp>`. Recover by
re-applying the series, never by popping the stash: the stash mixes patched and unpatched files, and
its untracked members may already be on disk.

Once the tree is verified (needles present, `git status` matches the series), the stash is a duplicate
and can be dropped, say you did.

## `git apply` refuses a patch whose new-file hunks already exist

When the update left the patch's created files behind as untracked, the whole patch fails, not just
that hunk. Prove byte-identity first (diff the patch body against the file), then apply with
`--exclude=<path>` for those paths and let the applier report them as already present.

## Put the verification checkout outside `~/.hermes`

- The test harness's home guard refuses file I/O against the real hermes home, and the install-layout
  detector treats a checkout's parent as a hermes home, so a clone under
  `~/.hermes/cache/scratch/<x>` makes the borrowed interpreter's stdlib look like guarded state and the
  run dies in fixture teardown with a `KeyError` on a pytest stash key instead of showing the real
  failure. A sibling of the home (`~/verify-<commit>`) runs clean.
- **`--tb=no` when the guard masks the error.** The guard fires while pytest formats a traceback, so
  the reported failure is the guard, not the test. `-q --tb=no -rf` gets the names; `--tb=long` on one
  test at a time gets the reason.
- **Prove the code under test came from the checkout**, not the installed tree: the venv's editable
  finder hardcodes the live paths, so print `cron.scheduler.__file__` before believing a pass.
  Shadowing that finder module on `PYTHONPATH` remaps the whole package set.

## The applier's non-mutating mode is `--dry-run`

`--check` exits with "unknown argument" and reads as a broken tool rather than a typo.
