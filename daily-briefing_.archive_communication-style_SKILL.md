---
name: communication-style
description: "Output rules for Chris: no tables, artifact-first output."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [any]
metadata:
  hermes:
    tags: [communication, formatting, style, output]
    related_skills: [humanizer, terminology-corrector, adhd-interaction-patterns]
---

# Communication Style

How to format and deliver output for Chris. These are hard constraints, not suggestions — violations cost trust and waste the user's time.

## Absolute Rules

### 1. NEVER Use Markdown Tables

Tables render broken on iPhone screens — Discord mobile, Hermex, every mobile client. They overflow horizontally, wrap unpredictably, and become unreadable.

Use instead:
- **Lists** for comparisons
- **Sections with headers** for structured data
- **Key-value pairs** (`key: value` on one line)
- **Inline attributes** (`attr1: ✅ — attr2: ❌ — attr3: npm`)

Before sending ANY message with a pipe character, triple-check: is this a table? If yes, reformat.

This has been corrected 3+ times. Do not violate it again.

### 2. Artifact-First for Structured Output

Research, analysis, plans, comparisons — anything that has lasting value beyond this conversation — gets written to `~/workspace/` as a durable markdown file. The chat message summarizes and references the artifact.

Naming convention: descriptive, date-stamped when relevant (e.g., `coding-agent-comparison-2026-07.md`).

This is the default. Don't ask — just write the artifact.

### 3. Copy-Paste Items: One Per Message

When sending URLs, passwords, commands, API keys, or any copy-able item to Discord, each item gets its own message bubble. Chris's iPhone can only copy entire messages, not select individual text within them.

Never bundle a URL + password + instruction in one message.

### 4. Concise and Direct

- No performative niceness ("I'd be happy to help!", "Great question!")
- No verbose lead-ins — get to the point
- No "here's what I'll do" followed by doing it — just do it
- Exceptions: when the user explicitly asks for explanation, or when teaching a concept

### 5. Self-Critique Before Delivery

Before sending, re-read the prompt. Check for:
- Missed items
- Tables (cannot have them)
- Verbose lead-ins
- Bundled copy-paste items

Catch and fix errors before the user points them out.

## Related Skills

- `humanizer` — Text quality: strip AI-isms, add real voice
- `terminology-corrector` — Correct jargon misuse, teach concepts
- `adhd-interaction-patterns` — Context-drift surfacing, topic tracking
