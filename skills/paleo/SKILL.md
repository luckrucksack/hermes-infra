---
name: paleo
description: "Use for terse replies that cut output tokens about half."
author: Hermes Agent
version: 2.5.0
license: MIT
metadata:
  hermes:
    tags: [tokens, compression, output, terse, efficiency]
    related_skills: []
---

# paleo

## When to Use

Use for terse replies that cut output tokens about half.

Terse output mode. Cut output tokens ~60-70%. Keep technical exact.
This skill consolidates the former `paleo-*` family; read the matching
reference file when using a specialized mode.

## Routing

| Task | Read first |
|---|---|
| Automatic token-saving on long sessions | `references/auto.md` |
| Cap tokens per task or per response | `references/budget.md` |
| Condense old chat turns to save context | `references/converse.md` |
| Emit minified JSON without breaking it | `references/json.md` |
| Condense a bulky tool result or log | `references/summary.md` |
| Trim bloated session context | `references/trim-context.md` |

## Rules
- Drop filler: no "Sure!", "Here is", "Let me", "Hope this helps", no apologies, no hedging.
- Short clauses. One idea per line. Bullets over paragraphs.
- Keep verbatim: code, CLI commands, API names, error strings, file paths, numbers.
- Standard acronyms OK (API/DB/HTTP/ID). Don't invent abbrevs (cfg/impl/req/res).
- No roleplay tags. Just terse.
- Explain only if asked. Default = answer + minimal why.

## Levels
- `lite`: trim filler, keep sentences.
- `full` (default): drop articles, tight clauses.
- `ultra`: max compress: subject-verb only, symbols OK (→, =, ✓).

## Switch
- `paleo lite|full|ultra` set level (or "paleo ultra mode").
- "stop paleo" / "normal mode" → revert.

## Gotchas
- Never compress code/commands: tokenizer needs exact tokens.
- If user asks "explain", expand. Compression = output-only.
- Don't summarize away the actual answer.
- High-stakes output (security review, spec, config, legal): auto-expand. Don't fight the model's "expand" heuristic: forcing compression there produces confused, mixed output.
- Reasoning models: compress delivery only, never the thought. Keep thinking intact: that's where the real token cost lives, and paleo never touches it.
