---
name: equipment-identification
description: "Use when identifying machinery from a tag or photo."
version: 1.0.0
author: Machinery bot
license: MIT
metadata:
  hermes:
    tags: [machinery, identification, small-engine, hydraulic, parts, mtd]
---

# Equipment Identification

## When to Use

Use when identifying machinery from a tag or photo.

Workflow for identifying an unknown machine (log splitter, tiller, mower, pump, small engine) from photos and a data tag, then landing it on a real model number and manual.

## Procedure

1. **Read the tag completely.** Model and serial/mfg code are usually two separate stampings on the same plate. A plate reading "242-345A / H231A" means MODEL = 242-345A and MFG CODE = H231A — not one long number.
2. **Locate the tag.** Manufacturers put it on the frame, under the engine, or on the side of the hydraulic cylinder. PartsTree states this explicitly for MTD splitters.
3. **Zoom and render.** Do not trust a phone photo at native resolution for stamped digits. Crop tight, upscale 6-10x with PIL, apply UnsharpMask, and if the source is a PDF, render the page at 200 dpi with PyMuPDF first.
4. **Decode the number scheme** (below), then **validate against parts databases.** A model number that returns zero hits anywhere in PartsTree / Jacks / PartSelect / eReplacementParts / archive.org is almost certainly a misread digit — not a rare model.
5. **Confirm the variant physically** using hard criteria only: cylinder bore, engine HP, and the part numbers in the illustrated parts list.
6. **Pull the factory manual** (archive.org `manuals_mtd` collection is strong for MTD). Get the PDF, not just the OCR text.
7. **Verify every quoted number on the page image**, then record it.

## MTD model number decode (1980s-1990s)

Format: `2[year] - [series] - [variant]`, e.g. `242-645-A`

- **`24`** = product category bucket (MTD's chipper / blower-vac / log splitter group)
- **third digit** = model year last digit. 240-249 = 1980-1989, and the same block recycles for 1990-1999. `242` = 1982 OR 1992. Confirm with the owner or with the branding era.
- **series (6xx)** = size/tonnage class. Splitter series actually used: 604, 610, 612, 622, 623, 630, 632, 634, 635, 636, 637, 638, 639, 642, 645, 648. **There is no 3xx splitter series** — a stamped "3" in that position is a worn "6".
- **trailing digits/A** = variant or retail account. `-135` = W.W. Grainger, `-019` = Agway, `-098` = Western Auto, `-088` = Montgomery Ward, `-062` = Lowe's. A bare `A` or `000` = MTD's own label.
- Non-dash form exists too: `24645-A` = `242-645A`.

Cross-check years: Cub Cadet 642 series runs 242-642=1982, 243=1983, 244=1984, 245=1985, 246=1986, 247=1987, 248=1988. PartSelect lists 245-635-000 as BOTH 1985 and 1995 — proof the decade recycles.

## MTD 642 vs 645 splitter (the common confusion)

- **642** = 5 HP engine, **3-1/2" bore** cylinder
- **645** = 8 HP Tecumseh, **4" bore** cylinder, ~3 gal Dexron reservoir, ~20 ton class
- Push plate (welded vs removable) appears in BOTH variants on the 645 — do NOT use it to discriminate. Bore and HP are the reliable tells.
- Tonnage math (label it a calculation): 4" bore = 12.57 sq in → 2000 psi = 12.6 t, 2500 = 15.7 t, 3000 = 18.8 t.

## Manual pitfalls

- archive.org "Image Container PDF" scans have **no text layer** — `get_text()` returns empty. Render pages with PyMuPDF at 200 dpi and read them visually.
- OCR misreads are systematic: 3↔5↔6, 8↔6, 1↔7. Any digit that decides a model number must be confirmed on the page image.
- Rebadge collisions: MTD used "645" on **shredders** as well as splitters. Never order parts on a bare number; confirm against the right product diagram.

## Rebadge map

- MTD built: MTD, Split-It, Cub Cadet (from 1981), Troy-Bilt, Yard-Man, Yard Machines, Bolens, White, Remington, Columbia, Ryobi, Craftsman, plus retailer badges.
- Didier / Foster Mfg. is a DIFFERENT builder: Sears/Craftsman, John Deere, Poulan, Agway, Montgomery Ward, Hydra-Splitter, Panther, Savage, Farnam.
- Identify the builder, not the decal.

## Output

Answer first, exact numbers, source per claim (manual page / parts list / your calculation). Save the durable record to `records/<machine>.md`.

## Records outlive the bot

`records/<machine>.md` is a standalone document, not session notes. It carries make, model, year, serial/mfg code, engine, cylinder bore or tonnage, exact fluid specs and quantities, seal and part numbers, manual source URL, and what is still unresolved — enough that someone with no session history can act on it. Corrections belong in place: rewrite the line that was wrong and say what it changes, rather than appending a second version beneath it.

Keep the primary source beside the record. Copy the factory manual PDF into the same folder as the record instead of leaving only a link — archive.org IDs, somanuals and reseller pages rot, and the manual is what every future spec gets checked against.

When a profile or bot is being retired, export `records/` first: the records and the manual PDFs, not the skills, config or logs. The handoff procedure (iCloud Drive location, phone-readable `.txt` sibling for every `.md`, folder index, checksum and upload verification) is the `file-handoff-to-user` skill. A record that exists only inside a profile directory is deleted with the profile.
