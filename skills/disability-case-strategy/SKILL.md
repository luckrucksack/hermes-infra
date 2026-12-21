---
name: disability-case-strategy
description: "Use when building a case theory or hearing prep."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [SSDI, SSI, case-theory, RFC, listings, counterargument, hearing-prep]
    related_skills: [disability-claims, grounded-citations]
---

# Disability Case Strategy — Methodology for a Winning Claim

## When to Use

Use when building a case theory or preparing for a hearing.

This is the methodology layer on top of `disability-claims` (which carries the rules,
forms, and deadlines). It encodes the workflow an experienced disability attorney uses
before drafting a brief or preparing testimony. Apply it case-first, not checklist-first.

## 0. The adversarial read (do this FIRST, always)

Read the record the way the examiner and the denial letter will read it — hostile
but fair. Before drafting anything, list the reasons this case LOSES. The denial
rationales are almost always predictable: (1) symptoms don't limit function, (2)
claimant's own activities prove capacity, (3) treatment gaps/noncompliance, (4)
polished presentation (masking) reads as health, (5) work history shows skilled
function, (6) good days captured in records get treated as typical days. Write
them down BEFORE the favorable evidence. The rest of the case is built to answer
that list. Never skip this step to stay optimistic.

## 1. Case theory — one sentence

Every winning file has a theory: the single sentence that explains why the
claimant cannot do any substantial gainful activity. Example shape (mental or
cognitive claim): "A severe medically determinable condition left the claimant
able to perform isolated, self-paced tasks at home, but unable to sustain
attention, interaction, or stress tolerance in any competitive workplace." Every
exhibit must serve the theory; anything that doesn't serve it either stays out
or gets a preemptive line.

## 2. Map evidence to the five steps (404.1520 / 416.920)

Build an evidence map before writing anything: for each step, which exhibits do
the work.

- Step 1 SGA: earnings record; failed work attempt facts (earnings, duration,
  accommodations, why it ended) — a failed work attempt is evidence FOR the
  claim, and the claimant's contemporaneous log is often the best source.
- Step 2 severe: diagnosis + treatment continuity + any exam/imaging.
- Step 3 listings: check candidly, never overclaim. Mental listings with
  paragraph C (serious & persistent, 2+ years) often beat paragraph B
  (marked in 2 of 4 areas / extreme in 1): C requires a documented 2-year
  history + marginal adjustment — easier to prove with longitudinal records
  than B's rating scale. Physical listings with strict severity thresholds often
  fail; route that functional evidence to RFC instead.
- Step 4 past relevant work: PRW is work within the last 5 years under the
  current rule (20 CFR 404.1560(b)(1), 89 FR 27667; older notices may reference
  15 years); classify SVP accurately (e.g., technical or language roles are often
  skilled).
- Step 5 other work: RFC + age/education/transferability; nonexertional
  limits reduce the grids to a framework only (404.1569a(c)-(d)).

## 3. RFC construction — function, not labels

RFC = the most the claimant can still do, sustained, 8h/5d (SSR 96-8p). Build
it function-by-function: attention/concentration, pace, attendance/reliability,
interaction with public/coworkers, stress tolerance, adaptation to change,
physical (e.g., lifting, standing, sitting, reaching, fine motor), and
environmental (e.g., temperature, fumes, noise, light). Demand functional
descriptions from treating sources: "cannot maintain attention on a rote task
past ~20 minutes without stopping" beats "disabled". 404.1520c rates
supportability + consistency. Opinion letters in programmatic terms
("limited to sedentary") are worthless (404.1520b(c)(3)(v)) — get behavior,
not conclusions.

## 4. The good-day problem (the biggest mental-claim killer)

Adjudicators see a claimant who showed up, dressed, on time, and coherent, and
conclude capacity. Providers see the same. The counters: (1) one-page framing
statement explaining the gap between presentation and function, anchored in the
claimant's own dated journal lines; (2) third-party statements (SSA-3380) from
people who see the bad days; (3) a dated journal that includes BOTH good and
bad days (a record of only disasters is itself a credibility attack); (4)
preemptive lines in the brief for every "good fact" in the record — the family
gathering, the errand run, the coherent appointment.

## 5. Reframe apparent noncompliance as impairment

Missed appointments, missed meds, gaps in care: adjudicators read these as
"not that bad" or worse, as credibility attacks. Reframe with the record:
executive dysfunction, memory lapses, panic about leaving the house, or sensory
overload can be part of the impairment itself, and a contemporaneous log can
document the mechanism (e.g., "missed follow-up appointments"; "unable to
initiate routine phone calls"). Weeks of care can be missing precisely because
the claimant cannot manage care.

## 6. Pre-empt the masking counterargument (articulate claimants)

Fluent writing, fast typing, technical sophistication = the denial letter's
easiest hook. The framing statement goes FIRST and names the paradox in the
claimant's own words: writing is a skill that survived; writing happens alone,
at one's own pace, in a quiet room; that is the opposite of competitive work.
Never withdraw the evidence — frame it.

## 7. Counterargument pre-mortem (explicit deliverable)

For the decision-maker, produce: likely objection → fact of record → robust
rebuttal (with exhibit cites). Keep the objection list short (3-5) and pick
defensible ones; a list of 12 objections looks desperate. Each rebuttal must
cite a dated record or a dated journal entry — no vibes.

## 8. Vocational realism

Age matters: 50-54 (closely approaching advanced age), 55+ (advanced age per
404.1563(d)–(e)); at advanced age (55+) the grids may skew favorably IF RFC is
sedentary/light and skills don't transfer. Skilled PRW cuts both ways: it proves
prior capability, but the vocational expert must then find transferable skills
— hard when the underlying skill is no longer usable (e.g., outdated technical
skills, inability to meet current pace or certification standards, or
accommodation-dependent work history).

Therapist vs acceptable source: counselors/LCSWs aren't "acceptable medical
sources" for establishing a medically determinable impairment
(psychiatrist/psychologist/MD/DO/PA/APRN are, within licensed scope). If
longitudinal therapy is from a counselor, pair it with at least one acceptable
medical source and get an RFC-style functional statement from that source.

## 9. Evidence integrity — the nonnegotiable

Never hide damaging entries; keep the honest range; never overstate. The
credibility architecture of the whole claim rests on the examiner believing
the file is the truth. One caught overreach poisons everything. If the
strongest argument requires suppressing a fact, the theory is wrong — fix the
theory.

## 10. Deliverable: the compact case document

Final output shape (what an experienced advocate delivers — compact):

1. One-paragraph case theory.
2. Principal disability areas (numbered, each: medical anchor + functional
   consequence + key dated evidence).
3. Evidence map: snippet table (provider/date/finding) per disability area.
4. Counterargument section: 3-5 objections, each with robust rebuttal and
   exhibit cites.
5. Framing statement (claimant's voice, approved by claimant).
6. Evidence gaps + next actions (what to request: RFC form, third-party
   statement, missing records).

No fluff. Every line either proves theory, rebuts an objection, or names a gap.

## References

- `disability-claims` skill (rules, deadlines, forms, citations).
- SSA 12.00 mental listings (paragraph B/C structure):
  ssa.gov/disability/professionals/bluebook/12.00-MentalDisorders-Adult.htm
- Cincinnati Bar Association, "Beyond the Diagnosis" (mental-health claims
  toolkit): cincybar.org article by that title — the good-day problem, the
  compliance reframe, third-party evidence, RFC forms.
