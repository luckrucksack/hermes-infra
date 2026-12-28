# SSDI / SSI Appeals — Process, Deadlines, Forms, Representation (cited brief)

**Purpose.** Knowledge-base section for the `ssdi` advocacy bot. Every rule below carries a citation and the operative sentence quoted verbatim. If a question is not covered here by a cited source, the bot should say so rather than answer from memory — never state a deadline, form number, or dollar amount that is not in this file or otherwise cited.

**As-of / retrieval dates.** All SSA.gov pages and POMS pages retrieved **2026-09-15**. Regulation text was pulled from the eCFR versioner API for the eCFR issue date **2026-09-14** (current version on that date). Dollar figures carry their own effective dates. Local copies of every regulation section quoted below are saved under `research/sources/ecfr-<section>.txt`.

**Citation key.** `[n]` = numbered Sources list at the bottom. Regulation cites are by CFR section; the eCFR subpart URLs and API call are in the Sources list.

---

## 0. Quick-reference card

### 0.1 The deadlines that matter

| Action | Deadline | Clock starts | Authority |
|---|---|---|---|
| Request reconsideration of an initial determination | **60 days** | "date you receive notice" (= presumed 5 days after the date on the notice) | 20 CFR 404.909(a)(1), 416.1409(a) `[21][23]` |
| Request hearing before an ALJ | **60 days** | receipt of the reconsideration determination (presumed +5 days) | 20 CFR 404.933(b)(1), 416.1433(b) `[21][23]` |
| Submit written evidence to the ALJ | **no later than 5 business days before the scheduled hearing** | — | 20 CFR 404.935(a), 416.1435(a) `[21][23]` |
| Request Appeals Council (AC) review | **60 days** | receipt of hearing decision or dismissal (presumed +5 days) | 20 CFR 404.968(a)(1), 416.1468(a) `[21][23]` |
| AC own-motion review window (not yours to file) | **60 days after the decision/dismissal** | date of decision | 20 CFR 404.969(a), 416.1469(a) `[21][23]` |
| File civil action in Federal district court | **60 days** | receipt of notice of the AC's action (presumed +5 days) | 20 CFR 404.981, 416.1481; 42 U.S.C. 405(g) `[21][23][20]` |
| Request continuation of benefits after a **medical cessation** (Title II / SSI) | **10 days** (plus 5 mail days per POMS) | receipt of the cessation notice | 20 CFR 404.1597a(f)(1),(g)(1); 416.996(c)(1),(d)(1); POMS GN 03101.020 `[21][23][18]` |
| Representative: fee request for direct payment | **60 days** after SSA mails the favorable notice (then a 20-day follow-up window) | mailing date | 20 CFR 404.1730(c)(1),(2)(i), 416.1530(c)(1),(2)(i) `[21][23]` |
| Either party: request review of a fee determination | **30 days** | date of the fee-determination notice | 20 CFR 404.1720(d)(1), 416.1520(d)(1) `[21][23]` |
| Reopening: any reason / good cause / fraud | **12 months / 4 years / anytime** | date of notice of initial determination | 20 CFR 404.988(a),(b),(c)(1) `[21]` |
| Hearing notice must be mailed at least | **75 days** before the hearing (amended/supplemental notice: 20 days) | — | 20 CFR 404.938(a),(d), 416.1438(a),(d) `[21][23]` |

### 0.2 The forms that matter

| Form | Exact SSA title | Used for |
|---|---|---|
| SSA-561 | "Request for Reconsideration" | Level 1 appeal `[8][12]` |
| SSA-3441-BK | "Disability Report – Appeal" | Required with disability-medical appeals (recon or hearing) `[9][12]` |
| SSA-827 | "Authorization to Disclose Information to the Social Security Administration" | Required (medical cases) to let SSA obtain records `[13][12]` |
| HA-501 (HA-501-U5) | "Request for Hearing by Administrative Law Judge" | Level 2 appeal `[6][12]` |
| HA-520 | "Request for Review of Hearing Decision/Order" | Level 3 appeal (AC) `[7][12]` |
| SSA-1696 | "Claimant's Appointment of Representative" | Appoint a representative (e1696 online or paper) `[10][12]` |
| SSA-1696-SUP1 | "Claimant's Revocation of the Appointment of a Representative" | Fire a representative `[12]` |
| SSA-1696-SUP2 | "Representative's Withdrawal of Acceptance of Appointment" | Rep quits `[12]` |
| SSA-1699 | "Registration for Appointed Representative Services and Direct Payment" | Rep registration with SSA `[12][15]` |
| SSA-1560 | "Petition For Authorization To Charge And Collect A Fee For Services Before The Social Security Administration" | Fee petition process `[11][12]` |
| SSA-795 | "Statement of Claimant or Other Persons" | Optional written statement `[12]` |

### 0.3 The money (with effective dates)

| Item | Amount | Effective | Authority |
|---|---|---|---|
| Fee cap under the **fee agreement** process | **$9,200** | favorable decisions on/after **2024-11-30** | 89 FR 40523; SSA Fee Agreements page; POMS GN 03920.006 `[14][16]` |
| Direct-payment fee limits | lesser of **25% of past-due benefits** or the fee SSA sets | current | 20 CFR 404.1730(b)(1)(iii)–(iv) `[21]`; SSI version: 416.1530(b)(1)(iii)–(v) `[23]` |
| Court-stage attorney fee limit | **not in excess of 25%** of past-due benefits | current | 20 CFR 404.1728(b), 416.1528(b) `[21][23]` |
| SSA "user fee"/assessment on direct fee payment | lesser of **6.3%** of the fee or a flat cap; flat cap **$123.00** | $123.00 effective **2025-12-01** | 20 CFR 404.1730(d), 416.1530(d) `[21][23]`; POMS GN 03920.019 `[19]` |

---

## 1. The appeal ladder

SSA's own summary of the ladder:

> "You have four opportunities to appeal our decision … You may not have to go through all the appeal levels." — SSA, "Appeal a decision we made" `[1]`

The regulation gives five ordered steps plus an expedited route:

> "The administrative review process consists of several steps, which usually must be requested within certain time periods and in the following order: (1) Initial determination… (2) Reconsideration… (3) Hearing before an administrative law judge… (4) Appeals Council review… (5) Federal court review… (6) Expedited appeals process." — 20 CFR 404.900(a) `[21]` (identical ladder for SSI at 20 CFR 416.1400(a) `[23]`)

**What happens if you miss a step:**

> "If you are dissatisfied with our decision in the review process, but do not take the next step within the stated time period, you will lose your right to further administrative review and your right to judicial review, unless you can show us that there was good cause for your failure to make a timely request for review." — 20 CFR 404.900(b) `[21]`

---

## 2. Step 1 — Reconsideration (initial determination review)

**Who reviews it.** Disability (medical) reconsiderations are done by the state Disability Determination Services; non-medical by an SSA employee:

> "An examiner from a Disability Determination Services (DDS) office in your state will review your request and original application." — SSA, Request reconsideration `[2]`

**Deadline (60 days):**

> "(1) Within 60 days after the date you receive notice of the initial determination (or within the extended time period if we extend the time as provided in paragraph (b) of this section);" — 20 CFR 404.909(a) `[21]`
> "We shall reconsider an initial determination if you or any other party to the reconsideration files a written request at one of our offices within 60 days after the date you receive notice of the initial determination (or within the extended time period if we extend the time as provided in paragraph (b) of this section)." — 20 CFR 416.1409(a) (SSI) `[23]`

SSA's plain-language version: "Once you receive a decision, submit a request for a disability or non-medical reconsideration within 60 days." `[2]`

**What to file.** Online at the SSA appeal pages, or by mail:

> "If you do not wish to appeal online, you should submit: Form SSA-561, Request for Reconsideration; [if] requesting reconsideration of a medical decision, also submit Form SSA-827, Authorization to Disclose Information…" — SSA Form SSA-561 page `[8]`
> "you should submit: Form SSA-3441, Disability Report - Appeal; Form SSA-827, Authorization to Disclose Information…; AND One of these two forms… Form SSA-561, Request for Reconsideration… OR Form HA-501…" — SSA Form SSA-3441 page `[9]`

**Extension if late:** written request giving reasons; extended if good cause (20 CFR 404.909(b), 416.1409(b); standards at 404.911/416.1411). `[21][23]`

**Special case — SSI medical cessation appeals at reconsideration** get a "disability hearing":
> "We will provide you with an opportunity for a disability hearing if: (1) You have been receiving supplemental security income benefits based on a medical impairment that renders you blind or disabled; (2) We have made an initial or revised determination based on medical factors that you are not blind or disabled because your impairment: (i) Has ceased; (ii) Did not exist; or (iii) Is no longer disabling; and (3) You make a timely request for reconsideration of the initial or revised determination." — 20 CFR 416.1414(a) `[23]` (Title II parallel: 20 CFR 404.914–404.918 exist as "Disability hearing" sections, per the eCFR table of contents `[21]`; not independently quoted here.)

---

## 3. Step 2 — Hearing before an Administrative Law Judge (ALJ)

**What it is.** The ALJ "will issue a decision based on the preponderance of the evidence in the hearing record"; appearance may be by audio, agency video, online video, or in person:

> "We will schedule you to appear by audio, agency video, online video, or in person… You may submit new evidence (subject to the provisions of § 416.1435), examine the evidence used in making the determination or decision under review, and present and question witnesses." — 20 CFR 416.1429 `[23]` (Title II mirror at 20 CFR 404.929 `[21]`; both as amended by 89 FR 68360/68362, Aug. 26, 2024)

**Deadline (60 days):**

> "(1) Within 60 days after the date you receive notice of the previous determination or decision (or within the extended time period if we extend the time as provided in paragraph (c) of this section);" — 20 CFR 404.933(b)(1) `[21]`; SSI: "The request must be filed at one of our offices within 60 days after the date you receive notice of the previous determination or decision…" — 20 CFR 416.1433(b) `[23]`

SSA plain language: "Once you get a reconsideration decision, submit a request for a disability or non-medical hearing within 60 days." `[3]`

**What to file.** Online, or mail/upload. On the form page:

> "You must appeal within 60 days from the date you got the reconsideration decision. We assume you got the reconsideration decision within 5 days of the date shown on that notice unless you can show us you did not get it within the 5-day period." — SSA Form HA-501 page `[6]`
> "If you are requesting a hearing on the denial of a claim for disability benefits, you must complete and sign additional forms. These forms are: SSA-3441, Disability Report - Appeal, and SSA-827, Authorization to Disclose Information to SSA. You may also need to complete a form SSA-1696, Appointment of Representative, if you are appointing a representative. Your representative should also sign the SSA-1696 before you send it to us." — SSA Form HA-501 page `[6]`

A hearing can also be requested "by filing a written request" (a letter suffices) with the content items listed in 404.933(a)/416.1433(a). `[21][23][6]`

**The 5-business-day evidence rule (critical):**

> "Each party must make every effort to ensure that the administrative law judge receives all of the evidence and must inform us about or submit any written evidence, as required in § 404.1512, no later than 5 business days before the date of the scheduled hearing. If you do not comply with this requirement, the administrative law judge may decline to consider or obtain the evidence, unless the circumstances described in paragraph (b) of this section apply." — 20 CFR 404.935(a) `[21]` (SSI: 20 CFR 416.1435(a) `[23]`)

Late evidence is still accepted if not yet decided and the miss was caused by: (1) SSA misleading you; (2) a physical, mental, educational, or linguistic limitation; or (3) some other unusual, unexpected, or unavoidable circumstance beyond your control (examples: serious illness, death/serious illness in immediate family, destroyed records, or records actively sought but received less than 5 business days before the hearing). — 20 CFR 404.935(b) `[21]`

**Hearing logistics deadlines:**
> "We will mail or serve the notice at least 75 days before the date of the hearing."; "If we need to send you an amended notice of hearing, we will mail or serve the notice at least 20 days before the date of the hearing." — 20 CFR 404.938(a),(d) `[21]`; SSI: 20 CFR 416.1438(a),(d) `[23]`

**Effect of the ALJ decision:**
> "The decision of the administrative law judge is binding on all parties to the hearing unless— (a) You or another party request a review of the decision by the Appeals Council within the stated time period…" — 20 CFR 404.955 `[21]`

---

## 4. Step 3 — Appeals Council (AC) review

**What it is:**
> "If you or any other party is dissatisfied with the hearing decision or with the dismissal of a hearing request, you may request that the Appeals Council review that action. The Appeals Council may deny or dismiss the request for review, or it may grant the request and either issue a decision or remand the case to an administrative law judge." — 20 CFR 404.967 `[21]` (SSI: identical at 20 CFR 416.1467 `[23]`)

**Deadline (60 days):**
> "(1) Within 60 days after the date you receive notice of the hearing decision or dismissal (or within the extended time period if we extend the time as provided in paragraph (b) of this section);" — 20 CFR 404.968(a) `[21]`
> "You may file your request at one of our offices within 60 days after the date you receive notice of the hearing decision or dismissal (or within the extended time period if we extend the time as provided in paragraph (b) of this section)." — 20 CFR 416.1468(a) `[23]`

SSA plain language: "Once you get a decision from your hearing, submit a request for a review within 60 days." `[4]`

**What to file / where:**
> "The preferred method for appealing the ALJ's decision or order is by using the SSA secure online process AC iAppeal Online. You may also use the form below, write a letter or fax. … Please send your request to: Social Security Administration Office of Appellate Operations 6401 Security Blvd Baltimore, MD 21235-6401. Or, Fax to: 1-833-509-0817" — SSA Form HA-520 page `[7]`
> "You must file your appeal within 60 days after the date you got the hearing decision or order. We assume that you got the hearing decision or order within 5 days after the date shown on the notice unless you can show us you did not get it within the 5-day period." — SSA Form HA-520 page `[7]`

**When the AC will review (grounds) — 20 CFR 404.970(a):** abuse of discretion; error of law; findings not supported by substantial evidence; a broad policy/procedural issue affecting the public interest; or new, material evidence that relates to the period on or before the date of the hearing decision with a reasonable probability of changing the outcome. `[21]`

**Evidence sent to the AC (strict):**
> "The Appeals Council will only consider additional evidence under paragraph (a)(5) of this section if you show good cause for not informing us about or submitting the evidence as described in § 404.935 because: (1) Our action misled you; (2) You had a physical, mental, educational, or linguistic limitation(s)…; or (3) Some other unusual, unexpected, or unavoidable circumstance beyond your control…" — 20 CFR 404.970(b) `[21]` (SSI parallel: 20 CFR 416.1470 `[23]`)

**AC can also review on its own motion:**
> "Anytime within 60 days after the date of a decision or dismissal that is subject to review under this section, the Appeals Council may decide on its own motion to review the action that was taken in your case." — 20 CFR 404.969(a) `[21]`; SSI: 20 CFR 416.1469(a) `[23]`

**Effect:** the AC decision, or the ALJ decision if review is denied, is binding unless a civil action is filed (or the decision revised); the court action is due "within 60 days after the date you receive notice of the Appeals Council's action." — 20 CFR 404.981 `[21]`; SSI: 20 CFR 416.1481 `[23]`

---

## 5. Step 4 — Federal court

**Deadline (60 days), statute:**
> "Any individual, after any final decision of the Commissioner of Social Security made after a hearing to which he was a party, irrespective of the amount in controversy, may obtain a review of such decision by a civil action commenced within sixty days after the mailing to him of notice of such decision or within such further time as the Commissioner of Social Security may allow." — 42 U.S.C. 405(g) `[20]`

**Deadline, SSA / regulation view:**
> "You may file an action in a Federal district court within 60 days after the date you receive notice of the Appeals Council's action." — 20 CFR 404.981 `[21]`; SSI: 20 CFR 416.1481 `[23]`
> "If you don't agree with our Appeals Council decision, you have 60 days to file a civil suit. … This is your last opportunity to appeal our decision." — SSA, File review by federal district court `[5]`

**Extension for good cause** by written request to the AC (or, for an expedited-appeals agreement, to an SSA office): "If you show that you had good cause for missing the deadline, the time period will be extended." — 20 CFR 404.982 `[21]`; SSI: 20 CFR 416.1482 `[23]`

Note on 405(g) wording: the sixty days runs from the **mailing** of the notice, with the Commissioner able to allow further time — SSA's regulations and pages express it as 60 days from receipt (presumed receipt = date on notice + 5 days). `[20][21][5]`

---

## 6. Deadline mechanics (applies to every 60-day step)

**The 5-day mailing presumption:**
> "Date you receive notice means 5 days after the date on the notice, unless you show us that you did not receive it within the 5-day period." — 20 CFR 404.901 `[21]`; SSI: identical at 20 CFR 416.1401 `[23]`

**The clock starts the day after receipt (POMS):**
> "The appeal period is generally 60 days. … The 60 days start the day after the individual receives the notice of the determination or decision. We presume the date the claimant or representative receives the notice is 5 days after the date on the notice, unless the claimant or representative can show us that they did not receive it within the 5 days." — POMS GN 03101.010 `[17]`

**Weekend/holiday rule (POMS):**
> "If the period for requesting the next appellate step ends on a Saturday, Sunday, legal holiday, or any other day (all or part of which is a non-workday for Federal employees by statute or Executive Order), we extend the period to include the next full workday." — POMS GN 03101.010 `[17]`

**Postmark (mail-filing) rule — verified 2026-09-15 (policy, not regulation):**
> "Use the stamp cancellation or 'postmark' date on the envelope for a mailed appeal if the receipt date would result in the loss or lessening of the claimant's rights or benefits. If the postmark is unreadable or there is no postmark, we consider the appeal timely filed if we receive it by the 70th day after the date on the notice of the determination or decision." — POMS GN 03102.100 §C.6 `[26]` (reconsideration, Title II; SSI: "we may accept the U.S. Postal Service stamp cancellation or 'postmark' date…" — SI 04020.020 §B.1 `[27]`)

The hearing and Appeals Council levels state the same rule — HALLEX HA 01205.040 §D `[28]` (request for hearing) and HA 01310.001 §D `[29]` (request for AC review) — and add that other evidence of when the claimant mailed the request will also be considered. Scope: USPS postmark specifically; the 70-day fallback equals 5 (presumed delivery to claimant) + 60 (appeal period) + 5 (mail back). A fallback for late-discovered mail, never a filing strategy.

**Late requests should always be accepted for consideration:**
> "Always allow the claimant to file an appeal request even if it is not timely." — POMS GN 03101.010 `[17]`

**Good-cause standard (same text in both programs):**
> "In determining whether you have shown that you had good cause for missing a deadline to request review we consider— (1) What circumstances kept you from making the request on time; (2) Whether our action misled you; (3) Whether you did not understand the requirements of the Act resulting from amendments to the Act, other legislation, or court decisions; and (4) Whether you had any physical, mental, educational, or linguistic limitations (including any lack of facility with the English language) which prevented you from filing a timely request or from understanding or knowing about the need to file a timely request for review." — 20 CFR 404.911(a) `[21]`; SSI identical at 20 CFR 416.1411(a) `[23]`

Examples where good cause may exist (non-exhaustive): serious illness preventing contact with SSA; death or serious illness in the immediate family; destruction of important records; difficulty finding necessary information; asking SSA for an explanation and filing within 60 days (recon/hearing) or 30 days (AC/civil suit) of it; SSA giving incorrect or incomplete information about how/when to appeal; **not receiving the notice at all**; sending the request in good faith to another government agency in time; and "unusual or unavoidable circumstances." — 20 CFR 404.911(b) `[21]`; SSI: 416.1411(b) `[23]`

Each specific step has its own extension clause keyed to this standard: reconsideration 404.909(b); hearing 404.933(c); AC 404.968(b); court 404.982 (SSI parallels 416.1409(b), 416.1433(c), 416.1468(b), 416.1482). `[21][23]`

---

## 7. Continuation of benefits while appealing a medical cessation (the 10-day election)

If SSA says your disability has "ceased," you can keep benefits flowing during the appeal **only if you ask within 10 days**:

> "If you want to receive continued benefits pending the outcome of your request for reconsideration, you must request reconsideration and continuation of benefits no later than 10 days after the date you receive the notice of our initial determination that your physical or mental impairment(s) has ceased, has never existed, or is no longer disabling." — 20 CFR 404.1597a(f)(1) `[21]`; SSI: 20 CFR 416.996(c)(1) `[23]`

Same 10-day rule applies at the next stage:
> "To receive continued benefits pending an administrative law judge's decision on our reconsideration determination, you must request a hearing and continuation of benefits no later than 10 days after the date you receive the notice of our reconsideration determination…" — 20 CFR 404.1597a(g)(1) `[21]`; SSI: 20 CFR 416.996(d)(1) `[23]`

If you miss the 10 days, continued benefits may still be paid if good cause is shown (404.911 / 416.1411 standards). — 404.1597a(f)(2),(g)(3) `[21]`

**Note the difference between the two clocks:** the **appeal itself** is due in 60 days (by itself, you keep the right to appeal); the **10-day** election controls whether benefits continue *during* the appeal. POMS describes the continuation window as "10-day (plus five mail days)":

> "…after the 10-day (plus five mail days) time limit to request statutory benefit continuation (SBC) or receive Goldberg Kelly (GK) payment continuation…" — POMS GN 03101.020 `[18]`

Continued payments stop with the earlier of (for Title II) the month before the month of an ALJ decision finding the impairment ceased, or the month before no timely appeal is pending — 20 CFR 404.1597a(b)(3) `[21]`; SSI parallel 416.996(a)(2) `[23]`.

---

## 8. Forms catalog — exact numbers and titles

All exact titles below are from SSA's own Forms index:

> "HA-501-U5 Request for Hearing by Administrative Law Judge; HA-520 Request for Review of Hearing Decision/Order; SSA-561 Request for Reconsideration; SSA-795 Statement of Claimant or Other Persons; SSA-827 Authorization to Disclose Information to the Social Security Administration; SSA-1560 Petition For Authorization To Charge And Collect A Fee For Services Before The Social Security Administration; SSA-1696 Claimant's Appointment of Representative; SSA-1696-SUP1 Claimant's Revocation of the Appointment of a Representative; SSA-1696-SUP2 Representative's Withdrawal of Acceptance of Appointment; SSA-1699 Registration for Appointed Representative Services and Direct Payment; SSA-3441-BK Disability Report - Appeal." — SSA, Forms index `[12]`

Notes:
- **HA-501 vs HA-501-U5:** SSA's forms index lists "HA-501-U5"; the form's own page is titled "Form HA-501 | Request For Hearing By Administrative Law Judge" `[6][12]`. Either label refers to the same hearing request.
- **SSA-827 purpose:** "SSA and its affiliated State disability determination services use Form SSA-827, 'Authorization to Disclose Information to the Social Security Administration (SSA)' to obtain medical and other information needed to determine whether or not a claimant is disabled." `[13]`
- **SSA-1696 options:** "You can sign and submit a written statement appointing the person, or use our standard form SSA-1696, Appointment of Representative. You can use our electronic version of the form by asking your representative to start an online submission where you both can complete your appointment electronically…" `[10]`
- **Do not cite "SSA-1695."** It did not appear in the SSA forms index when checked (2026-09-15); the current registration/direct-payment form is **SSA-1699** `[12]`.

---

## 9. Filing channels

- **Reconsideration & hearing:** appeal online via SSA's appeal pages (disability medical appeals can be filed online; "Other ways" allow upload after signing in); `[2][3]`
- **Appeals Council:** "The preferred method for appealing the ALJ's decision or order is by using the SSA secure online process AC iAppeal Online." Mail: Office of Appellate Operations, 6401 Security Blvd, Baltimore, MD 21235-6401; fax 1-833-509-0817. `[7]`
- **By letter:** all steps accept "a written request" (a letter, not only the form): 404.909(a), 404.933(a), 404.968(a) `[21]`
- **Telephone for help/questions:** 1-800-772-1213 (TTY 1-800-325-0778). `[6][7][8]`

---

## 10. Representation — who, and how

**Who may represent you:**
> "(a) You may appoint as your representative in dealings with us, any attorney in good standing who— (1) Has the right to practice law before a court of a State, Territory, District, or island possession of the United States… (b) You may appoint any person who is not an attorney to be your representative in dealings with us if the person— (1) Is capable of giving valuable help to you in connection with your claim; (2) Is not disqualified or suspended…; (3) Is not prohibited by any law…; and (4) Is generally known to have a good character and reputation. (c) Your representative(s) must be registered with us in the manner we prescribe." — 20 CFR 404.1705 `[21]`; SSI: 20 CFR 416.1505 `[23]`

**How appointment works (the appointment form is required):**
> "We will recognize a person as your representative if: (a) You and your representative complete and sign our prescribed appointment form; and (b) You or your representative file our prescribed appointment form in the manner we designate." — 20 CFR 404.1707 `[21]`; SSI: 20 CFR 416.1507 `[23]`

The prescribed form is **SSA-1696**; a plain written statement also works (SSA-1696 page `[10]`, quoted in §8). The representative "should also sign the SSA-1696 before you send it to us" — SSA Form HA-501 page `[6]`.

**Representative registration:** "You must register to be an appointed representative with SSA before you can be selected to assist a claimant." — SSA Representing Claimants page `[15]`; registration form **SSA-1699** `[12][15]`. Representatives are subject to SSA's rules of conduct and standards of responsibility (20 CFR 404.1740 / 416.1540, per eCFR) and can be suspended or disqualified (404.1745/416.1545 sections) `[21][23]`.

**Finding a representative:** your local office can provide legal referral services and non-profits; SSA points to usa.gov/legal-aid and the publication "Your Right to Representation" (EN-05-10075). `[10][25]`

---

## 11. Fees — the rules a claimant must know

**No fee without SSA authorization:**
> "Subject to paragraph (e) of this section, a representative must not charge or receive any fee unless we have authorized it, and a representative must not charge or receive any fee that is more than the amount we authorize." — 20 CFR 404.1720(b)(3) `[21]`; SSI: 20 CFR 416.1520(b)(3) `[23]`
> "A representative cannot charge or collect a fee from you unless we authorize it first." — SSA Form SSA-1696 page `[10]`

**Two mutually exclusive fee approval processes:**
> "To charge and collect a fee for services, the representative must use one of two mutually exclusive fee approval processes: The fee agreement process; or The fee petition process." — SSA Form SSA-1560 page `[11]`

### 11.1 Fee agreement process (the common route; the $9,200 cap lives here)

> "A fee agreement is a written statement, signed by the claimant and the claimant's appointed representative(s) who expect to charge and collect a fee for services before us… detailing the fee arrangement between the parties. The fee agreement must be submitted before the date of the first favorable determination or decision…" — SSA, Fee Agreements page `[14]`

Conditions for approval include:
> "The fee specified in the agreement does not exceed the lesser of 25 percent of the past-due benefits or such higher amount set by the Commissioner of Social security [sic] based on the maximum dollar amount in effect as of the date of the favorable decision." — SSA, Fee Agreements page `[14]` (SSA's page prints "security" lowercase)

**Current cap:**
> "In a Federal Register Notice published May 10, 2024 (89 FR 40523) SSA announced an increased maximum dollar amount that may be authorized under the fee agreement process. The new maximum amount is $9,200 effective November 30, 2024." … "The current maximum fee amount allowed is $9,200 when a favorable decision is issued on or after November 30, 2024." — SSA, Fee Agreements page `[14]`

POMS corroborates with the full history `[16]`: $4,000 (7/1/1991–1/31/2002, Pub. L. 101-508 §5106); $5,300 (2/1/2002–6/21/2009, 67 FR 2477-01); $6,000 (6/22/2009–11/29/2022, 74 FR 6080-02); $7,200 (11/30/2022–11/29/2024, 87 FR 39157); **$9,200 (11/30/2024–present, 89 FR 40523)**. The cap is fixed by the date of the favorable decision: "If the fee cap increases on or before the date of a favorable determination or decision, we will consider the new fee cap when authorizing the fee." — POMS GN 03920.006 `[16]`

**Practical size of a fee:** the fee agreement normally yields the lesser of 25% of past-due benefits or $9,200 (paid from past-due benefits; see direct payment below). `[14][16][21]`

### 11.2 Fee petition process (when there is no approved agreement)

> "In order for your representative to obtain approval of a fee for services he or she performed in dealings with us, he or she shall file a written request with one of our offices. This should be done after the proceedings… are completed." — 20 CFR 404.1725(a) `[21]` (form: SSA-1560 `[11][12]`)
The fee is set by SSA weighing factors including services performed, complexity, skill, time, results, and level of review — "we do not base the amount of fee we authorize on the amount of the benefit alone." — 20 CFR 404.1725(b) `[21]`; SSI: 416.1525(b) `[23]`.

### 11.3 Direct payment out of past-due benefits

Title II — the amount SSA pays the representative from past-due benefits:
> "(i) We will pay your representative out of the past-due benefits the lesser of the amounts in paragraph (b)(1)(iii) or (iv) of this section, less the amount of the assessment described in paragraph (d) of this section… (iii) Twenty-five percent of the total of the past-due benefits; or (iv) The amount of the fee that we set." — 20 CFR 404.1730(b)(1) `[21]`

SSI — "smallest of" three amounts: 25% of past-due (determined before reimbursement of interim assistance to a State), the past-due remaining after interim-assistance reimbursement, or the fee SSA sets. — 20 CFR 416.1530(b)(1)(iii)–(v) `[23]`

**Deadline for the representative to file for direct payment:**
> "within 60 days of the date we mail the notice of the favorable determination or decision." (then, if nothing is filed, a follow-up notice gives the representative "within 20 days from the date of the notice" to file a request or extension, or SSA pays all past-due benefits to the claimant) — 20 CFR 404.1730(c) `[21]`; SSI: 416.1530(c) `[23]`

### 11.4 The SSA "user fee" (assessment on direct payments)

> "The amount of the assessment is equal to the lesser of: (i) The product we obtain by multiplying the amount of the fee we are paying to the representative by the percentage rate the Commissioner of Social Security determines is necessary to achieve full recovery of the costs of determining and paying fees directly to representatives, but not in excess of 6.3 percent; and (ii) The maximum assessment amount." — 20 CFR 404.1730(d)(2) `[21]`; SSI: 416.1530(d)(2) `[23]`

Current flat-rate cap (POMS table, effective 2026-04-15 version): **$123.00 effective December 1, 2025** (prior: $120.00 eff. 12/1/2024; $117.00 eff. 12/1/2023). The regulation creates the cap effective September 1, 2004: "[C]aps the user fee at a flat-rate dollar amount or 6.3 percent of the fee payment, whichever is lower." — POMS GN 03920.019 (bullet, capitalization adapted) `[19]`; 20 CFR 404.1730(d) `[21]`

### 11.5 Review of a fee determination (either side)

> "We will review the decision we made about a fee if either you or your representative files a written request for the review at one of our offices within 30 days after the date of the notice of the fee determination." — 20 CFR 404.1720(d)(1) `[21]`; SSI: 416.1520(d)(1) `[23]` (late requests reviewed if good cause; the list of good-cause examples includes "[y]ou or your representative did not timely receive notice of the fee determination.")

### 11.6 Court-stage fees

> "If a Federal court… makes a judgment in favor of a claimant who was represented before the court by an attorney, and the court, under section 206(b) of the Act, allows to the attorney as part of its judgment a fee not in excess of 25 percent of the total of past-due benefits to which the claimant is entitled by reason of the judgment, we may pay the attorney the amount of the fee out of, but not in addition to, the amount of the past-due benefits payable." — 20 CFR 404.1728(b) `[21]`; SSI version: 20 CFR 416.1528(b) `[23]`

### 11.7 When no authorization is needed (exceptions)

No fee authorization is needed when a third party (entity or government agency) pays from its own funds and the claimant has no liability, with a written waiver by the representative; or when a court authorizes a guardianship/court-representative fee. — 20 CFR 404.1720(e) `[21]`; SSI: 416.1520(e) `[23]`; SSA Form SSA-1560 page `[11]`

---

## 12. Two special processes worth knowing

**Expedited appeals process** — if you do not dispute the facts but believe a law is unconstitutional, you can go straight to Federal district court after the initial determination has been reviewed: 20 CFR 404.900(a)(6), 404.923–404.928 (procedure) `[21]`; SSI: 416.1400(a)(6), 416.1423–416.1428 `[23]`.

**Reopening** — newer favorable rules may sometimes be applied to an old denial:
> "A determination, revised determination, decision, or revised decision may be reopened— (a) Within 12 months of the date of the notice of the initial determination, for any reason; (b) Within four years of the date of the notice of the initial determination if we find good cause, as defined in § 404.989, to reopen the case; or (c) At any time if— (1) It was obtained by fraud or similar fault…" — 20 CFR 404.988 `[21]`; SSI: 20 CFR 416.1488 (referenced by 404.988(c)(1)) `[21][23]`

---

## 13. Unverified / open items (do not assert without checking)

1. **SSA-1695** — not found in SSA's forms index on 2026-09-15. Do not cite it; use **SSA-1699** for registration/direct-payment paperwork. `[12]`
2. **Postmark vs. receipt date for appeal filings — VERIFIED 2026-09-15.** A mailed appeal is filed on the USPS postmark date where the receipt date would cost the claimant rights; unreadable/absent postmark → timely if received by day 70 after the notice date. Full text and citations in §6 (sources `[26]`–`[29]`). Do not assert a wider version (no general "mailbox rule"). Superseded pointer: HALLEX I-1-2 is Representative Fees, not a filing-rules chapter.
3. **EAJA (28 U.S.C. 2412) fees at the court stage** — not verified in this research. Do not quote it; verify first.
4. **42 U.S.C. 1383(c)(3)** (SSI judicial-review cross-reference) — not fetched; the SSI 60-day court deadline is cited here from 20 CFR 416.1481 and SSA's page instead. `[23][5]`
5. **Whether the $9,200 cap also caps fees approved via the fee *petition* process** — the cap is described as a fee-*agreement* limit (POMS GN 03920.006 title; 206(a)(2)(A)); petition fees are set under 404.1725/416.1525 factors. Do not tell a user the $9,200 figure applies to fee petitions without checking current POMS GN 03930 (fees authorized by petition).
6. **Current dollar value of the maximum assessment** is verified only as of the POMS version quoted ($123.00 eff. 2025-12-01) `[19]`; SSA adjusts it annually — re-check before quoting a later year.
7. **DI 12027.008** (POMS section referenced by GN 03101.020 for statutory benefit continuation) — the specific POMS page was not retrieved (URL returned 404 on 2026-09-15); the 10-day SBC/GK figure is instead supported by the regulations quoted in §7 and by GN 03101.020's own wording `[18]`.
8. Hearsay-only extras to avoid unless checked: any dollar amount not in §0.3; any form number not in §0.2/§8; "how long an appeal takes" statistics (not researched here).

---

## Sources

All items retrieved 2026-09-15 unless noted.

- [1] SSA — Appeal a decision we made: https://www.ssa.gov/benefits/disability/appeal.html
- [2] SSA — Request reconsideration: https://www.ssa.gov/apply/appeal-decision-we-made/request-reconsideration
- [3] SSA — Request hearing with a judge: https://www.ssa.gov/apply/appeal-decision-we-made/request-hearing
- [4] SSA — Request review of hearing decision: https://www.ssa.gov/apply/appeal-decision-we-made/request-review-hearing-decision
- [5] SSA — File review by federal district court: https://www.ssa.gov/apply/appeal-decision-we-made/file-review-federal-district-court
- [6] SSA — Form HA-501 page: https://www.ssa.gov/forms/ha-501.html
- [7] SSA — Form HA-520 page: https://www.ssa.gov/forms/ha-520.html
- [8] SSA — Form SSA-561 page: https://www.ssa.gov/forms/ssa-561.html
- [9] SSA — Form SSA-3441 page: https://www.ssa.gov/forms/ssa-3441.html
- [10] SSA — Form SSA-1696 page: https://www.ssa.gov/forms/ssa-1696.html
- [11] SSA — Form SSA-1560 page: https://www.ssa.gov/forms/ssa-1560.html
- [12] SSA — Forms index: https://www.ssa.gov/forms/
- [13] SSA — Information on Form SSA-827: https://www.ssa.gov/disability/professionals/ssa827_informationpage.htm
- [14] SSA — Fee Agreements (Representing SSA Claimants): https://www.ssa.gov/representation/fee_agreements.htm
- [15] SSA — Representing Claimants: https://www.ssa.gov/representation/
- [16] SSA POMS GN 03920.006 — Increases to Fee Cap Limits for Fee Agreements: https://secure.ssa.gov/apps10/poms.nsf/lnx/0203920006
- [17] SSA POMS GN 03101.010 — Time Limit for Filing Administrative Appeals: https://secure.ssa.gov/apps10/poms.nsf/lnx/0203101010
- [18] SSA POMS GN 03101.020 — Good Cause for Extending the Time Limit to File an Appeal: https://secure.ssa.gov/apps10/poms.nsf/lnx/0203101020
- [19] SSA POMS GN 03920.019 — User Fee for Direct Fee Payments: https://secure.ssa.gov/apps10/poms.nsf/lnx/0203920019
- [20] 42 U.S.C. 405(g) — U.S. Code (uscode.house.gov), retrieved 2026-09-15: https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title42-section405&num=0&edition=prelim
- [21] 20 CFR part 404, subpart J (Determinations, Administrative Review Process; §§ 404.900–404.999d) and subpart R (Representation; §§ 404.1700–404.1745), eCFR current version as of 2026-09-14: https://www.ecfr.gov/current/title-20/chapter-III/part-404/subpart-J and https://www.ecfr.gov/current/title-20/chapter-III/part-404/subpart-R (full text retrieved via eCFR versioner API: https://www.ecfr.gov/api/versioner/v1/full/2026-09-14/title-20.xml?part=404&section=404.900 etc.; local copies in `research/sources/`)
- [22] (Pointer — same URL as in [21]) 20 CFR part 404 subpart R, "Representation"; SSA pages list it separately as "Federal Regulations on Representation" `[15]`
- [23] 20 CFR part 416, subpart N (Determinations, Administrative Review Process; §§ 416.1400–416.1494) and subpart R (Representation; §§ 416.1500–416.1530), eCFR current version as of 2026-09-14: https://www.ecfr.gov/current/title-20/chapter-III/part-416/subpart-N and https://www.ecfr.gov/current/title-20/chapter-III/part-416/subpart-R
- [24] (Pointer — same URL as in [23]) 20 CFR part 416 subpart R, "Representation of Parties"
- [25] SSA — Legal representation page ("See Your Right to Representation", linking https://www.ssa.gov/pubs/EN-05-10075.pdf): https://www.ssa.gov/question/legal-representation
- [26] SSA POMS GN 03102.100 — The Reconsideration Process (§C.6 postmark exception), eff. 02/11/2014: https://secure.ssa.gov/poms.nsf/lnx/0203102100 (fetched 2026-09-15; local copy `references/sources/poms-gn03102.100.txt`)
- [27] SSA POMS SI 04020.020 — Requests for SSI Reconsideration (§B.1), eff. 10/05/2023: https://secure.ssa.gov/poms.nsf/lnx/0504020020 (fetched 2026-09-15; local copy `references/sources/poms-si04020.020.txt`)
- [28] HALLEX I-2-0-40 (HA 01205.040) — Request for Hearing Filing Requirements, §D Date of Filing the RH, eff. 05/01/2017: https://secure.ssa.gov/apps10/poms.nsf/lnx/2501205040 (fetched 2026-09-15; local copy `references/sources/hallex-ha01205.040.txt`)
- [29] HALLEX I-3-1-1 (HA 01310.001) — Filing a Request for Review, §D Date of Filing Request for Review, eff. 04/28/2016: https://secure.ssa.gov/apps10/poms.nsf/lnx/2501310001 (fetched 2026-09-15; local copy `references/sources/hallex-ha01310.001.txt`)
