---
name: morning-voice-briefing
description: Spoken daily briefing that rings the phone.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [productivity, morning, voice, briefing]
---

# Morning voice briefing

## When to Use

Use when running or changing the spoken daily briefing that rings the phone.

A cron job at 07:00 that reads local sources, writes a short spoken script, and makes the
phone ring. The working implementation is `~/.hermes/profiles/daily-briefing/briefing/`.

## Length is a promise, so measure it

- Target 25-35 s, hard cap 45. Words are a proxy; `afinfo <mp3> | grep 'estimated duration'`
is the truth. Aria at -4% runs ~2.4 words/second.
- Enforce in two places: drop whole sentences over a word budget before synthesis
(`cap_words`), then measure the rendered audio and re-cut + re-render once if it overruns.
If it still overruns, print a loud line and exit non-zero — a silent 85-second briefing
is the failure mode this prevents.
- Cap by dropping items, never by speaking faster or compressing sentences.

## The writing rules are in WRITING.md

`briefing/WRITING.md` holds the sourced craft rules (BLUF, PagerDuty alert copy, Aitne's
awareness gate, broadcast-for-the-ear sentence length, Alexa's pause punctuation) with the
quote and URL for each. The PROMPT in `speak.py` is downstream of it: change one, change the
other. The three that moved the output most: lead with what a source told him that he could
not see (never recite his own calendar), keep sentences to 8-14 words, and end them with a
period because a semicolon is silent in TTS.

Enforce the banned connectives in code, not just in the prompt — `_ask` rewrites
"regarding"/"in relation to" to "about" after cleaning. The model leaks them otherwise.

## What makes it listenable

- First sentence is the news. No greeting, no date, no "here is your briefing".
- Three items at most, filled in order: calendar today → someone waiting → deadline → open
thread. A model writing to a word budget fills from the top of the digest and drops the
bottom, so the digest's section order *is* the priority order.
- Each item is an instruction or a fact with a consequence: "Call Dave back, he asked
twice" beats "there is a thread awaiting your response".
- No sign-off, no closing question. A missing source is one short clause at the end — and
never the opening line, or the call leads with what could not be read.
- Ban connectives (regarding, also, additionally) and finished work: they read as filler.

## Honesty rules belong in the prompt

Post-hoc scrubbing loses; constrain generation. Report what the source says, name
uncertainty out loud, never turn "no record of an outcome" into "you missed it". Ban
missed / fallout / overdue / failure / crisis unless a source states them literally. If a
source is unconnected, say it is unconnected — never that the day is empty or free.

## Settled items must not resurrect

- Mark the block in the source file (`RESOLVED <date> — <reason>`) instead of deleting it:
history stays, and the parser skips blocks matching RESOLVED|EXCUSED|CLOSED|CANCELLED.
- Also add the term to `suppress_terms` and filter the *packet*, not just the prompt — a
chat that still mentions a closed obligation will otherwise put it back in the brief.
- Filter on the serialized item, not named fields: the term hides in nested turns.

## Calls ring per profile

- The gate is `<profile>/conduit-calls.json`; no file means `enabled: False` by default, so
the call is refused with `calls_off` even though the account toggle is on.
- A Conduit sync merges only the keys it sends, so a phone-side toggle can switch it off.
Have the job re-assert `settings.enabled = true` before calling and say so in the output
when it had to — better than a silent morning with no ring.
- A cron turn rings through `conduit_call_user` (`call_at_turn_end`); no call watch needed.

## The generator's own failure modes

- The `min_words` floor in `_ask` rejects short replies as refusals. Keep it at 8, not 25: a
  tight brief on a thin morning is legitimately ~20 words, and a 25-word floor silently
  throws the best writing away and falls through to the next model.
- The deterministic fallback takes `who.split()[0]`, which turns "an unknown number" into
  "an". Use a helper that keeps phrases starting with an article whole.
- The fallback must never paste the user's raw `last_user` text into the script: it is often
  a pasted prompt or a wall of caps. Use the session title, and skip `(untitled)`.

## Plumbing gotchas

- System python has no CA bundle: call OpenRouter with `curl --data-binary @file`.
- Reasoning models return `content: null` at a small `max_tokens`; give 2500.
- Apple Messages epoch is 978307200; `chat.db` is readable read-only, never write it.
- Cron `script:` paths are relative to the profile directory, not absolute.
- Keep a deterministic fallback assembler so a dead model never means dead audio.
