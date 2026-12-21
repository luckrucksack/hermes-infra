# macOS: TCC/Full Disk Access and iCloud-managed Desktop & Documents

Two failure modes that make a macOS disk task look impossible. Both were hit on
2026-11-15 while doing an "offload Desktop/Documents to iCloud" job.

## 1. Proving a Full Disk Access grant actually works

A fresh `python3` spawned as a CHILD of a long-running service is INCONCLUSIVE: it
inherits the parent's responsible-process TCC decision, so it reports the parent's
cached denial no matter what the user granted. A child is not a test.

Launch the probe from launchd so TCC evaluates it as its own responsible process:

```bash
launchctl submit -l fdatest -- <interpreter> /path/to/probe.py
# the probe must log os.getpid()'s ppid — 1 = launchd = a genuine fresh evaluation
```

**Always run a negative control.** `launchctl submit` alone does not prove the
grant if the submitted job could inherit launchd's own identity. Run the SAME probe
with a binary that has NO grant (`/usr/bin/python3`):

- control BLOCKED + granted binary OK = the grant is live and launchd-submit does
  not leak FDA. Decisive.
- both OK = the test proves nothing; launchd-submit is leaking identity.

Other traps:

- An ad-hoc-signed binary's grant is cdhash-keyed and **is honoured** once the user
  toggles it on; only an already-running process caches the old denial. So "grant
  added, still denied" means *restart that process*, not *the grant is fake*.
- **Re-verify the process before blaming staleness.** A conclusion naming a PID rots
  fast: 20 days after one such diagnosis the PID was long gone and the service had
  restarted onto the same binary, at which point a child-of-service probe returned OK
  and the "stale process, needs a restart" premise was simply false. Re-run the child
  probe first; OK there means the running service is already current.
- **Probe an FDA-only path, never Desktop/Documents alone.** `~/Library/Safari`,
  `~/Library/Mail`, `~/Library/Messages` are opened by no narrower grant, so they
  isolate FDA. Calendar/Contacts/Photos stores are their OWN grants and prove nothing
  about FDA either way.
- `sqlite3` on `~/Library/Application Support/com.apple.TCC/TCC.db` is refused
  (`authorization denied`) even with the grant — you cannot read TCC state
  directly. Test behaviour, never config.
- Write the probe script to a FILE and pass the path. `launchctl submit` with an
  inline `-c "..."` loses the quoting and produces no output file.

## 2. `~/Desktop` and `~/Documents` may ALREADY be iCloud, and `du` lies

With iCloud "Desktop & Documents Folders" on, `~/Desktop` and `~/Documents` **are**
`~/Library/Mobile Documents/com~apple~CloudDocs/Desktop|Documents` — same dev+inode.
Confim with `os.stat()`: identical `(st_dev, st_ino)` = same directory, not a copy.

Consequences:

- `st_size` (and therefore `du`/`du -sh`) reports **logical** size. A 7.8 GB library
  that is fully evicted reports 7.8 GB and occupies **56 KB**. Always measure
  on-disk bytes with `st_blocks * 512` before deciding anything is worth moving.
- `st_flags & 0x40000000` (`SF_DATALESS`) marks a placeholder. Count those files:
  340/343 dataless = the folder is already offloaded; there is nothing to move.
- **An empty `du` means TCC, not an empty folder.** `du -h -d 1 ~/Desktop`
  returning nothing is the permission error swallowed by `2>/dev/null`.
- **A dataless file reads as EMPTY, not as an error.** `cat`, `cmp`, `shasum`
  and `os.path.getsize` on a placeholder return zero bytes (`shasum` prints
  `e3b0c442…` — the empty-input hash, a dead giveaway) or fail with `Resource
  deadlock avoided`. `ls -lO` shows the `dataless` flag. Materialise it with
  `brctl download <path>` — verified 2026-11-15: flag clears in 1-2 s and the
  real bytes appear. This is why double-clicking `RemoveMacAI-Profile.mobileconfig`
  (a dataless placeholder) kept stalling the profile-approval prompt.

**Never `shutil.move()` into CloudDocs.** The move degrades to a copy across the
fileprovider boundary: you get a partial tree of zero-byte files, and the real
library stays put. Worse, touching the folder makes `fileproviderd` materialize
the whole library onto disk — free space dropped 12.5 GB -> 5.1 GB for several
minutes before it evicted again. Move things with Finder/`brctl` semantics, or
prefer not to move them at all once you know they are already dataless.

A zero-byte duplicate at the iCloud Drive ROOT (`CloudDocs/<Name>` alongside
`CloudDocs/Documents/<Name>`) is the residue of such an aborted move. It can
reappear after a local `rmtree` because the cloud zone still lists it; delete it
again once the pending upload has drained, and confirm it stays gone for 30s.
Before any such delete, prove it is not the real library: different `st_ino` from
the Documents copy, and every file zero bytes except `.DS_Store`.

## 3. Where the space actually goes when home is already offloaded

Measure `/` with `du -x -d 1` (its `/System` line can exced the volume size —
ignore it, use the per-directory lines that sum to the Data volume). Reachable
hogs on this install, in order: `~/.hermes` (state.db alone 530 MB), `~/Library`,
`/Applications`, `/Library/Developer` (Command Line Tools ~4 GB — deleting it
costs `git`), `/private/var` (swap `vm` 4.2 GB + `folders` 4.4 GB).

`Preboot` (16.4 GB of staged macOS update) and `System` (25.2 GB) are outside
reach: `sudo rm` is refused on `restricted` artifacts, and only an erase clears
them. Never promise disk back from those.

## One symptom worth knowing by sight

One symptom worth knowing by sight: a **dataless file reads as empty bytes**
(zero-length, or `Resource deadlock avoided`), it does not error loudly.
`brctl download <path>` materialises it in a second or two.

## Why this matters (framing)

A grant that "doesn't work" is usually a stale long-running process; and an
offload that looks pending is usually already done. Both were hit on
2026-11-15 — the deccisive tests, the `st_blocks` measurement, and why
`shutil.move()` into CloudDocs must never be used:
`references/macos-tcc-and-icloud-disk.md`
