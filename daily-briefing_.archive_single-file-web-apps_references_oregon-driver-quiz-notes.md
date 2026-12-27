# Driver Quizlet — recurring build notes (Oregon permit quiz)

The recurring task "make the next quiz" for the user's Driver Quizlet.
Updated 2026-09-08.

## What/where

- File: `~/Sites/divdiv_quiz/driver_quizlet.html` (single file, all logic inline).
- Served by a PLAIN `python -m http.server 8000` from that dir — user-run, and
  deliberately NOT launchd (user declined twice, last 2026-09-08; manual
  restart is the accepted ops model). Wedge/restart recipe: see
  `self-hosted-web-services/references/lan-serving-and-icloud-dataless.md`.
- Reachable at `http://100.116.128.73:8000/driver_quizlet.html` (Tailscale
  IP of the Mac) and on the LAN.
- Quiz is played on the daughter's phone; state lives ONLY in her browser's
  localStorage (offline-first by design) — the server never sees answers.

## File anatomy

- `BANK` = array of `{q, o[4], a, r, s}` objects (q=question, o=options,
  a=correct index, r=rule explanation shown as feedback, s=source tag).
- `QUIZ_SIZE = 12`; `STORE_KEY = "driverQuizlet"`.
- localStorage record: `[{date, ids:[BANK indices dealt], missed:[...]}]`,
  last 5 kept.
- `buildDaily()` = last round's `missed` (always included) + fresh fill from
  ids NOT dealt in the last 2 rounds; falls back to older ids when the bank
  runs low. Practice mode = missed only, not recorded.

So "make tomorrow's quiz: 10 new + the 2 she missed" means ONLY expand the
BANK — the misses fold in automatically. Tell the user that; the only caveat
is same phone/browser.

## Bank state & coverage ledger (2026-09-08)

- 49 questions total. 39 pre-existing, 10 added 2026-09-08.
- Pre-existing 39 leaned on manual study sections 1–4 (school buses,
  pedestrians, turns/intersections, move-over, distracted driving, DUI
  basics, railroad 15 ft, fog/hydroplane, basic parking/speed).
- The 10 added 09-08 came from the manual's LAST HALF (sections 5–7):
  streetcar/light rail rules ×2, parallel parking 12 in, fire-station
  15/75 ft, unattended breakdown vehicle, tire blowout, brake failure,
  bridges-freeze-first, near-freezing-most-slippery, open container law.
- Answer-position hygiene: the old 39 were ~38× correct at option A
  (pattern-gameable). New questions spread correct index across 0–3. User
  was offered a rebalance of the old ones (not yet accepted).

## Oregon Driver Manual sourcing (grounding new questions)

- Online manual TOC: `oregon.gov/odot/dmv/pages/online_manual/table_of_contents.aspx`.
  Chapters are `Study-Section_1..7.aspx` (1 Signs/Traffic Signals, 2 Lane
  Travel, 3 Turns & Intersections, 4 Sharing the Road, 5 Railroad Crossings /
  Light Rail & Streetcars, 6 Parking & Stopping, 7 Safe & Responsible
  Driving) + `Other.aspx` (apply, mandatory insurance, collisions,
  privileges). "Last half of the manual" ≈ sections 5–7 + Other.
- **`web_extract` returns EMPTY on these .aspx pages** — curl with a browser
  UA instead, then strip tags in python:
  `curl -s "<url>" -H "User-Agent: Mozilla/5.0 ... Chrome/126.0" -o /tmp/secN.html`
  then regex out `<script>/<style>`, replace block tags with `\n`, drop tags,
  `html.unescape`, collapse whitespace. Sections 5/6/7 ≈ 7–22 KB of clean text.
- Write every `r:` (rule) grounded verbatim in the pulled text; keep the
  section tag in `s:` (e.g. "Driver Manual — Safe & Responsible Driving ·
  Vehicle Equipment Failures"). Never write rules from memory.

## Verification for this file (after ANY edit)

```bash
# 1. JS syntax: extract <script> and node --check it (patch tool can drop commas)
python3 -c "import re;t=open('driver_quizlet.html').read();open('/tmp/q.js','w').write(re.search(r'<script>(.*?)</script>',t,re.S).group(1))"
node --check /tmp/q.js

# 2. Structural: every object parses, answer index in range, no dup questions
#    (regex block parse + ast.literal_eval on o; count == expected)

# 3. Served copy == disk + reachable
curl -s http://127.0.0.1:8000/driver_quizlet.html | shasum
shasum ~/Sites/divdiv_quiz/driver_quizlet.html   # must match
curl -s -o /dev/null -w "%{http_code}\n" http://100.116.128.73:8000/driver_quizlet.html  # 200

# 4. Emoji scan (see parent SKILL.md) must print nothing
```

## User-facing delivery style

- One URL per message (mobile), say it's live and unchanged if so.
- After a build, report: what was added + which manual sections, why the
  missed ones need no action, verification done. Include a short
  "TEACHABLE MOMENT" section — but ONLY for genuinely complex or high-stakes
  material (design tradeoffs, data-loss/security risk, cost/architecture calls),
  never for simple mechanics (user was self-taught and learns as we go; called
  out the over-explaining 2026-09-25).
- If the server was wedged, fix it FIRST (restart recipe in
  self-hosted-web-services reference) and say so plainly — the user wants
  the URL working, not a diagnosis essay.
