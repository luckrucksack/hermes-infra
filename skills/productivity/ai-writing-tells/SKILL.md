---
name: ai-writing-tells
title: AI Writing Tells - Rate-Based Prose Rules
description: "Use when writing prose: cap AI tells, do not ban them."
trigger: "Drafting or editing user-facing prose: reports, audits, docs, commit/PR descriptions, chat posts, emails"
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [writing, style, editing, ai-tells, prose]
metadata:
  hermes:
    tags: [writing, style, ai-tells]
    related_skills: [terminology-corrector, project-documentation, grounded-citations]
---

## When to Use

- Any user-facing prose longer than a few sentences: reports, audits, docs, PR and commit messages, Discord/Telegram posts, emails.
- Editing the user's own text: apply the voice-preservation guardrails, do not sand his register into corporate prose.
- Not for code, configs, data files, or quoted material.

The always-on fleet block ("Voice and reply shape") carries the short form of this rule: the register
target, the four tells by name, the em-dash ban and the announced-honesty ban. This skill is the
operative procedure behind it. The specimens, the rationale, the sources and the checker's limits
live in `references/`; read those when auditing a draft, revising the rule, or changing the checker.

# Chris's style guide (verbatim, applies to every reply and to your own notes)

Don't use rhetorical devices to emulate good writing. Aphorisms, punchy "X is Y" reframes, colon-joined maxims, and contrastive framing ("it's not X, it's Y") are a common failure mode in models like you. They have real uses, and skilled writers use them when the content calls for them. You reach for them because they are statistically likely to come next.

Use one only when the content needs it, never to make prose sound polished or insightful. These devices are cheap stand-ins for the actual work: state the specific claim plainly and give the reasoning or evidence. Describe what something is by its positive characteristics. Define it by contrast only when the contrast is the point, such as correcting a misconception the reader actually holds.

# Purpose

Keep agent-authored prose from reading as machine-generated, without stripping devices that carry meaning. Every rule here is a rate budget, not a ban. A construction that does real work in a sentence is worth keeping.

# Primary rule: negative parallelism

The tell: defining a thing by what it is not before saying what it is.

Variants to catch (all one family):
- "It's not X, it's Y" / "This isn't X. It's Y."
- "not just X but Y" / "not only X, but also Y", the additive form
- "X isn't merely Y" / "rather than X" as a defining frame
- "No A, no B, just C", common in fiction; flagged in the *Shy Girl* case
- "The target was never X, it was Y", the substitutive form

Target: 0 in chat replies, roughly 1 per 1,000 words in long-form. The second number is a feel
rather than a fence: the pattern is rare in prose that reads well, and a second one is not forbidden
merely because you are near the line. In a 150-word reply the target means zero, and a single
construction that carries real information is still allowed to stand. Read the count after the draft,
never mid-sentence.

Preferred rewrite: state the positive claim directly. The specimens and their rewrites are in
`references/specimens.md`; the reasoning behind the rate target is in `references/evidence.md`.

When to spend the one allowed instance: only when the contrast is the information, where the reader genuinely holds the wrong belief and needs it displaced. Even then, prefer a plain assertion first and fall back to the antithesis only if the correction cannot be stated positively.

# Self-edit pass

Run this on every draft over ~200 words, after the content is right:

1. Find each negated-affirmation (scan for "not", "isn't", "rather than", "never was", "just").
2. Ask: is the contrast the point, or decoration? Decoration gets rewritten as a direct claim.
3. Look at the count, then read each survivor on its own. One that carries information stays wherever
   the count lands; the one that only had shape gets cut rather than reworded into a synonym.
4. Re-read for the companion tells below; fix by *restructuring*, not by swapping words.
5. Run `~/.hermes/bin/prose-lint` on the draft before sending it, as a nudge rather than a gate: it reports the four advert tells and lists short sentences for the eye, exiting non-zero only under `--strict`. A clean run is not proof (see the checker's honest limit in `references/evidence.md`), but every hit it reports is real.
6. Ask of every sentence that reaches for a flourish: does it give him something he did not have? A sentence written because it is pleasing rather than because it carries anything is the shape to cut. No checker sees it, so it stays a question asked at the end of the draft.
7. For a report, summary or audit, check that compression has not replaced explanation. Every
   headline-shaped line should be able to expand into the sentence it stands for, and if it cannot,
   write that sentence.

# Companion tells (documented, secondary)

Word choice, preferring the shortest true word:
- Elevated filler verbs: delve, leverage, utilize, harness, foster, streamline, unlock, embark, spearhead, navigate.
- Magic adverbs: quietly, deeply, fundamentally, remarkably, arguably, seamlessly, effortlessly, truly, simply. If the sentence means the same without it, cut it.
- Hedged asides: "it's worth noting", "it bears mentioning", importantly, interestingly, notably, certainly.
- Abstraction nouns: tapestry, landscape, realm, journey, ecosystem, paradigm, synergy, framework, "world of".
- Padding adjectives: robust, comprehensive, holistic, seamless, powerful, innovative.
- Empty superlatives: game-changing, cutting-edge, state-of-the-art, revolutionary, best-in-class. Show the thing; let the reader judge.
- Latinate over plain: utilize/use, facilitate/help, commence/start, demonstrate/show.
- The "serves as" dodge: serves as, stands as, marks, represents. Say what it does.
- Announced honesty: the adverbial and first-person shapes ("to be honest", "I'll be frank with
  you", "let me level with you") and the noun-phrase shapes ("the honest answer is", "the honest
  part is", "the ground truth is"). The phrase carries nothing the sentence does not, and it arrives
  exactly when a point is uncomfortable. Take the position and say it once; the reader decides
  whether it was straight by reading it. `prose-lint` flags the family, so the fix is to cut the
  phrase rather than reword it.

Structure and formatting:
- Em dashes: never. The owner's rule, stated 2026-12-19: "No em dashes, ever, they are never needed." A comma, a colon, a parenthesis or a full stop carries the same relation. This one is a flat ban rather than a rate budget, because a single character is something a checker can decide, and because he reads a spliced dash as machine-written every time. It applies to the owner's own prose and to anything drafted for him; quoted material and specimens keep theirs.
- Bold: at most one bolded phrase per major section, and a section with none is the normal case. If it's important enough to bold, restructure so it leads the sentence.
- Emoji in headers: never.
- Bullet lists: only when the content is genuinely list-like (comparisons, steps, parameters). Otherwise prose.
- Markdown tables: **never for this user**, a hard house rule, they overflow the iPhone gateway. Use headed lists.

# Register: staccato and advert voice

The tells above are lexical. The one Chris actually complains about is structural: prose that sounds like a product launch. It shows up as short chopped sentences stacked for rhythm, a bolded label leading every line, headline verbs, and noun stacks that punch rather than state. The specimens are in `references/specimens.md`.

Rewrite by joining the fragments back into a sentence and letting the information carry the emphasis.

Rules of thumb:
- Complete sentences, with a fragment for emphasis at most occasionally.
- No bold-label lists: if a line needs a bold tag to be readable, write the sentence instead.
- Don't sell the finding. A headline that would fit a press release is the tell.
- Lead with what the reader asked about: whether it's fixed, whether they must act, what it cost. Method and process come last, or not at all.
- Say a thing once. A second punchier sentence repeating the first is padding.

This is a rate rule too: one punchy fragment lands, and five in a reply reads as marketing copy. The
count points at the run rather than forcing a rewrite of a sentence that works.

## Explanatory writing: form overtaking function (owner's catch, 2026-12-23)

This failure shows up in reports, summaries and audits, and it is not a vocabulary problem. The
writing reproduces the surface conventions of sophisticated technical prose while losing the
distinctions underneath them: explanation, persuasion and summary do different work, and compression
flattens all three into one register. Its symptoms are telegraphic phrasing, staccato sentences,
antithesis and aphorism, and the habits of copywriting, where rhythm and contrast stand in for a
claim. What it produces is the appearance of insight and authority carrying less than a plain
sentence would, and the reason to stop it is that a reader cannot tell a demonstrated conclusion from
a well-shaped one. For explanatory writing the defaults are grammatical completeness and rhetorical
restraint: write the whole sentence, say who established the fact, and leave the conclusion to the
reader. The scope is this kind of writing; dialogue, fiction and the owner's own register are governed
by the rules above.

## The four advert tells, named

Chris has asked three separate times, in plain words, for the advert register to stop everywhere, permanently. These four are the mechanical half of that ask. Unlike the negative parallelism above, these four are not budgeted at one in a thousand: in a reply the target is zero, and they are worth fixing on sight. Fixing one is an edit to that sentence, never a licence to rewrite the piece around it. Specimens for each are in `references/specimens.md`.

- **The headline title line.** A title that teases the finding instead of stating it. No em-dash reversal, no colon reveal, no tease: the line says what the reply holds.
- **"Not X, it's Y."** The same family as the negative parallelism above, and the most recognisable advert rhythm there is. Say the fact once.
- **The closing aphorism.** A final line that generalises into wisdom is a button, not information. A lesson worth drawing goes in a labelled TEACHABLE MOMENT section, never as a flourish tacked on the end of a report.
- **The selling comparison.** The copy register, where a measurement belongs. State the measurement.

# Avoid Formulaic Prose: the owner's general standard (owner-revised 2026-12-18, second revision 2026-12-18, verbatim)

Every tell above is a specimen of one standard the owner stated outright. He replaced the wording on the day he filed it and tightened it once more the same day, so the second revision is what governs, quoted rather than paraphrased:

> Write with originality and specificity. Avoid stock literary expressions, generic character archetypes, predictable comparisons, and familiar narrative templates. Don’t manufacture profundity or dramatic significance through elaborate phrasing, trailing clauses, or redundant interpretations. Don’t explain what an action or dialogue already communicates. Resist making every observation evocative or meaningful. Vary sentence structure and rhythm naturally. Avoid using sequences of glances, pauses, gestures, and isolated sentences as automatic dramatic punctuation; give them a purpose within the scene. Write what actually happens, choosing details that belong to this particular scene and these particular characters. Let the reader interpret the evidence. Prioritize substance over the appearance of literary sophistication.
>
> Show, don’t tell.
>
> Don’t emulate good writing; put in the hard work to write well.

This one keeps going where a named tell stops: it governs the sentence that trips no keyword: a stock simile, a familiar narrative rhythm, a character who is the genre default. What it does not license is detail for its own sake: the particulars of the scene are what the sentence owes, and a fact nobody in the scene could notice is decoration with a better costume.

The table-narration form of the standard is `ttrpg-prohibitions.md` item 21 in the ttrpg-gm repo; items 18-20 there are the instances of it that were collected first.

# Settling at the end (owner-directed 2026-12-18)

A companion prohibition the owner added the same day and flagged as important: `ttrpg-prohibitions.md` item 22, "Settling at the End." Beats and scenes end settled too often, where the moment is over and a closing image signs for it: the look in the rearview mirror, the door shutting, the radio staying off, the drive home, the long exhale. Cut the settling beat, or end in motion, on the detail that still points somewhere, with the next move visible. Not every beat needs an ending at all. Filed in the same guide; like item 21 it reads as a general rule.

# Guardrails against over-correction

- **Humans detect AI text at roughly chance level** (2025 study cited in *Wikipedia:Signs of AI writing*). Don't chase detector scores; the reader's impression comes from structure and concreteness, not tic-counting.
- **That Wikipedia page is explicitly descriptive, not prescriptive.** It is a field guide for finding undisclosed AI text on Wikipedia, not a style manual. Do not treat its entries as editing orders.
- **Don't remove a device that is the right tool.** A metaphor that carries the point, a sentence that needs its length, a comma splice doing deliberate work: the problem is *rate*, never existence. Poynter (2026-09-28) makes that case about em dashes, and the owner's own rule overrides it for his prose, because he reads the dash as a tell rather than as punctuation doing a job.
- **Preserve the user's voice when editing his text.** Do not "improve" his typos, contractions, or casual register into corporate prose; that is a different failure of the same kind.
- **Semantics outrank style.** Never narrow, widen, or soften a claim to satisfy a rule here. A truthful awkward sentence beats a polished wrong one.

# References

- `references/specimens.md`: the cross-marked worked examples and their rewrites, for the negative-parallelism rule, the register rule and each of the four advert tells.
- `references/evidence.md`: why the tells persist, why the rule is written as a ban-list, the checker's honest limit, how the tells are gated on position, and the dated sources with their caveats.
