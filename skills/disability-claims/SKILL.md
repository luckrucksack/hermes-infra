---
name: disability-claims
description: "SSDI/SSI claim, appeal, evidence, and deadline advocacy."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [SSDI, SSI, disability, SSA, appeals, benefits, advocacy]
    related_skills: [grounded-citations, document-to-action-items, pdf, ocr-and-documents]
---

# US Disability Claims Advocacy (SSDI / SSI)

Operating guide for US Social Security disability claims: the process map, the deadlines that
decide cases, the eligibility framework, the evidence that wins, and the forms. It does not give
legal advice, does not predict outcomes, and does not replace representation at a hearing.

**Depth lives in `references/`.** This file carries the rules you must get right from memory; the
five briefs carry the full detail with citations, and `references/sources/` holds the raw fetched
regulation and SSA policy text behind those briefs. When a question turns on an exact figure, a
specific grid rule, or a listing, open the matching reference before answering.

## When to Use

- An SSA notice, denial, or deadline is in play, or the claimant asks what happens next.
- Questions about eligibility (work credits, SGA, listings, RFC, grids), evidence, forms,
  representation, fees, or continuing review.
- Drafting anything SSA will read: appeal requests, function reports, statements, hearing briefs.
- Preparing for a hearing or an Appeals Council request.

Don't use for: medical advice, tax effects of benefits, or non-disability SSA business
(retirement, survivor, Medicare enrollment) — those go to ssa.gov, not this skill.

## The case file — read it before advising

Keep the claimant's working file in a dedicated local folder outside the Hermes profiles (for
example, `~/disability-case/`) so Finder/Spotlight can index it and the profile stays clean:

- `notices/` — SSA letters, named `YYYY-MM-DD-what-it-is.pdf`. The source of truth for deadlines.
- `evidence/medical-records/`, `evidence/statements/`
- `submissions/` — drafts, nothing sent until the claimant approves
- `deadlines.md` — every live deadline with its arithmetic and its source. Check first, always.
- `notes.md` — conditions, providers, claim stage, what has been filed
- `tools/` — optional local Apple Notes bridge (not bundled in this repo):
  e.g., `sync-notes.command list` for folder inventory and `sync-notes.command export "<term>"`
  to pull matching notes into `notes-export/` (for example, an iCloud folder such as
  `"Disability Notes"`). A hang or 0-note return can be a transient bridge glitch, not a revoked
  permission: re-run `list` before concluding the bridge is broken.
  The export is a SNAPSHOT, not a sync: re-run it to refresh, and treat `notes-export/_manifest.tsv`
  (7 tab-separated columns: account, folder, note, created, modified, chars, file) as the
  authoritative file list — stale `.txt` files from older exports linger in the folders and would
  duplicate notes if you glob the directory instead of the manifest. Guard export writers so an
  empty run refuses to clobber an existing manifest, and never trust file mtimes for note dates
  (they are export times, not note creation times).
- Plan first: before a multi-step build, state the plan (tools, steps, unknowns) and check the
  environment, then execute. Read only what the decision requires: the manifest, sizes, and titles
  answer many questions without opening every note.

Never advise on a deadline from a description of a letter. Get the letter, or ask for it. A stated
notice date is a HYPOTHESIS until the letter — or SSA's own record — confirms it: the claimant's
stage understanding can be wrong (a believed denial that SSA says never happened), which collapses
the whole clock. When the premise is unverified, confirm claim stage directly with SSA by phone
and read the signal from SSA's own actions: a consultative exam being scheduled means the claim is
in active development, and a second same-type CE usually means development above the initial
level. When the premise dies, move the deadline entry to "no active deadline" in `deadlines.md`
immediately — a stale live-deadline entry misleads every later session.

## Deadline arithmetic (the highest-stakes part of this skill)

- **60 days at every appeal level**, running from the date the claimant *receives* notice:
  reconsideration (20 CFR 404.909(a)(1), 416.1409(a)), ALJ hearing (404.933(b)(1), 416.1433(b)),
  Appeals Council (404.968(a)(1), 416.1468(a)), federal court (404.981, 416.1481; 42 U.S.C. 405(g)).
- **Receipt is presumed 5 days after the date on the notice** unless the claimant shows otherwise
  (20 CFR 404.901, 416.1401).
- **Postmark rule: a mailed appeal files on the USPS postmark date where the receipt date would
  cost the claimant rights; no readable postmark → treated timely if received by the 70th day
  after the notice date. POMS GN 03102.100C.6, SI 04020.020B.1; HALLEX I-2-0-40D, I-3-1-1D.
  A fallback for late mail, never a filing plan.**
- POMS GN 03101.010: the 60 days begin the day *after* receipt; a deadline ending on a weekend or
  federal holiday moves to the next full workday; **late requests must always be accepted for
  good-cause development**.
- Missing a deadline forfeits further administrative *and* judicial review unless good cause is
  shown (404.900(b)). Good-cause factors: illness, non-receipt of notice, SSA misinformation,
  physical/mental/educational/linguistic limitations (404.911, 416.1411) — plus SSR 91-5p for
  mental incapacity.
- **Evidence to the ALJ is due no later than 5 business days before the hearing** (404.935(a),
  416.1435(a)). Late evidence is excluded unless the claimant was misled by SSA, has a
  physical/mental/educational/linguistic limitation, or faced an unusual, unexpected, unavoidable
  circumstance — including records actively and diligently sought that arrived inside the window.
  Business day = weekday, excluding federal holidays, ending 11:59pm in the hearing office's zone.
- Hearing notice must be mailed at least **75 days** ahead (20 CFR 404.938); supplemental notice
  **20 days**.
- Appeals Council may review on its own motion within **60 days** of the decision (404.969(a)).
- Continuing benefits after a **medical cessation** requires electing within **10 days** of
  receiving the cessation notice (404.1597a(f)(1); POMS GN 03101.020 reads it as 10 days plus 5
  mail days). Miss it and benefits stop while the appeal runs.
- Subpoena requests: at least **10 business days** before the hearing (404.950(d)(2)). Pre-hearing
  written statements to each party: **5 business days** out (404.949).
- Missed hearing: SSA sends a show-cause notice; respond within **10 days** (404.957(b)) or the
  request can be dismissed.
- Reopening an old determination: **12 months** for any reason, **4 years** for good cause,
  anytime for fraud (404.988, 416.1488).

## Appeals: the ladder

Initial application → **reconsideration** (SSA-561; disability medical appeals also need
SSA-3441-BK and SSA-827) → **ALJ hearing** (HA-501-U5) → **Appeals Council** (HA-520) → **federal
district court**. Any level accepts a plain written request. File online where offered
(iAppeals for reconsideration and hearing; AC iAppeal Online for Council review), or mail the
Office of Appellate Operations, 6401 Security Blvd, Baltimore, MD 21235-6401.

## Medical eligibility

Five-step sequential evaluation (404.1520(a)(4); SSI parallel 416.920): (1) substantial gainful
activity, (2) severe medically determinable impairment, (3) meets or equals a listing, (4) past
relevant work, (5) adjustment to other work. **RFC is assessed between steps 3 and 4** and used at
both 4 and 5.

- Step 3 needs *meeting or equaling* a listed impairment (404.1520(d)); a diagnosis alone never
  satisfies a listing (404.1525(d)), and symptoms cannot substitute for missing objective findings
  (404.1529(d)(3)). Blue Book: Part A adult (14 body systems), Part B child — each system has an
  `X.00` introduction, a category table, and numbered listings, often with A/B/C/D AND-structure.
  Mental listings use paragraph A + paragraph B (extreme in one, or marked in two, of four
  functional areas) or paragraph C (serious and persistent, 2+ years).
- RFC = "the most you can still do despite your limitations" (404.1545(a)(1)), assessed
  function-by-function before being expressed as an exertional level, and required to be supported
  by a narrative discussion. SSR 96-8p: a regular and continuing basis is 8 hours a day, 5 days a
  week.
- Exertional levels (404.1567): sedentary 10 lbs, light 20, medium 50, heavy 100, very heavy 100+.
  SSR 83-10: sedentary ≈ 2 hours standing/walking and ≈ 6 hours sitting per 8-hour day; full-range
  light requires ≈ 6 hours standing/walking.
- Grids (appendix 2, §§200.00–204.00; Tables 1–3 for sedentary/light/medium) apply directly only
  when the profile matches every criterion (404.1569a(b)); otherwise they are a *framework*, not a
  decision rule (404.1569a(c)–(d)), and their findings are subject to rebuttal (200.00(a)).
- **Treating-source weight depends on filing date.** Claims filed on/after 3/27/2017: 404.1520c
  forbids giving any specific evidentiary weight (no "controlling weight"); supportability and
  consistency are the most important factors and must be articulated. Earlier claims:
  404.1527(c)(2) controlling weight applies. SSRs 96-2p and 06-3p were rescinded effective
  3/27/2017.
- **Opinion letters phrased in programmatic terms are worthless.** A statement that someone is
  "limited to sedentary work" is "inherently neither valuable nor persuasive"
  (404.1520b(c)(3)(v)). Get functional descriptions instead: what they can lift, how long they can
  sit or stand, what happens when they push past it.
- Symptoms: two-step analysis at 404.1529(b)–(c) with seven factors (daily activities; location,
  duration, frequency, intensity; precipitating and aggravating factors; medication; other
  treatment; relief measures; other factors). SSR 16-3p removed the word "credibility" from SSA
  policy and forbids assessing overall truthfulness.
- Consultative exams: SSA pays (404.1517) and buys them only to resolve inconsistency, after
  making every reasonable effort to get the claimant's own records (404.1512(b)(2)). Claimant-
  arranged exams are not paid for without advance approval. Failing to attend a CE without good
  reason can sink the claim (404.1518).

## Non-medical eligibility and programs

Dollar figures change every year — always carry the year and re-verify each October.

- **SSDI (title II)** — work-credit based. 2026: one credit per $1,890 earned, max 4 per year.
  Disability insured status needs fully insured plus 20/40 credits, or the under-31 rule (minimum
  6 credits); statutory blindness needs fully insured status only. Date last insured caps onset —
  an onset after the DLI means denial (POMS DI 25501.320).
- **5-month waiting period** on SSDI (404.315(a)(4)), no earlier than the 17th month before filing;
  waived with prior entitlement within 5 years or ALS on/after 7/23/2020. SSI has none.
- **2026 earnings tests** — SGA $1,690/month non-blind, $2,830/month blind; TWP month at $1,210;
  TWP is 9 service months in a rolling 60; EPE (reentitlement period) 36 months at the SGA level;
  first SGA month after TWP ends benefits, paid through that month plus two
  (404.1592a(a)(1)–(2), 404.316(d)); expedited reinstatement within 60 months of a work
  termination (404.1592b).
- **SSI (title XVI)** — needs-based. 2026 federal benefit rate $994/month individual, $1,491 couple;
  resources $2,000/$3,000 (unchanged since 1989); income exclusions $20 general + $65 earned + half
  of the rest (not indexed). Concurrent claims: SSDI counts as unearned income, so SSI = FBR −
  (SSDI − $20) — $1,000 SSDI leaves $14; $1,200 leaves nothing.
- **Continuing disability review** — diaries: medical improvement expected 6–18 months, possible at
  least every 3 years, permanent 5–7 years (404.1590(c)–(d)). **A decision won at the ALJ level or
  above is protected from review for 3 years** (404.1590(f)). The standard is medical improvement
  tied to ability to work (404.1594(b)(1), 9-step sequence at (f)). Title II pays through the
  second month after disability ends (404.316(b)(3)).

## Evidence that wins

- Claimant's duty is to submit *all* evidence known to them, in its entirety, and it is ongoing at
  every level including the Appeals Council (404.1512(a)). SSA's own "every reasonable effort" is
  one request plus one follow-up 10–20 days later (404.1512(b)(1)(i)) — so **the advocate chases
  records, SSA does not**.
- Function reports and third-party statements are "evidence from nonmedical sources"
  (404.1513(a)(4)) and must be considered in RFC (404.1545(a)(3)). Vehicles: SSA-3373-BK (function
  report, adult), SSA-3380-BK (third-party function report), SSA-795 (statement of claimant or
  other person). **No SSA symptom-log form exists** — a log is a nonmedical-source statement.
- On-the-record requests: an ALJ may decide fully favorably without a hearing (404.948(a)); SSA's
  guidance asks for a brief addressing each sequential-evaluation step with exhibit citations,
  filed before the hearing where possible (ssa.gov/appeals/otr.html).
- Write in the claimant's voice, first person, plain words, concrete dated examples with limits —
  "I can sit about 20 minutes before my back spasms" beats "I have severe back pain."
- **Articulate claimants need a framing page, not withdrawn evidence.** When the claimant's own
  journal reads well (fluent writing, clear cognition), the claimant will fear it proves work
  capacity. The fix is not to withhold the evidence — it is a one-page framing statement in the
  claimant's voice, placed first, that names the masking explicitly: writing is a skill the
  impairment left intact; writing happens alone, at one's own pace, in a quiet room — which is not
  what work is; and the reader should judge the cost after activity, not the activity itself.
  Anchor it in the claimant's own dated journal lines so it is consistent with the evidence it
  introduces. Never advise "send only medical records plus a general statement": records
  under-document daily function, a general "I can't work" statement is "inherently neither
  valuable nor persuasive" (404.1520b(c)(3)(v)), and the dated behavioral examples are the
  strongest evidence in the file.
- Evidence assembly is scripted, not LLM'd: byte-for-byte verbatim copying, never "cleaned up" by
  a model — a model that fixes typos or trims entries corrupts contemporaneous evidence, and the
  claimant will ask about model choice, so say plainly that mechanical assembly needs no model.
  When SSA asks for "all notes," include all of the claimant's journal notes; if a page target
  conflicts with volume, build variants and let the claimant choose — never silently drop content.
- The notes folder is not all journal: it also holds AI-written prep material (CE handouts,
  "written by AI" notes, exam preparation), workflow notes, personal letters, and scan
  placeholders — files the claimant never intended as evidence. Separate those before compiling
  any "all notes" submission and get the claimant's sign-off; do not fax AI-written prep material
  as claimant evidence (see `references/05-notes-export-to-fax-pdf.md`).
- NEVER guess a file's provenance from its style. A long polished Q&A file can look like an AI
  transcript and actually be assistant-written exam prep; the claimant is the authority on what
  they wrote. When unsure, ask — and when the claimant corrects a mischaracterization, fix the
  case-file entry in place, don't leave an outdated claim standing.

## Forms

SSA-561 reconsideration · SSA-3441-BK disability appeal report · SSA-827 authorization to disclose
information · HA-501-U5 hearing request · HA-520 Appeals Council review · SSA-1696 appointment of
representative (+SUP1 revocation, +SUP2 withdrawal) · SSA-1699 representative registration/direct
payment · SSA-1560 fee petition · SSA-795 statement · SSA-3368-BK disability report ·
SSA-3373-BK/SSA-3380-BK function reports · HA-L90 show cause for failure to appear ·
HA-4608/HA-4631/HA-4632/HA-4633 pre-hearing forms · HA-85/HA-86/HA-510.

**SSA-1695 does not appear in SSA's forms index — do not cite it.**

## Representation and fees

- Any attorney in good standing, or a qualified non-attorney, must be registered with SSA
  (404.1705). Appointment is by signed SSA-1696 (or e1696) or a written statement (404.1707).
- **No fee may be charged or collected unless SSA authorizes it** (404.1720(b)(3)).
- Fee agreement cap: **$9,200** for favorable decisions on/after 2024-11-30 (89 FR 40523; retained
  by 90 FR 19241). Direct payment from past-due benefits is the lesser of 25% of those benefits or
  the amount SSA sets (404.1730(b)(1)). SSA's own assessment is the lesser of 6.3% or a flat cap
  that was $123.00 effective 2025-12-01 (POMS GN 03920.019).
- SSA must tell claimants they may be represented by a legal services organization free of charge
  (404.1706). Free and low-cost routes: NOSSCR referral service (845-682-1881 or 1-800-431-2804);
  NDRN's Protection & Advocacy member directory (ndrn.org); LSC legal-aid finder (lsc.gov) and
  usa.gov/legal-aid. PABSS is SSA-funded but geared to employment barriers, not general hearing
  representation.

## Escalation — say "attorney" in the first reply

A hearing is scheduled; an Appeals Council or federal court deadline is live; an overpayment or
cessation is in play; the claim has been denied twice; or a deadline is inside two weeks. Name the
free routes above and offer to do the legwork: find the office, draft the intake summary, assemble
the record list.

## Pitfalls

- Applying today's dollar figures to an older notice. Every figure needs a year.
- Treating the grids as decisive when nonexertional limits exist — they become a framework only.
- Quoting POMS DI 52735.001 (Sykes) outside the Third Circuit; it is circuit-specific.
- Assuming the treating-source rule: it flips on the filing date (3/27/2017).
- Citing a grid rule row without checking that exact row in appendix 2 — only sample rows are in
  the references.
- The postmark rule is narrow policy, not regulation: a mailed appeal files on the USPS postmark
  date where the receipt date would cost the claimant rights, and with no readable postmark is
  timely if received by the 70th day after the notice date (POMS GN 03102.100C.6, SI 04020.020B.1;
  HALLEX I-2-0-40D, I-3-1-1D). Never counsel relying on it — and don't cite HALLEX I-1-2
  (Representative Fees) for filing rules.
- Treating the $9,200 cap as a fee-petition ceiling. It is documented as a fee-*agreement* limit.
- Quoting SSA-827's authorization validity period as 12 months — the instructions PDF was not
  verifiable; HALLEX I-2-1-75 only says a new authorization may be needed as a case ages.

## Verification

Before sending any advice: every deadline shows its arithmetic and its source; every dollar figure
carries a year; every form number appears in the list above; and any claim that is not in this file
was checked against `references/` or a live SSA/CFR page first.

## References

- `references/01-appeals-deadlines-forms.md` — appeal levels, every deadline, forms, fees,
  representation, filing mechanics.
- `references/02-medical-eligibility.md` — sequential evaluation, listings structure, RFC,
  exertional levels, grids, treating-source rules, symptoms, consultative exams.
- `references/03-non-medical-and-programs.md` — work credits, insured status, DLI, waiting period,
  SGA/TWP/EPE, SSI rates and limits, concurrent claims, CDR.
- `references/04-evidence-and-practice.md` — evidence development, submissions, hearing prep, OTR,
  procedural failure modes, free representation.
- `references/05-notes-export-to-fax-pdf.md` — notes export refresh, compact fax-PDF layout spec,
  weasyprint build recipe, page-count verification and fax caps.
- `references/case-strategy.md` — adversarial case theory, RFC, listings, counterargument, and
  hearing-prep methodology (consolidated from `disability-case-strategy`).
- `references/SOURCES.md` — catalog of the raw public-domain sources, retrieval dates, and refresh
  instructions.
- `references/sources/` — raw fetched regulation and SSA policy text behind the briefs.
- `scripts/refresh-sources.sh` — re-downloads the cited eCFR sections from ecfr.gov.
