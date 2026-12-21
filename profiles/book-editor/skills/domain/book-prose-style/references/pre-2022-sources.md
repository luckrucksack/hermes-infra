# Sources for the book's prose rules

Two lists, answering two questions. the owner's instruction was to take prose
exemplars from before 2022, when the generative models arrived and changed what
ordinary prose looks like. That governs the first list. The second is evidence
about machine writing, which is not an exemplar of anything, so the date cap does
not apply to it.

## A. Style exemplars, pre-2022

| source | date | read how | what it contributed |
|---|---|---|---|
| William Strunk Jr., *The Elements of Style* | 1918 | Project Gutenberg, eBook #37134, full text | Rule 11 (positive form) → R1. Rules 12–14 (definite language, omit needless words, avoid loose successions) → R3, R4, R5. Rules 16, 18 (keep related words together, emphatic word last) → R6. Rule 10 (active voice) → R7. The licence to break a rule with compensating merit → §12. |
| Strunk & White, *The Elements of Style* | 1959 | quoted in Pinker 2014 | "Write with nouns and verbs" → R2. |
| Joseph M. Williams (rev. Joseph Bizup), *Style: Lessons in Clarity and Grace*, 11th ed. | 2014 (1st ed. 1981) | the Ten Principles, verbatim with page references | Principle 2 and 3 (characters as subjects, actions as verbs) → R2. Principle 5 (old before new, keep related words together) → R6. Principle 8 (affirmative over negative) → R1. |
| William Zinsser, *On Writing Well* | 1976, 30th anniv. ed. 2006 | a published study summary of the book, not the book's own pages | Clutter and "strip every sentence to its cleanest components" → R4. Pruning qualifiers, active verbs, contractions, unity, rewriting → R4, R5, R7, §9. |
| Steven Pinker, *The Sense of Style* | 2014 | prologue and the chapter on usage | Classic style as a window onto the world → §4. The curse of knowledge → R11. Usage rules as folklore, and the copy editor who blue-pencils every passive → R7. |
| Francis-Noël Thomas & Mark Turner, *Clear and Simple as the Truth* | 1994, 2nd ed. 2011 | the companion site at classicprose.com | Classic style as presentation; the reader competent to recognise the truth; choices made silently → §4. |
| Brian W. Kernighan & P. J. Plauger, *The Elements of Programming Style* | 1974, 2nd ed. 1978 | the rule summary in the appendix, via a study of the book | "Write clearly — don't be too clever"; "Say what you mean, simply and directly"; "Use variable names that mean something"; "Don't just echo the code with comments — make every comment count"; "Make sure comments and code agree"; "Don't over-comment" → R12. |
| Google developer documentation style guide | archived 2021-01-16 | the tone and sentence-structure pages, via the Wayback Machine | Voice and tone; active voice and its exceptions → R7. "Choppy or long-winded sentences"; "starting all sentences with the same phrase" → R5. |
| Microsoft Writing Style Guide | archived 2021-01-10 (welcome), 2021-01-03 (top 10 tips) | the welcome and word-choice pages, via the Wayback Machine | Top 10 tips; simple words and concise sentences → R3, R4. "Use one term consistently to represent one concept" → R8. |
| Curtis Roads, *Composing Electronic Music* | 2015 | the preface | Stating scope and non-scope; precise vocabulary as an explicit goal → R11. |
| Gareth Loy, *Musimathics*, vol. 1 | 2006 | the PDF hosted at truthcloud.net | Definition with its unit at first use, and forward cross-reference: "Frequency is measured as cycles per second. The unit of one cycle per second is hertz (Hz) (see section 4.3.1)" → R9. |
| Miller Puckette, *The Theory and Technique of Electronic Music* | 2007 | the full PDF, msp.ucsd.edu/techniques/latest/book.pdf | Theory separated from implementation in each chapter → R10. The reader's required background named → R11. **And the sentence-length baseline in the guide's §6**: 87,573 prose words, mean sentence 22.8, variety 0.73, 9.8% under eight words, 22.5% over thirty. |

Two provenance notes, so nothing here is taken on faith. *The Computer Music
Tutorial* (Roads, 1996) was the source asked for on this book's own subject; its
text is not obtainable online, so the music-technology rules come from Roads'
later preface, from Loy and from Puckette, all read directly. The Zinsser extracts
were read from a published study summary rather than the book's own pages, and are
marked so a reader can check them against the 1976 text.

The Puckette numbers are the one place a style exemplar is also a measurement. The
mean and the shares come from splitting the extracted PDF text on sentence
boundaries and counting words, the same way `./bin/bedit tells` counts the book's.
They are not a like-for-like comparison with the book — a PDF extraction carries
headers and display equations that the font-aware split removes from the book's
count — so the comparison in §6 is directional, and the honest reading is that the
book's centre sits two words above a comparable technical book's and its short end
is two and a half points thinner.

## B. Evidence about machine writing, post-2022

| source | date | weight | what it contributed |
|---|---|---|---|
| Wikipedia, *Signs of AI writing* | read 2026-12-16 | **high** | The field guide, and the source of the ordering in §7: structural signs first (leaked Markdown, edit-summary voice, hedged disclaimers about sources, vague claims of connection), then the rule of three and negative parallelism as the tells that replaced the lexical ones. Also the em dash's move to the historical list, covering 2022 to September 2026 → S2–S5, S7, S9. |
| The research file the owner supplied on current AI-writing tells | 2026-12-15 | **high** | The structural material above, and "serves as" standing in for "is" in GPT and Gemini output → S8. Its model-by-model section is dropped: it covers models that no longer exist, and S10 rules out model-version lists. |
| *The Atlantic*, on Claude's verbal tics | 2026 | **low, a lead** | "matters", "load-bearing", "it's worth mentioning" as tells. One writer's impression rather than a measurement, so it is recorded with its provenance and weighted below everything measured → S11. |
| Pangram and arXiv studies of negative parallelism frequency | 2026 | **context only** | Roughly 3x frequency in model prose; shallow token bans act as output regularisers rather than removing the habit. Justifies a rate rule; supplies no rule of its own. |
| Gene Boggs, five articles on Perl.com | Jan 2025 – Oct 2026 | **authority on his voice** | First person and direct address, dry self-deprecation, fragments as beats, enthusiasm, definitions one per line. Used in §3 and in the fourth worked rewrite. Not an exemplar under the pre-2022 rule, which is a different question from how this particular author writes. |

## C. The book's own measurements

Produced here rather than read: `./bin/bedit tells` over `book/source/01 Musical
Creativity with Perl.pdf` on 2026-12-16. The numbers are in the guide's §5 and §6,
and the tool reproduces them. The comparison rows for Gene's article and for
Puckette were computed the same way over their own text, in the scratch directory,
for calibration only.
