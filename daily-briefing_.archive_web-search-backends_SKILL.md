---
name: web-search-backends
description: "Web search/extract backends: setup, wiring, upkeep."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [web, search, searxng, trafilatura, ddgs, infrastructure]
    related_skills: [macos-launchd-services, hermes-maintenance, hermes-browser-setup]
---

# Web Search & Extraction Backends

Use when setting up, rewiring, or maintaining Hermes web search/extraction backends (`web.search_backend` / `web.backend` / `web.extract_backend` in config.yaml), especially the self-hosted SearXNG instance.

## Current stack (2026-08-05)

- search: `web.search_backend: searxng` (self-hosted, http://127.0.0.1:8080); `web.backend: ddgs` is the shared fallback
- extract: `web.extract_backend: trafilatura` (custom plugin at `plugins/web/trafilatura/`, keyless)
- Tools register at session start — config changes apply to NEW sessions only. Verify mid-session via the registry simulation below; never claim a tool works this session.

## Backend resolution (how it works)

`tools/web_tools.py`:
- `_get_search_backend()` priority: `web.search_backend` (per-capability override) → `web.backend` (shared) → env auto-detect (SEARXNG_URL, TAVILY_API_KEY, EXA_API_KEY, ... → ddgs last).
- **No runtime provider failover**: a configured backend that errors returns an error to the agent. Resilience comes from the config-level fallback + launchd KeepAlive, NOT the resolver.
- Search-only backends (brave-free, ddgs, searxng) cannot extract — hence the separate trafilatura extract backend.

## SearXNG (self-hosted; agent-owned upkeep)

Install/config/update recipe: `references/searxng-install-recipe.md`. Key facts:

- **The PyPI package `searxng` is an IMPOSTER** — an unrelated MCP server by a different author (danchev/searXNG). Official SearXNG is git-only (no PyPI release). ALWAYS verify package identity before installing: `pip show <pkg>` → author/project_urls/summary vs the official repo. Purge imposters from venv AND pip cache AND leftover dependencies (`mcp`, `mcp-types` here).
- Runs under uwsgi with **`lazy-apps = true`** — without it, forked workers' asyncio network layer breaks and every engine times out (see macos-launchd-services pitfall).
- **No git tags, no GitHub releases** — version tracking is origin/master SHA comparison, never PyPI version.
- Engine-level 403s/CAPTCHAs (wikidata, startpage, duckduckgo) are NORMAL scraping noise; JSON responses carry `unresponsive_engines` and the agent handles them. Don't panic, don't trim engines unless search quality actually suffers.
- Health check: `curl 'http://127.0.0.1:8080/search?q=healthcheck&format=json'` → expect `"results"` key in <5s.
- Update watchdog: `~/.hermes/scripts/searxng-update.sh` (silent when current; git pull + `pip install --no-build-isolation -e .` + `launchctl kickstart -k` + health check when not), cron `f5070366d69c` Mondays 09:30.

## Diagnosing a backend that stopped working

Work the error text before touching config — the two failure shapes have opposite fixes:

1. **"no registered web {search,extract} provider has that name"** → a registration/plugin problem, not a backend problem. Check the plugin exists and is enabled (`hermes plugins list | grep web-`; `plugins.enabled` / `plugins.disabled` in config.yaml), then enable it. Valid extract backend names besides the plugin-provided ones (`trafilatura`, `native`): `firecrawl, tavily, keenable, exa, parallel`.
2. **"fetch failed or empty body: <url>"** → the provider ran fine and the SITE refused it. That is a WAF/bot-wall problem, not a backend problem: switch fetchers (browser tool) rather than backends. Government and regulatory hosts are the common case. See `blocked-page-recovery`, and for those hosts specifically `references/primary-source-fetching.md` (eCFR API for regulation text; the browser route when an agency site 403s everything).
3. **Before changing any config**, prove the provider itself works by importing and calling it on a known-good URL (`https://example.com`) in the profile's venv — that separates "provider broken" from "that site blocks us" and from "my config names the wrong thing".

## Verification idiom (mid-session, before the new session starts)

```python
import os
os.environ.setdefault('SEARXNG_URL', 'http://127.0.0.1:8080')
from hermes_cli.plugins import _ensure_plugins_discovered
_ensure_plugins_discovered()
from agent.web_search_registry import get_provider
p = get_provider('searxng')
print(p.name, p.is_available())
```

The registry populates at plugin import time — importing the plugin module first is what makes the lookup succeed.

## Pitfalls

- **Imposter packages**: check `pip show` author/home-page/summary against the official project before building anything on a pip package.
- **Editable-install chicken-and-egg**: SearXNG's setup.py imports the package (which imports msgspec at module load) — `pip install -e .` fails under build isolation. Fix: `pip install -r requirements.txt` first, then `pip install --no-build-isolation -e .`.
- **uwsgi + asyncio**: `lazy-apps = true` mandatory (see macos-launchd-services).
- **Config changes are next-session**: verify provider registration via the simulation above; never claim live tools this session.
- **`hermes update` may disturb custom plugins**: re-verify the trafilatura plugin after every update.
- **A configured backend whose plugin is DISABLED fails at call time with a self-misdiagnosing message.** `web.extract_backend: trafilatura` with the plugin not enabled returns *"no registered web extract provider has that name … Run 'hermes tools' to change it"* — but changing the backend is the wrong fix, and the error never mentions the plugin. The code path that names the real cause is `agent.web_search_registry._disabled_web_plugin_for(capability=…)`. Fix: `hermes plugins enable web/trafilatura` (writes `plugins.enabled: [web/trafilatura]`). Registration happens at session start, so this takes effect on the NEXT session — verify out-of-session, never claim it works mid-session.
- **Brave "free" tier is gone**: bundled brave_free plugin manifest is stale (paid API, card-required credit). Don't recommend it as a free option; docs-fix PR prepared on `fix/brave-pricing-docs` (blocked on `gh auth refresh -s workflow`).
