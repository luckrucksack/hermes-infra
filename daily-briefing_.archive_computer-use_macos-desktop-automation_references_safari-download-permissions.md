# Safari Download Permissions & DriveThruRPG Batch Downloads

## Safari "Allow Downloads" Dialog

When automating downloads from sites the user hasn't previously allowed,
Safari shows a blocking permission dialog:

> "Do you want to allow downloads on 'drivethrurpg.com'?"

**Symptoms before the dialog is dismissed:**
- All download button clicks silently fail — no files appear in ~/Downloads
- The `computer_use` click returns "Performed AXPress on AXButton 'Download'"
  but nothing happens
- No error, no feedback — just silent failure

**Detection:** Capture in `mode='vision'` (not SOM). The dialog is an
overlay with its own AX elements at low indices (1-4). In SOM mode the
elements are:
```
#1 AXTextArea 'You can change which websites can download files...'
#2 AXButton 'Cancel'
#3 AXButton 'Allow'
#4 AXStaticText 'Do you want to allow downloads on...'
```

**Fix:** Click the `Allow` button (element #3 from above). Downloads
immediately start flowing — including any queued from previous failed
clicks.

**Perma-fix:** The setting persists across sessions. Once allowed,
Safari never asks again for that domain.

## DriveThruRPG Download Workflow

### What Works
- **Individual download buttons:** Clicking "Download" next to each file
  in the library works reliably after the Safari permission is granted
- **Desktop sync app:** `/Applications/DriveThruRPG.app` syncs all
  purchased content to `~/Documents/DriveThruRPG/` organized by publisher

### What Does NOT Work
- **Batch "Select Next 20" + "Download selected":** Opens up to 20
  simultaneous "Untitled" Safari windows — one per selected file. These
  are DriveThruRPG download processing pages that redirect through an
  intermediate step but never trigger actual file downloads. The button
  text changes from "Download selected" → "Download 20 items" confirming
  the selection was registered, but the popups don't result in downloaded
  files. Use individual download buttons or the desktop sync app instead.
- **browser_navigate / browser_* tools:** DriveThruRPG uses Cloudflare
  bot protection. Headless browsers are blocked (shown as "Just a moment..."
  with security verification CAPTCHA). Use `computer_use` with Safari instead.

### Already-Installed Desktop App Check

Check if the desktop sync app is already managing downloads:
```bash
pgrep -l DriveThruRPG
ls ~/Documents/DriveThruRPG/
```

The app downloads to `~/Documents/DriveThruRPG/<Publisher>/<Product>/`.
It may already have hundreds of PDFs synced.

## iCloud Eviction Detection

On macOS, iCloud Drive can evict files to save local space. Evicted
files show their real size via `stat` but 0 bytes via `du`:

```bash
# Shows real file size (e.g. 80MB):
stat -f "%z" ~/Documents/DriveThruRPG/.../file.pdf

# Shows 0 bytes on disk:
du -sk ~/Documents/DriveThruRPG/.../file.pdf
```

**To get total expected size of evicted files:**
```bash
find ~/Documents/DriveThruRPG -name "*.pdf" -type f \
  -exec stat -f "%z" {} \; | awk '{s+=$1} END {printf "%.1f GB\n", s/1073741824}'
```

**To actually use evicted files** (upload to Drive, etc.), they must
be downloaded from iCloud first. `brctl download <path>` or simply
opening the file triggers a download.

**Pitfall:** `find ... -print0 | xargs -0 du -ch` reports 0B for
evicted files. Do not trust `du` on iCloud-backed folders.

### Forcing iCloud Download — Reliable Methods

**Method A — Batch copy to non-iCloud folder (recommended):**
```bash
mkdir -p ~/Downloads/batch
find ~/Documents/DriveThruRPG -name "*.pdf" -type f \
  -exec cp {} ~/Downloads/batch/ \;
```
`cp` reads the file content, which forces macOS to download each file from
iCloud before writing it to the non-iCloud destination. Monitor with `df -h`
— disk usage climbs as files land.

**Method B — Open with Preview (single-file test):**
```bash
open -a Preview <path-to-pdf>
```
Triggers immediate download. Good for verifying a file isn't corrupted.

**Methods that DO NOT work for evicted files:**
- `cat file.pdf > /dev/null` — returns immediately with zero data
- `brctl download <path>` — queues but doesn't guarantee immediate download
- `dd if=file.pdf of=/dev/null` — same as cat, no actual read triggers download
