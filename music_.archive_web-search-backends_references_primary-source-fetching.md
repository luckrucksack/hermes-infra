# Fetching citation-grade primary sources

When a claim rests on law, regulation, or an agency's own rules, the citation that
survives scrutiny is the **primary text** — the regulation, statute, or agency manual —
not an agency summary page or a third-party explainer. This is the source layer of the
web stack: which sources to reach for, and how to reach them when the default fetcher is
refused.

## Prefer the regulation over the agency's summary page

Agency consumer-facing pages paraphrase and omit. The binding text lives in the Code of
Federal Regulations (or the statute), and it is machine-readable even when the agency's
HTML site is WAF-protected. When both exist, quote the regulation by section; use the
summary page only for navigation.

## eCFR API (US federal regulations) — works with plain curl

```bash
# Full text of one section, as clean XML:
curl -s --compressed -H "Accept: application/xml" \
  "https://www.ecfr.gov/api/versioner/v1/full/{YYYY-MM-DD}/title-20.xml?part=404&section=404.1520"

# Discover exact part/section ids and titles (JSON):
curl -s --compressed "https://www.ecfr.gov/api/versioner/v1/structure/{YYYY-MM-DD}/title-20.json"
```

- **`--compressed` is mandatory.** Without it the API returns **406** with *"This endpoint
  requires response compression. Send an Accept-Encoding header that permits compression."*
  A 406 here is a missing header — not a blocked route, not a bad section id, not a network
  fault. Do not go hunting for a different endpoint.
- The date in the path selects a **point-in-time version**. Pass today's date for current
  law; keep the date handy when a rule is amended often, since currency is part of the
  citation's accuracy.
- The body is XML: strip tags before quoting, and quote the operative sentence verbatim
  rather than paraphrasing.
- When an assumed section number doesn't exist, the structure JSON is the authoritative id
  list — guessing section numbers burns rounds.
- The pattern generalizes: govinfo, state equivalents, and most agency data services are
  ungated where the human-facing HTML is not. Reach for the API before scraping.

## When the agency's own site refuses curl

Agency HTML (e.g. `ssa.gov`) returns **403 even with a full browser header set** — UA,
Accept, Accept-Language, `--compressed`. That is a WAF decision, not a credential mistake
or a quoting error, and retrying with more headers does not help. Two routes work:

- **Browser tool** — the stealth engine loads these pages normally. For many pages from
  one host, navigate once and harvest same-origin with `browser_console` `fetch()`
  (recipe in the `hermes-browser-setup` skill) rather than navigating N times.
- **The data API behind the page** — see the eCFR recipe above.

Agency publications and program operating manuals (PDFs, POMS-style manuals) are also
primary and frequently fetchable when the interactive site is not.

## Provenance, when you fall back to an archive

If both routes fail and you use an archived copy, the citation carries the snapshot date
and must say so — an archived rule page may predate an amendment, which for legal content
is a correctness problem, not a formatting one. Where the current rule matters, a snapshot
is context, not an answer.
