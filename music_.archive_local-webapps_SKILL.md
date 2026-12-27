---
name: local-webapps
description: "Use when serving single-file web apps on your LAN."
---

# Local Single-File Web Apps (build → serve → verify → hand off)

Use when the user wants a webpage served on the local network (family quizzes, tools, reference pages, dashboards) — anything delivered as one self-contained HTML file opened on another device over Wi-Fi.

## Workflow

1. **Ground content in authoritative sources first.** For quiz/test content: find the official manual/statutes (e.g. Oregon: ODOT Driver Manual — see `references/oregon-driver-research.md`). Cite the source inside the app ("Driver Manual — Sharing the Road · School Buses") — it makes the artifact trustworthy and teachable.
2. **Build ONE self-contained HTML file.** Hard requirements:
   - Zero external dependencies (no CDN links, no webfonts) — the LAN must work fully offline.
   - Mobile-first: target devices are phones (small viewport, touch). Big tap targets (≥48px), readable base font (16–18px), `viewport` meta.
   - System font stack (`-apple-system, BlinkMacSystemFont, ...`), no external assets.
   - No tables anywhere in the UI content (user's hard rule — applies to every surface).
   - All JS in one inline `<script>`; use typographic apostrophes (’) in string data to dodge escaping pain in large banks.
3. **Serve:**
   - `cd <dir> && python3 -m http.server 8000` — binds all interfaces by default, LAN-reachable.
   - Get the LAN IP: `ipconfig getifaddr en0` (fallback `en1`).
   - Running via terminal(background=true) keeps it alive for the session only — it dies with Hermes. ALWAYS give the user the one-liner restart command, and offer launchd persistence (see `macos-launchd-services` skill) when they want it to survive reboots.
4. **Verify end-to-end — not just HTTP 200.** Sequence: curl for 200 + content check → browser_navigate → drive the FULL UI flow via browser_console (see script below) → browser_vision screenshot for visual QA. A static page can serve 200 and still have broken JS.
5. **Hand off.** Rules for this user (mobile Discord):
   - The URL goes on its own line, ONE URL per message — he copies full messages on his phone.
   - Give the restart command and the macOS firewall caveat (System Settings → Network → Firewall → allow incoming for Python) in case the recipient can't connect.

## End-to-end verification snippet (browser_console)

Drive a whole interactive flow through the real DOM, then assert final state:

```js
(function(){
  document.getElementById('startBtn').click();
  var steps=[];
  for(var r=0;r<10;r++){
    var opts=document.querySelectorAll('#options .option');
    if(!opts.length){steps.push('FAIL: no options at round '+r);break;}
    opts[r%2===0?0:opts.length-1].click();
    steps.push('q'+(r+1)+': feedbackShown='+(!document.getElementById('feedback').classList.contains('hidden')));
    document.getElementById('nextBtn').click();
  }
  return JSON.stringify({endVisible:!document.getElementById('endScreen').classList.contains('hidden'),
    score:document.getElementById('scoreNum').textContent,
    reviewItems:document.querySelectorAll('.review-item').length}, null, 1);
})()
```

Then test the restart path (e.g. "New Round" button) resets state and reshuffles. Also read `browser_console` (no args) for JS errors.

## Pitfalls

- **gov .aspx pages return EMPTY content via web_extract** (oregon.gov online manual). Fix: `curl -s -A "Mozilla/5.0 ..." <url> -o page.html`, then strip with python regex (remove script/style, turn block tags into newlines, collapse whitespace). Works reliably for ODOT/ASP.NET pages.
- **oregon.public.law extracts boilerplate for some statutes** — `law.justia.com/codes/oregon/...` extracts cleanly. Prefer Justia for ORS text.
- Camofox health can report `browserConnected:false` when idle — navigation still works (server spawns browser on demand). Don't treat that flag as a failure.
- `python3 -m http.server` serves the directory listing too — fine for a quiz, but don't leave sensitive files in the served directory.
- **macOS firewall can silently block LAN clients while localhost works** — mention the firewall fix when handing off.
- **The Python http.server can die between sessions** — it's not a daemon. Before serving a quiz that was working in a previous session, check if it's still up (curl localhost:8000). If not, re-launch with `terminal(background=true)` or (better) set up launchd persistence via `macos-launchd-services` skill. Always give the user the restart one-liner too.

## Support files

- `references/oregon-driver-research.md` — source map + verified rule bank for Oregon permit questions (extend the quiz without re-researching).
- `templates/quiz-page-skeleton.html` — generic start/quiz/end-screen quiz skeleton with shuffle logic; expand the BANK array and set QUIZ_SIZE.
