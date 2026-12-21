---
name: book-prose-style
title: Book Prose Style · *01 Musical Creativity with Perl*
description: "Use when editing this book's prose: register and voice."
trigger: Writing or changing prose for this book or about it: a change reason, a proposal, an editorial note, front or back matter, or a sentence of the author's you propose to change
version: 1.1.0
author: Hermes Agent
license: MIT
tags: [writing, style, editing, book, perl]
metadata:
  hermes:
    tags: [writing, style, book-editing, prose]
    related_skills: [ai-writing-tells, terminology-corrector, grounded-citations]
---

# Prose style for *01 Musical Creativity with Perl*

## When to Use

- Writing or changing any prose for this book: a change record's `reason`, a
  proposal, an editorial note, the front or back matter, or a sentence of Gene's
  you are proposing to change.
- Judging whether a passage reads as machine-written, or whether a drafted
  passage belongs in this book.
- Not for code review, the ingest pipeline, the viewer, or the verification
  engine. Not for the style sheet, which the viewer workstream owns.

Load this whenever you write or change prose for this book or about it: a change
reason, a proposal, an editorial note, the final draft's front and back matter, or
a sentence of the author's you are proposing to change. The full guide is
`docs/style-guide.md` in the repo; this file is the working copy and carries the
rules in the form you apply them.

## What this skill is not

The style sheet is a different artifact and belongs to the viewer workstream. It
is the running record of decisions made for this book (`MIDI` capitalised, the
serial comma, heading case) at `book/review/stylesheet.json`, described in
`docs/change-record-schema.md`. This skill holds the rules for how prose is
written. Do not build, write or extend the style sheet from here.

## The author, and what the prose actually measures

**Gene Boggs** wrote this book and knows his subject: a musician, software
engineer and "epistemologist-at-large" (his Perl.com bio), with five articles on
Perl.com between January 2025 and October 2026, and music and MIDI modules on
CPAN. The book grew out of those articles. The audience is narrow: algorithmic
music making in Perl, for a Perl programmer who wants to make music, with a
musician who programs as the second reader. Nothing in the book teaches Perl.

He used Claude and Gemini on cheap plans for parts of it, and he was annoyed
enough by what they produced to write the phrase into his own introduction, where
he sets the book against "black-box 'AI slop'" and for "our critical thinking".

Measured on the book by `./bin/bedit tells`, 2026-12-16:

- 28 pages, 2,388 words of running prose against 1,259 of code; 47 paragraphs
  kept of 142 layout blocks, the rest headings, bullets and glossary.
- **Lexical tells: none in real use.** Zero negative parallelism of either shape,
  zero serves-as, zero hedged asides, zero padding adjectives, zero summary
  adverbs, zero abstraction nouns, zero Markdown leakage. Four "rather than" and
  three "ensures", both legitimate here, and one "delve".
- Nominalisation: two `requires` + gerund (p9, p18), one hedged predication,
  "has the potential to" (p4).
- Triads: 26 sentences carry three items in a row, and **3 of those are all
  abstract**. All three are on page 4.

So Gene's account holds up. The slop is not in the manuscript, and the first job
is keeping it out: a passage drafted later with a model will not arrive looking
like the rest of the book. The second job is the one the numbers point at.

## The lever: the prose runs long

| | sentences | mean | variety | under 8 words | over 30 words |
|---|---|---|---|---|---|
| this book | 97 | 24.6 | 0.74 | 7.2% | 26.8% |
| Puckette, *Theory and Technique of Electronic Music* (2007) | 3,885 | 22.8 | 0.73 | 9.8% | 22.5% |
| Gene's Perl.com article | 40 | 14.8 | 0.72 | 20.0% | 5.0% |

The variety is already healthy, so "vary your sentences" buys nothing. The centre
is shifted long and the short end is thin. A book with one sentence in fourteen
under eight words does not breathe.

**R0 · Give the reader short sentences to land on, and split the long ones.**
What to weigh is where the centre of the prose sits and how often a reader gets a
sentence to land on. The numbers in the table above are where it sits today, kept
as evidence for that judgment rather than a score to bring up. Puckette's book
sits inside the same band and is not a model of brevity, so the company worth
keeping is his rather than the shortest one available. Two habits produce the
tail, both with a rule already: a triad of nominalised items welded into one
sentence (R3, R4), and a parenthetical inserted mid-clause (R6).
`./bin/bedit tells --long` lists the candidates with their pages; a few entries
are code the font splitter read as prose, so read before editing.

## The register

Plain technical exposition for a reader who wants to make music with Perl. The
author explains a thing to someone who does not know it yet, in complete
sentences, at whatever length the idea needs. Variety is the point: a long
sentence that carries a chain of reasoning, then a short one that lands it.

This is not the fleet's chat register (a reply to the owner is a report, and its
title-line and closing-section rules do not apply to a book paragraph), not the
fiction register, and not advert copy. No selling comparisons, no exclamation
marks, no `simply` or `just` standing in for an explanation. Plain is not the same
as bare: a plain sentence that says the true thing beats a graceful one that says
it approximately.

**A note about the writing talks like a person.** A change reason and every note
the author reads use ordinary words about the prose; our craft vocabulary and the
machine's voice stay out of them. A note about Perl, MIDI or the code keeps its
precise words, because that is the subject. The rule and the vocabulary to avoid
are in the `book-editor` skill, under "Notes about the writing talk like a
person".

## The author's voice is not ours to sand down

His published prose is the authority on his register: his Perl.com articles are
from 2025–2026, so they are evidence of how he writes rather than style exemplars
under the pre-2022 rule, and that is a different question. What they show: first
person and direct address, dry self-deprecation, fragments used as beats,
unembarrassed enthusiasm (`:-)`, `Whew!`), jokes in code comments (`# naming
things is hard!`), and definitions given one per line, as short as they can be.

Keep his contractions, his rhythm, his idiom (`snapping together code`, `Audio
Legos`), his emphasis and his asides to the reader. Change what is actually
wrong: a misspelling, a broken anchor, a number that contradicts the code, a term
used two ways, a sentence that cannot be parsed, a claim the verification engine
has disproved, a sentence that reads as a model's rather than his. The test is
whether the sentence is *wrong*, not whether we would have written it differently.
If the only argument is taste, drop the change. The aside to cut is the one that
interrupts a clause, not the one that ends a sentence.

## The rules

Sentence level:

- **R0 · Short sentences to land on; split the long ones.** The book's
  first-order problem. See the lever above.
- **R1 · Lead with the claim; put a negation where it carries information.** A
  contrast earns its place when it names the thing the reader would otherwise
  assume. The "it's not A, it's B" family spends attention, and a page of them is
  the tell.
- **R2 · Characters in the subject, actions in the verb.** Recast
  "requires managing multi-dimensional state" into who does what.
- **R3 · Definite, specific, concrete language.** The number over the adjective,
  the example over the generalisation, words with one clear meaning. A triad of
  abstract qualities is this rule failing three times in one sentence.
- **R4 · Omit needless words.** Every qualifier that dilutes, every phrase that
  can be a word.
- **R5 · Vary sentence length and structure.** Already healthy here at 0.74; do
  not flatten it, and do not chase variety the book has.
- **R6 · Keep related words together; put the emphatic word last.** A
  parenthetical inserted mid-clause is the commonest way this book stretches a
  sentence past thirty words.
- **R7 · Active voice, except where the passive is the better choice.** The
  passive is right for an unknown actor or an emphatic object. Do not blue-pencil
  every one.

Terms and facts:

- **R8 · One term for one concept, everywhere.** Where two forms compete, the
  style sheet carries the ruling and the change cites it.
- **R9 · Define a term at first use, with its unit; cross-reference forward.**
  The physical picture, then the formalism, then the unit (hertz, decibels).
- **R10 · Separate the theory from the implementation.** The idea must be
  statable without naming a software package; the package comes after, marked as
  one way to do it.
- **R11 · Say what the book is and is not, and name the reader's required
  background.** An explicit "this is not a how-to manual" is information.

Code and apparatus:

- **R12 · Code is prose too.** 1,259 of the book's words are code. Names that say
  what they hold, comments that add something, comment and code in agreement, no
  over-commenting.
- **R13 · A code correction is proposed only after the code has been proved
  wrong.** Gene is an expert programmer and a wrong correction costs more than a
  missed one. Read the code from more than one angle first: the module may
  document the behaviour, the surrounding lines may supply what this line looks
  to be missing, a newer Perl may make the idiom legal, the construction may be
  deliberate. Then prove the defect by running it under the interpreter the book
  names, and put the input, output and exit status in the `claim` reason. Where
  it cannot be run, record a query, not a defect.
- **R14 · Every change record is written to be checked.** The `reason` names what
  is wrong in one sentence and adds information; a `claim` reason carries the
  working: inputs, computation, output, what the book says instead.

Each rule's source is in `references/pre-2022-sources.md`, and the Hermes rules
this one extends are in `references/hermes-rule-inventory.md`.

## Keeping machine writing out of a new passage

The manuscript is clean, so this is a guard for what gets drafted next. The field
guide is Wikipedia's *Signs of AI writing* (December 2026): the commonest signs are
structural: leaked Markdown, edit-summary voice, hedged disclaimers about
sources, vague claims of connection. The rule of three and negative parallelism
replaced the lexical tells.

**Two instruments, and neither decides anything.** A rate measures a text and lets
it be compared with a reference; that is what `bedit tells` reports. A checklist
finds a candidate inside a sentence, and it is the only instrument a proofreader
hunting slop from memory has. The full checklist, with what the book already
contains in each row, is §7b of `docs/style-guide.md`.

**The standard for every row, including the pattern the owner dislikes most:** one
instance is fine and forty is a diagnosis, and an instance that is there for a
good reason can stand. The reason is the test, not the count. Negative
parallelism's band is 0.5 per 1,000 words and this book is at 0.00.

Start with these, in order: Markdown that leaked into prose (`**bold**`, `##`,
backticks, `[link](url)`, pipe tables); edit-summary voice ("In this section we
will explore…"); hedges about sources ("it's worth noting", "arguably"); vague
connection verbs ("underscores", "highlights the importance of", "plays a crucial
role"); `serves as` where `is` belongs; a triad whose third item exists to
complete a shape. Then read the sentence twice, because the second reading is
where the decision happens.

A lead carries less weight than a measurement: *The Atlantic*'s report of
"matters", "load-bearing" and "it's worth mentioning" as Claude tells is one
writer's impression, recorded with its provenance and weighted below anything
measured. No model-version lists; the tells are properties of a text.

## Four worked rewrites

The author's sentences, from the typeset book, each with its page. Each rewrite
keeps his vocabulary, his lists and his rhythm.

### Page 4: the abstract triad and the hedged predication (S9, R3, R4)

> A central rule of musical programming is that thoughtful, intricate, or elaborate
> logic creates more engaging music. … Programs with layered rules, creative
> variation, and smart constraints generate music that has the potential to excite
> the listener.

Three adjectives that mean nearly the same thing, a triad of nominalised
qualities, and a claim propped on `has the potential to`:

> Music rewards detail. A program that varies its rules, its rhythms and its
> dynamics holds a listener longer than one that repeats a bar forever.

### Page 4: the template paragraph (S1, S3)

> While books exist on music theory and creativity, and books exist on musical
> computer programming, few resources directly address creativity itself in code.
> Music programming tutorials often stop at basic MIDI output or standard data
> structures, without showing how to compose with complex variation, structural
> evolution, and artistic intent.

`While X and Y exist, few Z`, with `books exist` twice, then `tutorials stop at X,
without showing Y` carrying the third abstract triad. No banned word, no
ungrammatical sentence; the paragraph is assembled rather than written.

> Books on music theory and books on musical programming rarely meet, and the
> reader who wants to write music in code is left to join them alone. A tutorial
> will show you how to emit a MIDI note and then stop. This book takes the next
> steps: writing music with variation, letting a piece evolve, and knowing why you
> made the choices you made.

### Page 9: split the sentence, and let the list be a list (R0, R6). 41 words:

> A music program moves sequentially through distinct phases: setting up the
> environment and variable scoping, executing loops and variation subroutines to
> build-up state in memory (often with a musical score object), and handling file
> I/O to write out MIDI files.

> A music program moves through three phases. First it sets up the environment and
> its variables. Then it runs loops and variation subroutines, building up state in
> memory, usually a score object. Finally it writes that score out as a MIDI file.

Mean sentence length drops from 41 to 11, the reader gets four places to stop, and
nothing is lost.

### Page 6: restore his own sentence (R2, R3, R4)

> In code, a musical note can be described as a multi-dimensional vector of numeric
> things like pitch (high or low), duration (long or short), and velocity (loud or
> soft)

He wrote this sentence first, in "Adventures in Real-Time MIDI" (October 2026),
and he is the authority on how he says it:

> A note is a little vector of a pitch (high or low) and a duration (long or short).

The draft kept his word `vector` and inflated it: `multi-dimensional`, `of numeric
things like`, and a third item appended to his two.

> A note is a little vector: a pitch (high or low) and a duration (long or short).
> Velocity (loud or soft) is the third number MIDI adds.

**When the contrast stays.** Page 20: a sustained note sounds "warm and expressive
rather than static and unchanging". The contrast is the information: a fixed
pitch is what the reader's program produces by default, so it stays. A checker
firing on `rather than` would flag a sentence doing its job, which is why R1
describes a quality and the checks count rates.

## The mechanical half

**`./bin/bedit tells [--verbose] [--long [N]] [--json]`** measures this book and
is the mechanical half of every rule above. Read-only. It splits code from prose
by font before counting anything, attributes findings to pages, and prints what it
set aside so the split can be checked rather than trusted. Measuring this book's
prose without that split gives a wrong number: a naive scan produced 41 Markdown
headings that were Perl comments and a mean paragraph of 968 words.

**`~/.hermes/bin/prose-lint <file>`** (or `-` for stdin, `pbpaste | prose-lint -`)
reads prose not yet in the book: a proposed replacement, a change reason, an
editorial note. It reports four shapes (a hook-style title line, the reversal
family including the cross-sentence form, a selling comparison, a bold label doing
a sentence's work), names the line and the tell, and rewrites nothing. It reports
and exits 0, so it reads as a nudge; `--strict` makes it exit 1 where a hook wants
a gate. It ignores quoted spans so a rule quoted inside prose does not trip it.

**Neither can decide** whether a description is finished, whether a sentence is
clear, whether a term is consistent, whether a contrast carries information,
whether a paragraph breathes, whether a comment matches its code, or whether a
sentence is the author's or a model's. Both count; the rules are decided by
reading, and a clean run is not a pass.

## The seam with the style sheet

When a change enforces a decision the sheet already records, cite the entry by
name. When a change is about the quality of a sentence, this guide is the
reference. A `consistency` or `style` change that gets accepted is what files a
decision into the sheet, and its `reason` becomes the entry's reason, and the viewer
workstream owns that write, not this skill.
