# Notes export → fax-ready PDF

Turn the Apple Notes disability journal into ONE compact PDF for fax/upload to SSA. Reusable
whenever evidence submission needs the notes: refresh the export, build with the case-folder
script, verify, hand the PDF to the claimant (the agent cannot transmit faxes — the deliverable
is the file for the claimant's fax app with the number SSA gave).

## Steps in order

1. **Refresh the export** — it is a snapshot, not a sync:
   `cd ~/disability-case/tools && ./sync-notes.command export "Disability"`
   (Where `sync-notes.command` is your local Apple Notes export script — not bundled in this repo.)
   Re-run before every build; a stale export misleads note counts and page estimates.
2. **Authoritative file list** = `notes-export/_manifest.tsv`, 7 tab-separated columns:
   account, folder, note, created, modified, chars, file. Two traps:
   - Expecting 8 columns (or globbing the folder) silently yields 0 rows or stale duplicates —
     old exports leave `.txt` files behind (e.g. an `iCloud/Notes/` copy of a note that later
     moved into the Disability Notes folder). Trust only manifest paths.
   - Sort by the manifest `created` timestamp, not the note titles — title dates contain typos
     (e.g. a note titled "1.15.25" that was actually created in 2026).
3. **Classify the set before building — journal vs. non-journal.** The Disability Notes folder
   holds more than the daily journal: AI-written CE prep (files whose titles say "written by AI"
   or "handout for ... exam" or "preparation for"), workflow notes ("records, ai"), personal
   letters, third-party correspondence, and scan placeholders. Those must NOT ride into a fax as
   claimant evidence. Technique: marker-scan the exported text for AI/prep fingerprints —
   repeated "Your answer:" blocks, SSA-process vocabulary ("residual functional capacity",
   "adjudicative", "evidentiary weight", "DDS"), titles containing "preparation"/"handout"/
   "written by AI", ChatGPT/Health-setup instructions, and tiny placeholder bodies. Then read
   the actual matched line of every borderline file — markers false-positive on ordinary words
   ("preparing" appears in normal journal sentences; a claimant journal may legitimately
   mention ChatGPT as evidence of needing step-by-step help). Confirm the final exclude list
   with the claimant; they are the authority on what they wrote.
3b. **Never guess provenance from style.** A polished Q&A file can look like an AI transcript and
   actually be assistant-written prep material (or vice versa). Ask the claimant what a flagged
   file is before declaring it; when they correct you, fix the case-file entry in place.
4. **Build the HTML**: `python3 ~/disability-case/tools/build-notes-pdf-compact.py`
   (User-supplied local builder script — not bundled in this repo.)
   Optional variant: `... EXCLUDE <pid-substring>` (e.g. `EXCLUDE p123`) to drop one note for a
   page-count comparison. The script strips a leading body line that merely repeats the note
   title and html-escapes everything else into `<pre>` — verbatim, never rewritten.
5. **Render the PDF**: `/opt/homebrew/bin/weasyprint in.html out.pdf`
   If weasyprint is missing: `brew install weasyprint`. It is the validated HTML→PDF converter
   for this case folder. Plain-text-only fallback: `/usr/sbin/cupsfilter -m application/pdf`
   handles UTF-8 text but gives no HTML/page-break/page-number control.
6. **Verify** — do this before handing the PDF over; the claimant may explicitly ask for a
   re-read of the whole set, so make it a routine pass, not a favor:
   - Page count via `mdls -name kMDItemNumberOfPages out.pdf` — Spotlight lags, retry once, or
     use osascript PDFKit (`ObjC.import("PDFKit"); ... d.pageCount`) for an immediate number.
   - Count-based checks against the manifest: every included note's probe (first ~50 chars of
     its body) present in the built HTML; every excluded pid/title absent; zero empty bodies;
     day+time sequence strictly non-decreasing (no chronology violations).
   - Spot-check the PDF text layer (read_file) for the first and last notes and for Unicode
     survival (curly quotes, em dashes, accented characters).
   - Then, if excluded files were dropped, re-read the whole built set once and confirm the
     claimant's intent matches the actual document — a "read everything again" request is a
     verification instruction, not a re-build request.

## Compact layout spec (claimant's standing preference — do not revert to page-per-note)

- "Disability Notes" appears ONCE, at the top of the content pages (after a 1-page cover).
- NO per-note titles and NO per-note page breaks — notes run together.
- Group by date; under each date header, each note shows its time stamp (from manifest
  `created`, converted to the claimant's local time zone, e.g., America/Los_Angeles) then the note body verbatim.
- Cover page: claimant name + blanks for SSN, claim number, fax number, date faxed. The claimant
  fills the blanks at fax time; never store the full SSN in the case folder.
- Letter size, ~9.5pt, `pre-wrap`, page numbers bottom-center.

## Page-count reality and fax caps

- A single very large note (~200K chars, e.g. a long narrative draft) renders roughly
  60–70 pages on its own; ~50 shorter notes fit in ~40 pages compact. Never promise a page
  target ("≤50 pages") without checking for monster notes — build both variants and let the
  claimant pick with real numbers.
- Fax services commonly cap ~100–150 pages per transmission. Over the cap, split the send
  (journal / long note) rather than dropping content when SSA asked for everything.

## Pitfalls

- Never run journal text through an LLM for "cleanup" — verbatim byte-for-byte is the rule for
  contemporaneous evidence; a model that "improves" the text is a liability.
- When the claimant asks which model to use for assembly, the honest answer is: none — script
  it. Mechanical byte work needs no model, and the model choice is irrelevant to fidelity.
- If the build script silently emits 0 notes, the manifest column-count guard is the first thing
  to check (7 columns, not 8).
- Filenames carry bracketed IDs (`... [p123].txt`), so a shell glob like `*[p123]*` treats the
  brackets as a character class and matches nearly every file — to open one note by pid, use
  `F="$(ls | grep p123)"` then `open "$F"`, never a `*[pid]*` glob.
- A raw-text probe can false-alarm "missing note" on HTML-escaped content: the build escapes `&`
  to `&amp;`, so a note containing "A&B" will not match a plain-text search. Probe with the
  escaped form (or normalize both sides) before declaring a note absent.
- Day-header count < note count is normal, not a bug: multiple notes legitimately share a date
  and only the first emits a header. Verify with the per-note sequence, not header-count ==
  note-count.
- The cover page wording must track the final selection: if notes were excluded, change "complete
  set / nothing removed" to "dated journal selection; prep material, AI-written documents, and
  personal correspondence are not included." A cover that overstates the contents is a
  self-inflicted consistency problem in the record.
