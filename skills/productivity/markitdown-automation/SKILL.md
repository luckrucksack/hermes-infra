---
name: markitdown-automation
description: "Use when a PDF or Office file's content must be extracted."
version: 2.0.0
author: Hermes Agent
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [pdf, conversion, markdown, documents]
---

# Document conversion: when to convert, when to read directly

## When to Use

Use when a PDF or Office file's content must be extracted.

MarkItDown 0.1.10 is installed as a uv tool at `~/.local/bin/markitdown`, with
the PDF reader included, and a `pdf2md` wrapper on the PATH. It turns PDF, DOCX,
PPTX, XLSX, HTML, EPUB, CSV, JSON, and XML into Markdown, keeping headings,
lists, links, and table layout where the source carries them as markup.

**It does not invent structure the source keeps implicit, and an EPUB is where
that bites.** Measured on one 300-page rulebook: MarkItDown returned 232,647
words, one heading and no page markers, because a reflowed book has no heading
markup to read — chapter titles and page numbers arrive smeared into the running
prose, mid-sentence. Building the same text from the source's own structure gave
197 headings and 295 page markers over the same word count. Its strength is
coverage rather than fidelity: it sniffs content instead of trusting extensions,
so it opens formats nothing else here will, and it is the wrong tool the moment
the consumer has to cite a page or navigate a chapter. When structure is the
point, build the text from the spine or the page breaks instead — for a book
that must become a PDF, see `references/epub-to-pdf.md`.

It lives outside the Hermes Python environment on purpose: Hermes updates
rebuild that environment and would silently drop a package installed inside it.

## The decision is about the task, not the extension

Convert when the document's content or structure is what the task needs. A
scanned receipt whose only useful fact is the total still qualifies. A PDF whose
text already exists in a cleaner form does not.

**Convert when**

- A document must be read, summarized, compared, or mined for facts.
- Structure matters: sections, clauses, tables, figure captions, form fields.
- The text has to survive into notes, a report, a knowledge base, or a prompt.
- `read_file` returned cramped or garbled text and layout is the reason.
- A contract, paper, manual, filing, or report must be quoted accurately.

**Read directly instead when**

- The same content already exists as text or Markdown: a repo file, a web page,
  a journal, a database. Read the better copy.
- The document is Foundry module text. Use the world readers.
- Only one page or one field matters in a long book. Extract that page; do not
  convert three hundred.
- The task is to fill or sign a document, not to read one.
- The task is about an image rather than a document. Use vision.
- The file is already Markdown or plain text that `read_file` handles.

## How

```bash
pdf2md report.pdf > report.md
pdf2md report.pdf | head -60        # keep the context small
```

Without the wrapper:

```bash
~/.local/bin/markitdown report.pdf
```

Office formats use the same command; the converter is chosen by content.

## Check before trusting

- Empty output or noise means the PDF has no text layer. It is a scan. OCR it
  locally: `pdf-ocr scan.pdf` (Apple Vision, on device, no cloud, no extra
  installs) or `vision-ocr page.png` for one image. OCR is imperfect on poor
  scans; read the result critically and quote only what is clear.
- Line wraps appear where the page wrapped. Rejoin sentences when quoting.
- Tables arrive as aligned plain text. Read them; do not claim a rendered table
  the source did not have.

## Verify or reinstall

```bash
markitdown --version                 # expect 0.1.10
printf '# check\n' > /tmp/md.md && markitdown /tmp/md.md
uv tool install "markitdown[pdf]"    # if missing
```

## Cost

Convert only what the task needs. A PDF is often the most expensive document in
the room, and half of one is usually enough.
