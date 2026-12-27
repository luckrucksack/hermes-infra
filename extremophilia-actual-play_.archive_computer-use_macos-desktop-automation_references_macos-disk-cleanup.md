# macOS Disk Cleanup — Aggressive Cache Clearing

When the Mac is low on free space (less than ~8GB), these are the
safe-to-delete cache directories and commands ranked by typical yield.

## Quick wins (no risk, run in any order)

```bash
# Browser caches (1-2 GB typical)
rm -rf ~/Library/Caches/BraveSoftware
rm -rf ~/Library/Caches/Google
rm -rf ~/Library/Caches/Firefox

# Development tool caches (500MB-2GB each)
rm -rf ~/Library/Caches/ms-playwright     # browser test binaries, reinstallable
rm -rf ~/Library/Caches/ms-playwright-go  # Go variant
rm -rf ~/.npm/_npx                        # old npx cache
npm cache clean --force                   # npm package cache

# Python caches
rm -rf ~/.cache/pip ~/.cache/uv ~/.cache/pypoetry

# Homebrew (typically 100-600MB)
brew cleanup -s

# Dead app caches (check what's installed)
rm -rf ~/Library/Caches/antigravity-updater  # if antigravity is dead
rm -rf ~/Library/Caches/com.nordvpn.macos    # VPN cache, safe to clear

# Old DMG installers in Downloads
ls -lh ~/Downloads/*.dmg  # review, then rm the stale ones
```

## Medium risk (app will rebuild on next use)

```bash
rm -rf ~/Library/Caches/electron     # Electron build cache
rm -rf ~/Library/Caches/node-gyp     # native module build cache
```

## Dead App Cleanup — Applications & Application Support

Before nuking any app, **always tell the user what each item is** with a one-line
description (what it does, why it's on their Mac, why it's safe to remove).
Present a table first, get explicit confirmation, then delete.

```bash
# Check for dead/old apps in Applications
du -sh /Applications/*.app 2>/dev/null | sort -rh | head -15

# Check Application Support for dead app data
du -sh ~/Library/Application\ Support/* 2>/dev/null | sort -rh | head -15
```

Common dead-app targets and their typical sizes:

| Path | Typical Size | App |
|---|---|---|
| `/Applications/Perplexity.app` | ~280MB | Perplexity AI desktop app |
| `~/Library/Application Support/com.openai.atlas` | ~170MB | ChatGPT macOS desktop app data |
| `~/Library/Application Support/Antigravity*` | ~600MB | Antigravity IDE data (if Antigravity is dead) |
| `~/.gemini/antigravity` | ~800MB | Cached Gemini model data for Antigravity |
| `~/.antigravity` | ~600MB | Antigravity config/cache |

**Pitfall:** `com.apple.wallpaper` in Application Support is typically
400-500MB — this is the macOS dynamic wallpaper engine's data. Do NOT
delete it; it auto-regenerates but may cause UI glitches.

## Verify after cleaning

```bash
df -h / | tail -1
```

## iCloud Eviction — Files That Look Real But Use 0 Bytes

macOS iCloud Drive can evict files to save local space. Evicted files
still report their real size via `stat -f "%z"` but `du` shows 0 bytes.
This causes confusion when counting total disk usage.

**Detection:**
```bash
# Real file size (e.g. 80MB):
stat -f "%z" ~/Documents/somefile.pdf

# Disk usage (0 for evicted):
du -sk ~/Documents/somefile.pdf
```

**To count total expected size of evicted files in a directory:**
```bash
find ~/Documents/DriveThruRPG -name "*.pdf" -type f \
  -exec stat -f "%z" {} \; | awk '{s+=$1} END {printf "%.1f GB\n", s/1073741824}'
```

**Pitfall:** `find ... -print0 | xargs -0 du -ch` reports 0B for evicted
files. Do not trust `du` on iCloud-backed folders — use `stat` instead.

To download evicted files from iCloud: `brctl download <path>` or simply
open/cat the file.

## APFS Disk Space Analysis — The Full Picture

**Pitfall: `df -h /` lies on APFS.** The `Used` column only counts the
system volume slice, not the Data volume where user files live.
Example output and what it actually means:
```
/dev/disk3s1s1   108Gi    15Gi   5.5Gi    74%  /
```
This says 15Gi used — but the real usage across ALL APFS volumes is
much higher. Use `diskutil apfs list` for ground truth:

```bash
diskutil apfs list 2>/dev/null | grep -E "Capacity|Name:|Capacity Consumed"
```

This shows each volume (Macintosh HD, Macintosh HD - Data, Preboot,
Recovery, VM) with actual `Capacity Consumed`. Summing these gives
the real total. The `Capacity Not Allocated` line is your true free
space.

### macOS Update Snapshots — The Ghost Space

APFS containers often host system update snapshots named
`com.apple.os.update-*`. These appear in `diskutil apfs listSnapshots /`
as `Purgeable: No` and are **sealed system snapshots** that macOS
won't let you delete while booted from them.

**Key facts:**
- They share data blocks with the current filesystem — they do NOT
  consume unique space equal to their apparent size, but they DO lock
  the container at a minimum size
- All OS update snapshots show `Purgeable: No` — macOS will NOT
  auto-thin them even when disk space drops to 85%+
- The `NOTE: This snapshot limits the minimum size of APFS Container`
  warning on one snapshot means it's pinning the container allocation
- `sudo tmutil deletelocalsnapshots /` has NO effect on these — they are
  NOT Time Machine snapshots
- `sudo diskutil apfs deleteSnapshot` returns error `-69529` for ALL
  snapshots while booted from the sealed system volume. This is NOT a
  permissions issue — the sealed system snapshot is in use.

**The circular dependency trap:** When the macOS Software Update requires
N GB free but the only reclaimable space is locked in OS update snapshots,
you're stuck — you need space to install the update, but you can't free
the snapshots without completing the update. Symptoms:

```
softwareupdate -i -a → "Not enough free disk space: X GB required"
diskutil apfs deleteSnapshot → "-69529: Unable to delete" (all snapshots)
tmutil deletelocalsnapshots → "Stale NFS file handle" (not TM snapshots)
df -h → ~15GB "used" but APFS container shows 90%+ capacity
```

**The only reliable deletion method is Recovery Mode:**
1. Shut down → hold Power button → "Loading startup options" → Options → Continue
2. Utilities menu → Terminal
3. `diskutil apfs listSnapshots /` (identify non-boot snapshots)
4. `diskutil apfs deleteSnapshot disk3s1s1 -uuid "<uuid>"`
5. Reboot normally. Container free space is now released.
6. Run `softwareupdate -i -a --restart` with sufficient space.

**Alternative — complete the staged update despite space warning:**
If System Settings shows a "Restart Now" button in Software Update (the
MSUPrepareUpdate snapshot is staged), the GUI path sometimes bypasses the
CLI space check. Open System Settings → General → Software Update and
click "Restart Now" if available.

**Preboot Volume Bloat — The Other Half of the Problem**

On systems that have survived multiple macOS upgrades, the Preboot volume
can grow to 30GB+ containing old boot environments. Key directories:
- `/System/Volumes/Preboot/<UUID>/` — old OS boot images (CANNOT safely
  delete while booted)
- `/System/Volumes/Preboot/Cryptexes/` — security containers/exclaves
  (13GB+ typical on newer macOS, cannot be manually cleaned)
- Installing a macOS update is the only safe way to clean Preboot.
  The update process consolidates old boot environments into the new one.

### How to properly answer "how much space is used"

```bash
# 1. APFS container overview (ground truth for free space)
diskutil apfs list 2>/dev/null | grep -A2 "Capacity"

# 2. Per-volume breakdown
diskutil apfs list 2>/dev/null | grep -E "Name:|Capacity Consumed"

# 3. User home directory
du -sh ~

# 4. Top-level directories in home
du -sh ~/Library ~/Documents ~/Downloads ~/.hermes ~/.[!.]* 2>/dev/null | sort -rh

# 5. Outside home (these count toward Data volume)
du -sh /Applications /private/var /Library /opt /usr/local 2>/dev/null

# 6. APFS snapshots (for the ghost-space investigation)
sudo diskutil apfs listSnapshots / 2>/dev/null
```

Present the breakdown as a table: column 1 = what, column 2 = size,
column 3 = notes (safe to clean? dead app? system?). The user needs
to see what's actionable vs what's system-required.

## Typical yield

A first-pass aggressive clean on a well-used dev Mac typically frees
4-6GB. The biggest single wins are usually:
1. `ms-playwright` (500-700MB) — can always `npx playwright install` later
2. `.npm/_npx` (500MB+) — old cached npx installs
3. Browser caches (500MB-1.5GB combined)
