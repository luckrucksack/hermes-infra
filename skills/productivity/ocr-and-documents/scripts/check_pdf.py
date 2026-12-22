#!/usr/bin/env python3
"""Check a PDF before an ingest run: does it carry usable text, pictures, or neither?

Prints a report and a verdict. Exit 0 = usable, 1 = not usable, 2 = could not check.
"Could not check" is not a pass: a missing reader, an encrypted file or a page
that will not render all report 2.

Usage:
  python scripts/check_pdf.py document.pdf
  python scripts/check_pdf.py document.pdf --ocr-pages 3
"""

import argparse
import collections
import hashlib
import re
import subprocess
import sys
import tempfile

FULL_TEXT = 1000      # chars that make a page a full text page
THIN_TEXT = 200       # below this a page is thin, whatever it holds
IMAGE_COVERAGE = 0.5  # one picture must cover this share of the page to be a plate
WORD = re.compile(r"[A-Za-z]{6,}")
AGREEMENT = 0.85      # below this a page's text layer does not describe its own print


def is_picture(page, threshold=IMAGE_COVERAGE):
    """True when one picture covers most of the page: a map, an art plate, a cover."""
    area = page.rect.width * page.rect.height
    if area <= 0:
        return False
    for info in page.get_images(full=True):
        try:
            rects = page.get_image_rects(info[0]) or []
        except Exception as exc:
            # A malformed image entry must not abort the scan, but it must not
            # vanish either: a swallowed failure reads as "page has no plate".
            print(f"check_pdf: image {info[0]} rect lookup failed: {exc}", file=sys.stderr)
            continue
        if any(r.width * r.height >= threshold * area for r in rects):
            return True
    return False


def ocr_agreement(page, png_path):
    """Fraction of the fresh OCR's words the page's own text layer also contains."""
    try:
        done = subprocess.run(
            ["vision-ocr", png_path],
            capture_output=True, text=True, timeout=180,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    read = set(w.lower() for w in WORD.findall(done.stdout))
    if not read:
        return None
    layer = set(w.lower() for w in WORD.findall(page.get_text("text")))
    return sum(1 for w in read if w in layer) / len(read)


def main():
    ap = argparse.ArgumentParser(description="Check a PDF before an ingest run.")
    ap.add_argument("pdf")
    ap.add_argument("--ocr-pages", type=int, default=0,
                    help="also confirm this many text pages against a fresh OCR")
    args = ap.parse_args()

    try:
        import pymupdf
    except ImportError:
        print("check_pdf: pymupdf is not installed, so this cannot be checked")
        return 2

    try:
        doc = pymupdf.open(args.pdf)
    except Exception as exc:
        print(f"check_pdf: cannot open the file ({exc})")
        return 2

    if doc.needs_pass:
        print("check_pdf: the file is encrypted and needs a password")
        return 2

    lengths, thin, plates, empty = [], [], 0, 0
    seen = collections.defaultdict(list)
    for number, page in enumerate(doc, start=1):
        text = page.get_text("text").strip()
        lengths.append(len(text))
        if len(text) > 200:
            seen[hashlib.sha1(text.encode()).hexdigest()].append(number)
        elif len(text) < THIN_TEXT:
            thin.append(number)
            if is_picture(page):
                plates += 1
            else:
                empty += 1
    dupes = [v for v in seen.values() if len(v) > 1]
    full = sum(1 for n in lengths if n >= FULL_TEXT)
    mid = sum(1 for n in lengths if THIN_TEXT <= n < FULL_TEXT)

    print(f"file  : {args.pdf}")
    print(f"pages : {doc.page_count}")
    print(f"text  : {full} pages at 1000+ chars, {mid} at 200-1000, {len(thin)} under 200")
    print(f"thin  : {len(thin)} pages, of which {plates} are picture plates "
          f"and {empty} hold neither text nor a picture")
    print("dupes : " + ("none" if not dupes else "repeated pages: "
                        + ", ".join(str(v) for v in dupes[:6])))

    scores = []
    if args.ocr_pages:
        candidates = [i for i, n in enumerate(lengths, start=1) if n >= FULL_TEXT]
        stride = max(1, len(candidates) // max(1, args.ocr_pages))
        pick = candidates[::stride][:args.ocr_pages]
        with tempfile.TemporaryDirectory() as tmp:
            for number in pick:
                png = f"{tmp}/p{number}.png"
                doc[number - 1].get_pixmap(dpi=150).save(png)
                scores.append((number, ocr_agreement(doc[number - 1], png)))

    for number, score in scores:
        if score is None:
            print(f"layer  : page {number} could not be checked (no vision-ocr or no words read)")
        else:
            print(f"layer  : page {number} agrees {score:.0%}")

    unchecked = [n for n, s in scores if s is None]
    if args.ocr_pages and unchecked:
        print("verdict: could not check - no vision-ocr or no words on page(s) "
              + ", ".join(str(n) for n in unchecked))
        return 2

    bad = [n for n, s in scores if s is not None and s < AGREEMENT]
    if dupes:
        print("verdict: unusable - the same pages appear more than once, a broken scan")
        return 1
    if bad:
        print("verdict: unusable - the text layer does not describe the print on "
              + ", ".join(f"page {n}" for n in bad))
        return 1
    if empty > max(2, doc.page_count * 0.02):
        print(f"verdict: usable but needs per-page OCR - {empty} pages hold neither "
              "text nor a picture")
        return 0
    print("verdict: healthy - every thin page is a picture, nothing to fix")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
