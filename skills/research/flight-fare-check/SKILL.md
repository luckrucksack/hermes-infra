---
name: flight-fare-check
description: "Use when checking flight fares or cheap dates for a route."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [flights, fares, travel, research, aggregators]
    related_skills: [hermes-agent]
---

# Flight Fare Checks — fast ladder

For questions like "cheapest flight X→Y", "soonest date under $X", "check fares across aggregators".
Goal: answer in minutes. Most time is lost to grid mechanics, bot-walled sites, and over-verifying — skip all three.

## When to Use

- User asks "cheapest flight", "soonest/cheapest date", or "anything under $X" for a route.
- User asks to compare fares across aggregators (Google Flights, KAYAK, CheapOair, Skyscanner, Expedia).
- Any planning question where fare timing matters.

## Rule 0 — Match effort to stakes

- Planning-level (rough price, when does it get cheap): stop at rung 1 or 2. Mark answer approximate, cite sources.
- Booking-grade (user is about to buy / asks to verify exactly): rungs 2–3 on two sites; note coverage honestly.
- Never grind all five aggregators "to be thorough" — no one live-scrapes five OTAs; cached + 2 live sources is the standard.

## Ladder — stop as soon as the question is answered

1. **Search-cache rung (seconds).** One or two `web_search` calls: `"<orig> to <dest> flights from $"` and `cheap flights <city1> <city2> <airline>`. OTA route pages (kayak.com/flight-routes/…, expedia.com/lp/flights/…, skyscanner.com/routes/…) publish current "from $X" prices and often next-cheap-date hints. Good enough for planning-level; hedge the precision ("per KAYAK route page, cached").
2. **Google Flights live (URL prefill, loads fast).**
   `https://www.google.com/travel/flights?q=oneway%20flights%20from%20AAA%20to%20BBB%20on%20YYYY-MM-DD`
   Read: top results (per-airline cheapest + nonstop), then "Date grid" for per-date prices — extract with the one-shot snippet below (do NOT fumble the a11y tree or manual scroll clicks), then ONE browser_vision screenshot to confirm. Also read the "Price insights" line ("currently low", "unlikely to drop below $X").
3. **KAYAK live (clean URLs, usually no bot wall).**
   `https://www.kayak.com/flights/AAA-BBB/YYYY-MM-DD?sort=price_a` (one-way; add a second date for round-trip).
   Read: Cheapest/Best/Quickest tabs, "Stops" filter prices in the left rail (Nonstop $X), and top result rows (airline + nonstop + $X + fare bucket). ~2 calls per date.
4. **Expedia / Skyscanner:** browser only, opportunistic — try only if rungs 1–3 left real ambiguity. **CheapOair:** deep links return Akamai "Access Denied"; homepage loads but expect friction — manual last resort, do not burn calls on it.

## Stop rules

- Threshold question ("anything under $X?"): stop once two independent sources agree yes/no.
- Date-range question: one authoritative grid (Google) + one cross-check date on KAYAK usually suffices.
- If the answer is "nothing cheap": stop there — do not keep checking more sites/dates.

## Pitfalls (learned the hard way)

- Google Flights date-grid DOM order can be **rotated**: the first text token may belong to the last visible column. Validate by overlapping two scroll reads, or one screenshot.
- Grid price = cheapest of ANY itinerary that day. If day-min > $X, then no fare (direct or not) is under $X (min ≤ every option). If day-min < $X, check nonstop explicitly before claiming a cheap direct exists.
- Quoted floors are often basic-economy buckets (Delta "Main Basic", Alaska "Saver") — say so when quoting.
- `web_extract` fails when the search backend is SearXNG (search-only). Fall back to the browser, or set `web.extract_backend` to firecrawl/tavily/keenable/exa/parallel (key goes in .env; then `hermes config set web.extract_backend <name>`).

## Google Flights date-grid extraction (one console call)

```js
(async () => {
  const dlg = [...document.querySelectorAll('div[role="dialog"]')]
    .find(d => (d.innerText||'').includes('Compared with other prices shown'));
  const findScroll = dir => [...dlg.querySelectorAll('button')]
    .find(b => (b.getAttribute('aria-label')||'').toLowerCase() === 'scroll ' + dir);
  for (let i = 0; i < 40; i++) {           // 1 click ≈ 1 day of travel
    const b = findScroll('left');           // or 'right'
    if (!b) break;
    b.click();
    await new Promise(r => setTimeout(r, 120));
  }
  await new Promise(r => setTimeout(r, 1000));
  const texts = [];
  const w = document.createTreeWalker(dlg, NodeFilter.SHOW_TEXT);
  let n; while (n = w.nextNode()) { const t = (n.textContent||'').trim(); if (t) texts.push(t); }
  return JSON.stringify(texts.slice(0, 60));
})()
```

Zip `Mon Oct 26`-style tokens with `$NNN` tokens in order (see rotation pitfall). "Scroll left" = earlier dates; drive to whichever end you need.
