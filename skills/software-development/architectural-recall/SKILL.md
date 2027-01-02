---
name: architectural-recall
description: "Use when you need your own architecture docs or decisions."
license: MIT
metadata:
  hermes:
    tags: [software-development, architectural, recall]
version: 1.1.0
author: Hermes Agent
---

# Architectural Recall

## When to Use

Find your own architecture docs & design decisions.

A compact retrieval pattern for when you need to find your own design work, architecture docs, past decisions, project layouts. Use when the user says "what we built for X" or you need to locate a doc whose name/path is fuzzy.

## Protocol (use only when you actually need it)

**Default path** (fast, skip if it works): `session_search(query="<key terms>")` then verify with `read_file()`.

**When default misses** (add parallel backends in the same turn):

```
session_search(query="<terms>", limit=3)
search_files(pattern="<term>", path="~/project")
memory_tencentdb_memory_search(query="<terms>", limit=3)
```

Pick the strongest hit and read the actual source. That's it, no extra layers, no flowcharts.

## Hard rules (these are the real value)

1. **Read the file, don't reconstruct.** Never answer from a snippet summary alone. Open the document.
2. **Report what you searched.** Never claim absence from a single query miss. Say "searched sessions, memory, and files for X — no hits."
3. **Use the `@session:...` link verbatim** when citing a past session. Don't rewrite it.

## Cost guard

This pattern costs extra tool calls per lookup, that's its cost. Don't use it reflexively. Try `session_search` alone first; escalate only when that misses. A parallel 3-backend search batch costs ~2-3 more round-trips of output tokens to read results, not token-spike territory, but not free.
