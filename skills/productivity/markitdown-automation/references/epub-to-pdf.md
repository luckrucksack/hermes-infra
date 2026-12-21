# Turning a book into a PDF, with its structure intact

For when a book arrives as EPUB and its consumer wants a PDF: an ingestion
pipeline that reads PDFs, a page-numbered citation, a print copy. Build one HTML
in spine order and render it once. No converter binary is required, and the
result keeps the page markers a flat text extraction loses.

## The recipe

```python
import glob, os, re
build = os.getcwd()                       # where the HTML will be written
opf = glob.glob("unpacked/**/*.opf", recursive=True)[0]
xml = open(opf, encoding="utf-8", errors="replace").read()

# manifest: id -> href. Attribute order inside <item> is NOT guaranteed, so pull
# the two attributes separately rather than with one id-then-href regex.
ids = {}
for tag in re.findall(r"<item\b[^>]*>", xml):
    i = re.search(r'\bid="([^"]+)"', tag)
    h = re.search(r'\bhref="([^"]+)"', tag)
    if i and h:
        ids[i.group(1)] = h.group(1)

spine = re.search(r"<spine[^>]*>(.*?)</spine>", xml, re.S)
page_dir = os.path.dirname(opf)
order = [ids[r] for r in re.findall(r'idref="([^"]+)"', spine.group(1))
         if ids.get(r, "").lower().endswith((".xhtml", ".html", ".htm"))]
```

Then, for each page in that order, take the `<body>` contents, resolve every
`src` against **that page's own directory** and rewrite it relative to the build
directory, wrap it as `<section class="page">`, and render the concatenation
with `weasyprint book.html book.pdf`. Give the CSS `section.page { break-after:
page; }` so the sections start where the book's own divisions did.

## The traps, each measured

- **`cp` from iCloud deadlocks.** An evicted file plus `cp`'s clone path gives
  `fcopyfile failed: Resource deadlock avoided`, while `ls` shows the file
  present at full size. Read the bytes instead (`cat src > dest`) to force
  materialization, then `unzip -t` the copy before trusting it. A single
  `brctl download` is not enough on the first try.
- **An `<item>` tag's attributes are unordered**, so `id` may follow `href`. A
  single `id="..." href="..."` regex silently misses entries and the spine
  lookup then raises on the first one that is missing, which is usually the
  cover.
- **Resolve images against the page, not the manifest.** Where pages and images
  share one directory the relative path between them is `.`, so any prefixing
  scheme based on the manifest leaves every `<img>` pointing at nothing and the
  render quietly produces a text-only PDF. Resolve
  `os.path.join(page_dir, src)` for real, and count how many resolved on disk
  before rendering rather than after.
- **`get_images()` counts a shared resource dictionary, not pictures on a page.**
  A document-level resource set reports the same N images for every page, which
  is how 479 pages appear to carry 68 pictures each. Count the image *draw*
  operations in the content stream for what will actually be visible, and
  cross-check the file size: images stored once is a plausible PDF, images per
  page is not.

## Verify before handing it on

Report the page count, whether a text layer extracts, and how many pages
actually draw an image. A render that reports success with zero images and a
plausible page count is the failure this catches.
