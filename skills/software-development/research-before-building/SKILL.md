---
name: research-before-building
description: "Use when about to build custom: research the standard first."
license: MIT
version: 0.1.0
author: Hermes Agent
platforms: [macos, linux, windows]
metadata:
  hermes:
    tags:
      - Research
      - Best-Practices
      - Troubleshooting
      - Configuration
---

# Research Before Building

When configuring a tool, installing a dependency, or solving a problem, always
research the intended or standard approach first, read official docs, check
source code, and find how "normal people" do it. Do NOT build a custom
workaround before verifying that the tool already supports a simpler path.

## Breadth first: top-shelf only (standing rule, Chris 2026-12-09)

His words: *"I want really top notch tech gear, so always really look hard,
don't just stop at the first one or two things you find. That goes across the
board for all of this type of research in Hermes."*

The first result that looks plausible is usually the popular one, not the best
one. Before recommending anything, a model, a library, a tool, an approach:

1. **Survey at least five candidates across every family**, including the ones
you have not heard of. Name the families explicitly in your plan so a gap is
visible.
2. **Go to the measuring instrument, not the marketing.** Papers with named
benchmarks, leaderboards, changelogs, issue trackers. Never compare numbers
taken from different metrics or different test sets, say which metric and
which set, or drop the number.
3. **Say what you rejected and why.** A recommendation without a rejected
shortlist is a guess wearing a tie.
4. **Check the license before the benchmark.** A better model you cannot ship
behind an MIT repo is not a candidate; it is a footnote.
5. **Re-check that the thing still exists.** Half the top search hits for fast-
moving domains are superseded, renamed, or abandoned. Verify the repo is alive
before you cite it.
6. **Stop on evidence, not on fatigue.** Stop when new candidates stop beating
the incumbent, and say so in one line.

## When to Use

- "Set up X" or "configure X" where X is an unfamiliar tool
- "Install Y" check if the tool already has a recommended provider or plugin first
- "How do normal people do this?"
- Any configuration task where you're about to write a custom server/script/shim
- User pushes back and says "did you check if there's a simpler way?"

## Prerequisites

- Source code or docs for the tool in question (`read_file`, `web_extract`,
  `browser_navigate` as appropriate)
- Credentials for any APIs the tool already connects to (check `.env` files)

## How to Run

Invoke through the `terminal` tool to grep source code, use `read_file` on
READMEs and config parsers, or `web_extract` for hosted docs. Look for the
tool's own recommendations before proposing any custom workaround.

## Procedure

0. Critique any skill before using it: if you loaded a skill for this
   task, pause and evaluate: is it complete? Are steps outdated? Are pitfalls
   missing? Can it be made better? Patch it before acting, never blindly
   follow a broken recipe. This is a hard rule: critique first, then act.
1. Find the authoritative source: the tool's README, official docs, or
   source code (especially config parsers and factory functions). Name the
   exact versions the project uses from its lockfile or manifest
   (package.json, pyproject.toml, go.mod, Cargo.toml) before fetching docs,
   and cite the page the pattern came from: a snippet for the wrong major
   version is worse than none (addyosmani `source-driven-development`).
2. Read the config schema: look for `config.ts`, `config.py`,
   `settings.yaml`, or README sections labeled "Configuration" / "Embedding" /
   "Providers". Identify ALL supported values, not just the default.
3. Check what's already available: scan `~/.hermes/.env` and the running
   process environment for existing API keys the tool could reuse.
4. Enumerate options by testing, not guessing: when the tool's API docs
   don't list what's available (e.g. OpenRouter's `/v1/models` doesn't list
   embedding models), test each candidate directly. Hit the endpoint with each
   model ID and observe which ones return 200 vs 400. This is the difference
   between "I picked the first model I saw" and "I confirmed what actually works."
   See `references/tencentdb-gateway-config.md` for the OpenRouter example.
5. Identify the simplest path: rank options by: (a) already-installed,
   (b) uses existing credentials, (c) no new daemons to maintain, (d) official
   recommendation, (e) community standard.
6. **Pause and present options** before building anything: especially when
   the user asks "how do normal people do it?" or pushes back on complexity.
7. Build only if no simpler path exists: and then prefer the tool's own
   extension points (plugins, providers, config fields) over external shims.

## Pitfalls

- Dismissing integration platforms without research: when the user asks
  "should we just use X?" (Composio, Zapier, etc.), don't dismiss it based on
  assumptions about provider support. Actually check their docs. Managed
  integration platforms handle OAuth, token refresh, and consent screens so you
  don't have to. One MCP connection can replace days of fighting with Google
  Cloud Console on mobile. When the user tells you you're wrong with sources,
  admit it immediately and pivot, don't double down. See
  `references/composio-hermes-mcp.md` for the setup flow.
- Grabbing the first option you see: when choosing between providers,
  models, or approaches, don't just pick the one in the README example. Actually
  enumerate what's available, compare the tradeoffs, and decide based on the
  use case. The user saying "slow down, think about what our use case is" means
  you skipped this step.
- Stopping at the first two good results: the standing rule above. A survey
  of two candidates is a coin flip with footnotes. If a recommendation could not
  survive "what else did you look at?", it is not done.
- Mobile UIs hide things: admin consoles (Google Cloud, Discord dev portal,
  etc.) often have different layouts on mobile vs desktop. Download buttons,
  copy icons, and menu items that are obvious on desktop may be buried in
  three-dot menus or missing entirely on mobile. **When the user shares
  screenshots and asks for help navigating, use `vision_analyze` on those
  images before giving instructions.** Never cycle through guesses ("look for
  maybe this, or maybe that"), actually look at what they sent. If the user
  is stuck finding a button on their phone, immediately pivot: (a) analyze
  their screenshots with `vision_analyze`, (b) install the CLI tool and do
  it programmatically from the Mac. Do not give the user a third round of
  speculative directions.
- Config parsers often have hardcoded blocks for certain values (e.g.
  `provider: "local"` may be parsed as disabled at the user-config level even
  though the internal service supports it). Always trace the code path from
  config parse → factory → service creation.
- YAML/JSON nesting matters: `embedding:` at top level vs `memory.embedding:`
  can silently fail. Cross-reference the config type definitions. See
  `references/tencentdb-gateway-config.md` for a worked example.
- Env var interpolation (`${VAR}`) in config files only works if the target
  process actually has the variable set in its environment.
- Bundled skill docs can be wrong: a skill's SKILL.md may reference flags,
  options, or behaviors that don't exist in the actual script or CLI. Always
  run `--help` on the tool/script before following a skill's instructions
  verbatim. Example: `google-workspace` skill says `setup.py` supports
  `--services drive --format json`, but the script only accepts:
  `--check`, `--check-live`, `--client-secret PATH`, `--auth-url`,
  `--auth-code CODE`, `--revoke`, `--install-deps`. No `--services`, no
  `--format`. Verify every flag with `--help` before using it.
- **Test, don't guess when something might be broken.** Hit the endpoint.
  If the user says a key is wrong or a config isn't working, don't speculate
  about which checkbox was missed. Actually curl the API, inspect the HTTP
  status and error body, and report exact findings. A 401 with a specific
  reason string tells you more than five rounds of guessing.
- README example configs may show deprecated or placeholder values. Prefer the
  config parser source code over README examples.
- **Web search gets blocked.** Browser-based search (Google, DuckDuckGo) will
  trigger CAPTCHAs from the local backend. This is expected bot detection, not
  a broken tool. Workarounds: DuckDuckGo Lite via `terminal` curl,
  a proper search API (Exa, Tavily), or Browserbase residential proxies.
  See `technical-investigation` skill's `references/web-search-blocked.md`.
- **Detect reconnection loops: don't restart yourself into a cycle.** When an
  MCP server or external service succeeds on initial connect but fails every
  reconnection probe (e.g. Composio `backend.composio.dev` cycling through
  "registered 77 tools" → "TaskGroup error" → parked 300s → repeat), you are
  in a whack-a-mole loop. Restarting the gateway gives you one fresh connection
  but the cycle resumes immediately. Step back and find a direct alternative
  rather than fighting the middleware. For Google services specifically, the
  the `google-workspace` skill (direct Google OAuth, no MCP intermediary) avoids
    this class of problem entirely. See `references/composio-reconnection-bug.md`
    for the full error pattern and decision tree.
  - Google OAuth gotchas: two recurring failures: (1) `org_internal` error
    means the consent screen's User Type is "Internal" (org-only) instead of
    "External" fix at console.cloud.google.com/apis/credentials/consent.
    (2) Google sign-in blocks automated browsers with "This browser or app may
    not be secure", use `open -a Safari` and read the redirect URL with
    AppleScript instead. See `references/google-oauth-pitfalls.md` for the
    full resolution flow and detection commands.

## Verification

After applying a researched config change, restart the service and hit its
health endpoint to confirm the feature is enabled:

```bash
curl -s http://127.0.0.1:<port>/health | python3 -m json.tool | grep -i <feature>
```

The health response should show the relevant service as `true`, not `false`.
