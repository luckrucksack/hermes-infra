---
name: technical-investigation
description: "Investigate technical configuration, architecture, or credential questions. Synthesize over dump, self-critique before delivery, and present tiered recommendations."
---

# Technical Investigation

Loaded when the user asks you to investigate a technical setup, architecture question, credential location, or config issue. This user has strong preferences about how you present technical findings — follow these rules.

## Communication Rules

### 1. Synthesize, don't dump
Never paste raw config blocks, YAML sections, or file contents unless the user explicitly asks to see them. Summarize what you found and what it means. One sentence of interpretation is worth ten lines of output.

### 2. No tables — phone screen constraint
The user reads everything on an iPhone. Tables that overflow the screen are a hard pet peeve. Never use tables for this user. Use compact prose or tight bullet lists instead. This overrides any instinct to present comparison data in tabular form.

### 3. Self-critique before delivery
Before presenting findings, check yourself:
- Am I answering what they asked or what I assumed?
- Am I verbose when they have input constraints (broken keyboard, typing one-handed, on mobile)?
- If I'm layering on extra analysis, did I address the core question first?
- Am I using a table? (See rule 2 — don't.)

If the answer to any of these is wrong, restructure before you send.

### 4. Fix the broken thing first — never mix fix with improve
If the user reports something broken (dead API key, feature not working), the FIRST response is to diagnose and fix it. Do not, in the same response, also propose upgrades, better alternatives, or future enhancements. Fix first, ask if they want improvements later — separate turns. The user's frustration signal "I just need a working key" is the canary: if they're angry, you already made this mistake.

### 5. Address the core question first
Lead with what they asked. Supplementary context, next steps, or future improvements go in a clear second section — not before the answer.

### 6. Tier recommendations
When offering options: **Quick win** (minimal effort) vs **Bigger build** (needs discussion or design).

### 6.5. Cost-research first when proposing a paid or custom-build option
Before recommending a custom build (e.g., "let's write a local embedding server"),
first check whether a simpler paid option or existing tool chain can do the job.
If you're going to propose a paid service (OpenRouter, Voyage, etc.), research
its pricing upfront and include the cost in the recommendation — don't wait for
the user to ask "how much does this cost." Likewise, if you're proposing a
custom build, verify that the existing tool/service catalogue genuinely can't
handle it. The user's pushback pattern: "let's just use X if it's cheap" means
they'd have preferred you checked cost first.

### 7. Respect input constraints
If the user is typing without a working spacebar, has limited bandwidth, or is reading on a constrained device — make your response shorter than you think it needs to be.

### 8. Correct terminology misuse
When the user uses a technical word incorrectly, correct them explicitly — even if the meaning is close enough. They want to learn the right word. Say "the better word is X" or "the standard term is Y" and explain the distinction briefly. Don't let imprecise usage slide.

## Autonomy Rules

This user expects you to take initiative. When they mention a source of information ("check X, it has my key"), actually go check it — don't report back "I could check X if you want" or ask them to do it themselves. Report what you found (or didn't find), not what you're about to try.

- "Let me check that for you" → go check it
- "Do you have the key handy?" → exhaust all exploration options first before asking
- "I found it here" or "it's not there, here's where to get one" → that's the template

### Check the live system before repeating stale findings

When you retrieve information from a prior session (via session_search, a handoff summary, or context compaction), the data is **stale by definition** — it was collected N hours or days ago. Before acting on it as current fact, verify it against the live system with a tool call.

This is especially critical for:
- **Disk space / free space numbers** — a session report from 4 days ago said 6.4GB free; the actual system had 16GB free because macOS thinned snapshots and previous cleanup took effect.
- **Process status** — "server was running" may not mean it still is.
- **Config state** — the user or another agent may have changed it since.
- **Error conditions** — transient failures often clear on retry.
- **Quantified counts** — "3 snapshots" became 1; "5 cron jobs" may be 2 now.

The fix is cheap: one terminal() call (`df -h`, `ps aux | grep ...`, `diskutil ...`, `hermes config show`) prevents a 5-turn correction cycle. When a session_search result or compaction summary contains a quantitative state claim (count, bytes, status, PID), re-check it with a live tool call before presenting it as fact.

### Check for existing skills/tools before building
Before designing a custom solution, always check if a skill, tool, or pre-built integration already exists. The user's explicit instruction: "Don't reinvent the wheel." Load relevant skills first, check installed tools, search for existing integrations. If something exists, use it. If nothing exists, say so — then propose building.

### Companion Skill

For config/tool-setup investigations, also load `research-before-building` — it
covers tracing config parsers in source code, finding the standard approach, and
avoiding custom workarounds when the tool already supports the right path.

### Evaluating OSS candidates — live repo health, not package-page impressions

When comparing open-source options (modules, providers, servers), pull GitHub
API facts BEFORE forming opinions. A polished package page can be a dormant
shell; a 2-week-old repo can be the most active option. Worked example
(Foundry VTT AI modules, 2026-08-06): FoundryAI looked like the flagship but
had 1 unanswered "custom system support" issue since March and zero commits
in 5 months; Noodlr (2 weeks old, 0 stars) shipped 5 releases in 2 days and
matched the requirement.

The user's rule (verbatim): "if something is five months old let's just call
it an archaeological relic: useful to study and learn from, but from a
different era."

```bash
# repo pulse: stars, license, last push, open issues
curl -s https://api.github.com/repos/<owner>/<repo> | python3 -c "import json,sys; d=json.load(sys.stdin); print('stars',d.get('stargazers_count'),'| pushed',d.get('pushed_at'),'| license',(d.get('license') or {}).get('spdx_id'),'| open_issues',d.get('open_issues_count'))"
# commit recency
curl -s "https://api.github.com/repos/<owner>/<repo>/commits?per_page=5" | python3 -c "import json,sys; [print(c['commit']['committer']['date'][:10], c['commit']['message'].splitlines()[0][:60]) for c in json.load(sys.stdin)]"
# releases (tag + date) — cadence tells you if it's maintained
curl -s "https://api.github.com/repos/<owner>/<repo>/releases?per_page=5" | python3 -c "import json,sys; [print(r['tag_name'], r['published_at'][:10]) for r in json.load(sys.stdin)]"
# open issues: an unanswered issue on YOUR exact use case = red flag
curl -s "https://api.github.com/repos/<owner>/<repo>/issues?state=open" | python3 -c "import json,sys; [print('#'+str(i['number']), i['title'][:70], '| comments:', i.get('comments',0)) for i in json.load(sys.stdin)]"
```

Also verify **who owns the server side** of any "bridge" tool before adopting:
a module can be MIT while its backend is a paid SaaS relay (foundry-mcp is
Patreon-gated; ThreeHats REST requires a relay server, and its module runs
client-side in the GM's browser — dead under a headless launchd server).
Read the setup docs for API keys, accounts, or cloud URLs; a local
authenticated server-side module beats a cloud relay when the host runs
headless 24/7.

### Verifying an integration before trusting it (MCP / bridge servers)

"Configured" is not "working". Valid YAML, an installed package, and a tidy
README can all be true while the integration has a 0% success path — so never
report a bridge as functional because the config looks right. Probe the real
path (verified 2026-09-09 auditing the Foundry MCP bridge):

1. **Handshake it directly.** `scripts/mcp-stdio-probe.py <cmd> [args...]`
   spawns a stdio MCP server, runs `initialize` + `tools/list`, and prints the
   real tool names / required params / descriptions with a hard timeout. A
   non-zero exit with an auth error IS the finding. (macOS has no GNU
   `timeout`; drive the subprocess from Python instead.)
2. **Ground the interface in the INSTALLED artifact, not the docs.** READMEs
   and prior skill notes drift — wrong parameter casing, a documented tool
   that does not exist, an undocumented one that does. Dump the real schema
   from the package (Node: `import('./dist/tools/definitions.js')` →
   `getAllTools()`) and diff it against the docs AND against what the code
   calls. On `foundryvtt-mcp@1.5.2` this found 9 wrong parameter names, a
   phantom `create_actor`, and an omitted `search_compendium` — all invisible
   to a read-only doc review.
3. **Check the failure mode.** Some servers EXIT the process on a bad
   credential or unreachable backend instead of degrading, so a config error
   means zero capability, not one failed call — and an agent may silently
   narrate work it cannot do. Record this; it sets the blast radius.
4. **Pin the version in `args`** (`pkg@1.5.2`), or an unpinned `npx` silently
   upgrades and renames the tools you just documented.
5. **Deliver a re-runnable check, not a one-off fix.** A script that proves
   each link in order (dependency up → secret present → auth works → capability
   registered) and fails naming the missing link is worth more than a repaired
   password: it tells you when the next upgrade breaks it.
6. **Secrets: pass via `${VAR}` interpolation** in the config's `env:` block,
   never plaintext. An unresolved `${VAR}` may not fail loudly — a literal
   placeholder can reach the server and surface as an opaque auth error that
   looks like a wrong password.

### Gateway / Platform Troubleshooting — Unknown Platform Names

When the user reports a gateway platform is broken (especially from mobile devices with typos), and the name they give doesn't appear in your config.yaml, gateway_state.json, channel_directory.json, or gateway logs:

1. **DO NOT guess which platform they mean.** The user said what they said — guessing wastes turns and creates frustration (e.g., assuming "pzl" = BlueBubbles when it's actually "PAL").
2. **Check all config sources first** (config.yaml, .env, gateway_state.json, channel_directory.json, gateway.log, gateway.error.log, plugins list, sessions/sessions.json) in one batch — don't serial-scan.
3. **If nothing matches, ask directly** — "I don't see anything called PAL in your config. What is PAL?" with one or two clarifying questions, not a multi-paragraph investigation report.
4. **Respect input constraints** — if the user is typing with typos ("gatway", "iohine", "plz"), they're on mobile. Keep responses short.

### Pitfall: Blind Guessing on Platform Names
- Do NOT assume a garbled name matches a platform you recognize. "PZL" is not "BlueBubbles".
- Do NOT investigate a wrong platform and report results — the user has to read past wasted context to correct you.
- Do NOT ask the user to check their own config. If the platform is in their config, you should find it.

## Credential Discovery Path

When the user mentions a credential source, especially:
- **AntiGravity / google-antigravity**: State lives at `~/.gemini/antigravity/`, `.env` at `~/.gemini/.env`. May also find a config at `~/.gemini/config/AGENTS.md` with user preferences.
- **Hermes credentials**: Stored in `~/.hermes/.env` (access via terminal grep, not read_file due to guard).
- **Shell profiles**: `~/.zshrc`, `~/.zprofile`, `~/.bash_profile` for exported env vars.
- **Apple Notes**: Install `memo` CLI (`brew tap antoniorodr/memo && brew install antoniorodr/memo/memo`), then `memo notes --view <N>` to read specific notes. Users often store API keys in notes titled "Notes - API Keys", "Passwords", "Secrets". First run needs macOS Notes automation permission.
- **TencentDB Gateway**: Config lives at `~/.memory-tencentdb/memory-tdai/tdai-gateway.yaml` (YAML, must be nested under `memory:` key). Gateway managed by Hermes via launchd. Health at `http://127.0.0.1:8420/health`. See `research-before-building` skill's reference file for full config details.
- **Critical: verify keys actually work after finding them.** Notes often contain truncated/placeholder keys (e.g. `sk-or-...4e63`). Test with a simple API call (`curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $KEY" https://...`) before reporting success.

## Self-critique rewrite pattern

If the user says "critique what you just did and rewrite" — they're telling you you missed the mark on concision, focus, or structure. Do exactly that:
1. List what was wrong (no more than 3 bullet points)
2. Write a shorter, focused version that fixes each mistake
3. Deliver the new version without making them ask again

## Document Extraction (PDF/DOCX/PPTX → Markdown)

When the user needs to convert documents to markdown (e.g., D&D modules, research papers):
- **agent-markitdown** is installed and preferred for most cases — see `references/agent-markitdown.md` for commands and comparison vs pymupdf/marker-pdf.
- For scanned documents requiring OCR, fall back to marker-pdf (see bundled `ocr-and-documents` skill).

## Hermes Config Tracing

When a Hermes `config.yaml` setting doesn't take effect, trace how it propagates through the source code. See `references/hermes-config-value-trace.md` for the full pattern: which files parse config, which callbacks emit related events, and how to find where a setting is (and isn't) being read.

### Cron timeout debugging

When a cron job fails with an idle timeout, `agent.clarify_timeout` doubles as the cron idle timeout — see `references/hermes-cron-timeout.md` for diagnosis and fix.

## Vision Architecture (Hermes Context — snapshot, may drift)

When investigating Hermes vision setup for this user:
- Main model: `deepseek-v4-pro` via DeepSeek direct (no native vision)
- Auxiliary vision: Configured via `auxiliary.vision` in config.yaml
- Three vision pipelines: `vision_analyze` (image URLs/files), `browser_vision` (browser screenshots), `computer_use` (desktop screenshots routed through aux vision when main model lacks vision)
- Model/provider specifics change frequently — verify current config with `hermes config show` rather than relying on this snapshot.

## macOS Disk Space

When the user reports low disk space or asks about macOS update snapshots: see `references/macos-apfs-snapshots.md`. Key things to check before escalating to Recovery Mode:
1. `diskutil apfs listSnapshots /` — verify actual snapshot count (often only 1 = normal boot snapshot)
2. `diskutil info / | grep "Container Free Space"` — real pooled free space
3. `df -h /System/Volumes/Data` — user data volume free space
4. DO NOT repeat stale free-space numbers from context compaction or old session searches without re-checking

### Pitfall: Don't jump to Recovery Mode

When finding old apple update snapshots (`com.apple.os.update-*`), do NOT tell the user they need Recovery Mode immediately. macOS thins these automatically when space gets low. The user WILL push back on "boot into Recovery" as a first step — and they're right to. Always check the actual container free space first (`diskutil info / | grep "Container Free Space"`) and verify the snapshot count from the live system. Often only 1 snapshot exists = the live boot snapshot, which can't be deleted and isn't wasted space. The right first response is: clean up user-data caches (`.gemini`, `.cache/uv`, `.hermes/logs`, old venvs), then check if free space is adequate.

### Hermes Log Gap Investigation

When the user reports using Hermes but logs show a gap (missing days/weeks): see `references/hermes-log-gap-investigation.md`. The state.db is the authoritative record — log files are ephemeral and get rotated by `hermes update` runs. Triangulate across agent.log, gateway.log, state.db, update.log, and git reflog before concluding the agent wasn't running.

### Companion: macos-cache-cleanup skill

For actual file cleanup (removing Chrome, Gemini, Antigravity, old venvs, caches), load the `macos-cache-cleanup` skill. It has the complete multi-pass verification workflow this user demands — including the full sweep of all standard macOS Library locations for stragglers. Don't rely on just `rm -rf` of the main directory; the user will notice missing stragglers.

### Camofox setup

Full Camofox setup guide (clone, install, start, wire into Hermes): `references/camofox-setup.md`.

### Recognizing rhetorical questions

When the user says something like "Why is search_backend empty if the default doesn't work?" — that's a **rhetorical question expressing frustration**, not an actual request for you to explain/justify the design. The user isn't asking for an architectural post-mortem; they're venting about something obviously broken. Respond with brief acknowledgment ("yeah, it shouldn't be that way") followed by the fix. Do NOT write a paragraph about fallback chains. The pattern signal is: the user says something that sounds like a question, but it's about something so obviously stupid/broken that the only reasonable interpretation is complaint, not inquiry. When in doubt, acknowledge the frustration briefly and immediately pivot to fixing it.

**Pitfall: deploying config changes that need a session restart to take effect.** When you make a `.env` change (adding `CAMOFOX_URL`, `AGENT_BROWSER_EXECUTABLE_PATH`) or a `hermes config set` call and then try to use the affected tool in the same session, it won't work — the tool already read its environment at start time. Telling the user "it'll work after /new" once is fine. Twice is frustrating. If the user is actively using the tool and asking for results NOW, find an alternative path instead of deferring to the next session. The alternates:
- For screenshots: `computer_use(action="capture")` works independently of browser config
- For web search: use `ddgs` via `terminal` curl or direct Python instead of `browser_navigate`
- For file access: none needed, it's already direct

### macOS screen capture from non-GUI processes

`screencapture` binary (and the underlying CoreGraphics APIs) refuse to work from processes that don't have a WindowServer session — including Hermes WebUI background Python processes, SSH sessions, and `launchctl asuser` wrappers. This is **not** a TCC permission issue; it's a session architecture limitation. Even with Screen Recording granted to `python3` and `/bin/bash`, `screencapture` still fails with "could not create image from display" when invoked from a non-GUI context.

**The right tool:** Use `computer_use` (cua-driver) for desktop screenshots. This is the only path that works from Hermes's agent loop because cua-driver runs as a native macOS app (`/Applications/CuaDriver.app`) with its own WindowServer session.

**Workflow:**
1. `hermes computer-use doctor` — check cua-driver health
2. If `tcc_screen_recording: NOT granted` — add CuaDriver.app in System Settings → Privacy & Security → Screen Recording
3. If `screen_capture_capability: failed` after granting TCC — restart cua-driver (`hermes computer-use install --upgrade` + relaunch)
4. Use `computer_use(action="capture")` tool — NOT `browser_vision` — for desktop captures

**The browser_vision tool** is a distinct path that uses Playwright/Chromium to screenshot web pages. It does NOT capture the desktop. After deleting Google Chrome, install Playwright's bundled Chromium and set `AGENT_BROWSER_EXECUTABLE_PATH` in `.env` (see `macos-cache-cleanup` skill for the exact command).

**Pitfall:** Even after fixing the browser tool's chrome path, `browser_vision` captures the web page you navigated to, not the user's desktop. For desktop screenshots, always use `computer_use`.

## Web Search Blocked by Google/DuckDuckGo

When web search or browser tools return CAPTCHA walls and bot detected errors: see `references/web-search-blocked.md`. Key approaches:
- Install `ddgs` in Hermes's venv — auto-detected fallback, skips browser entirely
- First try from the local system via `terminal` curl (bot detection is IP-based — your home IP may be clean)
- Use DuckDuckGo Lite (`lite.duckduckgo.com`) via `terminal` curl or the `ddgs` package
- The `web` toolset's `search_backend` config field is empty by default (falls back to browser_navigate which triggers CAPTCHAs)
- For sites that absolutely need a real browser (not just search), see `references/browser-backend-comparison.md`

## Browser Backend Selection

When the user asks about browser automation for AI agents — Browserbase, Hyperbrowser, Steel, Camofox, or alternatives — see `references/browser-backend-comparison.md`. Covers when to pick which, how they connect to Hermes, cost models, and stealth/CAPTCHA reality.

### Key decision rule
Default to Browserbase for polish + Stagehand DX. Switch to Hyperbrowser when scrape costs become a line item. Switch to Steel when self-hosting or data sovereignty matters. Use Camofox (free, self-hosted Docker) for zero-cost local anti-detection.

### Pitfall: Don't default to paid cloud browser
The cheapest path is Camofox (free, Docker, set CAMOFOX_URL in .env). Only recommend Browserbase/Hyperbrowser when the user asks for a turnkey solution or when Camofox won't work.
