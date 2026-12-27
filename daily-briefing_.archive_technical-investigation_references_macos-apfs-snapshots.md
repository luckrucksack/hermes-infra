# macOS APFS Snapshots & Disk Space

## What APFS snapshots are

macOS uses APFS snapshots as sealed, read-only copies of the system volume. Since macOS Big Sur, the system volume (Macintosh HD) is sealed at boot and mounted from a snapshot — the OS you're running *is* a snapshot. These appear as `disk3s1s1` (or similar, the `s1` = volume, `s1` = snapshot layer on top).

## When update snapshots accumulate

When macOS installs a system update:
1. A new `com.apple.os.update-<hash>` snapshot is created
2. The old `com.apple.os.update-*` snapshot should be cleaned up
3. Sometimes cleanup fails and outdated snapshots pile up

**These are NOT "wasted space" in the traditional sense.** APFS uses copy-on-write block sharing — two snapshots that share most data blocks only pay for the *differential* blocks, not the full 12GB each. A 12GB system volume with 3 snapshots might only consume ~14GB total, not 36GB.

## macOS self-manages these

macOS has automatic daemons that thin old `com.apple.os.update-*` snapshots when:
- The system detects low free space
- The boot snapshot is more than one generation old
- A new update creates yet another snapshot

In practice: on a 115GB disk with 70GB of user data, the system had 3 snapshots on July 21 and was down to 1 by July 22 without any user intervention.

## The one that can't be deleted

The single `com.apple.os.update-*` snapshot that remains is almost certainly the **live boot snapshot** — `/` is mounted directly from it. You cannot delete the snapshot you're booted from. `diskutil apfs listSnapshots /` will show exactly 1 snapshot with:
```
NOTE: This snapshot limits the minimum size of APFS Container diskX
```

This is not an error — it means APFS reserves enough container space so the delta between the base volume and the snapshot doesn't cause issues. The snapshot itself is ~12.6GB and is just... the operating system.

## Recovery Mode deletion (for accumulated snapshots)

If you genuinely have 3+ `com.apple.os.update-*` snapshots and space is critically low:

1. Boot into Recovery Mode (shut down, hold power button until "Loading startup options" → Options → Continue)
2. Utilities → Terminal
3. `diskutil apfs listSnapshots /Volumes/Macintosh\ HD` — find the UUIDs
4. Delete non-boot snapshots:
   ```
   diskutil apfs deleteSnapshot disk3s1s1 -uuid <UUID>
   ```
5. Reboot

**Only do this if macOS isn't thinning them on its own AND disk space is genuinely critical.** On modern macOS (Sequoia/Tahoe), the system is usually more aggressive about cleanup than in earlier versions (Ventura/Sonoma).

## How to check

```bash
# List snapshots on the boot volume
diskutil apfs listSnapshots /

# Container free space (the real pool)
diskutil info / | grep "Container Free Space"

# Actual usable space
df -h /

# What the Data volume shows (user files)
df -h /System/Volumes/Data
```

The key number is **Container Free Space** — that's the total free pool shared between the system volume and the Data volume. Not all of it may be usable (the snapshot reservation caps minimum container size), but it's the most relevant figure.

## Key facts

- The running OS IS a snapshot. You will always see at least one.
- APFS snapshots share blocks — the total footprint is much smaller than summing individual snapshot sizes.
- macOS thins them automatically. If you check back 24 hours later, they may be gone.
- "3 snapshots eating 30GB" from `du` / `df` is misleading — the unique data might be <1GB.
- Recovery Mode deletion is the nuclear option and almost never necessary.
