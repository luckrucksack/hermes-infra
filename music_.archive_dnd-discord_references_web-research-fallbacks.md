# Web Research Fallbacks

Techniques for scraping web content when browser-based tools (`browser_navigate`, `browser_snapshot`) are blocked by CAPTCHAs or JS challenges. Discovered during D&D Discord research (July 2026). Use `terminal` + `curl` as the primary fallback path.

## Search Engines

### DuckDuckGo HTML endpoint (works when JS version CAPTCHAs)

```
curl -sL "https://duckduckgo.com/html/?q=URL-ENCODED+QUERY" -H "User-Agent: Mozilla/5.0"
```

Parse results with Python:
```python
import re
links = re.findall(r'class="result__a"[^>]*href="([^"]+)"', html)
titles = re.findall(r'class="result__a"[^>]*>(.*?)</a>', html, re.DOTALL)
```

The DDN-encoded URLs need decoding — pass them through `curl -sL` or just use as-is (DuckDuckGo redirects correctly).

**Pitfall:** Google, Bing, and JS-based DuckDuckGo all block headless browsers. The HTML endpoint is the only one that works reliably.

## Reddit Content

### PullPush API (no auth required)

Search submissions:
```
curl -sL "https://api.pullpush.io/reddit/search/submission/?subreddit=SUBREDDIT&q=QUERY&size=5"
```

Search comments:
```
curl -sL "https://api.pullpush.io/reddit/search/comment/?subreddit=SUBREDDIT&q=QUERY&size=5"
```

Parse with Python `json.load(sys.stdin)`. Returns `data[].title`, `data[].selftext`, `data[].body`.

**Pitfall:** Subreddit-restricted searches on DnD/DMAcademy may return sparse results for niche queries. Broaden to global search (omit `subreddit`) and filter client-side.

### Reddit JSON API (frequently blocked)

```
curl -sL "https://www.reddit.com/r/SUBREDDIT/search.json?q=QUERY&restrict_sr=on&limit=5" -H "User-Agent: python:myapp:v1.0 (by /u/test)"
```

**Pitfall:** Reddit now returns HTML CAPTCHA pages instead of JSON for most curl requests. PullPush is the reliable fallback.

## Article Content Extraction

### Generic HTML-to-text pipeline

```python
import sys, re
html = sys.stdin.read()
# Remove scripts and styles
html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)
html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL)
# Strip tags
text = re.sub(r'<[^>]+>', '\n', html)
# Collapse whitespace
text = re.sub(r'\n{3,}', '\n\n', text)
text = re.sub(r'[ \t]+', ' ', text)
lines = [l.strip() for l in text.split('\n') if l.strip()]
print('\n'.join(lines[:300]))
```

### Keyword-based section extraction

For targeted extraction (e.g., finding role/permission sections in a long article):
```python
for i, line in enumerate(lines):
    if any(word in line.lower() for word in ['role', 'permission', 'dm', 'spectator']):
        start = max(0, i-2)
        end = min(len(lines), i+5)
        for j in range(start, end):
            print(lines[j])
        print('---')
```

**Pitfall:** Blog platforms that load content via JS (Medium, some WordPress themes) may return empty or skeleton HTML via curl. For Medium, the text content is usually inline in `<script>` tags — search for `"paragraph"` in the raw HTML and parse the JSON.

## Reliability Tier List

| Method | Reliability | Notes |
|--------|------------|-------|
| `terminal` + `curl` to known blog URLs | High | Content is inline HTML, no CAPTCHA |
| DuckDuckGo HTML endpoint | Medium | Works for discovery but returns DDN-encoded URLs |
| PullPush Reddit API | High | No auth, no rate limit for reasonable usage |
| Reddit JSON API | Low | Frequently CAPTCHA-blocked |
| Browser tools (Google, Reddit, DDG) | Very Low | Bot detection blocks headless browsers |
| Direct blog/article URLs | High | Most reliable path — use DDG to discover, then curl directly |
