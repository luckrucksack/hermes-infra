# Composio MCP Reconnection Bug

## Pattern

Composio's `backend.composio.dev` MCP endpoint exhibits a recurring failure cycle:

```
1. Gateway starts → Composio connects successfully → "registered 77 tool(s)"
2. Self-probe fires (every ~300s) → reconnection attempt
3. Reconnection fails: "unhandled errors in a TaskGroup (1 sub-exception)"
4. Server parks for 300s → self-probe fires again → fails again → parks again
```

The initial connection always works. Every subsequent reconnection probe fails.

## Actual Log Evidence (2026-07-14)

```
01:21:40 — MCP server 'composio' (HTTP): registered 77 tool(s): GOOGLEDRIVE_*
01:24:30 — MCP server 'composio': attempting revival from parked state
01:24:31 — MCP server 'composio' failed after 5 reconnection attempts, parking
01:29:31 — MCP server 'composio': attempting revival from parked state
01:29:31 — MCP server 'composio' failed after 5 reconnection attempts, parking
```

Three successful registrations (01:09, 01:18, 01:21) followed by two parked-failure cycles. The pattern repeats indefinitely.

## Root Cause

The `TaskGroup` error is likely a bug in either:
- The MCP Streamable HTTP transport's reconnection logic (protocol negotiation mismatch on reconnect)
- Composio's server-side session handling (doesn't handle reconnection cleanly)

**We cannot fix this from Hermes's side.** Restarting the gateway forces a fresh initial connection which succeeds, but the cycle resumes immediately.

## Decision Tree

```
Composio MCP reconnecting in a loop?
├── Is google-workspace skill already set up? (google_token.json exists)
│   ├── YES → Use google-workspace directly. Drop Composio.
│   └── NO  → Run google-workspace OAuth setup. Drop Composio.
└── Need a non-Google service via Composio?
    └── Accept that gateway restarts are needed as a workaround,
        OR find a direct/native integration for that service.
```

## Why google-workspace is better for Google services

- Direct Google OAuth — no MCP intermediary, no reconnection issues
- Token auto-refreshes via PKCE
- Same capabilities: Drive search/upload/download/share, Gmail, Calendar, Sheets, Docs
- No dependency on an external platform's uptime or API stability
- Already packaged as a Hermes skill with setup scripts
