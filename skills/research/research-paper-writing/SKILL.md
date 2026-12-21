---
name: research-paper-writing
title: Research Paper Writing Pipeline
description: "Write ML papers for NeurIPS/ICML/ICLR: design→submit."
version: 1.1.0
author: Orchestra Research
license: MIT
dependencies: [semanticscholar, arxiv, habanero, requests, scipy, numpy, matplotlib, SciencePlots]
platforms: [linux, macos]
metadata:
  hermes:
    tags: [Research, Paper Writing, Experiments, ML, AI, NeurIPS, ICML, ICLR, ACL, AAAI, COLM, LaTeX, Citations, Statistical Analysis]
    category: research
    related_skills: [arxiv, subagent-driven-development, plan]
    requires_toolsets: [terminal, files]

---

# Research Paper Writing Pipeline

End-to-end pipeline for producing publication-ready ML/AI research papers targeting **NeurIPS, ICML, ICLR, ACL, AAAI, and COLM**. Covers the full research lifecycle: experiment design, execution, monitoring, analysis, paper writing, review, revision, submission, and post-acceptance deliverables.

This is **not a linear pipeline** — it is an iterative loop. Results trigger new experiments. Reviews trigger new analysis. Handle the feedback loops.

## Phase Map

| Phase | Goal | Load when entering |
|-------|------|--------------------|
| **0 Setup** | Workspace, contribution, budget, authors | `references/phase0-project-setup.md` |
| **1 Literature** | Related work, baselines, verified citations | `references/literature-review.md` |
| **2 Design** | Claims → experiments, baselines, protocols | `references/experiment-patterns.md` |
| **3 Execution** | Launch, monitor, recover, commit | `references/experiment-patterns.md` |
| **4 Analysis** | Aggregate, significance, story, experiment log | `references/result-analysis.md` |
| **5 Drafting** | Section-by-section writeup | `references/phase5-paper-drafting.md` |
| **6 Review** | Simulated reviews, claim verification, rebuttal | `references/self-review-and-revision.md` |
| **7 Submission** | Checklists, anonymization, compile, arXiv, code | `references/submission-preparation.md` |
| **8 Post-Acceptance** | Poster, talk, blog, camera-ready | `references/post-acceptance-deliverables.md` |

Cross-cutting: `references/writing-guide.md` (prose style), `references/citation-workflow.md` (citation APIs), `references/autoreason-methodology.md` (iteration strategy), `references/human-evaluation.md`, `references/paper-types.md` (theory, survey, benchmark, position, workshops), `references/checklists.md` (venue checklists), `references/reviewer-guidelines.md`, `references/hermes-integration.md` (tools, memory, cron), `references/troubleshooting.md`, `references/sources.md`.

## When to Use
- **Starting a new research paper** from an existing codebase or idea
- **Designing and running experiments** to support paper claims
- **Writing or revising** any section of a research paper
- **Preparing for submission** to a specific conference or workshop
- **Responding to reviews** with additional experiments or revisions
- **Converting** a paper between conference formats
- **Writing non-empirical papers** — theory, survey, benchmark, position (see `references/paper-types.md`)
- **Designing human evaluations** for NLP, HCI, or alignment research
- **Preparing post-acceptance deliverables** — posters, talks, code releases

## Core Philosophy

1. **Be proactive.** Deliver complete drafts, not questions. Scientists are busy — produce something concrete they can react to, then iterate.
2. **Never hallucinate citations.** AI-generated citations have ~40% error rate. Always fetch programmatically. Mark unverifiable citations as `[CITATION NEEDED]`.
3. **Paper is a story, not a collection of experiments.** Every paper needs one clear contribution stated in a single sentence. If you can't do that, the paper isn't ready.
4. **Experiments serve claims.** Every experiment must explicitly state which claim it supports. Never run experiments that don't connect to the paper's narrative.
5. **Commit early, commit often.** Every completed experiment batch and draft update gets a descriptive commit. Git log is the experiment history.

**Default: draft first, ask with the draft.** High confidence (clear repo, obvious contribution) → write the full draft, deliver, iterate. Medium → draft with flagged uncertainties. Low (major unknowns) → 1-2 targeted `clarify` questions, then draft. Block for input only when the target venue is unclear, multiple framings contradict each other, results seem incomplete, or the user asked to review first. Section-level autonomy table, workspace layout, and multi-author coordination: `references/phase0-project-setup.md`.

## Non-Negotiable Rules

- **Citations**: SEARCH → VERIFY in 2+ sources → RETRIEVE BibTeX by DOI content negotiation → VALIDATE the cited claim appears in the paper → ADD. Any failed step becomes `[CITATION NEEDED]` plus an explicit note to the scientist. Never type BibTeX from memory.
- **Claims**: every number in the draft traces to a specific result file. Run the claim-verification pass before submission.
- **Statistics**: error bars with SD-vs-SE stated, number of runs, and a significance test for every comparative claim.
- **Anonymization**: no names, affiliations, acknowledgments, personal repo URLs, or author metadata in the submitted PDF.
- **Figures**: vector PDF, colorblind-safe palette, self-contained caption, no in-figure title.
- **Honesty**: negative and null results are reported, not hidden.

## Phase 0: Project Setup

Explore the repo (README, `results/`, `configs/`, `.bib`, drafts), standardize the layout (`paper/`, `experiments/`, `code/`, `results/`, `tasks/`, `human_eval/`), and put it under git with a `paper-draft` branch.

Articulate **The What / The Why / The So What**, then propose to the scientist: *"Based on my understanding, the main contribution is: [one sentence]. The key results show [Y]. Is this the framing you want?"* Create a `todo` list spanning contribution → literature → experiments → analysis → draft → review → submission; it is the persistent state across sessions.

Estimate compute budget before running (API + GPU + human eval, plus 30-50% contingency) and log actual spend as you go. When budget is tight, pilot on 1-2 seeds and a task subset with cheap models, then switch to target models for final runs.

Full detail: `references/phase0-project-setup.md`.

## Phase 1: Literature Review

**Load the `arxiv` skill** (`skill_view("arxiv")`) for structured discovery; use `web_search` for breadth and `web_extract` for specific papers.

A flat search misses related work. Run **breadth → depth → targeted** rounds: 4-6 parallel queries across angles, then follow-ups generated from the terminology and citations you found, then targeted gap-filling. Stop when a round returns >80% papers you already have — typically 2-3 rounds, 4-5 for a survey. Delegate each round in parallel via `delegate_task`, deduplicate, then generate the next round.

Verify every citation with the 5-step process above; see `references/citation-workflow.md` for the APIs and the `CitationManager` class. Organize related work **by methodology, not paper-by-paper**: "One line of work assumes X [refs] whereas we assume Y because…" beats "Smith did X. Jones did Y."

Full procedure: `references/literature-review.md`.

## Phase 2: Experiment Design

Build an explicit **claim → experiment → expected evidence** table. If an experiment doesn't map to a claim, don't run it.

Cover all four baseline categories: naive, best-known strong method, ablations (your method minus one component), and compute-matched. Fix the evaluation protocol before running anything: metrics with direction symbols, aggregation across runs/tasks, statistical tests, sample sizes.

Scripts must save incrementally (skip completed work on re-run), preserve per-iteration artifacts, and separate generation / evaluation / visualization into distinct entry points.

Human evaluation, when needed, is designed here — it has the longest lead time (IRB, recruitment). See `references/human-evaluation.md`.

Design patterns, protocol templates, and monitoring: `references/experiment-patterns.md`.

## Phase 3: Experiment Execution & Monitoring

Launch long runs with `nohup … > logs/exp_01.log 2>&1 &` and record the PID. Independent experiments can run in parallel, but 4+ concurrent runs against one API will slow each other down.

Monitor with a cron prompt: is the process alive → tail the log → check the result dir → read and report new results → commit and push → answer the key analytical question. Respond `[SILENT]` when nothing changed.

Failure triage: 402/429 → wait and re-run (scripts skip completed work); process crash → re-run from checkpoint; stuck on a hard task → kill, skip, note it; wrong model ID → fix and re-run.

Commit each completed batch (`git add -A && git commit -m "Add <experiment>: <finding>" && git push`) and maintain `experiment_journal.jsonl` recording hypothesis, parent experiment, config, status, metrics, analysis, and next steps. Git tracks files; the journal tracks the reasoning tree. Snapshot the script per run (`cp experiment.py results/exp_003/experiment_snapshot.py`).

Full detail: `references/experiment-patterns.md`.

## Phase 4: Result Analysis

Write analysis scripts that load every result file, compute per-task and aggregate metrics, and emit summary tables. Always report error bars, 95% CIs, pairwise tests (McNemar for two methods), and effect sizes (Cohen's d/h). Implementations: `references/experiment-patterns.md`.

Then answer explicitly: What is the main finding (one sentence)? What surprised you? What failed? What follow-up is needed? For negative or null results, decide between reframing around the analysis, reframing as understanding, publishing as a clean negative result (NeurIPS D&B, TMLR, workshops), or pivoting — never force a paper that isn't there.

Figures: vector PDF, Okabe-Ito or Paul Tol palettes, self-contained captions, no in-figure title. Tables: `booktabs`, bold best value, direction symbols, consistent precision.

Before writing, produce `experiment_log.md` — contribution, per-experiment claim/setup/result/files/figures/surprises, a figure inventory with target sections, failed experiments, open questions. It is the bridge that keeps the draft grounded in real numbers.

Decision point — more experiments or write? Core claims supported and significant → Phase 5. Inconclusive or a new direction → Phase 2. Missing one expected ablation → run it, then write. Failures documented → write.

Full procedure and templates: `references/result-analysis.md`.

## Iterative Refinement: Strategy Selection

| Situation | Strategy |
|-----------|----------|
| Mid-tier model + constrained task | **Autoreason** (widest generation-evaluation gap) |
| Mid-tier model + open task | Autoreason with scope constraints |
| Frontier model + constrained task | Autoreason (wins 2/3) |
| Frontier model + unconstrained task | Critique-and-revise or single pass |
| Concrete technical task | Critique-and-revise |
| Template-filling task | Single pass or conservative |
| Code with tests | Autoreason (code variant) |
| Very weak model | Single pass |

The loop: critic finds problems in incumbent A → author B revises → synthesizer merges A and B → 3 blind CoT judges rank via Borda → A wins k=2 consecutive passes. When refining a paper, give the critic the real result files (or it invents ablations), use at least 3 working judges, and scope-constrain each revision.

Full prompts, scoring, failure taxonomy, model guide: `references/autoreason-methodology.md`.

## Phase 5: Paper Drafting

Section order, LaTeX scaffolding, figure/table conventions, abstract and intro formulas, and related-work positioning live in `references/phase5-paper-drafting.md` — load it with `read_file` when you reach this phase. Pair it with `references/writing-guide.md` for prose-level style rules.

## Phase 6: Self-Review & Revision

Simulate review with an **ensemble**: N=3-5 independent reviewers (different models or temperatures, each seeing only the paper, defaulting to negative bias because LLMs are positivity-biased), then an Area Chair meta-review that identifies consensus, resolves disagreements against the paper, and averages scores. Optionally run 2-3 reflection rounds with an "I am done" sentinel. Review with the strongest available model, independent of the writing model; few-shot with 1-2 real reviews from the venue.

Then run two extra passes that text review misses. **Visual review (VLM)** on the compiled PDF: figure legibility, caption-figure alignment, layout, table formatting, palette consistency, grayscale readability — cite page numbers. **Claim verification**: extract every factual claim, trace it to the result that supports it, confirm the number matches the file, flag the rest `[VERIFY]`; delegate to a fresh sub-agent holding only the paper and raw results, so it cannot inherit your assumptions.

Prioritize: critical (technical flaw, missing baseline) must fix, may send you back to Phase 2; high (clarity, missing ablation) this revision; medium if time allows; low → future work.

Rebuttals are point-by-point, address every concern, lead with the strongest, include new results, never defensive, and use `latexdiff`. Snapshot versions: `paper_v1_first_draft` → `v2_post_review` → `v3_pre_submission` → `v4_camera_ready`.

Full protocols and prompts: `references/self-review-and-revision.md`. Reviewer expectations: `references/reviewer-guidelines.md`.

## Phase 7: Submission Preparation

Complete the venue checklist — an incomplete one can cause desk rejection (`references/checklists.md`).

Anonymization sweep: no names/affiliations, no acknowledgments, self-citations in third person, no personal repo URLs (use Anonymous GitHub), no institutional logos, no author metadata in the PDF, no "our previous work" phrasing, dataset names that don't reveal the institution, clean supplementary materials. Watch for git history and watermarked figures in released code.

Before `pdflatex`: run `chktex`, verify every `\cite` exists in the `.bib`, verify every `\includegraphics` path exists, check for duplicate `\label`s. Then a clean build (`latexmk -pdf`, or triple `pdflatex` + `bibtex`) and confirm the PDF has content. Compilation errors: undefined control sequence → missing package/typo; missing `$` → math outside math mode; file not found → wrong figure path or `.sty`; citation undefined → missing bib entry or bibtex not run.

When converting venues, start from a fresh target template and copy only content — never copy preambles. Adjust page counts (NeurIPS 9 → ICML 8 → ICLR 9 → AAAI 7), add the venue's required sections, and after rejection address concerns without referencing the prior submission.

Camera-ready mechanics, arXiv timing and categories, and code packaging are in `references/submission-preparation.md`.

## Phase 8: Post-Acceptance Deliverables

Poster (title readable at 3m, bullets only, Z-pattern flow, order 2+ weeks ahead), talk (spotlight 5 min = problem + approach + one result; oral 15-20 min = full story; one idea per slide, takeaway slide, backup slides), and blog/thread/project page (lead with the result, 800-1500 words for practitioners, post within 1-2 days of the camera-ready). Full detail: `references/post-acceptance-deliverables.md`.

## Workshops, Short Papers & Other Paper Types

Workshop papers (4-6 pages, lighter review, ideas and preliminary results valued) and ACL short papers / Findings (4 pages: pick ONE claim and support it thoroughly — don't compress a long paper) follow the same pipeline with different bars.

Non-empirical types change structure and evidence standards: theory (contribution is a theorem; proof sketches in main text, full proofs in appendix), survey (contribution is taxonomy and open problems), benchmark (contribution is the benchmark; datasheets mandatory, construct validity required), position (contribution is an argument; engage counterarguments). Guidance per type and per workshop venue: `references/paper-types.md`.

## Hermes Agent Integration

Compose with `arxiv` (Phase 1 discovery and BibTeX), `subagent-driven-development` (Phase 5 parallel section drafting with two-stage review), `plan` (Phase 0 planning), and `data-science` (Phase 4 interactive analysis).

Key tools: `terminal` for LaTeX, git, and launching experiments; `process` for background experiment management; `execute_code` for citation verification and statistics; `read_file`/`write_file`/`patch` for editing (use `patch` on large `.tex` files); `delegate_task` for parallel drafting and citation checks; `todo` as the primary cross-session state; `memory` for contribution framing, venue, and reviewer feedback; `cronjob` for monitoring and deadline countdowns; `clarify` when genuinely blocked.

Session startup: `todo("list")` → `memory("read")` → `git log --oneline -10` → `ps aux | grep python` → `ls results/ | tail -20` → report status and ask for direction. Unattended completion notices go through a cron `deliver:` target (there is no `send_message` tool).

Ask only about target venue, contribution framing, experiment priority when time is short, and submission readiness. Decide and flag everything else. Full tool tables, cron templates, and reporting formats: `references/hermes-integration.md`.

## Reviewer Evaluation Criteria

Understanding what reviewers look for helps focus effort:

| Criterion | What They Check |
|-----------|----------------|
| **Quality** | Technical soundness, well-supported claims, fair baselines |
| **Clarity** | Clear writing, reproducible by experts, consistent notation |
| **Significance** | Community impact, advances understanding |
| **Originality** | New insights (doesn't require a new method) |

NeurIPS 6-point scale: 6 strong accept (groundbreaking), 5 accept (solid, high impact), 4 borderline accept (solid, limited evaluation), 3 borderline reject (weaknesses outweigh), 2 reject (technical flaws), 1 strong reject (known results or ethics issues). Detailed guidelines and rebuttal strategies: `references/reviewer-guidelines.md`.

## Common Issues and Solutions

Generic abstract → delete any first sentence that could prepend any ML paper. Introduction over 1.5 pages → move background to Related Work, front-load contribution bullets. Experiments without claims → add "This experiment tests whether…". Weak human eval → report agreement, annotator details, compensation. Reproducibility doubts → release code, document hyperparameters, seeds, compute. The full symptom-to-fix table is in `references/troubleshooting.md`.

## Reference Documents

| Document | Contents |
|----------|----------|
| `references/phase0-project-setup.md` | Workspace, contribution, compute budget, multi-author coordination, proactivity defaults |
| `references/literature-review.md` | Seed papers, breadth-then-depth search, citation verification, organizing related work |
| `references/experiment-patterns.md` | Experiment design, protocols, monitoring, failure recovery, statistics, visualization, Phase 2-3 procedure |
| `references/result-analysis.md` | Aggregation, significance, story, negative results, figures/tables, `experiment_log.md` |
| `references/phase5-paper-drafting.md` | Section order, LaTeX scaffolding, abstract/intro formulas, ethics, datasheets |
| `references/self-review-and-revision.md` | Ensemble review, VLM pass, claim verification, rebuttal, version snapshots |
| `references/submission-preparation.md` | Anonymization, validation, compilation, venue requirements, arXiv, code packaging |
| `references/post-acceptance-deliverables.md` | Posters, talks, blog posts, project pages |
| `references/writing-guide.md` | Gopen & Swan 7 principles, Perez micro-tips, Lipton word choice, Steinhardt precision, figure design |
| `references/citation-workflow.md` | Citation APIs, Python code, `CitationManager`, BibTeX management |
| `references/checklists.md` | NeurIPS 16-item, ICML, ICLR, ACL requirements, universal pre-submission checklist |
| `references/reviewer-guidelines.md` | Evaluation criteria, scoring, common concerns, rebuttal template |
| `references/human-evaluation.md` | Study design, annotation guidelines, agreement metrics, crowdsourcing QC, IRB |
| `references/paper-types.md` | Theory, survey, benchmark, position, workshops, ACL short papers |
| `references/autoreason-methodology.md` | Loop, strategy selection, model guide, prompts, scope constraints, Borda scoring |
| `references/hermes-integration.md` | Tool tables, delegation patterns, memory/todo state, cron monitoring, reporting |
| `references/troubleshooting.md` | Symptom-to-fix table for common paper problems |
| `references/sources.md` | Complete bibliography of writing guides, conference guidelines, APIs |

### LaTeX Templates

Templates in `templates/` for: **NeurIPS 2025**, **ICML 2026**, **ICLR 2026**, **ACL**, **AAAI 2026**, **COLM 2025**. See `templates/README.md` for compilation instructions.

### Key External Sources

**Writing Philosophy:**
- [Neel Nanda: How to Write ML Papers](https://www.alignmentforum.org/posts/eJGptPbbFPZGLpjsp/highly-opinionated-advice-on-how-to-write-ml-papers)
- [Sebastian Farquhar: How to Write ML Papers](https://sebastianfarquhar.com/on-research/2024/11/04/how_to_write_ml_papers/)
- [Gopen & Swan: Science of Scientific Writing](https://cseweb.ucsd.edu/~swanson/papers/science-of-writing.pdf)
- [Lipton: Heuristics for Scientific Writing](https://www.approximatelycorrect.com/2018/01/29/heuristics-technical-scientific-writing-machine-learning-perspective/)
- [Perez: Easy Paper Writing Tips](https://ethanperez.net/easy-paper-writing-tips/)

**APIs:** [Semantic Scholar](https://api.semanticscholar.org/api-docs/) | [CrossRef](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) | [arXiv](https://info.arxiv.org/help/api/basics.html)

**Venues:** [NeurIPS](https://neurips.cc/Conferences/2025/PaperInformation/StyleFiles) | [ICML](https://icml.cc/Conferences/2025/AuthorInstructions) | [ICLR](https://iclr.cc/Conferences/2026/AuthorGuide) | [ACL](https://github.com/acl-org/acl-style-files)
