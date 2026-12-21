# Memory eval — baseline

The score to beat. Any change to memory (consolidation pass, provider update,
embedding fix, prompt change) is measured against this line, not assumed.

```
python3 ~/.hermes/skills/memory-dream/scripts/memory_eval.py
```

## Baseline — 2026-12-05 (hybrid, current)

| metric | value |
| --- | --- |
| recall@5 (headline) | **96.2%** — 51 of 53 |
| precision@5 | 0.309 |
| MRR | 0.818 |
| strategy seen | `hybrid` 53/53 — vector + keyword merged |
| cost | $0 (no LLM judge), ~20 s wall |
| corpus | 53 questions, all grounded in `l1_records` |

Measured after the embedding migration to `gemini-embedding-001` (2048 dims) and
a full L1 re-embed. Two items still fail — `q008` (MEMORY.md budget) and
`q028` (contradiction judge) — both are crowded out by 15 vector candidates
scoring level with the keyword hit under RRF; they pass in the FTS-only run.
A second run the same day, while the L0 re-embed job was competing for the
provider quota, scored 92.5% (49/53) with two different failures — a run is
only comparable on a quiet store. Check `strategy:` in the summary line: if any
question answered `fts`, the run is not a hybrid measurement.

## Previous baseline — 2026-12-05 (FTS only, embeddings dead)

| metric | value |
| --- | --- |
| recall@5 (headline) | **90.6%** — 48 of 53 |
| precision@5 | 0.291 |
| MRR | 0.752 |
| strategy seen | `fts` 53/53 — no vector contribution |
| cost | $0 (no LLM judge), ~4.2 s wall |
| corpus | 53 questions, all grounded in `l1_records` (default store, 635 rows) |

Run: `python3 scripts/memory_eval.py` — 53 lines, one per question.

## The five misses (2026-12-05)

All five are paraphrases whose words do not appear in the record, which is
exactly what a keyword-only index cannot bridge:

- `q032` "How much space was freed for the Tahoe update?" -> `2.1 GB`
- `q036` "Where do durable artifacts go?" -> `~/workspace`
- `q038` "How much of the Google Drive is used?" -> `9.4GB/15GB` (record is partly Chinese)
- `q043` "How should the AI treat fabricated output?" -> `never simulate or fabricate`
- `q046` "Which embedding model does the memory store use?" -> `llama-nemotron`

These are the floor a working embedder should lift: with `strategy=hybrid` the
same corpus should pass them without keyword overlap. If the embedding fix
lands and recall@5 does *not* move above ~92%, the fix did not take — check
`embedding_probe.py` rather than trusting the score alone.

## How to read a re-run

- **Within ±2 points** — RRF tie-breaking noise; not a regression.
- **Down 3+ points** — a pass removed, reworded, or invalidated something the
  owner relies on. Find the newly failing ids, read their `source_record`, and
  fix the cause (usually a supersession whose successor lost the searchable
  wording). Then re-run and append the new number here.
- **Up** — record it with the date and what changed. Keep the last three
  baselines; delete older ones.

Append each measured run as one line:

```
2026-12-05  recall@5 90.6%  precision@5 0.291  mrr 0.752  strategy fts     (baseline, embeddings dead)
2026-12-05  recall@5 96.2%  precision@5 0.309  mrr 0.818  strategy hybrid  (gemini-embedding-001, L1 re-embedded)
2026-12-17  recall@5 92.5%  precision@5 0.309  mrr 0.771  strategy hybrid  (dream-pass run right after a partial L0 reembed — busy store, not a baseline)
```

The +5.6 points between the two lines is the value of the vector leg on this
corpus; keep the FTS row for comparison if the embedder dies again.

## Corpus rules

Every item needs `question`, `expect` (a short string that appears verbatim in
the source record), optional `alt`, and `source_record`. `--verify-grounding`
re-checks that the store still contains each expected answer; if it fails, fix
the corpus item, do not weaken the match. Do not add a question whose answer
you cannot point to in `l1_records` — an ungrounded item measures nothing.
