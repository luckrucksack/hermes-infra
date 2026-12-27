# Browser Backend Comparison (2026)

When Hermes needs a real browser (not search APIs) — for pages that require JavaScript, have aggressive anti-bot measures, or need interactive sessions — the local Chromium backend gets blocked. These are the cloud/self-hosted alternatives.

## Quick Comparison

**Browserbase** — the polish leader. Cloud-managed Chromium fleet, session replay UI, persistent contexts, native Stagehand integration. Free tier available. Best DX for \"give the LLM a browser.\" Hermes supports natively via `BROWSERBASE_API_KEY` + `BROWSERBASE_PROJECT_ID` env vars.

**Hyperbrowser** — the volume/CAPTCHA king. Built-in CAPTCHA solving, aggressive stealth defaults, residential proxy rotation. Cheaper at high volume than Browserbase. Structured extraction endpoints (\"scrape this URL\" → \"return structured data\"). Switch when Browserbase costs become a line item.

**Steel** — the open-source option. Apache-licensed SDK and core stack. Self-hostable. No built-in CAPTCHA or Stagehand wrapper — you bring your own agent framework. Best for privacy-sensitive/regulated environments that can't use third-party clouds.

**Camofox** — self-hosted Firefox anti-detection browser. Free, runs in Docker or bare metal. Wraps Camoufox (Firefox fork with fingerprint randomization — canvas, WebGL, audio, font, timezone). Built into Hermes — set `CAMOFOX_URL=http://localhost:9377` in `.env` and Hermes detects it automatically.

**Camofox is now INSTALLED and RUNNING on this system** (`http://localhost:9377`). Cloned from `github.com/jo-inc/camofox-browser` to `~/.hermes/camofox-browser/`, npm installed, started with `PORT=9377 node server.js`. Set `CAMOFOX_URL=http://localhost:9377` in `~/.hermes/.env`. Requires a session restart (`/new` in WebUI) for Hermes tools to detect it. Idle stats: ~110MB RSS, 0 active tabs/sessions, browser pre-warms in ~4.4s.

## How Each Connects to Hermes

- **Browserbase** — `BROWSERBASE_API_KEY` + `BROWSERBASE_PROJECT_ID` env vars. Set `browser.engine` to `browserbase` in config. Free tier.
- **Browser Use** — `BROWSER_USE_API_KEY` env var. Set `browser.engine` to `browser-use` in config. Free tier.
- **Camofox** — `CAMOFOX_URL` env var (e.g. `http://localhost:9377`). No config change needed — Hermes auto-detects via `is_camofox_mode()` which checks if `CAMOFOX_URL` is set. Free (self-host hardware only).
- **Hyperbrowser** — `HYPERBROWSER_API_KEY` env var. Custom provider plugin. Paid.
- **Steel** — `STEEL_API_KEY` env var. Custom provider plugin. Paid or self-host.

Note: Hermes's native browser backends are Browserbase and Camofox. Hyperbrowser and Steel require custom setup.

## When to Pick Which

- **Building an agent, want the smoothest \"let the LLM click\" SDK** → Browserbase. Stagehand pairing is the best DX.
- **Heavy scrape workloads, CAPTCHA is the bottleneck** → Hyperbrowser. Built-in captcha solving at competitive volume pricing.
- **Need self-hosting / data sovereignty** → Steel. Open-source, Apache-licensed, same SDK local and in prod.
- **Want zero cost, willing to run Docker** → Camofox. Free Firefox anti-detection browser, Hermes native support.
- **Prototyping / hackathon** → Browserbase free tier + Stagehand. Fastest path to a working agent.

## Stealth Reality Check

- **Google/Cloudflare Turnstile**: Defeatable by all three cloud providers with the right session config. Hyperbrowser is the most aggressive default.
- **DataDome / PerimeterX / Akamai Bot Manager**: Harder — success rates fluctuate weekly. No vendor guarantees.
- **hCaptcha / reCAPTCHA Enterprise**: Still difficult — specialized solvers required or manual intervention.

None of these vendors guarantees success on actively-defended targets. Consider it a moving floor, not a feature checkbox. For agents that interact with public-facing sites you control, anti-bot is rarely the bottleneck.

## Cost Model

Rough order-of-magnitude in 2026 for a 60-second agent session:

- Browserbase: ~$0.02-0.05/session (per-GB pricing tied to data transferred)
- Hyperbrowser: ~$0.01-0.03/session (per-session model, cheaper at volume)
- Steel: Free (self-hosted) or ~$0.02/session (cloud)
- Camofox: Free (self-host hardware only)

**Session churn dominates cost**, not per-session price. An agent that re-opens 5 sessions per task multiplies the bill.

## Sources

Mid-2026 comparison articles from PkgPulse, TinyFish, APIScout, Notte, MCP.Directory, and AI Multiple — all comparing Browserbase vs Hyperbrowser vs Steel for AI agent workloads.