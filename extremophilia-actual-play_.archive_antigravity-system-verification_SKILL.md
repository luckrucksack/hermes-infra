---
name: antigravity-system-verification
description: "Verification and anti-hallucination guide for Google Antigravity SDK work. Pairs with google-antigravity-sdk."
---

# Antigravity System Verification

LOAD this skill alongside `google-antigravity-sdk` when working with Antigravity
agents on this system. It encodes system-specific state and hard-won pitfalls.

## Critical Pitfalls

### Hallucination Prevention

**NEVER fabricate SDK code.** The Antigravity Python SDK (`google-antigravity`
pip package) may or may not be installed. Before writing any import statements
or code examples:

1. Verify the package exists: `pip3 show google-antigravity || uv pip show google-antigravity`
2. If not installed, say so clearly — do NOT invent APIs like
   `from antigravity.agents import M3AAgent` or any other fabricated module path
3. The user has explicitly demanded zero hallucination. Fabricated code wastes
   time and erodes trust. When in doubt, verify first, then act.

This is a FIRST-CLASS rule. Previous sessions repeatedly hallucinated Antigravity
SDK code that looked plausible but didn't correspond to any real package.

### Desktop App vs Python SDK

The Google Antigravity **desktop app** (at `~/.gemini/antigravity/` and
`~/.antigravity/`) is a separate product from the Python SDK. The desktop app
authenticates via its own OAuth flow and manages agents through a GUI. The
Python SDK is the programmatic interface. Don't conflate the two — check which
one the user is working with.

### Verification Checklist

Before making claims about what's installed or working:
- Check pip/uv for Python packages
- Check running processes (`ps aux | grep`)
- Check port listeners (`lsof -i :PORT`)
- Hit health endpoints (`curl http://localhost:PORT/health`)
- **Test the actual tool** — config settings and env vars can be present while
  the service is down (or vice versa). Only a live test confirms functionality.

## System State (Chris Coon)

| Component | Status | How to verify |
|---|---|---|
| Antigravity desktop app | ✅ Installed | `ls ~/.gemini/antigravity/` |
| Antigravity app data | ✅ Present | `ls ~/.antigravity/` |
| Python SDK | ❌ NOT installed | `pip3 show google-antigravity` returns nothing |
| GEMINI_API_KEY | ❌ NOT set | Commented out in `~/.hermes/.env` |
| TencentDB memory gateway | ✅ Running (port 8420) | `curl -s http://127.0.0.1:8420/health` |
| Memory provider | `memory_tencentdb` | `hermes config show` grep memory |

## Related Skills

Load `google-antigravity-sdk` first — this skill supplements it with
system-specific constraints and verification steps.
