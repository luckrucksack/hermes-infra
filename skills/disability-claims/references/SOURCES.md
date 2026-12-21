# Sources Catalog (`references/sources/`)

Every file in `references/sources/` is a verbatim text copy of a **United States federal
regulation (20 CFR)** or **Social Security Administration (SSA) policy document (POMS / HALLEX)**.
Works of the United States Government are in the public domain under **17 U.S.C. § 105** and may
be freely copied, distributed, and updated.

## Retrieval Dates

- **eCFR (20 CFR Parts 404 and 416):** retrieved **2026-09-15** via the eCFR versioner API
  (`https://www.ecfr.gov/api/versioner/v1/full/<date>/title-20.xml`). Brief `01` cites the
  **2026-09-14** eCFR snapshot; brief `02` cites **2026-09-01**; briefs `03` and `04` cite
  **2026-01-01**. See each brief's header for exact issue dates.
- **SSA POMS & HALLEX pages:** retrieved **2026-09-15** from `https://secure.ssa.gov/`.

## Updating

Run `./scripts/refresh-sources.sh [YYYY-MM-DD]` to re-download all 48 cited eCFR sections from
`ecfr.gov`. POMS and HALLEX pages are frequently bot-gated on `secure.ssa.gov`, so refresh those
manually in a browser if you need newer versions.

---

## 20 CFR Part 404 (Title II — SSDI) — 25 files

| File | Section | Title |
|---|---|---|
| `ecfr-404.900.txt` | 20 CFR § 404.900 | Introduction (administrative review process) |
| `ecfr-404.901.txt` | 20 CFR § 404.901 | Definitions (including 5-day receipt presumption) |
| `ecfr-404.907.txt` | 20 CFR § 404.907 | Reconsideration — general |
| `ecfr-404.909.txt` | 20 CFR § 404.909 | How to request reconsideration |
| `ecfr-404.911.txt` | 20 CFR § 404.911 | Good cause for missing the deadline to request review |
| `ecfr-404.929.txt` | 20 CFR § 404.929 | Hearing before an administrative law judge — general |
| `ecfr-404.933.txt` | 20 CFR § 404.933 | How to request a hearing before an administrative law judge |
| `ecfr-404.935.txt` | 20 CFR § 404.935 | Submitting written evidence to an administrative law judge |
| `ecfr-404.938.txt` | 20 CFR § 404.938 | Notice of a hearing before an administrative law judge |
| `ecfr-404.953.txt` | 20 CFR § 404.953 | The decision of an administrative law judge |
| `ecfr-404.955.txt` | 20 CFR § 404.955 | The effect of a hearing decision |
| `ecfr-404.967.txt` | 20 CFR § 404.967 | Appeals Council review — general |
| `ecfr-404.968.txt` | 20 CFR § 404.968 | How to request Appeals Council review |
| `ecfr-404.969.txt` | 20 CFR § 404.969 | Appeals Council initiates review (own-motion) |
| `ecfr-404.970.txt` | 20 CFR § 404.970 | Cases the Appeals Council will review |
| `ecfr-404.981.txt` | 20 CFR § 404.981 | Effect of Appeals Council's decision or denial of review |
| `ecfr-404.982.txt` | 20 CFR § 404.982 | Extension of time to file action in Federal district court |
| `ecfr-404.988.txt` | 20 CFR § 404.988 | Conditions for reopening |
| `ecfr-404.1597a.txt` | 20 CFR § 404.1597a | Continued benefits pending appeal of a medical cessation determination |
| `ecfr-404.1705.txt` | 20 CFR § 404.1705 | Who may be your representative |
| `ecfr-404.1707.txt` | 20 CFR § 404.1707 | Appointing a representative |
| `ecfr-404.1720.txt` | 20 CFR § 404.1720 | Fee for a representative's services |
| `ecfr-404.1725.txt` | 20 CFR § 404.1725 | Request for approval of a fee |
| `ecfr-404.1728.txt` | 20 CFR § 404.1728 | Proceedings before a State or Federal court |
| `ecfr-404.1730.txt` | 20 CFR § 404.1730 | Payment of fees |

## 20 CFR Part 416 (Title XVI — SSI) — 23 files

| File | Section | Title |
|---|---|---|
| `ecfr-416.996.txt` | 20 CFR § 416.996 | Continued disability or blindness benefits pending appeal of a medical cessation determination |
| `ecfr-416.1400.txt` | 20 CFR § 416.1400 | Introduction (administrative review process) |
| `ecfr-416.1401.txt` | 20 CFR § 416.1401 | Definitions (including 5-day receipt presumption) |
| `ecfr-416.1407.txt` | 20 CFR § 416.1407 | Reconsideration — general |
| `ecfr-416.1409.txt` | 20 CFR § 416.1409 | How to request reconsideration |
| `ecfr-416.1411.txt` | 20 CFR § 416.1411 | Good cause for missing the deadline to request review |
| `ecfr-416.1414.txt` | 20 CFR § 416.1414 | Disability hearing — general |
| `ecfr-416.1429.txt` | 20 CFR § 416.1429 | Hearing before an administrative law judge — general |
| `ecfr-416.1433.txt` | 20 CFR § 416.1433 | How to request a hearing before an administrative law judge |
| `ecfr-416.1435.txt` | 20 CFR § 416.1435 | Submitting written evidence to an administrative law judge |
| `ecfr-416.1438.txt` | 20 CFR § 416.1438 | Notice of a hearing before an administrative law judge |
| `ecfr-416.1467.txt` | 20 CFR § 416.1467 | Appeals Council review — general |
| `ecfr-416.1468.txt` | 20 CFR § 416.1468 | How to request Appeals Council review |
| `ecfr-416.1469.txt` | 20 CFR § 416.1469 | Appeals Council initiates review (own-motion) |
| `ecfr-416.1470.txt` | 20 CFR § 416.1470 | Cases the Appeals Council will review |
| `ecfr-416.1481.txt` | 20 CFR § 416.1481 | Effect of Appeals Council's decision or denial of review |
| `ecfr-416.1482.txt` | 20 CFR § 416.1482 | Extension of time to file action in Federal district court |
| `ecfr-416.1505.txt` | 20 CFR § 416.1505 | Who may be your representative |
| `ecfr-416.1507.txt` | 20 CFR § 416.1507 | Appointing a representative |
| `ecfr-416.1520.txt` | 20 CFR § 416.1520 | Fee for a representative's services |
| `ecfr-416.1525.txt` | 20 CFR § 416.1525 | Request for approval of a fee |
| `ecfr-416.1528.txt` | 20 CFR § 416.1528 | Proceedings before a State or Federal court |
| `ecfr-416.1530.txt` | 20 CFR § 416.1530 | Payment of fees |

## SSA Policy (POMS & HALLEX) — 5 files

| File | Policy Reference | Title / Effective Date |
|---|---|---|
| `poms-gn03101.010.txt` | POMS GN 03101.010 | Time Limit for Filing Administrative Appeals (eff. 09/19/2023) |
| `poms-gn03102.100.txt` | POMS GN 03102.100 | The Reconsideration Process — §C.6 postmark exception (eff. 02/11/2014) |
| `poms-si04020.020.txt` | POMS SI 04020.020 | Requests for Supplemental Security Income (SSI) Reconsideration (eff. 10/05/2023) |
| `hallex-ha01205.040.txt` | HALLEX I-2-0-40 (HA 01205.040) | Request for Hearing Filing Requirements (eff. 05/01/2017) |
| `hallex-ha01310.001.txt` | HALLEX I-3-1-1 (HA 01310.001) | Filing a Request for Review (eff. 04/28/2016) |

Total: **53 files** (48 eCFR + 3 POMS + 2 HALLEX).
