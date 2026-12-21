# Evidence and origins — harness-retro

## The paper

Christoph Treude, Sebastian Baltes. "How Do Coding-Agent Harnesses Self-Evolve? An Empirical Study of Retrospective Adaptation." arXiv:2610.34938, cs.SE + cs.AI, submitted 2026-10-26. Artifact: doi.org/10.5281/zenodo.23653700.

Studied Matt Pocock's `/retro` skill (github.com/mattpocock/skills, MIT, commit b0618bc at study time; current main fetched 2026-12-17). Claude Code 2.1.295 / Opus 5.5 on 30 SWE-bench Verified issues, fresh Docker container per issue, /retro run after the task session.

## Numbers the skill's rules rest on

- 125 proposals across 30 sessions (2–6 each). Mechanism split: executable check 38, navigation pointer 24, instruction 21, information access 20, tool/config 12, none 10.
- Trigger split: 101 experience-driven, 19 prior-driven, 5 weak. Lint accounted for 18 of the 19 prior-driven; only 9 of the 38 executable checks could report failure in the task environment as written (28 needed absent tools or hooks that never fired).
- 24 proposals implemented; 12 adaptations evaluated in 13 transfer events (each: 5 sessions with, 5 without, fresh containers, same prompt; issues chosen to reproduce the targeted problem; 3 adaptations also run on control tasks).
- 7 informative events (≥3 of 5 original-harness sessions encountered the problem). Outcomes: 2 eliminated the targeted action (5/5 → 0/5); 1 reduced it (5/5 → 2/5); 4 showed no reduction; 1 comparison adaptation (pre-commit config, prior-driven) was never read or run by any session.
- Coverage was the discriminator: both eliminating adaptations covered the instances later sessions actually encountered; all four no-effect cases involved incomplete lists (failures absent from the transferred known-failures files).
- Costs: task success differed by at most one session in every event. The SymPy CLAUDE.md that removed the failed pytest call also bundled "run the CI lint checks before finishing" — every adapted session ran them; median elapsed time rose 88 → 156 s. On one Sphinx control task it went 82 → 245 s.
- Conclusion (paraphrased): self-evolution needs ways to establish whether a change helps on later tasks and to revise or remove changes that do not; evaluation must check whether the targeted problem arose, whether the agent consulted the adaptation, and whether its actions changed.

## Threats / scope

Selection of evaluation issues that reproduce the problem overestimates how often an adaptation would help on arbitrary tasks. Five sessions per harness, seven informative events: the counts describe these cases. Implementations ran in the same containers as their originating sessions, so transferred files could carry context absent from the proposal text. Labeling was not fully blind. One agent, one version of /retro, environment problems only — navigation and coding-convention adaptations were not evaluated.

## The original skill (summary, current main)

`/retro` instructs: read the session's primary sources; look for improvement candidates in categories — navigation, automated checks (read the repo's existing check command first; an un-linted repo is itself a finding), coding standards (mechanical violations get a check, judgement calls go to the review agent), global AGENTS.md (move steering out of it where possible), tool economy, no-ops in steering files, information access; present candidates in order of severity. Its reference notes: review agents have the least context pressure, so standards enforcement belongs to review, not implementation; CLAUDE.md/AGENTS.md should be used sparingly, mostly for navigation pointers.

## Mapping to this fleet

| Study term | This fleet |
|---|---|
| harness | SOUL / fleet-rules / skills / scripts / configs / hooks / launchd gates / repo AGENTS.md + CI |
| CLAUDE.md, CODING_STANDARDS.md | SOUL + fleet-rules (always-on), skills (load on trigger), repo AGENTS.md |
| session, later issue from the same repository | Hermes session or workstream, later sessions in the same area |
| hooks / CI / pre-commit | `~/.hermes/bin` gates, launchd WatchPaths, repo tests + CI |
| human selection and evaluation | the user decides direction; the coordinator lands gated files; the ledger drives evaluation |

## Related papers (context, not folded into the skill)

- arXiv:2604.11088 — "Guardrails beat guidance": random community rule files and curated rules showed the same pass rate on 58 SWE-bench Verified tasks. Prose rules are weak; checks are strong.
- arXiv:2605.30621 — "Harness updating is not harness benefit": updating ≠ benefit; the same lesson from a different harness.
- arXiv:2601.20404 — AGENTS.md files cut median wall-clock on 124 PRs (99 → 70 s), the strongest positive result in the related work.
