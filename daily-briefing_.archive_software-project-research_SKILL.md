---
name: software-project-research
description: "Compare external software/tools/vendors via primary sources."
version: 0.1.0
author: Hermes
platforms: [macos, linux, windows]
metadata:
  hermes:
    tags: [Research, Comparison, Evaluation, Vendors, Primary-Sources, Software]
---

# Software Project Research

Deep-dive evaluation of external software projects / vendors ("do deep research on X vs Y", "compare memory backends", "is tool Z maintained?"). The deliverable is a claim-audited comparison grounded in primary sources — repos, official docs, package registries — NOT marketing pages or prior summaries.

## When to Use

- User asks to compare two or more tools/libraries/services/plugins for their stack
- Evaluating whether an existing component should be switched (vendor/tool migration decisions)
- Any "is X maintained / does X support Y" question where the answer affects a decision
- The user hands you a prior write-up or summary and says "let's talk about that" — audit it before extending it

## Workflow

1. **Anchor the date and load the discipline skills.** `date +%Y-%m-%d` for the temporal anchor; load `temporal-anchor` (date-verify claims) and `grounded-citations` (ledger + verify gate) before extracting anything.

2. **Primary sources first.** For each candidate: web_extract the GitHub repo page (README is the ground truth), then the official docs site, then the package registry entry. Secondary sources (blog coverage, community threads) only to corroborate or find what primary sources hide.

3. **Probe package registries and repo APIs directly** — these are the most reliable metadata sources and often work when HTML pages fail (see exact commands below).

4. **Maintenance-velocity check.** Compare `pushed_at` / last publish date against today: is the project active, or quiet? Stars are vanity; last-push date and release cadence are the signal. Check BOTH the product repo and the adapter for YOUR framework.

5. **Integration reality check.** Check the host framework's official docs (e.g., Hermes' memory-providers page) for whether the tool is officially supported, bundled, or community-adapter-only. Distinguish product maturity from adapter maturity — an official product can have a fragile community adapter, and a community plugin can be the only path.

6. **Claim audit.** Separate marketing claims from engineering facts. Check benchmark disclosures (which models, which dates, which mode). Watch for metric conflation (see checklist below).

7. **Write with citations.** Register every source in the grounded-citations ledger at retrieval time, cite inline, render the Sources block mechanically, pass `verify --min-coverage 0.5`. Iterate on the verify gate — it will flag thin coverage and over-cited lines (see Evidence & citations).

8. **Deliver per this user's conventions** (see Output conventions).

## Registry & repo probes (exact commands)

npm — the registry JSON always works when npmjs.com HTML fails to extract, and carries license, maintainer, publish timeline, and the FULL README inline:

```bash
curl -s https://registry.npmjs.org/<package> -o /tmp/pkg.json
python3 - <<'EOF'
import json; d=json.load(open('/tmp/pkg.json'))
print('latest:', d['dist-tags']['latest'], '| license:', d.get('license'),
      '| created:', d['time']['created'], '| published:', d['time'][d['dist-tags']['latest']],
      '| maintainers:', [m['name'] for m in d.get('maintainers',[])])
print('repo:', d.get('repository'), '| desc:', d.get('description'))
print('README:', d.get('readme','')[:6000])
EOF
```

PyPI — same pattern:

```bash
curl -s https://pypi.org/pypi/<package>/json | python3 -c "
import json,sys; d=json.load(sys.stdin); i=d['info']
print(i.get('version'), i.get('license'), i.get('requires_python'), i.get('summary'))
print(i.get('project_urls'))"
```

GitHub repo health — stars, license, and activity in one call:

```bash
curl -s https://api.github.com/repos/<owner>/<repo> | python3 -c "
import json,sys; d=json.load(sys.stdin)
print('stars:', d.get('stargazers_count'), '| forks:', d.get('forks_count'),
      '| pushed_at:', d.get('pushed_at'), '| license:', (d.get('license') or {}).get('spdx_id'),
      '| open_issues:', d.get('open_issues_count'))"
```

Known failures to route around: npmjs.com HTML pages and reddit HTML often return empty bodies to web_extract — use the registry JSON instead; for reddit, either try old.reddit via curl or cite the search snippet (which supports only what it literally says).

## Claim audit checklist

- **Who owns it?** Two "competing" products can be one company (TencentCloud's TencentDB Agent Memory vs Tencent Hunyuan's Hy-Memory). Check orgs before framing an "enterprise vs community" narrative.
- **Metric conflation.** Exact wording matters: "70%+ fewer memories" (compaction) is NOT "70% token reduction". Quote the claim exactly and map it to what it actually measures.
- **Benchmark comparability.** Numbers from different benchmarks (WideSearch vs LongMemEval) are not comparable. Note when a vendor's number includes auxiliary mechanisms (e.g., token savings including short-term tool-log compression).
- **Disclosure.** Trust vendor benchmarks more when eval setup is disclosed (memory/answer model, judge model, eval dates, mode). Flag undisclosed setups.
- **Migration cost.** Does the alternative have an importer for the existing system's data? No importer = re-seed cost is a real decision factor.
- **Source-of-truth split.** For the user's systems: mechanics/data owned by a live system (Foundry VTT, databases) should not be duplicated into a memory backend — the memory layer holds state and pointers, not duplicates. Evaluate tools against that split.

## Evidence & citations

- Populate the grounded-citations ledger (`sources.py add <url> --title ...`) in the same batch as each extract, never from memory afterwards.
- **The verify checker treats each bullet line as ONE sentence** — semicolons do not split. Keep ≤3 `[n]` bracket citations per line or it flags over-citing; when a line would exceed 3, split it into separate sentences.
- Coverage gate: run `verify --min-coverage 0.5`; on failure, add citations to uncited prose sentences and split over-cited lines, then re-render (`render --replace-in`) and re-verify. Two failed passes with identical text = the edits didn't change anything; re-read the file first.
- Render the Sources block mechanically — never hand-type URLs into it.
- Mark genuinely unsourceable claims `[unverified]`.

## Output conventions (this user)

- Dated artifact → `~/workspace/<topic>-<YYYY-MM-DD>.md`; the chat reply summarizes, it does not duplicate.
- **NO markdown tables anywhere** — lists, sections, key-value lines only. Hard constraint.
- Lead the chat reply with corrections to any prior claims or summaries, each citing the primary source that disproves it.
- Flag vendor-reported benchmarks as vendor-reported.
- End with the 1–3 open questions whose answers would change the recommendation.
- A "plan" is not a durable artifact; only research/analysis lands in ~/workspace/.

## Pitfalls

- Trusting a prior write-up (the user's, a previous session's, or a blog's) instead of re-deriving from primary sources. Prior summaries routinely misattribute numbers.
- Treating "open-source" as "officially integrated" — check who maintains the adapter for YOUR framework and when it last moved.
- Comparing benchmark numbers across different benchmarks and presenting them as head-to-head.
- Registering sources after writing prose (reintroduces hallucinated URLs).
- Citing a search snippet for a claim that needs the page body — web_extract first.
- Forgetting the verify-loop mechanics above and burning cycles on near-miss coverage.
- **Installing the tool before the user approves.** The evaluation phase is read-only. Every tool added creates maintenance burden (updates, cache files, config drift) even if unused. Wait for explicit go-ahead. See `references/tool-evaluation-workflow.md`.
- **Recommending a technique without failure-mode analysis.** The user would rather over-research than under-research. Never shortcut to "this saves tokens" without considering false negatives, false positives, and cost inversion.

## Verification

- `sources.py verify <artifact> --min-coverage 0.5` exits 0 with no over-cite warnings.
- Artifact exists in ~/workspace/, chat reply contains: corrections with citations, a recommendation with revisit triggers, and the open questions.

## References

- `references/tencentdb-vs-hy-memory-2026-08.md` — condensed findings and the AI-DM memory-backend decision (TencentDB Agent Memory vs Hy-Memory), with revisit triggers and watch items.
- `references/tool-evaluation-workflow.md` — evaluating third-party tools against the existing stack, deciding whether to install, and cleaning up after premature installs. Use when the user asks "what do you think of X?" about a new tool.
