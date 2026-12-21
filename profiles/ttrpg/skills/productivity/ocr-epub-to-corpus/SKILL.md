---
name: ocr-epub-to-corpus
description: "Use when OCR EPUBs must become a heading-structured corpus."
version: 1.0.0
platforms: [macos]
metadata:
  hermes:
    tags: [ocr, epub, corpus, markdown]
---

# Scanned EPUB -> structured markdown corpus

## When to Use
Scanned/OCR EPUBs (e.g. Internet Archive "hocr-to-epub") that must become a chunked,
provenance-tracked text corpus.

## Shape of these EPUBs
- `EPUB/content.opf` spine lists `page_0.html .. page_N.html`, one HTML page per print page.
- Each page body is ONE `<p>` (OCR merged everything) plus `<img>` art. No `<h*>` tags, and
  `toc.ncx`/`nav.xhtml` are usually empty -> headings MUST be recovered heuristically.
- Metadata often says "generated using automated character recognition" -> expect drop-cap
  letter loss, symbol-garbage runs, and running headers/footers embedded mid-text.

## Read XHTML directly, do not use markitdown
`markitdown` on these returns the same OCR text but with no page or heading structure.
Unzip and parse the page HTML with regex (`<body>..</body>`, drop `<img>`, drop the
`<b>The text on this page is estimated...` warning, split on `</p>`).

## Cleaning rules that work (in order)
1. Drop an iCloud-stub that will not unzip: `brctl download "<file>"`, then poll
   `ls -lO` until the `dataless` flag is gone. "Resource deadlock avoided" = evicted stub.
2. Tokenize; strip leading/trailing junk with a two-good-word boundary:
   cut at first `i` where `toks[i]` and `toks[i+1]` are both alpha len>=3 AND the
   preceding <=10-token window is >=35% junk (single chars / symbols). Reverse for the tail.
3. Drop a lone trailing integer (page number); collapse `[p. N]`-style dot-leaders.
4. Drop a page when <60 alpha chars remain or >42% junk tokens (covers/plates).

## Headings
- CHAPTER: regex `CHAPTER (ONE|TWO|..)\b`; take the BEST title from the book's own CONTENTS
  page (parse "Chapter N: Title"), not the OCR body (drop caps lose letters: "RESTIGE LASSES").
- SECTION: frequency-count ALL-CAPS phrases (multiword freq>=2, single words in a curated
  whitelist freq>=3). Replace the FIRST occurrence per page only, and require it to start a
  sentence: regex `(^|[.!?:]\s+|\n)CAND`. Blocklist game abbrevs (NPC, DC, AL LG, TH LEVEL),
  publisher boilerplate, and credit-page surnames (real false positives).
- Exclude any candidate equal to / a word of a chapter title (kills running-header dupes).

## Chunking
Split at heading boundaries; re-split segments >800 words on sentence then comma boundaries;
final guard splits any piece >1.2x cap by word count. Records `{id, book, heading_path, text, words}`.

## Verify
- `sha256sum` each source; `git check-ignore` the output dir before finishing (paid content).
- Stats: word/line counts per book, per-chapter prose-vs-table by function-word fraction.
