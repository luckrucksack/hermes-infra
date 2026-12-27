---
name: model-weights-licence-audit
description: Use when adopting an ML model — read the weights clause.
version: 1.0.0
author: Music
license: MIT
metadata:
  hermes:
    tags: [licensing, ml, due-diligence, oss]
    related_skills: [research-before-building, complete-removal]
---

# Model weights licence audit

## When to Use

Load this whenever a plan, table or dependency list names an ML model, checkpoint or pretrained
weight file — before the model is adopted, and again before it is bundled, redistributed or made the
default path. Also load it when someone else (or a previous turn) reports a model's licence and you
are about to build on that report.

A repo's `LICENSE` file covers the **code**. Model weights are a separate work with a separate grant,
and the clause that governs them is frequently **not** in `LICENSE`.

## Rule

A licence claim is not a finding until you have read the clause that covers the weights and quoted it
verbatim. "MIT including weights" without that quote is a fabrication, even when the repo badge says MIT.
A claim that reads correct, passes a glance, and is wrong on the one clause that decides the
architecture is the failure mode that costs a plan revision — check the clause that actually binds.

## Procedure

1. Read `README.md` fully, not just the badge. The carve-out usually lives in a `## License` section.
2. Read `LICENSE` and diff it against the README's claim. Silence in `LICENSE` is not permission.
3. Locate the weights: committed (find the `.pt`/`.ckpt`/`.sdict`), or fetched at runtime (grep for
   `hf_hub_download`, `torch.hub`, a CDN URL). A committed blob is covered by the repo licence unless
   carved out; a separately-hosted blob is a separate work with default all-rights-reserved.
4. Classify into exactly one of four states, and write the state into the decision doc:

| State | Meaning | May we bundle? |
|---|---|---|
| **Granted** | an explicit sentence licenses the weights | yes, with attribution |
| **Uncarved** | weights in the licensed repo, no carve-out | yes, but cite it as inferred |
| **Carved out** | README restricts the weights (NC, research-only) | **no** — fetch at runtime, show the clause |
| **Unstated** | separate blob, nothing said | **no** — default copyright applies |

## Pitfalls

- **The README carve-out is invisible to a licence badge and to the GitHub API.** The API returns the
  `LICENSE` file's SPDX id; it will happily report `MIT` for a repo whose weights are non-commercial.
- **"Non-commercial research purposes" is narrower than "personal use".** A hobbyist using a tool is
  not obviously doing research. Do not upgrade the grant when restating it.
- **A hosted model card is the only place a HF checkpoint's terms are declared.** If you cannot read
  it, the state is *Unstated*, not *MIT* — but before recording "unreadable", test the endpoint
  itself. A `401` on a known-public repo (`openai/whisper-large-v3`) means the host is broken; a `401`
  on one repo usually means **that repo id does not exist**. `facebook/demucs` returns 401 because
  there is no such repo — Meta's Demucs weights ship in the GitHub repo, not the Hub. Run
  `api/models?search=<name>` to find the real id before concluding a card is gated. A typo is not an
  access block, and "the host is blocked" recorded as fact sends the next reader down the wrong path.
- **Training-data caveats travel with the weights.** Beat This! ships MIT weights and still warns that
  some training files are copyrighted or limited-CC and puts that assessment on the user.
- Audit every model in the table, not the one under discussion. A stack is as restricted as its worst row.

## Consequence for architecture

Do not search for a clean library that does not exist. Decide the legal *shape* of the tool instead:
MIT code, weights never committed, fetched by the user after an explicit acknowledgement that prints
and records the clause. Then the default path must be permissive, and the restricted model is an opt-in
accuracy tier — never a silent download.
