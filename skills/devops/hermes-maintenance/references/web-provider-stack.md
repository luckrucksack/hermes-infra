# Hermes Web Provider Stack — config, authoring, verification (2026-08-05)

Class-level notes for the `web` toolset (web_search / web_extract): how
backends resolve, how to author a custom provider plugin, and how to verify
without restarting. State verified on v2026.7.30-783, 2026-08-05.

## Config keys & resolution

- `web.backend` — shared fallback for both capabilities.
- `web.search_backend` / `web.extract_backend` — per-capability overrides.
  Resolution (`tools/web_tools.py` `_get_capability_backend`): specific
  backend, if configured AND available, wins; else falls through to
  `web.backend`; else env auto-detect; else `firecrawl` (which then fails
  with "no provider" since it's keyed). So a keyed-but-unconfigured
  "preferred" backend degrades gracefully only if a keyless fallback sits in
  `web.backend`.
- Tools register ONLY when the resolved backend is available — empty config +
  no keys = web_search/web_extract absent from the session entirely (not even
  in the deferred catalog).
- Registration is per-session: config/tool changes appear in the NEXT
  session (prompt-caching invariant). Nothing you do mid-session proves it —
  only the next session does. Backend *choice* is per-call, so adding an env
  key later flips the active backend without restart.

## Provider inventory (plugins/web/*)

- `ddgs` — keyless DuckDuckGo search. Needs `pip install ddgs` (venv). 30s
  hard cap + disposable child process by design (GIL-hang protection).
- `trafilatura` — custom, keyless, extract-only (this machine's
  `web.extract_backend`). Needs `pip install trafilatura` (venv).
- `searxng` — self-hosted search, needs a SearXNG instance URL.
- `brave_free` — **PAID as of 2026-08** (manifest stale; live page: $5/mo
  credit trial, no free tier).
- keyed: `tavily`, `exa`, `parallel`, `firecrawl`, `xai`.

## SearXNG notes (the self-hosted metasearch option)

SearXNG is a METASEARCH aggregator, not an index: it has no web database of
its own; it forwards each query to up to ~274 upstream services (Google,
Bing, DDG, Brave, Reddit, Wikipedia, ...), merges/dedupes, and serves one
unified page or JSON API response. AGPL-3.0, ~35k stars, active. Name:
SearX (2014, stylized "search") + NG = Next Generation community fork.

Why it's the upgrade path over ddgs:
- Resilience — failure surface spreads across all upstream engines; ddgs
  dies if DuckDuckGo changes HTML; a commercial API dies if pricing changes.
- No keys/accounts/quotas ever — you own the instance; cost is politeness
  (upstream throttle management: per-engine limits, timeouts, health checks).
- Privacy: no user tracking/profiling by design.

Tradeoffs (honest):
- You're the sysadmin: an always-running server (light — few hundred MB RAM;
  Docker or pip install), updates to maintain.
- Scraping realities relocate, they don't disappear — heavy use still gets
  throttled at your server.
- Result quality = your engine config.

Wiring into Hermes: bundled `searxng` plugin needs only `SEARXNG_URL` (config-
aware env, e.g. `http://localhost:8080`) + `web.search_backend: searxng`;
the instance's JSON API is what the plugin talks to. Verify instance health
before switching (a dead URL makes web_search fail).

## Authoring a custom provider (proven with trafilatura)

Three files under `plugins/web/<name>/`:

1. `plugin.yaml`:
```yaml
name: web-<name>
version: 1.0.0
description: "..."
author: user
kind: backend
provides_web_providers:
  - <name>
```
2. `__init__.py`:
```python
from plugins.web.<name>.provider import XProvider
def register(ctx) -> None:
    ctx.register_web_search_provider(XProvider())
```
3. `provider.py` — subclass `agent.web_search_provider.WebSearchProvider`:
   - `name` (must match the config key), `display_name`
   - `is_available()` — cheap, no network (dep import check / env var)
   - `supports_search()` / `supports_extract()` — capability flags
   - `search()` or `extract()`; extract returns a LIST of dicts:
     `{url, title, content, raw_content, metadata?, error?}` — per-URL
     errors go in the dict, never raise (other URLs must still process)
   - `get_setup_schema()` — optional, powers the `hermes tools` picker

Discovery is directory-scan based (plugin.yaml + __init__.py under
plugins/web/), so a new dir is auto-loaded — no `plugins.enabled` entry
needed for bundled-style backends. `pip install` the dep into the hermes
venv (`~/.hermes/hermes-agent/venv/bin/pip`), NOT system python.

## Verification (no gateway restart)

Real-path check (exercises actual discovery — better than manual register):
```bash
cd ~/.hermes/hermes-agent && venv/bin/python -c "
import sys; sys.path.insert(0, '.')
from hermes_cli.plugins import _ensure_plugins_discovered
_ensure_plugins_discovered()
from agent.web_search_registry import get_provider, get_active_extract_provider
p = get_provider('trafilatura')
print(p.name, p.is_available())
print(get_active_extract_provider().name)
"
```
Then prove extraction on a live URL through the provider's `extract()` —
boilerplate-free content + title is the pass criterion.

## Pitfalls

- **Verify vendor pricing live.** The bundled brave_free plugin.yaml claimed
  a free tier Brave removed; trusting it produced a wrong recommendation the
  user caught. curl the vendor's pricing page and grep "free"/"plan" before
  asserting cost. Stale bundled manifests are normal.
- `web_extract` post-processing (char_limit, cache/web storage, footer) is
  handled by the tool after the provider returns — providers return full
  clean content and don't truncate.
- A search-only provider (ddgs/brave/searxng) as `extract_backend` yields a
  typed "search-only backend" error, not a silent fallback.

## Troubleshooting: web tools absent from the catalog

**Symptom:** `web_search` / `web_extract` are absent from the session — not
just unusable, but not in the deferred tool catalog at all. Cause: the `web`
toolset only registers when a backend is configured AND its provider is
available. Empty `web.backend`/`web.search_backend` + no provider API keys =
no tools.

**Keyless fix (no API key needed):**
```bash
~/.hermes/hermes-agent/venv/bin/pip install ddgs
hermes config set web.backend ddgs
hermes config set web.search_backend ddgs
```

**"trafilatura package not installed" while it IS installed — install into the RUNTIME python, not the venv (2026-11-09).** The gateway executes plugins under `~/.hermes/tools/python-3.14.x+<date>-darwin-arm64/bin/python3` — the per-install runtime, which a `hermes update` can bump to a NEW minor version (3.14.7 → 3.14.9) that never had the package. The venv (3.11) and the old runtime can both have trafilatura while the LIVE gateway's runtime lacks it; the plugin caches `_HAS_TRAFILATURA` at import, so web_extract keeps failing until the gateway restarts even after the install. Fix: `~/.hermes/tools/python-3.14.9+*/bin/python3 -m pip install trafilatura` (find the active runtime via `ps aux | grep gateway`), then the next gateway restart picks it up. Diagnose by testing the import with the gateway's OWN interpreter.

**Two interpreters, and BOTH need it (2026-11-10).** The gateway imports the plugin under the tools python, but `hermes doctor` (and one-shot `hermes -z` runs) execute inside the staged runtime venv `~/.hermes/installs/<hash>/environments/<env>/venv` — so doctor keeps printing `⚠ web extract (trafilatura selected; provider not configured)` even while the gateway extracts fine, and a fresh `hermes doctor` is the wrong oracle for this. That venv ships **no pip**: install with `uv pip install --python <venv>/bin/python trafilatura`. Verify both interpreters import it, then prove it with a live `web_extract` call; a long-running gateway caches `_HAS_TRAFILATURA` at import, so the flag only clears on restart.

**Provider inventory** (`plugins/web/*/plugin.yaml`): `ddgs` (DuckDuckGo,
KEYLESS, needs `pip install ddgs`), `trafilatura` (custom extract-only
provider, KEYLESS, needs `pip install trafilatura` — see
`references/web-provider-stack.md`), `searxng` (self-hosted, needs a
SearXNG instance), `brave_free` (**PAID — no free tier as of 2026-08;
bundled plugin.yaml still claims "free signup 2k queries/mo" but the live
pricing page shows $5/month credit trial only**), keyed: `tavily`, `exa`,
`parallel`, `firecrawl`, `xai`.

**Pitfall — verify vendor pricing live, never trust the bundled manifest:**
the `brave_free` plugin.yaml shipped with Hermes describes a free tier that
Brave removed. A future session recommending "Brave free tier" from that
manifest repeats this error. When recommending ANY provider, check the
vendor's live pricing page (curl + grep for "free"/"plan") before asserting
cost. Stale bundled docs are the norm, not the exception.

**How registration works (verify without restarting the gateway):** bundled
web plugins auto-load at gateway startup; each exposes `register(ctx)` that
the plugin manager calls (`ctx.register_web_search_provider(...)`). The
registry is populated at import/plugin-load time — a bare
`get_provider('ddgs')` in a fresh python returns None. Faithful simulation:
```bash
cd ~/.hermes/hermes-agent && venv/bin/python -c "
import sys; sys.path.insert(0, '.')
from agent import web_search_registry as reg
from plugins.web.ddgs import DDGSWebSearchProvider
class Ctx:
    def register_web_search_provider(self, p): reg.register_provider(p)
Ctx().register_web_search_provider(DDGSWebSearchProvider())
p = reg.get_provider('ddgs'); print(p.name, p.is_available())
"
```

**Caveats:**
- Takes effect on the NEXT session — tool registration happens at session
  start (prompt-caching invariant). Neither you nor a subagent can verify
  mid-session; only the next session proves it.
- `web_extract` previously required a keyed extract backend; as of 2026-08-05
  the custom **trafilatura** provider (`plugins/web/trafilatura/`, keyless,
  GPL-3.0 lib) is the configured `web.extract_backend` on this machine.
  Authoring + verification of custom providers: `references/web-provider-stack.md`.
- **Real-path verification without restart** (better than the manual-register
  simulation above — exercises actual plugin discovery):
  `_ensure_plugins_discovered()` then `get_provider(name)` /
  `get_active_extract_provider()` in a fresh venv python with
  `sys.path.insert(0, '.')` from the agent repo root; then prove extraction
  with a live URL through the provider's `extract()`.
- **Import paths moved (2026-08-06 update):** `_ensure_plugins_discovered`
  now lives in `hermes_cli.plugins` (was `agent`). Memory providers are
  enumerated/loaded via `plugins.memory.list_memory_provider_names()` /
  `load_memory_provider(name)` — verify the tencentdb provider after any
  update with `load_memory_provider('memory_tencentdb').is_available()`.
- `ddgs` ships a 30s hard cap + disposable-child-process isolation by design
  (the package can hang holding the GIL); slow DDG responses surface as
  timeout errors, not freezes.
- DDG scraping is rate-limited; for volume search work prefer a keyed backend.
