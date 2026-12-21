---
name: book-editor
description: Use when editing the Perl book or working in book-editor.
version: 1.0.0
author: Hermes (book-editor profile)
license: MIT
metadata:
  hermes:
    tags: [book-editing, ingest, anchoring, pymupdf, coordinates]
    related_skills: [ocr-and-documents, markitdown-automation, complete-removal]
---

# Editing *01 Musical Creativity with Perl*

## When to Use

Load this when a task touches `~/workspace/book-editor` or the book itself:
ingesting it, editing its text, answering what the PDF actually contains, or
changing anything in the repo. It carries the seam between the workstreams, the
interpreter trap that has already broken one of them, and the measured facts about
the book that must not be re-derived from its description.

The book is commissioned work. The editor is employed by its author, the author has not
copyrighted it, so its material is committed in the repo and there is no copyright
boundary to respect.

Repo: `~/workspace/book-editor`, remote `luckrucksack/book-editor`.

## The seam, and who owns what

Two workstreams share the tree. Getting this wrong is how a working piece breaks.

- **W1 owns** `bedit/`, `bin/bedit`, `tests/test_bedit.py`, `docs/`, `book/`, and
the top-level files.
- **W2 owns** `viewer/`, `bin/bedit-view`, `book/review/changes.json`,
`book/review/stylesheet.json`, and the draft. It renders its own page images and
reads words straight from the PDF, so it does not consume `book/pages/pNNN.json`.
- **W3 owns** `bverify/`, the independent verification engine.

**Do not rename `bedit.store.BOOK_DIR`, `BookStore` or `find_repo`, or
`bedit.errors.BookError`.** The viewer's CLI imports all four. A rename breaks the
viewer and reads as a broken viewer rather than as a rename. Ask first.

Files you did not write appear in this tree while you work. Do not delete them and
do not work around them.

## Who the book is for, and who wrote it

**The author is Gene Boggs**, an elite software engineer who writes about his own
subject, and he has presented on it at symposiums. The editor is employed by him to help
create the book. Gene wrote most of it himself and used Claude and Gemini on the
cheap plans for some of it, and he was annoyed enough by their output to write the
phrase "AI slop" into his own introduction. Treat that as the brief: the register
we are pulling the prose away from is machine-generated padding, and the standard
we are pulling it toward is a person who knows the subject explaining it.

**The audience is narrow on purpose.** Algorithmic music making in Perl —
live-coded generative composition, MIDI event generation, chaos equations mapped to
pitch. The reader is a programmer who wants to make music, or a musician who wants
to program. They know what a hash is; they may not know what a semitone is. Write
for that reader and do not explain the room they already work in.

**Never add AI tells while fixing them.** The point of the edit is that it cannot
read as machine-written, so a rewrite that introduces a smooth triadic cadence or a
"not X, it's Y" reversal has made the book worse while making the sentence
prettier. See the `book-prose-style` skill for the rules and for the measured
baseline, so nobody re-derives it.

## Resolve the interpreter; do not trust `python3`

PyMuPDF is installed under `/usr/local/bin/python3` and nowhere else on this
machine. `python3` on PATH does not always resolve there: in a non-interactive
background shell it resolves to `/usr/bin/python3`, which cannot import it, and the
failure reads as a broken app rather than a wrong interpreter. This cost W2 a
failed startup.

`bin/bedit` asks each candidate whether it can import PyMuPDF and uses the first
that can. `bin/bedit --where` says which one it picked. `BEDIT_PYTHON=/path` names
one and skips the search. When none works it prints what it tried and how to
install PyMuPDF into one, and exits 1.

Prove a fix of this kind in a bare-PATH shell, not by hand:

```sh
env -i PATH=/usr/bin:/bin HOME="$HOME" sh -c './bin/bedit probe'
```

MarkItDown is a `uv` tool at `~/.local/bin/markitdown` on purpose. A Hermes update
rebuilds its Python environment and would drop a package installed inside it.

## Measure what the book is; do not take its description

The book was described as carrying graphs and charts. It has none. Measured over
all 458 drawing paths: every one is a filled rectangle — 430 grey bands at 0.941
fill, which is the shading behind code blocks, and 28 white page backgrounds. Zero
lines, zero curves, zero stroked paths, zero placed images, and only those two fill
colours in the whole document. A chart needs a line, a curve, a stroke or an image.

Book identity, pinned: 28 pages, 1,364,848 bytes, sha256
`e9847d2754f41650bf5ec595432b70da4f4a273b500346df0faa5b0fc1e95321`, text layer of
46,275 characters, page 3 blank. It is a long guide, not a manuscript; size the
work to 28 pages.

So there is **no figure pipeline**: no page rendering, no vision pass, no per-figure
storage, no figure index. `bedit/shapes.py` is a census instead: it classifies every
path and reports one it cannot name as an error, which is what would catch a later
revision that does contain a chart. The coverage check stays for the same reason.

Two rules fall out of this, and they generalise:

- **A check that reports zero from a real measurement is still working.** Keep it.
It is the thing that notices when the subject changes.
- **When a description and a file disagree, measure the file.** Then say so. The
author's account of this book was wrong about its charts.

Keep the code-block rectangles. A code block is a real structural element of this
book and the viewer needs to know where the code sits.

## Before a record calls the book's code wrong

Gene is an expert Perl programmer and the book is his. A wrong correction costs
more than a missing one: it costs the project its credibility with the man we are
working for. So attack your own finding first, and only what survives the attack
goes in as contradicted.

The attacks, all five, before any coding correction:

- Read the surrounding lines. The comment may belong to a different call, or to
the line above or below the one you ran.
- Check whether a default is set elsewhere, on the page or in a module.
- Consider whether the argument is meant in another form — a range read as
boundary-inclusive, a name read as the module's own convention.
- Read the module's actual source, not its documentation.
- Ask whether the page describes a version, a convention, or a different call than
the one you ran.

What survives becomes `contradicted`. What does not is a query or a note. In this
engine that distinction is structural: a contradicted claim **carrying a `fix`
template emits a `replace`**, which asserts the book is wrong and proposes the
words, and a contradicted claim **without one emits a `query`**, which raises it
and proposes nothing. So a finding that survived only in part gets no `fix`.

**Every record carries the program's own output.** That is the standard the page 8
and page 16 records are held to, and page 16's diagnosis was independently
confirmed. A record resting on reasoning rather than a run is not finished.

Attacks that landed, and what changed:

- Page 4's preamble gives "use v5.40" as an example of a version identifier, so it
describes how the examples are written and sets no floor. The claim that the book
required 5.40 was attacking something the book never said, and the claim now asks
what a reader needs: nothing here needs a newer perl than the system's, which is a
fact about the book rather than a fault in it.
- Page 7's step-interval comment is right about the scale; the program is short a
note, so the comment documents a seven-step pattern the code prints six of.
- Page 11's `'C4'` is MIDI::Simple's own octave convention, one below the
scientific convention the book's prose uses. Both are right inside their own
convention, so the fix leaves the pitch alone and changes only the volume form.
- Page 19's arithmetic cannot decide whether the comment or the chord should move,
so that record proposes no replacement.
- Page 16's numbers are explained by Perl's own coercion: `'d48' + 12` is 12
because a string beginning with a letter has no numeric part, which is why the
downbeat line plays a 12-tick note and the offbeat line passes -12 and dies.

Library facts measured here, so nobody re-derives them: `MIDI::Simple::n()` reads
each argument by its form, so a bare integer is a note number and volume must be
written `V100`; `MIDI::Util::midi_dump()` returns a hash reference and takes
`'length'` (quarter-note counts) or `'ticks'` (the same values already times 96);
`TICKS` is 96 and is exported.

## The main job is the prose

Proofreading and style editing is the point of the work; the verification engine is
what keeps the technical claims honest underneath it. Gene's words stay his own —
change a sentence when it actually sounds better, not to make it sound like us. The
register to pull away from is machine-generated padding, and the standard to pull
toward is a person who knows the subject explaining it. Rules and the measured
baseline live in `book-prose-style`.

## Notes about the writing talk like a person

A note about Perl, MIDI, music theory or the book's code keeps the subject's own
precise words, because that is what the note is about. A note about the writing
itself talks like a person: no editor's craft vocabulary ('participial clause',
'gerund', 'independent clauses', 'the cadence the style guide flags', 'the book's
measured defect', 'the tell on the page'), and none of the machine's voice ('the
words here should read: ...').

The reason is who reads it. Gene is the author and an expert; a note that talks
about his prose in our internal vocabulary reads as machine output even when the
change is right.

## The ingest, run

28 pages, 6,805 words, 866 lines, 430 code blocks, 0 figures, in about eight
seconds. Eight pages carry fewer than 150 words, and only one of them is empty:
page 3 is blank by design, and the other seven are code-heavy rather than thin
(p17 has 45 words against 14 code blocks, p19 has 23 against 5, p24 has 78 against
24). A page whose listing fills it has few words because the code is the page. Do
not pad one, and do not call it thin without looking at its code-block count.

The ingest reads the iCloud original and writes with `--no-copy-source`, so it
cannot rewrite the committed copy in `book/source/`. Verify both hash the same
before trusting a grid against either:

```sh
shasum -a 256 ~/Library/Mobile\ Documents/com~apple~CloudDocs/01\ Musical\ Creativity\ with\ Perl.pdf
shasum -a 256 book/source/01\ Musical\ Creativity\ with\ Perl.pdf
```

**The viewer does not read `book/pages/`.** It opens the PDF, takes each page's
words from it, and renders its own pixmap at 150 dpi, so the grids are the anchor
for `bedit span` and for the change records, not the viewer's input. A page grid
being absent breaks anchoring; it does not break the reading surface. The two can
disagree and the viewer will still be right, because the PDF is its source.

To put the book on screen, name the PDF: `resolve_source` refuses rather than
guessing when no source is given. `--host` defaults to `127.0.0.1`, which is this
Mac only, so **an iPad or a phone reaches nothing until it is passed `0.0.0.0`**;
the port defaults to 8790.

```sh
./bin/bedit-view serve --source "book/source/01 Musical Creativity with Perl.pdf" --host 0.0.0.0
```

## An edit is a record, never a note

An edit names a page and a span of words on that page, and carries a proposal, a
category and a reason. It is proposed, then accepted or rejected, and the original
text stays recoverable. That is Word's Track Changes, and it is the model here.

The schema is `docs/change-record-schema.md`, owned by the verification workstream,
and implemented in `viewer/model.py`. Read it there rather than from memory.

**An edit that cannot be anchored to a real span on the page is a failure to
report, not a note to keep.** Check it, do not assume it:

```sh
./bin/bedit span --page 9 --words 12-18
```

That resolves the span against the stored word grid and exits non-zero when it runs
off the end of the page or backwards. A record whose anchor does not resolve is a
defect in the record; re-anchor it or drop it.

The style sheet is the other half: one ruling per entry, made once and enforced
everywhere, which is what keeps a long book internally consistent instead of
re-deciding the same question at every encounter. The viewer owns the file.

## Where things live

The ingest writes, under the store root (`book/` by default):

```
book/source/      the PDF, committed
book/text/        document.md, and pages/pNNN.md
book/pages/       pNNN.json — the word grid and the code blocks
book/report/      pages.json, shapes.json, ingest.json
```

There is no page image and no `figures/` directory. `book/smoke/`, `book/proof/`,
`book/review/render/` and `book/review/draft/draft*` are generated and gitignored;
everything else under `book/` is tracked. Full list: `docs/paths.md`.

A word ordinal is only valid against the file whose sha256 the run recorded. If the
PDF is ever re-exported, every index can shift and every change record has to be
re-anchored.

## The source PDF in iCloud Drive

Canonical copy: `~/Library/Mobile Documents/com~apple~CloudDocs/01 Musical
Creativity with Perl.pdf`. **Never modify, move or delete it.** The repo holds a
copy. If it is an un-downloaded placeholder, `brctl download` it before reading.
A dataless placeholder reads as an empty file rather than as an error — `ls -lO`
says `dataless` and `read_file` gives you nothing — so download it first. The
review-copies folder in iCloud holds the same kind of placeholder.

Two ways a placeholder lies about itself, both worth knowing before you trust a
number:

- `shasum -a 256` on a placeholder returns the hash of the empty string,
  `e3b0c442…`, with no error. A "mismatch" against a local file is usually this,
  not a bad copy. Check `ls -lO` for `dataless` before believing a hash.
- `cp` onto a placeholder fails with `Resource deadlock avoided`, an
  iCloud/FileProvider error rather than a permissions one. Copy to a dot-file in
  the same directory and `mv -f` it over the target, which replaces without
  reading the old bytes. Then confirm with `ls -lO` that `dataless` is gone and
  hash both sides.

## The base-14 fonts cannot draw what the store holds

PyMuPDF's `helv`, `hebo` and friends cannot encode a curly quote, an em dash, an
en dash or a right single quote. `insert_text` writes the missing glyph and the
reader sees a middle dot where the punctuation was — measured 2026-12-19: 41
characters across 20 of the 37 records were printing as `·`.

So text is mapped through `enc()` in `tools/export_review_notes.py` before it
reaches the page, and `verify()` compares against that same mapping. Comparing a
page against the raw store text is what let this hide: the old check stripped
non-word characters before comparing, so a dot standing in for a dash compared
equal. Any check over a rendered document has to compare the characters the font
can actually draw, or it certifies the substitution instead of catching it.

Embedding a real font would be the other fix and would keep the curly quotes. It
is not free: `wrap()` measures every line with `pymupdf.get_text_length` against
the base-14 metrics, so the measuring font and the drawing font have to move
together or lines overflow their column.

## Working rules

- **Stage explicit paths.** Never `git add -A`, never `git commit -a`. Run
`git status --short` and read it before every commit.
- Files you did not write belong in the commit — everything in this tree is ours —
but say so in the report rather than letting them ride along silently.
- Do not commit a package another workstream is still writing. A second commit when
it lands is ordinary history.
- **Smoke before ingest.** `./bin/bedit smoke` runs the whole pipeline over 3 pages
for about a fifth of a cent and proves the code end to end.
- Do not run the full ingest of the book without sign-off.

## Measuring the prose

`./bin/bedit tells` measures what the book's prose is made of — the lexical tells,
nominalisation, sentence rhythm, and the triadic cadence split into the two kinds a
single count confuses. Read-only; it writes nothing. Run it before and after an
editing pass, and `--verbose` to see what it set aside and why.

The split it makes is the point. It classifies each layout block by which font
carries its characters and joins the block's lines back into a paragraph before
counting anything. Without that, the numbers lie: a first pass reported 41 Markdown
headings that were Perl comments, a triad rate that was mostly the table of
contents, and a mean paragraph of 968 words. If you write another measurement over
this book, split it the same way or do not report the number.

## The review PDFs (`tools/export_review_pdfs.py`)

Three files, one pass, drawn onto the source PDF so nothing is re-typeset and page
breaks, code blocks and tables stay as the author set them:
`original-changes-marked.pdf` (the book as printed, every anchored change
highlighted), `corrected-corrections-marked.pdf` (every replacement applied in
place, still marked), `corrected-clean.pdf` (the same corrections, no highlights
and no annots at all). `export/` is gitignored; the generator is tracked.

```sh
/usr/local/bin/python3 tools/export_review_pdfs.py \
  --source "$HOME/Library/Mobile Documents/com~apple~CloudDocs/01 Musical Creativity with Perl.pdf" \
  --store book/review/changes.json --out-dir export
```

Rules here were measured, not guessed:

- **`insert_textbox` into an anchor's union rect draws nothing when it returns
  negative.** That is how the first build lost 16 of 27 replacements and reported no
  error. Lay the text out yourself at explicit baselines instead.
- **A replacement is written where the words it replaces sit.** An anchor inside one
  printed line is written over that span, with x taken from the anchor's first word
  minus the width of the replacement's own leading indent, so a code line keeps its
  indent. An anchor across several printed lines takes its whole paragraph: re-lay
  its lines at the same left edge, baselines and font, and swap the anchored
  sentences in the joined text. Records sharing printed lines must be laid out in
  one flow or their replacements land on top of each other — that is pages 5 and 18.
- **An anchor nested inside another is carried by the outer replacement.** Absorb it
  only when the inner replacement is a substring of the outer; otherwise raise and
  name the pair.
- **Never treat a single-box anchor as a whole-line code rewrite.** A partial anchor
  in a monospace line (`midi` inside a comment) otherwise wipes the rest of the line.
- **Highlight per printed line, not per word box.** Drawn per word, a marked code
  line reads as a row of loose blocks because the spaces stay unmarked.
- **Verify independently of the generator.** For each record: the replacement is in
  the page's text, is in the anchor's band, and the original is gone from that band.
  Make the band column-wide, from two and a half lines above the anchor to three
  below. A tight rect clip reports false failures, because a replacement that starts
  on the line above the anchor falls outside it and a word like `midi` appears
  elsewhere on the page.
- **Fonts:** ArialMT→helv, Arial-BoldMT→hebo, CourierNew→cour, metrically the same
  so nothing reflows. Inline code is RobotoMono-Regular in the source; on every
  reflowed line it sits inside an anchor whose replacement text is plain, so the
  corrected copy renders it in the paragraph font by design, not by a lost face.

## Delivering the review copies to Gene

Apple Mail on this Mac sends, through its single iCloud account as
`Author <sender@example.com>`. The send is proved by a copy landing in
`mailbox "Sent Messages" of account "iCloud"` and the outbox count coming back 0;
there is no bounce receipt for a Gmail recipient, so those two are the whole
answer. Read the sent copy's headers (`From`, `Date`, `To`, `Message-Id`) before
calling it sent.

Five things break, all measured:

- `item 1 of (email addresses of account "iCloud")` errors **-1700**. Do not set a
  sender on the outgoing message; leave it to pick the account itself.
- `sent mailbox of account "iCloud"` errors **-1728**, and so does a `whose` clause
  over `every message of drafts mailbox`. Neither name resolves that way. Use
  `mailbox "Sent Messages" of account "iCloud"` and `mailbox "Drafts" of account
  "iCloud"`, and filter by reading `subject of` each message inside the loop
  instead of in a `whose`.
- A script that errors after `send m` has still sent. `send` is reached before the
  confirmation lines run, so a failure in the tail reads as a failed send while the
  message is already gone. Check the mailbox before believing the error.
- The bare `drafts mailbox` specifier errors **-1728**. Address mailboxes as
  `mailbox "Drafts" of account "iCloud"`.
- Deleting a draft from a cached list silently does nothing, and reassigning
  `every message of mb` throws **-10003**. Delete by id, one at a time:
  `delete (first message of mb whose id is N)`. Get the ids from
  `id of mm` first — they match the `.emlx` filenames under `Drafts.mbox`.

A recent mtime on a file in `Sent Messages.mbox` is not evidence of a send: Mail
rewrites unrelated messages' files, so an old July message can carry a fresh
timestamp. Match the `Subject:` header, never the mtime alone.

The stronger proof is the `.emlx` trailer: every file under `Sent Messages.mbox`
ends in a plist whose `remote-id` is the IMAP UID the server assigned when Mail
appended the message. A non-empty `remote-id` means the append reached the server,
which Mail does only after SMTP accepted the message; a send still sitting in the
outbox has no such copy. The trailer is the last 400 bytes of the file.

`content:` also wraps the body. Mail puts the string inside its URL-share blockquote
(`Apple-Mail-URLShareWrapperClass`), so the `text/plain` alternative that Mail
derives carries `> ` at the start of every line and a stray `"` at the end, and the
HTML alternative carries a literal `\n\n` after the signature. That blockquote sets
`border-left-style: none` with inherited padding, so nothing is indented on screen
and a Gmail recipient reads the HTML. Reading the plain-text alternative and
concluding the body went out mangled is a false alarm.

Send invisibly so no window opens on the user's screen:

```applescript
tell application "Mail"
	set m to make new outgoing message with properties {subject:theSubject, content:theBody, visible:false}
	tell m to make new to recipient at end of to recipients with properties {address:"recipient@example.com"}
	send m
end tell
```

## Tests

```sh
/usr/local/bin/python3 -m unittest discover -s tests -t .
```

Every PDF they read is built in the test, in a scratch directory that removes
itself. No test touches the real book. The suite also covers the verification
engine (`bverify`), including an end-to-end pass that anchors every record through
the viewer's own locator.

When a fixture makes a PDF with `insert_image`, pass PNG bytes from
`get_pixmap().tobytes("png")`. Passing a filename gives
`FzErrorFormat: unknown image file format`.
