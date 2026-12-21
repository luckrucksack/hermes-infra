---
name: file-handoff-to-user
description: "Use when handing files to the owner's devices via iCloud Drive."
version: 1.0.0
author: Machinery bot
license: MIT
metadata:
  hermes:
    tags: [files, icloud, macos, archive, verification]
---

# File Handoff To The User

## When to Use

Any file that has to reach the owner's devices and outlive the session: owner's manuals, machine records, exports, documents he will open on his iPhone. Also the export step before a profile or bot is retired, when its artifacts must survive it.

## Procedure

1. **Destination.** iCloud Drive root is `~/Library/Mobile Documents/com~apple~CloudDocs/`. Use the folder he named and create it if missing (`mkdir -p`); it appears on his phone under Files → iCloud Drive. Never leave a handoff file inside the profile directory only.
2. **Copy, don't move.** Leave the source in place until the copy is verified, then name both locations in the report.
3. **Filename.** ASCII, descriptive, identifier first: `MTD 242-645A Log Splitter Manual (Form 770-0821).pdf`. Em dashes and other non-ASCII sync fine on APFS but mangle in Files-app downloads and share links, so use plain hyphens.
4. **Phone-readable sibling.** Write every Markdown record twice: `X.md` (canonical, diffable) and `X.txt` (same text). iPhone Files previews `.txt` natively and `.md` inconsistently, and the cost is a few KB.
5. **Index the folder.** A `README.txt` saying what each file is, where it came from (URL, repo, archive ID), and the facts he would otherwise have to re-derive. The folder may be opened years later by a person or a bot carrying none of this session's context.
6. **Verify, then report.** Checksum each copy against its source (`md5`), confirm it opens (PDF page count), then confirm iCloud actually uploaded it — run `scripts/icloud-uploaded.swift`. A write into the CloudDocs path is not evidence the file reached iCloud.
7. **Report shape.** What changed, what is verified, where it lives on his phone. This is an archive, not a reclaim: no `df` pair unless something was actually deleted.

## Pitfalls

- **`mdls -name kMDItemIsUploaded` returns `(null)` on a fresh write** — Spotlight has not indexed it yet. Null is "cannot check", not "not uploaded"; reaching for it as the upload proof produces a false negative on every new file.
- **`brctl status` reports download state, not upload.** Its `last-sync` timestamp and `sync:has-synced-down` flag do not advance when you push a file up, so grepping it cannot prove an upload happened.
- **Swift has no `.ubiquitousItemIsUploaded` member on the macOS SDK.** Building the key set with the dot-shorthand fails to compile; construct it from the raw string instead: `URLResourceKey(rawValue: "NSURLUbiquitousItemIsUploadedKey")`.
- **pyobjc is not in the system python** (`import Foundation` fails), so `NSFileManager` is not reachable that way. Use `swift -e`, or the script shipped here.
- **Checksum before counting.** The same artifact often exists twice on disk (a download and a copy in the record folder); `md5` first, and if they match, report one file, not two.
- **Flat beats nested in a phone folder.** Files-app navigation is the bottleneck, not tidiness; leave a right-sized handful of clearly named files at the top level.
- **A prompt-sync flag is not a delivery.** iCloud may legitimately be busy; if all paths report `CANNOT-CHECK`, say the write landed locally and the upload is unproven rather than reporting either success or failure.

## Files

- `scripts/icloud-uploaded.swift` — per-path upload probe with three outcomes (`UPLOADED` / `NOT-UPLOADED` / `CANNOT-CHECK`) and distinct exit codes, so a blocked check never reads as a pass or a failure.
