# Common Issues and Solutions

Symptom-to-fix table for the problems that most often block a paper: generic abstracts,
overlong introductions, experiments without explicit claims, missing significance testing,
scope creep, resubmission after rejection, missing broader-impact statements, weak human
evaluation, reproducibility questions, theory papers without intuition, and negative results.

Load this when a reviewer, advisor, or your own read-through surfaces one of these symptoms.

---

## Common Issues and Solutions

| Issue | Solution |
|-------|----------|
| Abstract too generic | Delete first sentence if it could prepend any ML paper. Start with your specific contribution. |
| Introduction exceeds 1.5 pages | Split background into Related Work. Front-load contribution bullets. |
| Experiments lack explicit claims | Add: "This experiment tests whether [specific claim]..." before each one. |
| Reviewers find paper hard to follow | Add signposting, use consistent terminology, make figure captions self-contained. |
| Missing statistical significance | Add error bars, number of runs, statistical tests, confidence intervals. |
| Scope creep in experiments | Every experiment must map to a specific claim. Cut experiments that don't. |
| Paper rejected, need to resubmit | See Conference Resubmission & Format Conversion (Step 7.7 in `submission-preparation.md`). Address reviewer concerns without referencing reviews. |
| Missing broader impact statement | See Step 5.10 in `phase5-paper-drafting.md`. Most venues require it. "No negative impacts" is almost never credible. |
| Human eval criticized as weak | See Step 2.5 in `experiment-patterns.md` and `human-evaluation.md`. Report agreement metrics, annotator details, compensation. |
| Reviewers question reproducibility | Release code (Step 7.10 in `submission-preparation.md`), document all hyperparameters, include seeds and compute details. |
| Theory paper lacks intuition | Add proof sketches with plain-language explanations before formal proofs. See `paper-types.md`. |
| Results are negative/null | See Phase 4.3 in `result-analysis.md` on handling negative results. Consider workshops, TMLR, or reframing as analysis. |
