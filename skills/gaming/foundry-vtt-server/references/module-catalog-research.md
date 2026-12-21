# Module catalog research — foundryvtt.com search, pricing pages, vetting

Depth behind the "Adventure content & module research" section of SKILL.md.
Verified live against foundryvtt.com + the GitHub API.

## The catalog has no API and no popularity sort

The official catalog (5,827 add-on modules) has NO public API
(`/api/packages/` → 404) and NO popularity sort (`?sort=downloads` is
ignored; listing is newest-first only). To search it programmatically:

```bash
# the type param MUST be "package" — "module" silently returns zero results
curl -s "https://foundryvtt.com/search/?type=package&q=<query>" \
  -H "User-Agent: Mozilla/5.0" | grep -oE '/packages/[a-z0-9-]+' | sort -u
```

Parse package slugs from the grep output; titles via
`grep -oE '<h3[^>]*>...<a[^>]*>([^<]+)</a>'` if needed. Category tag pages
(`/packages/tag/<tag>`, e.g. `ai-tools`) list slugs the same way. Noodlr is
NOT in the catalog — installs via GitHub manifest URL only.

## Pricing — package pages show NO prices; use foundryvtt.store JSON-LD

foundryvtt.com package pages (`/packages/<slug>`) never display prices; they
link out to the store (`foundryvtt.store/products/<slug>`) or publisher
sites. The store is a Next.js app (client-rendered — its `/search?q=` results
do NOT appear in the browser AX snapshot; read them from the DOM instead), but
each product page embeds a clean JSON-LD block with name + price:

```bash
curl -s "https://www.foundryvtt.store/products/<slug>" -H "User-Agent: Mozilla/5.0" \
  | python3 -c "import re,sys,json; t=sys.stdin.read(); m=re.search(r'<script type=\"application/ld\+json\">(.*?)</script>', t, re.S); d=json.loads(m.group(1)); print(d.get('name'), d.get('offers',{}).get('price'))"
```

- **TRAP — RSC flight protocol false prices:** the store's raw HTML embeds
  React Server Component payloads where `$30`, `$15`, `$2e` etc. are
  REFERENCE IDs, not dollar amounts. Grepping the raw page for `\$NN` produces
  plausible-looking fake prices everywhere. Always parse the JSON-LD block
  instead — never raw-grep dollar signs on this site.
- **DriveThruRPG is Cloudflare-gated** (preview. + www. both; curl AND the
  stealth browser get the bot-check page). When a package links there for
  purchase, get prices from search snippets (e.g. DriveThruRPG's own
  "Adamantine Metal Products" listing page shows per-product prices in search
  results) — do not burn turns fighting the challenge.
- Delta Green content pricing map (the worked example, incl. which item to
  buy first): `references/store-pricing-research.md`.

## Vetting every candidate — the relic rule

Compatibility badges on the listing are not enough; verify maintenance via
the GitHub API:

```bash
curl -s https://api.github.com/repos/<owner>/<repo> \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('pushed_at'))"
```

- **pushed_at > ~2-3 months ago** = alive. **Months of silence = relic**
  (study it, don't run it) — Foundry's API moves fast; a dormant module
  breaks on the next version.
- **Check for community forks before rejecting a dormant classic.** The
  original Simple Calendar (vigoren/foundryvtt-simple-calendar) went dormant
  15 months; the active continuation is the "Reborn" fork (Fireblight-Studios,
  published as `foundryvtt-simple-calendar-reborn`). Search `<name> reborn` /
  check the package page's Source link.
- Client-side modules (GM-browser sidebar, e.g. Simulacrum, FoundryAI,
  Noodlr) are dead when no browser is logged in — fine for live table play,
  useless for autonomous prep (see the AI-DM bridge section of SKILL.md).
- No-tables rule applies to review artifacts too — use lists.

Verified shortlist + AI-DM landscape as of 2026-08-06:
`references/module-catalog-review-2026-08-06.md`.

## Install-time facts

- Version badges are advisory: a v13-verified module installs and loads on
  14.365 with no errors (cosmetic "unverified" notice at most). Core
  min/max RANGE is what blocks an install, not the verified badge.
- Activation in v14 is the `core.moduleConfiguration` world setting, never
  `world.json` — see `references/troubleshooting.md`.
