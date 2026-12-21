# 03 — Non-Medical Eligibility, SSDI vs. SSI, and Continuing Disability Review

**Brief for the `disability-claims` skill — knowledge base section 3**
Compiled: 2026-09-15. All dollar figures carry the year they apply to and a source URL. Regulatory text quoted below is from the eCFR edition of **2026-01-01** (title 20), retrieved via the eCFR versioner API on 2026-09-15.

**Usage rule for this file:** never state a threshold without its year and source. When a figure in this file is older than the current year, re-verify it against the SSA COLA fact sheet for the current year before quoting it.

---

## 0. Currency table — all figures below are 2026 unless marked otherwise

| Item | 2026 amount | Source |
|---|---|---|
| COLA (Social Security + SSI) | 2.8% | [SSA 2026 COLA Fact Sheet](https://www.ssa.gov/news/en/cola/factsheets/2026.html) |
| SGA — non-blind | **$1,690/month** | [ssa.gov/oact/cola/sga.html](https://www.ssa.gov/oact/cola/sga.html); [2026 COLA Fact Sheet](https://www.ssa.gov/news/en/cola/factsheets/2026.html); [Red Book, What's New in 2026](https://www.ssa.gov/redbook/newfor2026.htm) |
| SGA — statutorily blind | **$2,830/month** | same three sources |
| Trial Work Period month trigger | **$1,210/month** | [ssa.gov/oact/cola/twp.html](https://www.ssa.gov/oact/cola/twp.html); [2026 COLA Fact Sheet](https://www.ssa.gov/news/en/cola/factsheets/2026.html) |
| Quarter of coverage (1 work credit) | **$1,890** earned | [ssa.gov/oact/cola/QC.html](https://www.ssa.gov/oact/cola/QC.html); [2026 COLA Fact Sheet](https://www.ssa.gov/news/en/cola/factsheets/2026.html) |
| SSI Federal Benefit Rate (FBR) — individual | **$994/month** | [ssa.gov/oact/cola/SSI.html](https://www.ssa.gov/oact/cola/SSI.html); [Understanding SSI — SSI Benefits (2026 Edition)](https://www.ssa.gov/ssi/text-benefits-ussi.htm) |
| SSI FBR — eligible couple | **$1,491/month** | same |
| SSI — essential person | **$498/month** | [ssa.gov/oact/cola/SSI.html](https://www.ssa.gov/oact/cola/SSI.html) |
| SSI resource limit — individual / couple | **$2,000 / $3,000** (unchanged; statutory, not indexed) | [2026 COLA Fact Sheet](https://www.ssa.gov/news/en/cola/factsheets/2026.html); [Understanding SSI — SSI Resources (2026 Edition)](https://www.ssa.gov/ssi/text-resources-ussi.htm); authority: [20 CFR 416.1205](https://www.ecfr.gov/current/title-20/section-416.1205) (last raised Jan 1, 1989) |
| SSI Student Earned Income Exclusion (SEIE, students under 22) | **$2,410/month; $9,730/year** | [2026 COLA Fact Sheet](https://www.ssa.gov/news/en/cola/factsheets/2026.html); [Red Book, What's New in 2026](https://www.ssa.gov/redbook/newfor2026.htm); [Understanding SSI — SSI Income (2026 Edition)](https://www.ssa.gov/ssi/text-income-ussi.htm) |
| SSI earned-income exclusions | first **$65** of monthly earnings + **one-half** of the remainder; plus the **$20** general exclusion applies first | [20 CFR 416.1112(c)(5),(7)](https://www.ecfr.gov/current/title-20/section-416.1112); [20 CFR 416.1124(c)(12)](https://www.ecfr.gov/current/title-20/section-416.1124); [Understanding SSI — SSI Income (2026 Edition)](https://www.ssa.gov/ssi/text-income-ussi.htm) |
| Medicare (SSDI) entitlement | begins after **24 months** of SSDI entitlement | [Red Book, Overview of our Disability Programs](https://www.ssa.gov/redbook/eng/overview-disability.htm) |
| Medicare 2026 premiums (reference only) | Part A base **$565**/month, 45% reduced **$311**; Part B **$202.90**/month base | [Red Book, What's New in 2026](https://www.ssa.gov/redbook/newfor2026.htm) |

Everything above was live on 2026-09-15. History tables (SGA 1975–2026, TWP 1978–2026, QC 1978–2026, FBR history) live at the same OACT URLs if an older-year figure is ever needed.

---

## 1. The two programs at a glance

SSDI is title II (disability trust fund; you must be "insured" through FICA contributions on your own earnings record, or a spouse's/parent's). SSI is title XVI (general tax revenues; needs-based, requires limited income and resources, and is available to people who are aged, blind, or disabled, including children). Source: [Red Book, Overview of our Disability Programs](https://www.ssa.gov/redbook/eng/overview-disability.htm). Statutory base: the same Red Book page; regulatory eligibility for SSI: [20 CFR 416.202](https://www.ecfr.gov/current/title-20/section-416.202).

| Question | SSDI (title II) | SSI (title XVI) |
|---|---|---|
| Work history required | Yes — number of work credits/insured status (§404.130) | **No** work history requirement ([416.202](https://www.ecfr.gov/current/title-20/section-416.202)) |
| Income/resource test | No (unearned income does not reduce SSDI; worker's comp/public disability offsets are separate) | Yes — countable income must be under FBR; resources ≤ $2,000/$3,000 (2026) |
| Waiting period for cash benefits | **5 full consecutive months** of disability ([404.315(a)(4)](https://www.ecfr.gov/current/title-20/section-404.315)) | **None** — payment begins with the month after the month of initial eligibility, never before the first month following the application date ([416.501](https://www.ecfr.gov/current/title-20/section-416.501)) |
| Earnings test after entitlement | SGA applies (with TWP and EPE protections) | SGA is used at the initial determination (and appeals); once eligible, benefits are reduced by countable income rather than ended by SGA ([416.974(a)](https://www.ecfr.gov/current/title-20/section-416.974); 1619(a) below) |
| Health coverage | Medicare after 24 months of SSDI entitlement (Red Book, above) | Medicaid (state-administered; continued under 1619(b) rules in many cases — §416.264) |
| State supplement | None | Many states add a state supplement ([Understanding SSI — SSI Benefits](https://www.ssa.gov/ssi/text-benefits-ussi.htm)) |
| Dependents | Auxiliary benefits available on the worker's record (Red Book, above) | No auxiliary benefits; couple rate only |
| Payment basis | PIA (lifetime covered earnings) | FBR minus countable income |

---

## 2. SSDI non-medical eligibility: work credits, insured status, DLI, waiting period

### 2.1 Work credits (quarters of coverage)

- One quarter of coverage (QC) = one Social Security "credit." In **2026**, you earn 1 credit per **$1,890** of covered wages/self-employment income; **maximum 4 credits per year**, regardless of earnings. Source: [ssa.gov/oact/cola/QC.html](https://www.ssa.gov/oact/cola/QC.html).
- To be **fully insured** you need at least **6 QCs** and at most **40 QCs** (roughly 1 QC per year of work after age 21). [20 CFR 404.110(b)(1)](https://www.ecfr.gov/current/title-20/section-404.110).

### 2.2 Disability insured status (the "recent work" test) — 20 CFR 404.130

"You must meet one of these rules and you must be fully insured." ([§404.130(a)](https://www.ecfr.gov/current/title-20/section-404.130))

- **Rule I — 20/40:** fully insured **and** at least **20 QCs in the 40-quarter period** ending with the quarter for which insured status is tested (i.e., the quarter in which you become disabled, or a later disabled quarter, per §404.131(a)). (§404.130(b)) In plain terms: SSA's own summary is "at least 20 credits during a 40-quarter period that ends with the quarter in which the disability begins" ([SSA OACT Actuarial Note 122](https://www.ssa.gov/oact/NOTES/as122/as122_Body.html)).
- **Rule II — disabled before age 31:** fully insured **and** QCs in at least **one-half** of the quarters from the quarter after you turned 21 through the current quarter (odd number of quarters reduced by one; if the period is shorter than 12 quarters, you need at least **6 QCs in the 12-quarter period** ending with the claim quarter). (§404.130(c))
- **Rule III — prior period of disability before 31** and disabled again at 31+: one-half of quarters since 21, capped at 20 of the last 40. (§404.130(d))
- **Rule IV — statutory blindness:** fully insured status alone is enough; no recency test. (§404.130(e))
- "Fully insured" for disability purposes uses §[404.110](https://www.ecfr.gov/current/title-20/section-404.110) with the end of the elapsed-years period set by [§404.132](https://www.ecfr.gov/current/title-20/section-404.132) (generally the year your period of disability or waiting period begins).
- **When you must be insured:** in the quarter you become disabled or a later quarter in which you are disabled. For benefits, you must have disability insured status in your first full month of disability or, if later, the 17th month (with a waiting period) or 12th month (without) before the month you file. ([§404.131](https://www.ecfr.gov/current/title-20/section-404.131))

### 2.3 Date last insured (DLI)

- "The date last insured (DLI) is the last day of the quarter a claimant meets insured status for disability or blindness. For title II Disability Insurance Benefit (DIB) claims, adjudicators cannot establish onset after the DLI." ([POMS DI 25501.320](https://secure.ssa.gov/poms.NSF/lnx/0425501320), TN 24 (05-20), effective 08/12/2015)
- The same POMS section: DDS "must not establish the EOD after the DLI" and "Deny the claim if you cannot establish the EOD on or prior to the DLI." The 12-month duration requirement still applies even if the DLI is in the past.
- A person can have **more than one DLI** (e.g., one for blindness based on fully insured status alone, another for disability). (POMS DI 25501.320)
- Interest on DLI is technical: work credits earned may be updated with lag earnings; field offices compute DLI with tools (DISCO/DIBwiz). (§§ cross-referenced in POMS DI 25501.320; see unverified list.)

### 2.4 The 5-month waiting period (SSDI only)

- You must "have been disabled for 5 full consecutive months or no waiting period is required. The 5-month waiting period begins with a month in which you were both insured for disability and disabled. Your waiting period can begin no earlier than the 17th month before the month you apply." ([§404.315(a)(4)](https://www.ecfr.gov/current/title-20/section-404.315))
- **No waiting period** if you were previously entitled to disability benefits or had a period of disability within **5 years** of the month you became disabled again, or if you have ALS and the application was approved on or after July 23, 2020. (§404.315(a)(4)(i)-(ii))
- Benefits begin with the first month covered by the application in which all requirements are met; with a waiting period, "your benefits cannot begin earlier than the first month following that period." ([§404.316(a)](https://www.ecfr.gov/current/title-20/section-404.316))
- SSI has **no waiting period**; earliest possible SSI payment is the month after the month of initial eligibility and never before the first month following the application date. ([§416.501](https://www.ecfr.gov/current/title-20/section-416.501))

---

## 3. Working while on SSDI: SGA, Trial Work Period, Extended Period of Eligibility

### 3.1 SGA

- Definition: work activity that is both **substantial** and **gainful**; SSA primarily looks at earnings. ([§404.1572](https://www.ecfr.gov/current/title-20/section-404.1572); evaluation guides for employees [§404.1574](https://www.ecfr.gov/current/title-20/section-404.1574), self-employed [§404.1575](https://www.ecfr.gov/current/title-20/section-404.1575), impairment-related work expenses [§404.1576](https://www.ecfr.gov/current/title-20/section-404.1576))
- **2026 monthly SGA level: $1,690 (non-blind) / $2,830 (blind).** A person earning more than the amount "is ordinarily considered to be engaging in SGA" (net of IRWE). ([ssa.gov/oact/cola/sga.html](https://www.ssa.gov/oact/cola/sga.html))
- SSI note from the same SSA page: "SGA for the blind does not apply to Supplemental Security Income (SSI) benefits, while SGA for the non-blind disabled applies to Social Security and SSI benefits." For SSI, SGA is evaluated at the initial claim (and appeals); §416.974(a) is expressly scoped to "your application for supplemental security income benefits (when we make an initial determination on your application and throughout any appeals you may request)."
- After you have received SSDI for at least 24 months, SSA evaluates work **on earnings alone** — it will not use other information (e.g., comparability of work) to find SGA. 24 months need not be consecutive; the clock starts the first day of the month after the 24th month of actual or constructive receipt. ([§404.1574(b)(3)(iii)-(iv)](https://www.ecfr.gov/current/title-20/section-404.1574))

### 3.2 Trial Work Period (TWP) — SSDI only

- During the TWP you may test work and still be considered disabled: up to **9 months of services** (not necessarily consecutive) **within a rolling 60-month period**. ([§404.1592(a),(e)(2)](https://www.ecfr.gov/current/title-20/section-404.1592))
- A month counts as a service month in **2026** if you earn more than **$1,210** (employee test), or in self-employment if you work more than 80 hours in the month or have net earnings over the same monthly amount. ([ssa.gov/oact/cola/twp.html](https://www.ssa.gov/oact/cola/twp.html); §404.1592(b))
- **No earnings limit** during TWP months — earnings do not stop benefits (they may affect SSI if you also get SSI). (ssa.gov/oact/cola/twp.html: "The trial work period does not apply to SSI benefits.")
- One TWP per period of entitlement to cash benefits. (§404.1592(c))
- Work during the TWP is not, by itself, a reason to stop benefits until 9 service months are performed; medical cessation can still occur if new evidence shows you are not disabled. (§404.1592(a),(e)(3))

### 3.3 Extended Period of Eligibility / reentitlement period — SSDI only

- SSA consumer materials call it the **Extended Period of Eligibility (EPE)**; the regulation calls it the **reentitlement period** ([§404.1592a](https://www.ecfr.gov/current/title-20/section-404.1592a)). It is **36 months** (15 months for pre-1988 entitlements) beginning with the first month after the TWP ends. (§404.1592a(b)(2))
- There is **no separate dollar threshold** for the EPE: the SGA amount applies ($1,690 non-blind / $2,830 blind in 2026). Working over SGA for the first time after the TWP = disability ceases; SSA then pays benefits for the **cessation month plus the two succeeding months**, whether or not you work in those two months. After that, no benefits for months over SGA. (§404.1592a(a)(1)-(2); cf. §404.316(d))
- If you stop doing SGA **within** the EPE, benefits **start again without a new application**. (§404.1592a(a)(2))
- After the EPE ends: the first month of SGA after that → termination (month of cessation + 2 succeeding benefit months). (§404.1592a(a)(3)(ii))
- **Termination month** for work cases: the third month following the earliest month you perform (or are determined able to perform) SGA; for people with a disabling impairment who completed a TWP, never earlier than the first month after the EPE ends. ([§404.325](https://www.ecfr.gov/current/title-20/section-404.325))
- **Expedited reinstatement (EXR):** if entitlement was terminated because of work, you can ask to be reinstated without a new application if you stop SGA **within 60 months** of the prior termination, the current impairment is the same as or related to the prior one, and you are disabled under the medical improvement review standard (MIRS). ([§404.1592b](https://www.ecfr.gov/current/title-20/section-404.1592b)) Up to **6 consecutive months of provisional cash benefits** (and Medicare) may be paid while SSA decides. ([§404.1592e(a)](https://www.ecfr.gov/current/title-20/section-404.1592e))

### 3.4 SSI work rules (contrast)

- SSI has **no TWP or EPE**. Work reduces the SSI payment through income counting (§416.1112; §416.1124) rather than triggering SGA-based cessation.
- **1619(a) special SSI cash benefits** let you keep receiving (reduced) SSI even when gross earnings exceed the SGA level. ([§416.261](https://www.ecfr.gov/current/title-20/section-416.261))
- **1619(b) special SSI eligibility status** preserves Medicaid after cash payments stop because of earnings, when the person meets the §416.265 conditions. ([§416.264](https://www.ecfr.gov/current/title-20/section-416.264))
- Eligibility can be **terminated after 12 consecutive months of benefit suspension** for any reason (including excess income), effective with the start of the 13th month. ([§416.1335](https://www.ecfr.gov/current/title-20/section-416.1335))

---

## 4. SSI non-medical eligibility: FBR, income, resources, payment timing

### 4.1 Who may get SSI — 20 CFR 416.202

Aged 65+, blind, or disabled; U.S. resident and citizen/national or qualifying noncitizen; **income within limits**; **resources within limits**; and you file an application. SSI applicants must also "appl[y] for any other program benefits or payments for which he or she may be eligible (for example, pensions or Social Security benefits)" ([Understanding SSI — SSI Eligibility (2026 Edition)](https://www.ssa.gov/ssi/text-eligibility-ussi.htm)).

### 4.2 Federal Benefit Rate and how the payment is computed (2026)

- FBR: **$994/month** individual; **$1,491/month** eligible couple; **$498** essential person. ([ssa.gov/oact/cola/SSI.html](https://www.ssa.gov/oact/cola/SSI.html))
- Payment = FBR − **countable income**; for a couple the payment is divided equally between the spouses. (same page; [§416.410](https://www.ecfr.gov/current/title-20/section-416.410), [§416.412](https://www.ecfr.gov/current/title-20/section-416.412))
- Some states add a supplement; SSA administers the supplement in some states and the state does in others. ([Understanding SSI — SSI Benefits](https://www.ssa.gov/ssi/text-benefits-ussi.htm))

### 4.3 Income counting (the non-medical heart of SSI)

- Definition: income is anything received in cash or in kind that can be used to meet needs for **food or shelter**; earned income (wages, self-employment, royalties, honoraria, sheltered workshop pay); unearned income (Social Security benefits, pensions, unemployment, interest, cash gifts, etc.); in-kind income; deemed income. ([Understanding SSI — SSI Income (2026 Edition)](https://www.ssa.gov/ssi/text-income-ussi.htm); definitions at [§416.1102](https://www.ecfr.gov/current/title-20/section-416.1102), [§416.1104](https://www.ecfr.gov/current/title-20/section-416.1104))
- **$20 general exclusion** — first $20 of unearned income in a month; if unearned income is under $20, the unused remainder reduces countable earned income. ([§416.1124(c)(12)](https://www.ecfr.gov/current/title-20/section-416.1124); §416.1112(c)(4))
- **$65 + one-half of the remainder** — earned income exclusion. ([§416.1112(c)(5),(7)](https://www.ecfr.gov/current/title-20/section-416.1112)) These two exclusions are statutory and are **not** indexed for inflation ($20 and $65 in 2026 — see SSA's own worked examples using them).
- Other exclusions include: IRWE for disabled recipients under 65 (§416.1112(c)(6)); blind work expenses (§416.1112(c)(8)); PASS (§416.1112(c)(9)); the **Student Earned Income Exclusion** for students under 22 — **$2,410/month / $9,730/year in 2026** (§416.1112(c)(3); 2026 COLA Fact Sheet).
- **ISM change:** effective 09/30/2024, **food is no longer counted in in-kind support and maintenance**; only shelter is. (SSA, Understanding SSI — SSI Income / Eligibility, 2026 Edition)
- Worked example (SSA's own, 2026 figures): $300 monthly Social Security benefit → −$20 = $280 countable → $994 − $280 = **$714** SSI. ([Understanding SSI — SSI Income](https://www.ssa.gov/ssi/text-income-ussi.htm))
- Worked example (SSA's own, 2026 figures): $317 gross wages → −$20 → −$65 = $232 → ÷2 = $116 countable → $994 − $116 = **$878** SSI. (same page)

### 4.4 Resources

- Countable resource limit: **$2,000 individual / $3,000 couple** (2026; unchanged — the regulation last raised the limits effective January 1, 1989). ([Understanding SSI — SSI Resources (2026 Edition)](https://www.ssa.gov/ssi/text-resources-ussi.htm); [§416.1205](https://www.ecfr.gov/current/title-20/section-416.1205); 2026 COLA Fact Sheet)
- Key exclusions (same SSA page): home you live in + its land; household goods/personal effects; life insurance ≤ $1,500 face; one vehicle regardless of value if used for transportation; burial spaces; burial funds ≤ $1,500 each; property used in a trade/business or job; PASS set-asides; up to $100,000 in an ABLE account; retroactive SSI/Social Security benefits for 9 months; grants/scholarships set aside for education (9 months); IDA savings; EITC payments (12 months); federal tax refunds (12 months); some trusts; certain clinical-trial compensation; and more.
- If resources exceed the limit at the start of a month, no SSI that month; selling excess resources generally makes you eligible "beginning the month after you sell." (same page)
- Deeming of income and resources applies from an ineligible spouse, parent(s), or sponsor (see [§416.1160](https://www.ecfr.gov/current/title-20/section-416.1160) ff. and [§416.1202](https://www.ecfr.gov/current/title-20/section-416.1202) — details not summarized here).

---

## 5. Concurrent claims (SSDI + SSI at the same time)

- Definition: "We use the term 'concurrent' to describe people who are eligible for disability benefits under both the SSDI and SSI programs." ([Red Book, Overview of our Disability Programs](https://www.ssa.gov/redbook/eng/overview-disability.htm))
- Mechanics: SSDI counts as **unearned income** for SSI. It reduces the SSI payment dollar-for-dollar after the $20 general exclusion: `SSI = FBR − (SSDI − $20)`. ([Understanding SSI — SSI Income (2026 Edition)](https://www.ssa.gov/ssi/text-income-ussi.htm); §416.1121/§416.1124)
- **Arithmetic illustration (2026 FBR, math checked 2026-09-15):**
  - SSDI $1,000/mo → countable $980 → SSI $994 − $980 = **$14/mo**.
  - SSDI $1,200/mo → countable $1,180 > $994 FBR → **$0 SSI** (SSI eligibility ends for months countable income exceeds the FBR).
  - Couple with $1,050 SSDI on one record → countable $1,030 → SSI $1,491 − $1,030 = **$461/mo** (before any deeming rules for an ineligible spouse).
- SSI requires the claimant to pursue other benefits they may be eligible for, including Social Security ([Understanding SSI — SSI Eligibility](https://www.ssa.gov/ssi/text-eligibility-ussi.htm)) — so applying for both is the standard posture for low-earnings-history claimants.
- **Concurrent CDR:** if a medical cessation is appealed in both programs, "the title II claim will be handled in accordance with title II regulations while the title XVI claim will be handled in accordance with the title XVI regulations." ([§404.1597a(a)](https://www.ecfr.gov/current/title-20/section-404.1597a); [§416.996(a)](https://www.ecfr.gov/current/title-20/section-416.996)) The two continuation-of-benefits elections are separate (see §7).

---

## 6. Continuing Disability Review (CDR): frequency, standard, medical improvement

### 6.1 When and how often a CDR happens

- CDR is a statutory periodic review of continued entitlement. ([§404.1594(a)](https://www.ecfr.gov/current/title-20/section-404.1594); [§416.994(a)](https://www.ecfr.gov/current/title-20/section-416.994))
- **Frequency** ([§404.1590(c)-(d)](https://www.ecfr.gov/current/title-20/section-404.1590); SSI mirror [§416.990(c)-(d)](https://www.ecfr.gov/current/title-20/section-416.990)):
  - **Medical Improvement Expected (MIE)** diary: review at **6 to 18 months** after the most recent decision.
  - **Medical Improvement Possible (MIP)**: review **at least once every 3 years**.
  - **Permanent impairment / Medical Improvement Not Expected (MINE)**: review **no less frequently than once every 7 years but no more frequently than once every 5 years** (this is the "7-year rule").
  - For SSI, nonpermanent cases are reviewed at least every 3 years unless SSA waives the requirement after consulting the State agency.
- A CDR can also be **triggered** by: finishing a TWP (SSDI), returning to work, "substantial earnings ... reported to your wage record," the beneficiary saying they recovered/returned to work, a VR agency report, or evidence raising a question. (§404.1590(b); §416.990(b))
- After you win at the ALJ/Appeals Council/federal court level, no CDR for at least **3 years** unless the case is on an MIE or vocational diary or a question is raised. (§404.1590(f))
- Special rules exist for Ticket to Work participants and for people who work (§§404.1590(h)-(i), 416.990(h)-(i)) — not summarized here.

### 6.2 The substantive standard: medical improvement review standard (MIRS)

- **Medical improvement** = "any decrease in the medical severity of your impairment(s) which was present at the time of the most recent favorable medical decision," based on improvement in **symptoms, signs, and/or laboratory findings**. ([§404.1594(b)(1)](https://www.ecfr.gov/current/title-20/section-404.1594); SSI adults: [§416.994(b)(1)(i)](https://www.ecfr.gov/current/title-20/section-416.994))
- If improvement exists but is **not related to ability to work** (no increase in functional capacity for basic work activities) and no exception applies, **benefits continue**. (§404.1594(b)(2))
- The evaluation steps (§404.1594(f)): (1) Are you doing SGA? If yes and TWP is complete → disability ends. (2) Does the impairment meet/equal a listing? → disability continues. (3) Has there been medical improvement? (4) If yes, is it related to ability to work? (5) If no improvement or unrelated, do any **exceptions** apply? (6) Is the impairment still severe? (7) Can you do past relevant work? (8) If not, can you do other work given age, education, and past work experience? If yes → disability ends; if no → continues.
- In most cases (limited exceptions), SSA must **also** show you are currently able to engage in SGA before ending benefits. (§404.1594(a); §416.994(b))
- **Exceptions** (SSA may end benefits even without medical improvement): first group includes advances in medical/vocational therapy or technology, failure to cooperate, and **currently engaging in SGA** — §404.1594(d)(1), (d)(2), (d)(5); second group at §404.1594(e). If a first-group exception applies, SSA must still show current ability to do SGA. (§404.1594(d))
- **The month disability ends** is determined under §404.1594(g) (for SSI, §416.994(b)(6) and §416.986 for blindness).
- **Work-triggered cessations** follow the SGA/TWP/EPE rules in §3, not the medical-improvement analysis: SSA must "find disability to have ended" if you are engaging in SGA (with any applicable TWP completed) (§404.1594(f)(1)); earnings after TWP are evaluated under the work rules in §404.1590(b)(4)-(5).

---

## 7. What happens when benefits stop

### 7.1 SSDI (title II) — cash benefits

- **Medical cessation:** entitlement ends "the second month after the month in which your disability ends" ([§404.316(b)(3)](https://www.ecfr.gov/current/title-20/section-404.316)) — i.e., the cessation month plus 2 more months of payment.
- **VR protection:** benefits (and dependents') can continue past the medical cessation if you were already participating in an appropriate VR/employment/support program and SSA determines completion/continuation will increase the likelihood you won't return to the rolls; benefits generally stop the month you complete or stop participating. (§404.316(c); [§404.1597(a)](https://www.ecfr.gov/current/title-20/section-404.1597))
- **Advance notice:** except in listed situations, SSA gives advance notice with a summary of the information and **10 days** (extendable on request) to respond before ceasing. (§404.1595(b)-(d))
- **Suspension before a determination** is possible when the evidence clearly shows you are not disabled and waiting would overpay you (e.g., post-TWP work more than 2 months ago); 12 consecutive months of suspension for failure to provide information → termination in month 13. ([§404.1596](https://www.ecfr.gov/current/title-20/section-404.1596))
- **Continuation pending appeal:** you may elect continued cash benefits **and/or Medicare** pending reconsideration and/or an ALJ hearing. Request reconsideration + continuation **within 10 days of receiving** the cessation notice (good-cause rules under §404.911 apply to late requests); then request a hearing + continuation within **10 days of receiving** the reconsideration notice. Continued benefits stop effective the earlier of (i) the month before the month of an adverse ALJ decision (or Appeals Council final action on remand) or (ii) the month before the month no timely appeal is pending. Work/earnings or workers' comp can stop or adjust continued benefits. ([§404.1597a](https://www.ecfr.gov/current/title-20/section-404.1597a))
- **Work termination:** see §3.3 — EPE termination/grace months, §404.325 termination month, EXR within 60 months with up to 6 months provisional benefits.

### 7.2 SSI (title XVI) — payments

- **Medical cessation:** "The last month for which we can pay you benefits based on disability or blindness is the **second month after the month in which your disability or blindness ends**," and you must still meet income/resource/other requirements for those months. ([§416.1331(a)](https://www.ecfr.gov/current/title-20/section-416.1331))
- **Advance written notice** of intent to suspend/reduce/terminate is required in nearly all cases. ([§416.1336(a)](https://www.ecfr.gov/current/title-20/section-416.1336))
- **Continuation pending appeal (all adverse actions):** if the appeal is filed **within 10 days after receipt** of the notice, payment continues or is reinstated at the previously established level until the initial appeal decision (60 days total to request appeal; good cause for late requests; receipt presumed 5 days after the notice date). (§416.1336(b))
- **Continuation after a medical cessation:** continued benefits pending reconsideration and/or an ALJ hearing; separate election required at each level; request within **10 days after receipt** of the initial cessation notice (reconsideration level) and again within 10 days after receipt of the reconsideration notice (ALJ level). Continued benefits stop effective the earlier of the month before an adverse ALJ decision or the month before no timely appeal is pending. (§[416.996](https://www.ecfr.gov/current/title-20/section-416.996))
- **VR protection:** same structure as title II — continuation if already participating in an appropriate VR/employment/support program, ending the month you complete or stop. ([§416.1338](https://www.ecfr.gov/current/title-20/section-416.1338))
- **Excess income, not medical:** payment simply drops to $0 while countable income exceeds the FBR; benefits can be revived when income falls; but **12 consecutive months of suspension → termination** effective month 13 (§416.1335).
- Overpayments and repayment are a separate topic (not in this brief).

---

## 8. Usage rules for this section

1. Always attach the **year** and the source URL to any amount ($1,690, $994, $1,210, $1,890, $2,410, etc.). If the user asks about a year other than 2026, say the figure must be re-verified against that year's COLA fact sheet.
2. Never mix programs: SSDI thresholds (work credits, SGA/TWP/EPE) do not apply to SSI, and SSI thresholds (FBR, $2,000/$3,000 resources) do not apply to SSDI.
3. "Extended Period of Eligibility" and "reentitlement period" are the same thing (§404.1592a); use SSA's consumer term but cite the regulation.
4. The TWP has **no earnings cap**; the EPE has **no separate dollar figure** — the SGA amount ($1,690/$2,830 in 2026) is the operative number.
5. CDR questions: lead with the MIRS standard (medical improvement related to ability to work) and the benefit-continuation rights (10-day elections), because these are the two things beneficiaries most often miss.
6. Distinguish "disability ended" (medical cessation) from "benefits not payable for months over SGA" (work) and from "income too high" (SSI). Each has different restart mechanics.

---

## 9. Sources (all accessed 2026-09-15)

**SSA web pages**
- SGA amounts: https://www.ssa.gov/oact/cola/sga.html
- TWP trigger amounts: https://www.ssa.gov/oact/cola/twp.html
- Quarter of coverage: https://www.ssa.gov/oact/cola/QC.html
- SSI federal payment amounts: https://www.ssa.gov/oact/cola/SSI.html
- 2026 COLA Fact Sheet: https://www.ssa.gov/news/en/cola/factsheets/2026.html
- Red Book, What's New in 2026: https://www.ssa.gov/redbook/newfor2026.htm
- Red Book, Overview of our Disability Programs: https://www.ssa.gov/redbook/eng/overview-disability.htm
- Understanding SSI — Income (2026 Ed.): https://www.ssa.gov/ssi/text-income-ussi.htm
- Understanding SSI — Eligibility Requirements (2026 Ed.): https://www.ssa.gov/ssi/text-eligibility-ussi.htm
- Understanding SSI — Resources (2026 Ed.): https://www.ssa.gov/ssi/text-resources-ussi.htm
- Understanding SSI — Benefits (2026 Ed.): https://www.ssa.gov/ssi/text-benefits-ussi.htm
- SSA OACT Actuarial Note 122 (recency-of-work test summary): https://www.ssa.gov/oact/NOTES/as122/as122_Body.html

**POMS**
- DI 25501.320 (DLI and EOD), TN 24 (05-20), effective 08/12/2015: https://secure.ssa.gov/poms.NSF/lnx/0425501320

**Regulations (20 CFR, eCFR edition of 2026-01-01; retrieved via eCFR versioner API)**
- 404.110, 404.130, 404.131, 404.132 (insured status); 404.315, 404.316 (entitlement, waiting period, when benefits end); 404.1571–404.1576 (SGA/work); 404.1590 (CDR frequency); 404.1592, 404.1592a, 404.1592b, 404.1592e (TWP, EPE, EXR, provisional benefits); 404.1594 (CDR/MIRS); 404.1595, 404.1596, 404.1597, 404.1597a (post-cessation, notice, suspension, continued benefits pending appeal); 404.325 (termination month).
- 416.202, 416.410, 416.412, 416.501 (eligibility, payment amount/timing); 416.974 (SGA for SSI initial claims); 416.990, 416.994, 416.996 (SSI CDR, continued benefits); 416.1102, 416.1104, 416.1111, 416.1112, 416.1124 (income counting/exclusions); 416.1201, 416.1205 (resources); 416.261, 416.264 (1619(a)/(b)); 416.1331, 416.1335, 416.1336, 416.1338 (termination, suspension, notice, VR continuation).

## 10. Unverified / to verify before relying on

- **2027 figures** — not yet published as of 2026-09-15. The next COLA/figure announcement is typically in October; re-run the OACT pages then and update §0.
- **Plain-language credits-by-age chart** (e.g., "if you're under 24, 6 credits in 3 years") — not located in a current SSA consumer page; the regulatory equivalents in §404.130(b)-(e) (quoted above) are verified and should be used instead.
- **DLI computation details** — POMS RS 00301.101–00301.800 referenced by DI 25501.320 were not fetched; only DI 25501.320 itself is verified here.
- **1619(b) 2026 state threshold table** ("Medicaid While Working State Threshold Amounts," cited by Red Book, What's New in 2026) — table page not fetched; amounts are state-specific.
- **State SSI supplement amounts** — vary by state and were not collected; verify per state (SSA lists which states administer supplements: https://www.ssa.gov/ssi/text-benefits-ussi.htm).
- **POMS GN 01010.245 (concurrent claims processing)** — cited by search results, not fetched; do not quote.
- **Deeming rules** (§§416.1160–416.1169, 416.1202–416.1204a) — scoped out of this brief; fetch before advising on spousal/parental deeming.
