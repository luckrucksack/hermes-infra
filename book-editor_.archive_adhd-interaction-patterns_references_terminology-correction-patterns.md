# Terminology Correction Patterns (for `terminology-corrector` skill)

This file lives under `adhd-interaction-patterns` because corrections happen within ADHD drift. The `terminology-corrector` skill is user-created (locked from agent edits), so correction patterns get documented here.

## Common Corrections Made for This User

| User filler | Correct term | Brief explanation |
|---|---|---|
| "thing" / "stuff" (vague) | The specific noun | MCP server, tool definition, JSON schema, context window, API endpoint, prompt budget, provider, model, fallback chain |
| "the whatever thing" | Component name | Name the actual tool/component/service |
| "that composio thing that was flooding" | MCP tool definitions loaded into context | 77 individual tool schemas, ~40K tokens of overhead |
| "the thing that got deleted" | Log rotation gap from update | `agent.log` rotated, old log became `.1`, new log starts fresh — user perceives absence |
| "the thing that checks every message" | `tool_search` deferred loading mechanism | Keeps deferred tools out of context until explicitly needed |

## Teaching Pattern for This User

When this user asks about something they've heard of:

1. Name it precisely
2. Give the category (is it a tool? a protocol? a service? a port?)
3. Explain what it does in one sentence in plain English
4. Explain why it matters to *them* — connect to their setup
5. Offer to go deeper with `/teach`

They prefer: action > deliberation, teaching > hand-holding, knowing > being told.

## The Composio MCP Explanation (Green Path)

This specific explanation worked well — use it as a template for explaining any integration service:

1. **What it is**: "Composio is an MCP (Model Context Protocol) bridge service — think of it as the middleman that connects Hermes to external apps"
2. **What it exposes**: "It surfaces those apps as tools Hermes can use"
3. **The specific problem**: Google Drive → 77 individual tool definitions, each with a JSON schema describing parameters
4. **The cost**: "~40K tokens of tool definitions loaded into the prompt on every API call"
5. **The fix**: "v0.19 deferred loading — they're held back until you actually need Drive"
6. **The bypass**: bridge script at `~/.hermes/scripts/composio_drive.py`
