# Evidence, rationale and the checker's limits

Why the rules in `SKILL.md` exist, why they are written as they are, what the checker can and cannot
do, and where the evidence comes from. Read this when auditing a draft, revising the policy, or
changing the checker.

## Why negative parallelism persists (so you don't just re-add it)

- ~3x more frequent in LLM text than human text (Pangram estimate, reported by The Atlantic, 2026-07-12).
- Roughly 4x growth in corporate communications 2023→2025 (Barron's, via The Atlantic, 2026-07-12).
- Suspected causes: frequency in training data; RLHF raters scoring it higher because it conveys an "impression of nuance and insight"; next-token dynamics satisfying both a likely negative descriptor and a higher-rated positive one (Wikipedia: *Negative parallelism*, citing Oremus 2026-07-12).
- Model-generated training data makes the tic self-reinforcing, and unlike `delve` it has shown no sign of fading.

## Why this rule is a ban-list, and how to phrase it

The wording is deliberate, and the goal is frequency reduction, not elimination.

**The numbers are symptom checks, not fences.** Every count is read after a draft is finished, never
while writing one. Being at the number, or one past it, is not a reason to stop mid-sentence, to cut a
sentence that carries something, or to rewrite a passage that already reads well. The count tells you
where to look; the sentence decides. What gets cut is the construction that only had shape, and it
gets cut for that reason rather than for the arithmetic.

- **Name the exact strings.** Constrained-generation experiments (N=15,600 trials, 6 models) found that any constraint forcing a model off its default generation path acts as an output regularizer, and that the *shallowest* lexical bans work best: a filler-word ban (+6.0pp) beat the deepest linguistic constraint (+3.7pp). So a concrete token blacklist outperforms a description of a stylistic concept. Keep the literal quoted strings in the rule.
- **Pair the ban with a positive production spec.** "State the claim directly" is the behavior to emit; the blacklist only removes the fallback. A rule that only forbids leaves nothing in its place.
- **Fuse negations to what they modify.** Models represent distant negations weakly: a document that flags a claim as false can leave the model believing the claim (2.5% → 88.6% belief when finetuned on flagged text), while negations fused into the claim itself ("X did not happen") largely hold. Write the rule as a constrain-this-verbatim list rather than as a warning about a category. Caveat: that result is training-time, so the in-context transfer is directional, not proven.
- **Expect a nudge, not a cure.** The prior sits in the weights, reinforced by raters who scored the pattern highly. Nothing in a prompt removes it. In-context rules shift probability by single-digit points. The enforceable half is the self-edit pass in `SKILL.md`, so run it on long-form output instead of trusting the rule alone.

## The checker's honest limit

The three artifacts that carry a tell can drift apart without anything noticing: the rail names it,
the catalogue in `SKILL.md` describes it, and `prose-lint` implements it as a pattern. That is how the
announced-honesty rule was named in the rail, catalogued here and checked for the old shapes while the
model used the noun-phrase family. The agreement test lives in `~/.hermes/bin/doctrine-gate`, which
runs hourly and asserts all three still name the same tells in both directions, against the map in
`~/.hermes/bin/prose-tells.json`. A mismatch fails the gate and names the file and the tell, so adding
a tell means adding it in three places: the catalogue, the rail's voice section, and the map plus a
pattern in the checker.

`~/.hermes/bin/prose-lint` decides the four tells and exits 1 on them. It deliberately does **not**
score fragments: it lists short sentences separately for the eye and never rules on them. A machine
cannot tell "It authenticates fine." (a whole sentence) from "It earned its place." (a fragment), and
a checker that guessed would print exactly the false verdict the script exists to catch. It also
ignores quoted spans, so a reply that names a tell or quotes a specimen does not trip it on its own
text. Fragments stay a judgement call in the rule text, and the fleet rule reads them as taste rather
than a gate: one can land, and a run of them is what reads as a billboard.

## Gate a tell on position, not on vocabulary

The durable rule behind that split, and it is not about this one script: a tell gated on vocabulary
cries wolf. Word patterns match anywhere in a file, so a rule that fires on certain words fails a
heading that happens to use them ("one limit is worth knowing") and a sentence that merely shares
their shape ("the thing that keeps the fleet alive"), and neither is an aphorism. The advert tells
divide cleanly in two.

- Lexical tells: the headline title line, "not X, it's Y", the selling comparison and the bold-label line. Wording defines them, so word patterns catch them reliably.
- Positional tells: the closing aphorism and the fragment. Place and function define them, not vocabulary. An aphorism is the last short line that generalises, so the checker gates it on position and fires only when the final prose line is short and carries the aphoristic wording. A fragment is a sentence missing a subject or a verb, which no word list can decide, so short sentences are listed for the eye instead of scored.

A false positive is as serious as a missed tell. A checker that reports a failure on good prose gets
ignored, and an ignored checker is worse than no checker, because the real tells then pass unnoticed
behind the noise. It has happened twice here, both times from vocabulary matching, so read the flagged
line against the rule before believing the lint, and fix the checker before trusting its output.

## Sources (dated)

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

## Caveats on the evidence

The 3x figure is a vendor estimate from an AI-detection company, not a peer-reviewed measurement; the
4x figure is one consultancy's count of corporate filings. Treat both as directional. The
peer-reviewed finding to trust is the PNAS one: the real signature is dense, noun-heavy,
style-invariant prose, of which negative parallelism is the most visible symptom.
