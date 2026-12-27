---
name: hermes-browser-setup
description: "Set up browser backends for Hermes — Camofox (Firefox stealth via Camoufox), Browserbase (cloud), and browser_use. Covers installation, Docker vs direct, .env wiring, and recovery after Chrome deletion."
---

# Hermes Browser Backend Setup

## Pre-flight Check (before ANY browser work)

1. See which engine is active: `grep -A2 "^browser:" ~/.hermes/config.yaml` — likely `engine: camofox` on this machine.
2. If camofox: `curl -s http://localhost:9377/health` — expect `{"ok":true,"engine":"camoufox","browserConnected":true,...}`. A healthy server means browser_navigate is already going through stealth Camoufox — no need to "switch" to it.
3. If the server is down: `launchctl start com.hermes.camofox` (or `~/.hermes/scripts/start-camofox.sh`), then re-check health.
4. `CAMOFOX_URL` lives in `~/.hermes/.env`; config section is `browser.camofox.*`.
5. Escalation: if a site blocks the camofox engine (403/CAPTCHA), fall back to curl with different endpoints (old.reddit.com, .json APIs) BEFORE assuming the browser is broken.

### The reverse escalation: curl is blocked, the browser is not

Government, regulatory, banking, and major-retailer hosts commonly refuse `curl`/`web_extract` with 403 **even with a full browser header set** (UA + Accept + Accept-Language + `--compressed`) while the stealth browser loads the same page fine — so a 403 alone tells you nothing about whether the page is reachable. When a fetch is refused, test the browser before concluding the page is unreachable.

When you need MANY pages from one blocked host, do not navigate N times: **navigate once, then harvest same-origin.** The loaded tab already carries the cookies, TLS fingerprint, and headers that beat the WAF, so `fetch()` from inside it succeeds where an external fetcher is refused — one navigation, N pages:

```js
// browser_console, from a tab already on the target host:
(async () => {
  const urls = ["/path-a", "/path-b"];
  const out = [];
  for (const u of urls) {
    const r = await fetch(u, {headers: {"Accept": "text/html"}});
    const d = new DOMParser().parseFromString(await r.text(), "text/html");
    d.querySelectorAll("script,style,nav,header,footer,aside").forEach(e => e.remove());
    const t = ((d.querySelector("main") || d.body).innerText || "").trim();
    out.push({u, status: r.status, text: t.slice(0, 2500)});
  }
  return out;
})()
```

- Strip `script/style/nav/header/footer/aside` and prefer `main` — a whole-page `innerText` is mostly menu chrome and floods the context window.
- Return a bounded slice per page and keep batches small: the return value lands in context, and an over-long return gets truncated (silently dropping the pages you asked for last).
- A same-origin `fetch` result is a **live** page, not an archive snapshot — cite it normally.
- Every blocked host deserves the same second look as the pagination: an ungated data endpoint (`/api/`, `.json`, `?format=json`) is usually cleaner than scraping the HTML.

Pitfall: the memory note "tiered fallback (regular→Camofox→desktop)" is STALE — camofox is the primary engine here, not a fallback tier. Trust config, not memory.

### Camofox Troubleshooting Reference

A reference file `references/camofox-transient-500-troubleshooting.md` covers
the common pattern where `browser_navigate` returns a 500 on `/tabs` but the
Camofox health endpoint reports OK — retry before concluding the service is down.

## Which Backend to Use

| Condition | Recommendation |
|-----------|---------------|
| Firefox installed, anti-detection needed | **Camofox** (free, self-hosted, FF-based) |
| Need cloud browsers with replay UI | **Browserbase** (paid, free tier available) |
| Need high-volume CAPTCHA solving | **Hyperbrowser** (paid, not natively supported) |
| Need self-hosted open-source | **Steel** (paid cloud or free self-host) |

## Camofox Setup

Camofox is a Node.js REST API server wrapping **Camoufox** — a Firefox fork with C++-level fingerprint spoofing (navigator.hardwareConcurrency, WebGL, AudioContext, screen geometry, WebRTC).

### Prerequisites
- Node.js (v18+)
- npm

### Install

```bash
# Clone and install
cd ~/.hermes
git clone https://github.com/jo-inc/camofox-browser.git
cd camofox-browser && npm install
```

### Run

```bash
cd ~/.hermes/camofox-browser
PORT=9377 node server.js
```

First launch downloads the Camoufox binary automatically. Runs on `http://localhost:9377`.

### Wire into Hermes

```bash
echo "CAMOFOX_URL=http://localhost:9377" >> ~/.hermes/.env
hermes config set browser.camofox.managed_persistence true
```

### Verify

```bash
curl -s http://localhost:9377/health
# Expected: {"ok":true,"engine":"camoufox","browserConnected":true,...}
```

### Auto-start with launchd

Create `~/Library/LaunchAgents/com.hermes.camofox.plist` with `program` pointing to `node server.js` in the camofox-browser directory.

### Cleanup

```bash
# Remove Camofox
rm -rf ~/.hermes/camofox-browser/
# Remove cached browser profiles
rm -rf ~/Library/Caches/camoufox/
rm -rf ~/.camofox/
```

### Restart Required

The `.env` entry (`CAMOFOX_URL`) takes effect on a new Hermes session (`/new` in WebUI, or gateway restart).

## Chrome Recovery (After Deletion)

Deleting `/Applications/Google Chrome.app` breaks Hermes's `browser_vision` tool since it hardcodes that path. Fix with Playwright's Chromium:

```bash
uv pip install --python ~/.hermes/hermes-agent/venv/bin/python playwright
~/.hermes/hermes-agent/venv/bin/python -m playwright install chromium
echo "AGENT_BROWSER_EXECUTABLE_PATH=\$HOME/Library/Caches/ms-playwright/chromium-1228/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing" >> ~/.hermes/.env
```

The Playwright Chromium binary is named "Google Chrome for Testing" — the env var avoids hardcoded path lookup. Symlinks won't work due to baked-in framework reference paths.

## Browser Mode in v0.21.0+

Hermes v0.21.0 introduced a new `browser-use` mode (default when `browser.backend` is unset and `browser-use` CLI is available). Three backend systems co-exist:

- **`agent-browser` (built-in tools)** — browser_navigate/click/type/snapshot, auto-resolves via npx on first use. This is what Camofox uses exclusively.
- **`browser-cdp`** — Playwright-based CDP connection. Requires `playwright install chromium`. Not needed with Camofox.
- **`browser-use` mode (default in v0.21.0+)** — Single `browser_exec` tool; agent writes Python to drive the browser. Composes with any CDP-capable backend. **Camofox has no CDP endpoint and automatically keeps the built-in tools regardless of mode setting.**

### Key v0.21.0 features relevant to Camofox setup

- **Hybrid routing** (on by default): cloud provider for public URLs, auto-spawned local Chromium sidecar for LAN/localhost/private addresses. Disable with `browser.auto_local_for_private_urls: false`.
- **Real profile browsing**: `browser.use_real_profile: true` copies your default browser profile into a managed snapshot with cookies and logins. Snapshot runs headless. macOS/Linux OK; Windows requires fully quitting the browser.
- **Drivable in-app browser**: desktop Electron app feature (not a tool backend) — the agent navigates and clicks in the embedded browser tab.
- **Camofox users**: existing workflow unchanged. Camofox routes through `agent-browser` tools regardless of mode. The Camofox stealth engine is unaffected by the new default mode.

## User Preferences

- This user HATES tables in chat responses. Use bullet blocks for comparisons, never tables.
- This user wants things to "just work" — minimize configuration steps and permission prompts.
- When removing software, be thorough: find stragglers, sweep them, verify zero remain.
