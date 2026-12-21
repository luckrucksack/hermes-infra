# Hermes writing rules — inventory

What the machine already carries about prose, read on 2026-12-15/16 and re-checked
after the 2026-12-16 fleet-block cut, and what it means for this book. Each entry
names the file, what the rule says, and whether it governs the book's prose.

## 1. `~/.hermes/fleet-rules.md`

The generated fleet block, injected into every profile's SOUL.md between the
`FLEET-RULES:START` and `FLEET-RULES:END` markers.

| rule | governs the book? |
|---|---|
| **Reply shape** — open with `---`, then one title line that says what the reply holds; never the bot's own name; numbered `1 · heading` sections | No. This is the shape of a chat reply to the owner. A book paragraph is not a reply. |
| **Write like a person** — the advert register is banned; the named tells are the headline title line, "Not X, it's Y", the fragment, the closing aphorism, the selling comparison, the bold-label list | Yes, in substance. The tells are the same habits in any register, and the ban is permanent and fleet-wide. |
| **Describe the thing; never define it by what it is not** — the reversal is the signal that the description is unfinished; an informative negation stays | Yes. This is R1, stated as a description standard rather than a keyword ban. |
| **Report only what changes his next move** — outcome first, then only what he must decide | Yes, for change reasons and editorial notes: a note earns its place by changing the author's next move. |
| **Answer the question asked, then stop** / **Say the plain thing once** | Yes. R4 applied to a paragraph. |
| **Disk numbers carry a `df` pair** | No. Not prose. The disk rule is now one section, pointing at the `update-storage-reclaim` skill. |
| **Rules are earned and enforced** | No. Not prose; it governs how a rule is written. |
| **A receipt is not a delivery** / **A check run in the wrong place is a false verdict** | Not prose rules. They are the reason a `claim` reason must carry its working (R14). |
| **Authority first, then make the other side match** | Not prose. Relevant when the draft and a decision disagree: the decision is authoritative, the draft gets changed. |
| **Know which layer a tool lives in** | A code rule, not prose. It decides where this skill may be edited. The code-writing standard that sat beside it moved into the `code-doctrine` skill. |

## 2. `~/.hermes/skills-canonical/productivity/ai-writing-tells/SKILL.md` (v1.0.0)

**Governs the book: yes.** This is the main Hermes rule on the subject and the one
The owner named.

- **Negative parallelism is the primary rule.** Budget: zero in chat replies, hard
  maximum of one instance per 1,000 words in long-form prose, spent only when the
  contrast is the information. The book is long-form, so the budget applies as
  written.
- **The variants it names:** "It's not X, it's Y"; "not just X but Y"; "X isn't
  merely Y"; "No A, no B, just C"; "The target was never X, it was Y".
- **The preferred rewrite:** state the positive claim directly. Its own worked
  pair: "It's not about speed, it's about accuracy" becomes "Accuracy matters more
  than speed".
- **The voice-preservation guardrail.** The skill requires keeping the author's
  voice when editing his own text. That guardrail is expanded into §2 of the guide.
- **Out of scope in the skill itself:** code, configs, quoted material.
- **Evidence, for context only:** roughly 3x frequency in LLM prose (Pangram via
  The Atlantic, 2026-07-12); 4x growth in corporate comms 2023–2025 (Barron's);
  PNAS 2025 "Do LLMs write like humans?"; arXiv 2604.02699 (shallow token bans as
  output regularisers, +6.0pp vs +3.7pp); Negation Neglect arXiv 2605.13829. These
  are all post-2022, so they justify the rule and are not style exemplars.
- **related_skills:** `terminology-corrector`, `project-documentation`,
  `grounded-citations`.

## 3. `~/.hermes/bin/prose-lint`

**Governs the book: yes, for prose not yet in the book.** A 145-line Python program. It
reads a file or standard input, prints `line N  label: text` for each hit, and
exits 1 when it finds one. It never rewrites.

- **Tells it decides:** the headline title line (a bolded line containing ` — `
  or `: ` used as a reveal); the reversal family, including the cross-sentence
  form (`the point/problem/thing/issue/question/news isn't…`); the selling
  comparison (`than/unlike the/what one/you/we`); the bold-label line. The closing
  aphorism is position-gated to the last prose line and length-capped.
- **What it deliberately leaves to judgement:** short sentences are listed
  separately as candidates, because a machine cannot tell "It authenticates
  fine." from "It earned its place."
- **Its carve-outs:** quoted spans (double, curly, backtick) are ignored, so a rule
  quoted inside the prose does not trip it. `**…** ·` is exempt as the reply title
  line.
- **Its honest limit, in its own words:** a clean run is not proof, and every hit
  it reports is real.

## 3b. `./bin/bedit tells` — the repo's own measurement

**Governs the book: yes, and it is the mechanical half of every rule in the
guide.** Read-only, over `book/source/01 Musical Creativity with Perl.pdf`. It is
in `bedit/tells.py`, wired at `bedit/cli.py`, and its docstring explains why the
obvious version of it lies: a typeset PDF breaks sentences across visual lines, so
a scanner reading the extracted text counts headings as sentences, calls a Perl
comment a Markdown heading, and reports a chapter as a paragraph. Measured against
this book the naive scanner produced 41 Markdown headings that were code and a
mean paragraph of 968 words.

So it classifies each layout block by the font carrying its characters before
counting anything, joins visual lines back into paragraphs, sets headings, bullets
and glossary lines aside (and prints them so the split can be checked), and
attributes every finding to a page. `--long [N]` lists the sentences over a word
count, longest first, which is the instrument for R0; `--verbose` shows the
set-aside blocks; `--json` feeds other programs.

**One measuring tool, not two.** A parallel checker was written for this skill
before `bedit tells` was known to exist, and it was deleted. It read a Markdown
rendering of the book rather than the PDF, so it was the naive scanner the module
warns about, and two tools claiming to measure the same prose is the same failure
as two skills claiming the same trigger.

## 4. `~/.hermes/profiles/book-editor/skills/.archive/communication-style/SKILL.md` (v1.0.0, archived)

**Governs the book: partly.**

- **Never Markdown tables** — because they render badly on the owner's iPhone. This is
  a chat-channel rule. Repo docs may use tables; the book has its own typesetting.
- **Artifact-first** — durable output goes to `~/workspace/` with a descriptive
  date-stamped name. Applies to what we produce, not to the book.
- **One copy-paste item per bubble** — a chat rule.
- **Concise and direct, no performative niceness** — carries over to editorial
  notes and change reasons.
- **Self-critique before delivery** — carries over: read the guide against the
  draft before proposing anything.

## 5. `~/.hermes/skills-canonical/creative/humanizer/SKILL.md` (v2.5.1)

**Governs the book: as a diagnostic, not a rulebook.** A port of `blader/humanizer`,
built on Wikipedia's "Signs of AI writing" project. Thirty-four patterns, a
six-step task (identify, rewrite, preserve meaning, maintain voice, add soul, final
anti-AI pass), and voice-calibration input routes. Useful as a checklist when a
passage reads as machine-made. Its patterns are drawn from web and marketing prose,
and its upstream is post-2022, so it informs the diagnosis rather than setting the
register.

## 6. `~/.hermes/skills-canonical/productivity/terminology-corrector/SKILL.md` (v0.1.0)

**Governs the book: in spirit.** Correct a term in flow, explain one level deeper
than the misuse, never condescend. The book's technical vocabulary (R8, R9) is the
place this applies.

## 7. `~/.hermes/profiles/book-editor/skills/.archive/project-documentation/SKILL.md` (archived)

**Governs the book: partly.** Its `references/public-post-voice.md` is the closest
Hermes has to a published-voice guide.

- Plain declaratives, first person singular; past tense for what was built,
  present for what runs.
- Not folksy, not hype. It names the words to avoid: "game-changer", "seamless",
  "blazing fast".
- Declarative over hedged.
- Required structure: state what works, then what does not work yet, then the
  lessons with their reasons.
- Sanitisation pass before anything is published: strip private addresses, hostnames,
  ports, credential and environment names, internal paths, usernames.

The anti-hype list and the declarative-over-hedged rule carry into the book's front
and back matter. The seven standing rules in the same skill (ground claims in the
live system, never commit or push without approval, and so on) govern how we work,
not how the prose reads.

## 8. `~/.hermes/skills-canonical/research/grounded-citations/SKILL.md` (v1.2.0)

**Governs the book: yes, for its references.** Every outside claim carries an
inline marker and a Sources entry; an evidence quote comes from the extracted page

text, never from a search snippet or a paraphrase; the ledger owns the url-to-number
mapping. The book already numbers its references (`2, 98`), so this is the rule for
checking that a cited number says what the sentence claims it says.

## 9. `~/.hermes/skills-canonical/research/research-paper-writing/SKILL.md` (v1.1.0)

**Governs the book: two rules only.** Never invent a citation (its own estimate is
roughly a 40% error rate for model-supplied references); mark an unverified claim
`[CITATION NEEDED]` rather than asserting it. The rest of the skill is specific to
machine-learning conference papers and does not apply.

## 10. The profile SOUL.md files

Every profile's SOUL.md is a short identity head followed by the same generated
fleet block, and the four standing rules (Autonomy, Partnership, Generalization,
Method) now sit at the top of that block instead of in per-profile copies. Two of
them matter here.

- **Partnership** — critique is data, not displeasure; bring unrequested
  suggestions; ask a question only when the answer changes what you do.
- **Generalization** — a domain lesson is written into the domain's own skill, and
  proposed fleet-wide wording goes into a report. That rule is why this guide is a
  skill in this profile first, and why nothing here edits `fleet-rules.md`.

## 11. Excluded: the fiction and game material

the owner's instruction was to take the style guides that apply and leave the fiction
ones. These are excluded by that instruction:

- `~/.hermes/skills-canonical/ttrpg/ttrpg-voice-directive/SKILL.md` — scene-ending
  lines, show-don't-tell, "do not perform good writing", detail-over-beauty. Craft
  doctrine for narration and dialogue.
- The novelizer and GM master prompt lineages under `~/ttrpg_gm/`.
- `~/.hermes/skills-canonical/**/songwriting-and-ai-music` — lyric and prompt
  craft, not prose.

One part of the TTRPG doctrine is used, and it is used as evidence rather than as
craft: the doctrine's own rule that two style regimes must not be mixed, and that
the fleet's report rules govern work messages while play messages suspend them.
That separation is why §1 of the guide states plainly that the book's register is
neither the report register nor the fiction register.
