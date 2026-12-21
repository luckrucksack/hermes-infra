# launchd exit 78 with empty logs, and the SearXNG editable install

`launchctl list` shows `-  78  <label>` (EX_CONFIG) with both log files at 0 bytes.

## launchd exit 78 with EMPTY logs = missing WorkingDirectory

`launchctl list` shows `-  78  <label>` (EX_CONFIG) and BOTH `StandardOutPath` /
`StandardErrorPath` are 0 bytes. Zero bytes is the tell: launchd never exec'd the
program, so nothing could be logged. First suspect is the plist's `WorkingDirectory`
pointing at a directory that no longer exists (a disk purge takes the source tree
with it). A missing `ProgramArguments` target exits **127**, not 78 — the number
distinguishes "dir gone" from "binary gone".

Fix in three parts, so the same failure can never be silent again:
1. Point `WorkingDirectory` at a stable dir that holds the config (`~/.hermes/searxng`),
   not the source tree, then `launchctl bootout` + `bootstrap`.
2. Guard the start script: `[ -d <src>/searx ] || { echo "FATAL: ..." >&2; exit 78; }`
   before the `exec`, so a future loss lands in the error log.
3. Prove it with a real request, not a port check.

**SearXNG specifically:** the venv holds an *editable* install —
`__editable___searxng_<ver>_<sha>_finder.py` maps `searx` →
`~/.hermes/searxng-src/searx` — so a deleted source tree needs no venv rebuild, only
the tree restored at the version in `pip show searxng` (`2026.10.25+54ca1d9cf` =
commit `54ca1d9cf`): `git clone --filter=blob:none` + `git checkout <sha>` (~50 MB).
`uwsgi.ini`'s `chdir=` must point at that same tree or uwsgi dies with
`chdir(): No such file or directory`. Startup noise about engines that can't load is
settings drift from an older release — every stale entry is `disabled: true`, so
commenting it out changes no behaviour. `uwsgi` is linked against a versioned
`~/.hermes/hermes-agent/.hermes-runtime/python/generation-*/lib/libpython3.11.dylib`;
that coupling is a real (unfixed) fragility if Hermes ever prunes the generation.
