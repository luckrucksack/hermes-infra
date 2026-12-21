# Foundry Store Pricing Research — technique + Delta Green worked example (2026-08-06)

## The technique (reusable for ANY Foundry premium content)

1. Package pages on foundryvtt.com (`/packages/<slug>`) show NO prices.
   They link to the marketplace: `foundryvtt.store/products/<slug>` (or publisher sites).
2. The store is Next.js. Its `/search?q=` page is client-rendered — results do NOT
   show in the browser accessibility snapshot. Read them from the DOM instead
   (`document.querySelectorAll('a[href*="/products/"]')` via browser_console).
3. Product pages embed clean JSON-LD — parse THAT, never raw-grep dollar signs:

```bash
curl -s "https://www.foundryvtt.store/products/<slug>" -H "User-Agent: Mozilla/5.0" \
  | python3 -c "import re,sys,json; t=sys.stdin.read(); m=re.search(r'<script type=\"application/ld\+json\">(.*?)</script>', t, re.S); d=json.loads(m.group(1)); print(d.get('name'), d.get('offers',{}).get('price'))"
```

## TRAP — RSC flight protocol fake prices

The store's raw HTML contains React Server Component flight payloads where tokens
like `$30`, `$15`, `$2e`, `$undefined` are REFERENCE IDs — NOT dollar amounts.
A naive grep for `\$[0-9]+` on the raw page returns dozens of plausible-looking
"prices" that are all wrong (this cost several wasted probes on 2026-08-06).
Rule: on foundryvtt.store, price = JSON-LD `offers.price` ONLY.

## TRAP — DriveThruRPG is Cloudflare-gated

`preview.drivethrurpg.com` AND `www.drivethrurpg.com` both serve the bot-check
page to curl and to the stealth browser. Don't fight it. Get prices from web
search snippets instead — DriveThruRPG's own "Adamantine Metal Products"
listing page (`drivethrurpg.com/metal.php`) shows per-product prices and IS
indexed by search engines (e.g. snippet: "Delta Green: Agent's Handbook (with
The Complex) for Foundry VTT $22.99").

## Delta Green content map (Arc Dream Publishing) — as of 2026-08-06

- The **system itself is FREE** (community-made with Arc Dream's permission;
  v1.7.0 installed). Only *content* costs money.
- Store prices (JSON-LD verified):
  - Agent's Handbook (full rules compendium): $19.99 store / $22.99 DriveThruRPG
    "with The Complex" / $30 plain PDF on DriveThruRPG
  - Need to Know (quickstart + operation "Last Things Last", 6 pre-made agents): $6.99
  - Operations: Convergence, Extremophilia, Observer Effect, Viscid, PX Poker
    Night, FULMINATE, Music from a Darkened Room, Puppet Shows, Star Chamber —
    $6.99 each; Reverberations $4.99; Jack Frost $14.99
- Near-miss on the shop rail: **Call of Cthulhu Core Content $29.99** (Chaosium)
  — cousin game, easy to conflate with Delta Green's ~$30 rulebook PDF.
- Buying recommendation: **Need to Know ($6.99) first** — standalone quickstart
  with a ready-to-run operation. Agent's Handbook ($19.99) once the table is real.
- Bundle check: foundryvtt.store/bundles currently has NO Delta Green bundle
  (only Daggerheart $89.98, Arcana Unleashed $44.98); /deals is empty — don't
  hunt for one that doesn't exist.
