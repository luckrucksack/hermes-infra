# Web Search Blocked by Search Engines

## Problem

Google, DuckDuckGo, and other search engines return CAPTCHA pages or "bot detected" errors when Hermes tries to search via `browser_navigate`. The snapshot shows a CAPTCHA challenge or a "sorry" page instead of search results.

**This is expected behavior.** The local browser backend runs from the Mac's home IP address without any stealth/bot-evasion features. Search engines aggressively rate-limit and CAPTCHA programmatic browsers.

## Root Cause

The `browser` config has `engine: auto` (defaults to local Chromium), and the `web.search_backend` is empty. With no search backend configured, Hermes falls back to `browser_navigate` for web searches — which triggers CAPTCHAs because: (a) it's headless or Electron Chromium, (b) no residential proxies or stealth mode, (c) no persistent cookies/sessions.

## Quick Workarounds (in order of preference)

### 1. Install 'ddgs' — Hermes auto-detects it (free, works from agent tools)

Hermes's web search tool has a native DuckDuckGo fallback when the `ddgs` Python package is importable in Hermes's venv. The fallback chain (`_get_backend()`) checks for `ddgs` before reaching the final "firecrawl" default. Install once and any `web_search()` call skips the browser entirely:

```bash
uv pip install --python ~/.hermes/hermes-agent/venv/bin/python ddgs
```

No config change needed. Verify:

```bash
~/.hermes/hermes-agent/venv/bin/python -c "
from ddgs import DDGS
with DDGS() as ddgs:
    results = list(ddgs.text('test query', max_results=3))
    for r in results:
        print(r.get('title',''), '|', r.get('href',''))
"
```

**Pitfall:** The older `duckduckgo_search` package name is a stub that returns 0 results. Always install `ddgs` explicitly.

### 2. DuckDuckGo Lite via curl (free, works from terminal)

DuckDuckGo's `lite.duckduckgo.com` endpoint renders search results as plain HTML with no JavaScript requirement. Works from `terminal` / `curl`:

```bash
curl -s "https://lite.duckduckgo.com/lite/?q=search+query+here" | grep -i "result\\|link" | head -10
```

More robust extraction requires parsing the HTML response for `<a rel="nofollow" href="...">` links.

### 3. DuckDuckGo via curl with custom headers

Some DuckDuckGo endpoints work better with specific User-Agent headers:

```bash
curl -s -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36" \
  "https://html.duckduckgo.com/html/?q=search+query"
```

### 4. Use a proper search API

- **Google Programmable Search API** (`GOOGLE_API_KEY` + `GOOGLE_CX`) — 100 queries/day free
- **Exa API** (`EXA_API_KEY`) — paid but excellent for LLM workloads
- **Tavily API** (`TAVILY_API_KEY`) — built for AI agents, 1000 free queries/month

These bypass the browser entirely and return structured results.

## Proper Fix (Browserbase)

Browserbase is a headless browser service with residential proxies that Google doesn't flag:

```bash
# 1. Get an API key from https://browserbase.ai
# 2. Configure Hermes:
export BROWSERBASE_API_KEY="..."
export BROWSERBASE_PROJECT_ID="..."
hermes config set browser.engine browserbase
# 3. Restart session
```

Alternative: **Camofox** (also supported via `camofox` section in `browser:` config) — similar residential proxy approach.

## What NOT to do

- Do NOT try scraping Google with custom User-Agent headers from the local backend — Google detects and blocks aggressively
- Do NOT try to automate around the CAPTCHA — it's a distributed bot-detection system
- Do NOT tell the user "research is broken" — DuckDuckGo Lite and search APIs still work
- Do NOT repeatedly retry Google/DuckDuckGo from the browser — the rate-limiting escalates
