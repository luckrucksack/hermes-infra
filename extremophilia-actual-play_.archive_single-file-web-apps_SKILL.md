---
name: single-file-web-apps
description: "Build single-file offline HTML apps (quizzes, flashcards)."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [html, offline, quiz, study-app, lan, localStorage]
    related_skills: [self-hosted-web-services, claude-design]
---

# Single-File Web Apps

Use when the user wants a small interactive web tool for family/LAN use —
quizzes, flashcards, study apps, checklists, calculators — delivered as ONE
self-contained `.html` file (inline CSS+JS, no build step, no CDN, works
fully offline, mobile-first). Example: "Driver Quizlet", a daily Oregon
permit-test quiz served to a daughter's phone over home Wi-Fi.

## Deliverable shape

1. **One file, zero dependencies.** System font stack, no external assets,
   no internet needed at runtime. Works in plain Safari on a phone.
2. **Serve from a NON-iCloud directory** — `~/Sites/<project>/` with
   `python3 -m http.server 8000`. Never `~/Desktop` (iCloud evicts files to
   "dataless" placeholders and serving silently breaks — see
   `self-hosted-web-services/references/lan-serving-and-icloud-dataless.md`).
3. **Mobile-first layout** (max-width ~560px, ≥48px touch targets, big type).
4. For study apps, keep a **question bank** (20–30 items) and deal 10–12 per
   round — gives the "daily" variety without building anything heavy.

## This user's design defaults (learned 2026-08, apply without asking)

- **Name-only branding**: title/header is exactly the product name ("Driver
  Quizlet"), no taglines, subtitles, or descriptors attached to it. Keep
  functional labels (date, question count) separate and minimal.
- **Muted palette**: warm gray background, soft charcoal ink (never pure
  black/white), sage/muted-green primary, muted terracotta for errors —
  not saturated brand colors.
- **Rounded edges**: 16–22px cards, 14px+ buttons, pill progress bars.
- **NO emojis anywhere** — not in headings, buttons, or feedback text.
  Use words ("Correct" / "Not quite") and color-coding instead of ✅❌.
  Verify with a scan: macOS `grep` has no `-P`, so use python:
  `python3 -c "import re;t=open('f.html').read();print([c for c in t if re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u2190-\u21FF\u2B50]').match(c)])"`
- No markdown tables, ever (global rule).
- Plain-English explanations beat jargon: when offering infra changes
  (launchd service, etc.), explain what the thing IS in one short paragraph
  first, then offer — the user asks follow-up questions and decides.

## State & rotation pattern for study apps (miss-tracking)

The user will ask for "tomorrow's quiz = N new + the ones she missed".
Answers live ONLY in the device's browser (offline design — the server never
sees them), so build the memory INTO the page:

- Stable ids = index in the BANK array (never the shuffled position).
- `localStorage` key holds an array of past rounds:
  `[{date, ids:[...], missed:[...]}]`, keep the last 5.
- Next daily round = last round's `missed` (always included, capped at
  QUIZ_SIZE) + fresh fill from bank ids NOT in the last 2 rounds' `ids`;
  fall back to older ids when the bank runs low.
- Practice mode = a round of just the missed questions; do NOT write it to
  the record (only daily rounds advance the memory).
- Start screen shows a recall note ("Includes N you missed last time") and a
  "Practice the ones you missed" button when missed > 0.
- Caveat to tell the user: state is per-device — she must use the same
  phone/browser, and clearing site data resets it.

## Verification (do this before declaring done)

1. **Emoji scan** (python regex above) — must print nothing.
2. **Serve check**: curl the LAN IP, byte-count with `tr -d ' '` before
   comparing (raw `wc -c` output pads with spaces and false-fails).
3. **One real DOM round** via `browser_console` expression: click start,
   answer all questions through the real buttons, assert feedback shows,
   end screen appears, review count is right, and `localStorage` record
   shape is `{ids: N, missed: M}`.
4. **Miss-inclusion check**: read the missed questions from the review
   list's "Missed" tags, start the next round, and assert every missed text
   appears among the new round's questions with no duplicates.

## Pitfalls

- **Don't over-simulate.** One real round through the DOM is the standard.
  The user stopped a staged multi-day "simulate tomorrow" browser run
  ("Don't simulate anything") — no elaborate simulated-day theater, and if
  the user says stop, stop immediately.
- **Your own earlier test data pollutes later checks**: a previous
  click-through round writes localStorage on the test device. Clear the
  key (`localStorage.removeItem`) before asserting a fresh-state flow.
- **Serving/network-side failures** (phone can't reach the page) live in the
  `self-hosted-web-services` skill — see its lan-serving reference for the
  full diagnostic ladder.

## Maintaining an existing quiz bank (expanding the content)

When the user asks for "new questions" on an existing quiz that already has
a BANK array:

1. **Discover the current bank size first.** Read the file and count questions
   (`q:` fields in the BANK array) — don't assume you know the count.
   `execute_code` or a terminal python one-liner works.
2. **Research authoritative sources for the NEW topics** — never reuse
   stale or guessed rules. Web search for the specific statute or manual
   section; prefer `.gov` and `.public.law` sources.
3. **Add new questions with `patch`**, not `write_file`. Find the LAST
   question object in the BANK (the closing `}` before `];`) and append
   new objects before the `];` terminator. This avoids rewriting the entire
   HTML file and its JS logic. Each new question needs `q, o, a, r, s` keys
   matching existing objects.
4. **Verify post-expansion:**
   - Count went up (e.g., 29→39).
   - Page serves without errors.
   - Run one real DOM round to ensure the randomization picks the new
     questions (they're in the pool now — no need to verify every item).
5. If `QUIZ_SIZE` needs changing (user asked for 12 instead of 10), find and
   update that variable too.

### Expansion pitfalls (learned 2026-09-08)

- **"N new + the ones she missed" needs NO extra work for the misses** — the
  miss-tracking machinery already folds the last round's missed questions
  into the next daily round automatically. The task is purely: expand the
  BANK. Tell the user that; the only caveat is same phone/browser.
- **`patch` fuzzy matching can silently DROP a trailing comma** on the anchor
  object's lines (JS object properties must be comma-separated; the result
  is a clean-looking SyntaxError). After ANY patch to the file, run a syntax
  check: extract the `<script>` body to a temp file and `node --check` it
  (see the Oregon quiz reference for the ready one-liner).
- **Check answer-position distribution before trusting a bank.** Existing
  banks can be ~all correct answers at option A (pattern-gameable — the old
  Driver Quizlet bank was ~38/39 at index 0). Spread new questions' correct
  index across 0–3 and offer to rebalance the old ones.
- **Validate structure programmatically after expansion**: parse every
  object, assert `a` < options length, no duplicate question text, expected
  total count.
- **Verify the SERVED copy, not just the file**: `curl -s URL | shasum` vs
  `shasum <file>` must match, plus HTTP 200 on the LAN/Tailscale IP.

## Support files

- `references/oregon-driver-quiz-notes.md` — the recurring Driver Quizlet
  build: file anatomy (BANK / QUIZ_SIZE / localStorage miss machinery),
  Oregon Driver Manual sourcing recipe (curl + browser UA — `web_extract`
  returns empty on those `.aspx` pages), the manual's section map
  ("last half" = study sections 5–7 + Other), coverage ledger, and
  verification one-liners. Quiz-server ops (deliberately NOT launchd;
  wedged `http.server` restart) live in `self-hosted-web-services`.
