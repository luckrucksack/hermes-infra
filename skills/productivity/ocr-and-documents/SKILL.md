---
name: ocr-and-documents
description: "Extract text from PDFs/scans (pymupdf, marker-pdf)."
version: 2.3.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [PDF, Documents, Research, Arxiv, Text-Extraction, OCR]
    related_skills: [pdf, docx, powerpoint]
---

# PDF & Document Extraction

## When to Use

Use when text must come out of a PDF or a scan (pymupdf, marker-pdf).

For DOCX: see the `docx` skill (create/edit) or use `python-docx` for structured reads.
For PPTX: see the `powerpoint` skill (full create/read/edit support).
For PDF manipulation (merge, split, forms, watermarks, creation): see the `pdf` skill.
This skill covers **text extraction from PDFs and scanned documents**.

> **Coming from a `read_file` EXTRACTION COVERAGE WARNING?** `read_file` auto-converts local PDFs but reads the text layer only; the warning footer lists the pages that yielded no text (scanned images). For a handful of pages, render + vision is fastest: `pdf-ocr file.pdf` runs local OCR with Apple Vision (no installs, no cloud); `vision-ocr page.png` does one image. For bulk OCR of many pages, use marker-pdf below (Step 2).

## Step 1: Remote URL Available?

If the document has a URL, **always try `web_extract` first**:

```
web_extract(urls=["https://arxiv.org/pdf/2402.03300"])
web_extract(urls=["https://example.com/report.pdf"])
```

This handles PDF-to-markdown conversion via Firecrawl with no local dependencies.

Only use local extraction when: the file is local, web_extract fails, or you need batch processing.

## Step 2: Choose Local Extractor

| Feature | pymupdf (~25MB) | marker-pdf (~3-5GB) |
|---------|-----------------|---------------------|
| **Text-based PDF** | ✅ | ✅ |
| **Scanned PDF (OCR)** | ❌ | ✅ (90+ languages) |
| **Tables** | ✅ (basic) | ✅ (high accuracy) |
| **Equations / LaTeX** | ❌ | ✅ |
| **Code blocks** | ❌ | ✅ |
| **Forms** | ❌ | ✅ |
| **Headers/footers removal** | ❌ | ✅ |
| **Reading order detection** | ❌ | ✅ |
| **Images extraction** | ✅ (embedded) | ✅ (with context) |
| **Images → text (OCR)** | ❌ | ✅ |
| **EPUB** | ✅ | ✅ |
| **Markdown output** | ✅ (via pymupdf4llm) | ✅ (native, higher quality) |
| **Install size** | ~25MB | ~3-5GB (PyTorch + models) |
| **Speed** | Instant | ~1-14s/page (CPU), ~0.2s/page (GPU) |

Decision: Use pymupdf unless you need OCR, equations, forms, or complex layout analysis.

If the user needs marker capabilities but the system lacks ~5GB free disk:
> "This document needs OCR/advanced extraction (marker-pdf), which requires ~5GB for PyTorch and models. Your system has [X]GB free. Options: free up space, provide a URL so I can use web_extract, or I can try pymupdf which works for text-based PDFs but not scanned documents or equations."

---

## pymupdf (lightweight)

```bash
pip install pymupdf pymupdf4llm
```

Via helper script:
```bash
python scripts/extract_pymupdf.py document.pdf              # Plain text
python scripts/extract_pymupdf.py document.pdf --markdown    # Markdown
python scripts/extract_pymupdf.py document.pdf --tables      # Tables
python scripts/extract_pymupdf.py document.pdf --images out/ # Extract images
python scripts/extract_pymupdf.py document.pdf --metadata    # Title, author, pages
python scripts/extract_pymupdf.py document.pdf --pages 0-4   # Specific pages
```

Inline:
```bash
python -c "
import pymupdf
doc = pymupdf.open('document.pdf')
for page in doc:
    print(page.get_text())
"
```

---

## marker-pdf (high-quality OCR)

```bash
# Check disk space first
python scripts/extract_marker.py --check

pip install marker-pdf
```

Via helper script:
```bash
python scripts/extract_marker.py document.pdf                # Markdown
python scripts/extract_marker.py document.pdf --json         # JSON with metadata
python scripts/extract_marker.py document.pdf --output_dir out/  # Save images
python scripts/extract_marker.py scanned.pdf                 # Scanned PDF (OCR)
python scripts/extract_marker.py document.pdf --use_llm      # LLM-boosted accuracy
```

**CLI** (installed with marker-pdf):
```bash
marker_single document.pdf --output_dir ./output
marker /path/to/folder --workers 4    # Batch
```

---

## Arxiv Papers

```
# Abstract only (fast)
web_extract(urls=["https://arxiv.org/abs/2402.03300"])

# Full paper
web_extract(urls=["https://arxiv.org/pdf/2402.03300"])

# Search
web_search(query="arxiv GRPO reinforcement learning 2026")
```

## Split, Merge & Search

pymupdf handles these natively, use `execute_code` or inline Python:

```python
# Split: extract pages 1-5 to a new PDF
import pymupdf
doc = pymupdf.open("report.pdf")
new = pymupdf.open()
for i in range(5):
    new.insert_pdf(doc, from_page=i, to_page=i)
new.save("pages_1-5.pdf")
```

```python
# Merge multiple PDFs
import pymupdf
result = pymupdf.open()
for path in ["a.pdf", "b.pdf", "c.pdf"]:
    result.insert_pdf(pymupdf.open(path))
result.save("merged.pdf")
```

```python
# Search for text across all pages
import pymupdf
doc = pymupdf.open("report.pdf")
for i, page in enumerate(doc):
    results = page.search_for("revenue")
    if results:
        print(f"Page {i+1}: {len(results)} match(es)")
        print(page.get_text("text"))
```

No extra dependencies needed, pymupdf covers split, merge, search, and text extraction in one package.

## Before you spend on a source: check the copy first

An ingest is a purchase: model tokens per page, and a page that does not read is paid for whether or not anything extracts from it. So measure the copy before you pay for it.

```
python scripts/check_pdf.py document.pdf
python scripts/check_pdf.py document.pdf --ocr-pages 3
```

- **Healthy**: most pages carry full text and every page with little or no text is a picture, a map or an art plate. Nothing to fix.
- **Usable, needs work**: a minority of pages hold neither text nor a picture, or return only a fragment of a few dozen characters. Those need a per-page OCR pass, never a bulk one.
- **Unusable**: text whose length and presence look fine but does not describe what is printed. Character counts cannot see that.

**A text layer is a claim, not evidence.** The layer can be offset by a page, drawn from the wrong image, or invented, and still read perfectly, look complete, and be wrong. Only a fresh OCR of the same page confirms it, so `--ocr-pages 3` samples full-text pages and prints agreement per page. Any sample that disagrees, however clean its character count, is a page you are about to pay for and then lose. Duplicate pages are a broken scan and never a source worth ingesting.

## Mixed books: decide per page, not per document

A book is rarely all one thing. The common shape is a text layer on most pages and scanned images
on a minority, and choosing one extractor for the whole document is wrong in both directions:
a bulk OCR pass would pay to process hundreds of good pages to recover a few dozen real ones,
and text-only extraction drops the image pages outright, which is where the race write-ups and
stat blocks live.

Measure before choosing, per page. Read the text length and whether the page has draw operations;
a page with little or no text is the one that needs OCR, and a document-level "this is a scan"
judgement misses a book that is mixed. Then OCR only those pages with the on-device reader
(`pdf-ocr file.pdf`, or a single page with `vision-ocr page.png`) and splice the result back. That
reader is installed, free and off the network, so cost is not the reason to skip it; accuracy is.
On a 479-page book it recovered clean prose from pages the text layer had nothing for.

Judge recovery on the page, not on the run. A page that yields a fragment of a few dozen
characters was not recovered, and counting pages that returned any text passes it. Look for prose:
sentences, a heading, a name.

---

## Notes

- `web_extract` is always first choice for URLs
- pymupdf is the safe default: instant, no models, works everywhere
- marker-pdf is for OCR, scanned docs, equations, complex layouts: install only when needed
- Every helper script accepts `--help` for full usage
- marker-pdf downloads ~2.5GB of models to `~/.cache/huggingface/` on first use
- For Word docs: `pip install python-docx` (better than OCR: parses actual structure)
- For PowerPoint: see the `powerpoint` skill (uses python-pptx)
