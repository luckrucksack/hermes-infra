# Measurement traps that will make you wrong

Every trap here has produced a wrong number in a real report. Read this before
you quote a size or claim a reclaim.

## `du` reports what a name accounts for, never what removal returns

This is the trap that costs the most, because the number looks authoritative.
`df` before and after is the only instrument that answers "what did removing
this free". Two measured cases on this machine:

- Chrome's code-sign clone directory. Two measurements four weeks apart, and
  they disagree because the state was different, which is the whole point:

  - 2026-12-15: `/private/var/folders/*/*/X/com.google.Chrome.code_sign_clone`
    held 46 clones of the same `Google Chrome.app`, each 1.5 GB. `du` read
    **67 GB**. Deleting one clone returned **0.55 MiB**; deleting five (7.5 GB by
    `du`) returned **2.38 MiB**. That build was still installed and running, so
    the clones shared their blocks with it.
  - 2026-12-28: nine clones accumulated Dec 19 to Dec 27, 1.5-2.2 GB each,
    **14.7 GB** by `du`. Deleting all nine returned **1.47 GiB** by `df` (free
    6,575,804 -> 8,118,968 KB), about **165 MB per clone**. Those signing
    sessions were long over, so the clones were the last holder of their blocks.

  A clone is an APFS clonefile copy of the app bundle: the bytes are counted at
  every name that holds them and freed only when the last one goes. So the
  directory *accounts for* a number `du` cannot be trusted for, and removal
  returns somewhere between almost nothing and a sixth of what `du` claimed.
  **Which case you are in depends on whether the bundle the clone was made from
  is still installed, and the `df` pair is the only thing that tells you.**
  Never quote the `du` figure, and never quote a reclaim from this tree without
  the pair.
- **`/System/Volumes/Preboot`.** `du` reads 35 GB; `diskutil apfs list` reports
  **10.8 GB** consumed. The difference is clones and firmlinks.
- **uv's package cache.** `~/.hermes/cache/uv` measured **0.65 GB** by `du -sk`.
  `uv cache clean --force` on it returned **+56 MB** by `df`. uv hardlinks cached
  entries into the environments that used them, so most of the apparent size was
  never exclusive to the cache. The rung is still worth having, the previous
  ladder pointed `uv cache clean` at `~/.cache/uv` (empty) while the real cache
  filled under the Hermes home, and logged `PURGED ... delta +0 MB` 262 times.

Corollary: **`du` can also total more than the volume holds.** `du -h -d 1
/System/Volumes/Data` totalled **135 GB** against a **107.5 GiB** volume. That
gap is not freeable space and must never be quoted as such. Use
`diskutil apfs list`'s per-volume `Capacity Consumed` for the honest split.

## `statvfs` counts in `f_frsize` units, and APFS reserves nothing

Two ways a free-space probe reads a wrong number while looking correct:

- **The unit is `f_frsize`, not 512.** On this machine `f_frsize` is 4096. A
  probe that multiplies `f_bfree` by 512 reads the number **eight times too
  small**, measured 1.32 GiB where `df` and `diskutil` both said 10.35 GiB.
  Multiply by `f_frsize` (or use `df`, which already does).
- **`f_bfree == f_bavail` on APFS.** There is no reserved-block reserve, so the
  "root keeps 5%" arithmetic from UFS/ext4 does not apply and subtracting it
  understates free space.

Also worth knowing before writing a monitor: `statvfs` on `/` and on
`/System/Volumes/Data` returns **identical** numbers, because free space belongs
to the APFS container and not to the volume. Only *used* is per-volume.

## `du` undercounts massively under TCC

`du -sx ~/Library` can emit 143 `Operation not permitted` errors,
`Application Support`, `Containers`, `Mail`, `Messages` and `MobileSync` are
TCC-protected. **`sudo` does not bypass TCC** (root is subject to it too); only
**Full Disk Access** for the binary unlocks them. A `du` total is a lower bound.
Reconcile with `used - sum(measurable)` and say plainly what is still hidden.

## iCloud-backed directories hang `du`

`~/Pictures` and `~/Movies/TV` are iCloud/Photos-backed. On an iCloud Photos
library, `du` can trigger materialisation of dataless files, a multi-GB
download the user did not ask for. Do not retry; report as unmeasurable, with
the reason.

The same eviction shows up as an unreadable file with a plausible byte count:
`file` and `plutil` report `Resource deadlock avoided` while a directory listing
looks fine. Pull it back with `brctl download <path>` and the size does not
change, only readability does.

## Snapshots are usually not the answer

Check `tmutil listlocalsnapshots /` and
`diskutil apfs listSnapshots /System/Volumes/Data` **before** blaming them. On
this machine there are none. The single sealed snapshot on `disk3s1s1` is the
boot image, not waste. Do not jump to Recovery Mode over a snapshot theory.

## A git directory that looks guilty and is not

`~/.hermes/hermes-agent/.git` is ~467 MB in **2 fully packed** packs, with
`git count-objects -vH` reporting `garbage: 0` and `prune-packable: 0`, so
`git gc --prune=now` reclaims **nothing**. A reported "1.2 GB of git objects" was
actually `node_modules` (1.2 GB) sitting beside it. Verify with
`git count-objects -vH` before proposing a gc, and never touch the working tree
or a pinned/detached commit to save space.

## A running daemon's container is not free real estate

`lsof` will show handles, and deleting under a live process is messy even when
it usually survives (the process keeps its file descriptors, so the inodes
persist until it exits). Prefer the process's clearly-named `Caches`
subdirectory, or report the container instead of removing it. Check
`sudo lsof +D <path>` first: nothing means green light, a hundred handles means
you found someone's working state.

## A stale size is normal, and so is a zero

A prior run reported a **3.0 GB Logitech cache that did not exist** and a
**1.7 GB Chrome cache that was actually 18 MB**. Before any `rm -rf`, stat it:

```bash
du -sh "$path" 2>/dev/null || echo 'MISSING'
```

If the size does not match the claim, find out why before acting. A cache that
was already cleaned four days ago reading 0 B is not a failure; it is
information.

## Names are not content

A directory named `cache` is not evidence of cache, and a file with a plausible
byte count is not evidence of readable bytes. Scan the bytes before acting on
the name.
