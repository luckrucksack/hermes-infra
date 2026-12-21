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

The always-on fleet block ("Write like a person") carries the short form of this rule: the register
target, the four tells by name, the em-dash ban and the announced-honesty ban. This skill is the depth
behind it, including the catalogue with specimens, the rewrites, the self-edit pass and the sources.
Keep it that way: the rail is paid on every turn of every profile, so depth belongs here.

# Purpose

Keep agent-authored prose from reading as machine-generated, **without** stripping devices that carry meaning. Every rule here is a **rate budget**, not a ban. A construction that does real work in a sentence is worth keeping (Poynter, 2026-09-28, see Guardrails).

# Primary rule: negative parallelism

The tell: defining a thing by what it is not before saying what it is.

Variants to catch (all one family):
- "It's not X, it's Y" / "This isn't X. It's Y."
- "not just X but Y" / "not only X, but also Y", the additive form
- "X isn't merely Y" / "rather than X" as a defining frame
- "No A, no B, just C", common in fiction; flagged in the *Shy Girl* case
- "The target was never X, it was Y", the substitutive form

**Target: 0 in chat replies, roughly 1 per 1,000 words in long-form.** The second number is a feel
rather than a fence: the pattern is rare in prose that reads well, and a second one is not forbidden
merely because you are near the line. In a 150-word reply the target means zero, and a single
construction that carries real information is still allowed to stand. Read the count after the draft,
never mid-sentence (same rate discipline the `avoid-ai-writing` style guide applies to em dashes,
Sept 2026 edition).

**Preferred rewrite: state the positive claim directly.**

- ✗ It's not about speed, it's about accuracy.
- ✓ Accuracy matters more than speed.

- ✗ This isn't just a config change — it's a governance decision.
- ✓ This config change moves a decision to the governance layer.

- ✗ The bottleneck was never the model. It was the prompt.
- ✓ The prompt was the bottleneck.

**When to spend the one allowed instance:** only when the contrast *is* the information, where the reader genuinely holds the wrong belief and needs it displaced. Even then, prefer a plain assertion first and fall back to the antithesis only if the correction cannot be stated positively.

## Why it persists (so you don't just re-add it)

- ~3x more frequent in LLM text than human text (Pangram estimate, reported by The Atlantic, 2026-07-12).
- Roughly 4x growth in corporate communications 2023→2025 (Barron's, via The Atlantic, 2026-07-12).
- Suspected causes: frequency in training data; RLHF raters scoring it higher because it conveys an "impression of nuance and insight"; next-token dynamics satisfying both a likely negative descriptor and a higher-rated positive one (Wikipedia: *Negative parallelism*, citing Oremus 2026-07-12).
- Model-generated training data makes the tic self-reinforcing, and unlike `delve` it has shown no sign of fading.

# Phrasing: why this rule is a ban-list

The wording is deliberate, and the goal is frequency reduction, not elimination.

**The numbers are symptom checks, not fences.** Every count below is read after a draft is finished,
never while writing one. Being at the number, or one past it, is not a reason to stop mid-sentence, to
cut a sentence that carries something, or to rewrite a passage that already reads well. The count tells
you where to look; the sentence decides. What gets cut is the construction that only had shape, and it
gets cut for that reason rather than for the arithmetic.

- **Name the exact strings.** Constrained-generation experiments (N=15,600 trials, 6 models) found that any constraint forcing a model off its default generation path acts as an output regularizer, and that the *shallowest* lexical bans work best: a filler-word ban (+6.0pp) beat the deepest linguistic constraint (+3.7pp). So a concrete token blacklist outperforms a description of a stylistic concept. Keep the literal quoted strings in the rule.
- **Pair the ban with a positive production spec.** "State the claim directly" is the behavior to emit; the blacklist only removes the fallback. A rule that only forbids leaves nothing in its place.
- **Fuse negations to what they modify.** Models represent distant negations weakly: a document that flags a claim as false can leave the model believing the claim (2.5% → 88.6% belief when finetuned on flagged text), while negations fused into the claim itself ("X did not happen") largely hold. Write the rule as a constrain-this-verbatim list rather than as a warning about a category. Caveat: that result is training-time, so the in-context transfer is directional, not proven.
- **Expect a nudge, not a cure.** The prior sits in the weights, reinforced by raters who scored the pattern highly. Nothing in a prompt removes it. In-context rules shift probability by single-digit points. The enforceable half is the self-edit pass below, so run it on long-form output instead of trusting the rule alone.

# Self-edit pass

Run this on every draft over ~200 words, after the content is right:

1. Find each negated-affirmation (scan for "not", "isn't", "rather than", "never was", "just").
2. Ask: is the contrast the point, or decoration? Decoration gets rewritten as a direct claim.
3. Look at the count, then read each survivor on its own. One that carries information stays wherever
   the count lands; the one that only had shape gets cut rather than reworded into a synonym.
4. Re-read for the companion tells below; fix by *restructuring*, not by swapping words.
5. Run `~/.hermes/bin/prose-lint` on the draft before sending it, as a nudge rather than a gate: it reports the four advert tells and lists short sentences for the eye, exiting non-zero only under `--strict`. A clean run is not proof (see *The checker's honest limit*), but every hit it reports is real.
6. Ask of every sentence that reaches for a flourish: does it give him something he did not have? "Your intuition has a name" (owner's catch, 2026-12-19) is the shape to cut, a sentence written because it is pleasing rather than because it carries anything. No checker sees it, so it stays a question asked at the end of the draft.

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
- Announced honesty: "to be honest", "I'll be frank with you", "let me level with you". The phrase
  carries nothing the sentence does not, and it arrives exactly when a point is uncomfortable. Take
  the position and say it once; the reader decides whether it was straight by reading it. `prose-lint`
  flags the family, so the fix is to cut the phrase rather than reword it.

Structure and formatting:
- Em dashes: never. The owner's rule, stated 2026-12-19: "No em dashes, ever, they are never needed." A comma, a colon, a parenthesis or a full stop carries the same relation. This one is a flat ban rather than a rate budget, because a single character is something a checker can decide, and because he reads a spliced dash as machine-written every time. It applies to the owner's own prose and to anything drafted for him; quoted material and specimens keep theirs.
- Bold: at most one bolded phrase per major section, and a section with none is the normal case. If it's important enough to bold, restructure so it leads the sentence.
- Emoji in headers: never.
- Bullet lists: only when the content is genuinely list-like (comparisons, steps, parameters). Otherwise prose.
- Markdown tables: **never for this user**, a hard house rule, they overflow the iPhone gateway. Use headed lists.

# Register: staccato and advert voice

The tells above are lexical. The one the owner actually complains about is structural: prose that sounds like a product launch. It shows up as short chopped sentences stacked for rhythm ("Not one monster. Three landmines plus a long tail."), a bolded label leading every line, headline verbs, and noun stacks that punch rather than state.

Rewrite by joining the fragments back into a sentence and letting the information carry the emphasis:

- ✗ Disk is back — 12.73 GB reclaimed. Three landmines plus a long tail.
- ✓ Free space is back up to 20.8 GB. The space went to three big items and a long tail of small writes.

Rules of thumb:
- Complete sentences, with a fragment for emphasis at most occasionally.
- No bold-label lists: if a line needs a bold tag to be readable, write the sentence instead.
- Don't sell the finding. A headline that would fit a press release is the tell.
- Lead with what the reader asked about: whether it's fixed, whether they must act, what it cost. Method and process come last, or not at all.
- Say a thing once. A second punchier sentence repeating the first is padding.

This is a rate rule too: one punchy fragment lands, and five in a reply reads as marketing copy. The
count points at the run rather than forcing a rewrite of a sentence that works.

## The four advert tells, named

The owner has asked three separate times, in plain words, for the advert register to stop everywhere, permanently. These four are the mechanical half of that ask, named with specimens from our own replies so the rule can be checked rather than re-described. Unlike the negative parallelism above, these four are not budgeted at one in a thousand: in a reply the target is zero, and they are worth fixing on sight. Fixing one is an edit to that
sentence, never a licence to rewrite the piece around it.

- **The headline title line.** A title that teases the finding instead of stating it.
  - ✗ **The promised model isn't on your account — the leg works anyway, on a better one**
  - ✓ **What the NVIDIA key gets you, and a defect in the probe**
  No em-dash reversal, no colon reveal, no tease. The line says what the reply holds.
- **"Not X, it's Y."** The same family as the negative parallelism above, and the most recognisable advert rhythm there is.
  - ✗ Kimi took 57 seconds, which isn't a fallback leg, it's a hang.
  - ✓ It took 57 seconds, which is too slow to sit in a fallback chain.
  - ✗ That's not a bug, it's a pattern.
  - ✓ The same shape shows up in three other places.
  Say the fact once.
- **The closing aphorism.** A final line that generalises into wisdom is a button, not information.
  - ✗ The thing that tells you the system is fine is usually the last part anyone verifies.
  A lesson worth drawing goes in a labelled TEACHABLE MOMENT section, never as a flourish tacked on the end of a report.
- **The selling comparison.** The copy register, where a measurement belongs.
  - ✗ A bigger model than the one you were promised, faster than the one you're running now.
  - ✓ It carries 1M of context and answered in 4 seconds; the current fallback took 57.
  State the measurement.

## The checker's honest limit

`~/.hermes/bin/prose-lint` decides the four tells above and exits 1 on them. It deliberately does **not** score fragments: it lists short sentences separately for the eye and never rules on them. A machine cannot tell "It authenticates fine." (a whole sentence) from "It earned its place." (a fragment), and a checker that guessed would print exactly the false verdict the script exists to catch. It also ignores quoted spans, so a reply that names a tell or quotes a specimen does not trip it on its own text. Fragments stay a judgement call in the rule text, and the fleet rule reads them as taste rather than a gate: one can land, and a run of them is what reads as a billboard.

## Gate a tell on position, not on vocabulary

The durable rule behind that split, and it is not about this one script: a tell gated on vocabulary cries wolf. Word patterns match anywhere in a file, so a rule that fires on certain words fails a heading that happens to use them ("one limit is worth knowing") and a sentence that merely shares their shape ("the thing that keeps the fleet alive"), and neither is an aphorism. The advert tells divide cleanly in two.

- Lexical tells: the headline title line, "not X, it's Y", the selling comparison and the bold-label line. Wording defines them, so word patterns catch them reliably.
- Positional tells: the closing aphorism and the fragment. Place and function define them, not vocabulary. An aphorism is the last short line that generalises, so the checker gates it on position and fires only when the final prose line is short and carries the aphoristic wording. A fragment is a sentence missing a subject or a verb, which no word list can decide, so short sentences are listed for the eye instead of scored.

A false positive is as serious as a missed tell. A checker that reports a failure on good prose gets ignored, and an ignored checker is worse than no checker, because the real tells then pass unnoticed behind the noise. It has happened twice here, both times from vocabulary matching, so read the flagged line against the rule before believing the lint, and fix the checker before trusting its output.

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

# Sources (dated)

- Will Oremus, "The Most Famous AI Writing Tic Is Also the Most Mysterious", The Atlantic, 2026-07-12. https://www.theatlantic.com/technology/2026/07/ai-chatbot-writing-tic-negative-parallelism/687892/
- "Negative parallelism", Wikipedia. https://en.wikipedia.org/wiki/Negative_parallelism (cites Oremus 2026-07-12)
- "Wikipedia:Signs of AI writing", WikiProject AI Cleanup. https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing
- Matthew Crowley, "AI learned how to write from humans...", Poynter, 2026-09-28. https://www.poynter.org/reporting-editing/2026/ai-changing-human-writing-editors-em-dash/
- `avoid-ai-writing` rate-target catalogue (GitHub repo `conorbronsdon/avoid-ai-writing`, Sept 2026 edition)
- Better Tropes tell catalogue with rewrites. https://fromfireside.com/tools/better-tropes
- PNAS 2025, "Do LLMs write like humans?" Instruction-tuned models are noun-heavy and informationally dense, and struggle to match human stylistic variation. https://www.pnas.org/doi/10.1073/pnas.2422455122
- Dolezal et al., "The Impact of AI-Generated Text on the Internet", arXiv 2604.26965. ~35% of newly published websites AI-generated/assisted by mid-2025
- Mayne, McKinney, Dubiński, Karvonen, Chua, Evans, "Negation Neglect: When models fail to learn negations in training", arXiv 2605.13829 (May 2026). Distant negations weakly represented, fused ones hold
- Jehu-Appiah, "Trivial Vocabulary Bans Improve LLM Reasoning More Than Deep Linguistic Constraints", arXiv 2604.02699 (Apr 2026). Shallow lexical bans as output regularizers, +6.0pp

# Caveats on the evidence

The 3x figure is a vendor estimate from an AI-detection company, not a peer-reviewed measurement; the 4x figure is one consultancy's count of corporate filings. Treat both as directional. The peer-reviewed finding to trust is the PNAS one: the real signature is dense, noun-heavy, style-invariant prose, of which negative parallelism is the most visible symptom.
