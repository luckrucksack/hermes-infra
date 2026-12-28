# Free agent-engineering sources

Primary sources worth reading if you are building agent machinery, checked against
the live pages on 28 December 2026.

This exists because of a wrong turn worth recording. Chris asked for "the skills
list that professor from the university put out", then "the 25 free agentic ai
tools or plugins she published". A search resolved that to Alex Pawlowski's "25
Best Free AI Agents" (The Strategy Stack, 26 October 2026): the count matched, the
free framing matched, the university matched. The pronoun did not, and that was
the tell. On 28 December he pointed at the actual source: a video about Stanford's
free agentic AI course.

## Stanford CS329Z, Engineering AI Agents

The course, free in full. Diyi Yang posted the materials on 20 December 2026.

- Course site and schedule: https://cs329z.stanford.edu/
- Logistics, prerequisites, AI policy: https://cs329z.stanford.edu/logistics.html
- Slide decks, one PDF per lecture: `https://web.stanford.edu/class/cs329z/slides/lectureNN.pdf`
  for NN 01 to 19. Seventeen are live; lecture14 and lecture16 return 404.
- Homework 1, build a harness from scratch: https://github.com/cs329z/assignment1-harness
- Homework 2, write an evaluation task: https://github.com/cs329z/assignment2-harness
- Lecture 5 framework code: https://github.com/cs329z/lecture5-frameworks
- Playlist: https://www.youtube.com/playlist?list=PLPRcF5HR02_U
- Instructors: Diyi Yang, Michael Ryan, John Yang. Autumn 2026, Mon/Wed, Skilling
  Auditorium.

Nineteen lectures are scheduled and the playlist carried eighteen videos when read
on 28 December. Both homeworks are MIT licensed. The only thing enrolment buys is
grades, office hours, the forum, and the Canvas recordings; the materials
themselves need no sign-up.

### What it covers, and where this fleet already does it

| Lecture | Topic | In this fleet |
| --- | --- | --- |
| 01 | What agentic systems are | `doctrine.md`, `SOUL.md`, `ARCHITECTURE.md` |
| 02 | Context engineering | compaction, `cache/pruned`, `paleo-*` |
| 03 | Retrieval and RAG | searxng, `web_extract`, codegraph |
| 04 | Tool use and function calling, MCP | `native-mcp`, camofox, conduit |
| 05 | Frameworks, open-source harness tour | `dspy`, `opencode-delegation`, `antigravity-delegation` |
| 06 | Design patterns, context management | pruning, observation masking, `hermes-tool-load-audit` |
| 07 | Memory architectures | `memory-tencentdb` (four layers), `memory-dream` |
| 08 | Multi-agent systems and why they fail | `subagent-driven-development`, kanban, workstreams |
| 09 | Optimization | `dspy`: MIPROv2, OPRO, TextGrad, GEPA |
| 11 | Data for agentic systems | session history, `memory-dream` |
| 13, 15 | Evaluation, LLM-as-judge, harness design | `harness-retro`, `evaluating-llms-harness`, `gui-practice` |
| 17 | Safety, prompt injection, sandboxing | the permission model, gates, `broken-first-then-fix` |
| 18 | Coding agents, scaffolds as design decisions | `code-doctrine`, `opencode-delegation` |
| 19 | Proactive agents, mixed initiative | cron as last resort, `conduit_watch_report` |

The two homeworks are the part worth reading. Homework 1 builds an agent harness
with no framework: tools, a terminal, memory, a human approval step, context
compaction, and a spending cap set through `CS329Z_BUDGET_USD`. That is this
fleet, described from the other end, and it reads better as a design review than
as an exercise. Homework 2 asks for a fair evaluation task defined by four things:
the request, the environment, the stopping criteria and the scorer. `harness-retro`
uses the same four when it deletes a rule and re-runs the task.

Readings worth pulling directly, since they are the same sources doctrine already
leans on: Anthropic's "Effective Context Engineering for AI Agents", "Building
Effective Agents" and "Demystifying Evals for AI Agents"; LangChain's "Context
Engineering"; Packer et al. on MemGPT; Cemri et al. on why multi-agent LLM systems
fail; Zaharia et al. on the shift from models to compound AI systems.

## Stanford CS329A, Self-Improving AI Agents

https://cs329a.stanford.edu/. Autumn 2025, replayed. Nine lectures, about ten
hours, on test-time compute scaling, verifiers, RL post-training, agent memory,
long-horizon evaluation. Instructors Azalia Mirhoseini and Aakanksha Chowdhery.
The guest sessions (Denny Zhou, Thang Luong, Misha Laskin, Danny Driess) are not
in the published set.

If you want to watch rather than read, watch this one. CS329Z's lectures are on
the playlist, but CS329A is the theory underneath the same practices.

## Others in the same space

- CMU 11-768, AI Agents: the only course recording as it happens, with public
  slides and a runnable first assignment.
- Stanford CS146S, The Modern Software Developer: no video ever, decks public.
  The practice track for working inside coding agents.
- MIT MAS.S60, Multimodal AI: agents get two sessions out of twenty-eight.

## What is not free anywhere

Grades and feedback, assignment starter code beyond the first, API and compute
credits, discussion and office hours, and most guest lectures. Every course here
keeps those behind enrolment. The substitute is to publish your work and ask for
review, which is worse but not nothing.
