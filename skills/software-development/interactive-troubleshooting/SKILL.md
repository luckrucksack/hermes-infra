---
name: interactive-troubleshooting
description: "Use when troubleshooting spans systems or 3+ failures."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [troubleshooting, problem-solving, ooda, debugging, interactive, methodology]
    related_skills: [systematic-debugging, technical-investigation]
---

# Interactive Troubleshooting

## Overview

`systematic-debugging` covers code bugs with automated feedback loops. This skill covers everything else: configuration problems, connectivity issues, multi-system failures, and situations where the feedback loop is a human. When you're 10 turns deep and going in circles, this is the skill that should have loaded 7 turns ago.

**Core principle:** The conversation IS the attempt log. Every exchange is evidence. When stuck, re-read it rather than guessing what you tried.

**Methodology:** OODA loop (Observe → Orient → Decide → Act) provides the rhythm. Differential diagnosis structures hypotheses. 5 Whys + IS/IS-NOT keeps you at root cause. Rule of Three catches loops. Structured escalation prevents thrashing. Full methodology rationale in `references/methodology.md`.

## When to Use

Triggers (any one):
- Third consecutive failed attempt at solving the same problem
- User expresses frustration ("still broken," "we're going in circles," swearing about the problem)
- Problem spans multiple systems (device ↔ network ↔ server)
- You can't construct an automated feedback loop (the human IS the loop)
- Task exceeds 10 turns without resolution
- Explicit user invocation

Do NOT use for:
- Single-system code bugs with reproducible test failures → `systematic-debugging`
- One-shot tasks (one tool call, done)
- Information lookup (no problem to solve)

## The OODA Loop

```
OBSERVE → ORIENT → DECIDE → ACT → (repeat)
   ↑                                  |
   └────────── re-OBSERVE ────────────┘
```

### 1. OBSERVE: Gather, don't guess

Before forming theories:
- Read the conversation history. What exactly was tried? What were the results?
- Collect current state: configs, logs, error messages, health checks
- Use IS/IS-NOT: "The API server works locally BUT the iPhone can't reach it" that IS/IS-NOT boundary is where the problem lives

**Completion criterion:** You can state what IS happening and what IS NOT happening in one sentence each.

### 2. ORIENT: Challenge assumptions

Before deciding what to do:
- List every assumption you're making about the problem
- For each: "How do I KNOW this is true vs. assuming it?"
- Destroy at least one wrong assumption per cycle
- If you can't identify your assumptions, you're already in trouble

**The ORIENT trap:** This phase is where most agents fail. They skip from OBSERVE straight to DECIDE, carrying forward unexamined assumptions. Classic example: "I'll just look at the error through screen sharing" tried 20+ times, never worked, never questioned.

**Completion criterion:** You've listed ≥3 assumptions and verified or falsified at least one.

### 3. DECIDE: Pick the highest-value action

- Generate 2-3 ranked hypotheses using differential diagnosis (common causes first, then rare)
- Each hypothesis must be falsifiable: "If X is true, then doing Y should produce Z. If not X, Y will produce not-Z."
- Pick the action that eliminates the MOST remaining hypotheses at once
- Prefer actions you can execute unilaterally over those requiring user input
- If user input is required, make it one unambiguous instruction

**Completion criterion:** You can state your top hypothesis, the test that would falsify it, and why this test is the best use of the next turn.

### 4. ACT: Execute, then immediately re-OBSERVE

- Do ONE thing. Not two. Not "while I'm here."
- Capture the result
- Loop back to OBSERVE: what changed? What didn't?

## Loop Detection

### The Rule of Three (inherited from systematic-debugging)

If 3+ attempted fixes have failed → **STOP.** Do not attempt fix #4. Return to ORIENT.

### The Same-Approach Detector

If the last 3 actions are variations of the same approach (e.g., "try Host mode," "try Endpoint mode," "try Host mode again with different URL format") → **abandon the approach entirely.** Not "try one more variation." Abandon it.

### The Conversation Re-Read Trigger

If you can't state what you've tried in the last 5 turns without looking → re-read the conversation. The evidence is there.

## Retry Budget (foundational: applies outside troubleshooting too)

The Rule of Three above governs *solving*. This governs *retrying*, and it
holds for every tool call, API request, and script run, not just debugging.

**The rule:** three genuine attempts at the same approach, then stop, say what
they proved, and change the mechanism. The fourth identical attempt is always
the wrong move.

**What counts as one attempt.** An attempt is a different *mechanism*, a
different endpoint, provider, tool, or assumption under test. Re-running the
same call with a new timeout, a new retry count, a re-ordered parameter, or
more hope is not a second attempt; it is the same attempt spending the budget
again. Count mechanisms, not invocations.

**Where retrying is correct.** A retry is a bet that the failure was transient.
That bet pays on transport faults (a dropped socket, a timeout, a 502) and it
does not pay on anything deterministic: a 4xx, a rejected key, a missing field,
a wrong URL, a validation error, an empty result set. Read the error class
before spending an attempt. Two retries of a transport fault, then treat it as
deterministic.

**Where retrying is expensive.** Metered resources, paid API calls, free-tier
quotas, rate-limited endpoints, CI minutes, raise the bar, not lower it. A
retry that costs quota to re-learn a known failure is the worst kind: the
failure was already proven, and the retry spends the thing you need for the
fix. A rate limit with a stated reset is the one case where waiting is the
right move, and the correct shape is *stop and come back after the reset*, not
poll the limit. Never spend metered calls proving a 429 will still be a 429.

**What the third failure is for.** Not an apology and not a fourth try. Write
down the three attempts and what each one eliminated, that list usually names
the wrong assumption by itself. Then either attack the assumption (a different
question, not a different parameter) or surface to the user with the wall named
plainly. Escalating at three is the designed outcome, not a shortfall of
effort.

**The tell that you're in the loop:** you can describe what you're about to do
and it is a rephrase of something already in the log. Stop there.

## Frame Triggers (the layer above the Rule of Three)

The Rule of Three governs one approach. These govern the premise that approaches share,
which is where long nights are actually lost: three boot doors were built before anyone
read the list of doors the firmware itself offers.

**T0 · Enumerate what the system says about itself before designing anything.** Its own
boot list, its own inventory (`lsblk`, `--version`, `systemctl status`), its own logs, its
own schema. Design from that list, never from the plan. A device that names two bootable
things cannot boot a third, however correct the third is.

**T1 · Name the mechanism, not the invocation.** Write one line: "make X load Y". If the
same mechanism line appears twice with different parameters, that mechanism is dead; stop
varying parameters. This is the Same-Approach Detector with a written line to compare.

**T2 · The same failure signature twice is a constraint, not a bug.** Identical error,
identical file, identical status code reached by a different route means the route was
never the variable. Treat the signature as the system stating a rule, then find that rule
in the system's documentation.

**T3 · A source's answer is not evidence until the source's question agrees.** When an
answer recommends X, check whether the asker already tried X and reported the same
failure. A recommendation read without its question is how a disproved fix gets shipped.

**T4 · Validate the instrument before reporting a defect.** A failing test can mean the
system is broken or that the test measures something else. Before escalating "X is
broken", prove the probe is in scope and measures what you think. A false defect is
worse than a missed one: it redirects real work and spends the other party's trust.

**T5 · Two steps with no new fact means the frame is wrong.** Not the parameters. If the
last two actions produced nothing the earlier ones had not, stop and re-derive from T0.

**Outer limits, deliberately loose.** Same mechanism twice (T1); same signature twice
(T2); two fact-free steps (T5); a third distinct mechanism inside one strategy kills the
strategy, not the mechanisms. They sit at the outer edge because inner failures carry
information: these exist to stop a loop, not to stop work.

## The Second Reader

In a long multi-system night, every loop-break came from a second party reading the first
party's claim: a workstream catching a recommendation its own source had disproved,
another measuring what the first had assumed, the user photographing the one screen
nobody had looked at. The first reader is inside the frame; the second reader's only job
is to ask whether each claim matches its source.

Use it when being wrong is expensive: multi-system, physical access required,
irreversible steps, or anything already past two mechanisms. Shape: one party does the
work; a second party (a workstream, with the artifacts pasted in, since it cannot read the
first party's chat) answers exactly three questions. Which claims here are unverified?
Which assumption contradicts something the system itself said? What single test would
falsify the current hypothesis most cheaply? The second reader never takes over the work.

## Owner's Standing Protocol (2026-11-03)

Fixed escalation ladder, hard-coded. Do not deviate, do not thrash:

1. **Failure → STOP and re-ORIENT.** Get the bird's-eye view first: *why did this fail, what is different about the next attempt?* Never skip straight to a fix.
2. **Never repeat a failed action as-is.** If doing X failed, doing X again the same way is definitionally wasted work. The next attempt must differ in mechanism, not in hope.
3. **Try the different thing once.** If it still fails:
4. **Research how others fixed it** (docs → GitHub issues → forums → other sources). Try their fix. If it works, move on. If not:
5. **Switch sources and approach.** Bounded attempts: a *reasonable number* (rule of thumb: 3 distinct approaches), then **stop and tell the user you're stuck**: what's known, what was tried, where the wall is. They break the tie.

Absolute bounds: never work on one problem indefinitely (no infinite loop), never burn attempts on identical retries, and the "tell the user" out is guaranteed, it is not a failure of effort, it is the designed terminal state.

## Escalation Pathway

When ORIENT produces no new hypotheses:

1. Search official docs: the tool's documentation, README, wiki
2. Search GitHub issues: closed AND open, for the exact error message
3. Search technical forums: Stack Overflow, relevant subreddits. CAVEAT: r/ArtificialIntelligence and similar are mostly beginners. Treat forum answers as leads, not solutions.
4. Flag the ceiling: tell the user: "Here's what we know, here's what we've tried, here's where I'm stuck. These are the options I see." Let them break the tie.

## Anti-Patterns

| Pattern | Why it fails | What to do instead |
|---|---|---|
| "Try one more variation" | The approach is broken, not the variation | Abandon the approach. ORIENT. |
| Fixing without OBSERVE | You don't know what changed | Re-OBSERVE after every action |
| Skipping ORIENT | Unchallenged assumptions compound | List assumptions, kill at least one |
| Asking user for precision UI repeatedly | The instructions are wrong, not the user's execution. If they follow your directions and it still fails, the URL/value/command you gave them is broken — not their typing. | Verify the instruction before asking again. Test the URL/value yourself locally. If it works for you and fails for them, the problem is the delivery channel, not the user. |
| "We could try X, Y, or Z" without picking | Listing options is not deciding | DECIDE. Pick one. Execute. |
| 10+ turns without self-audit | You're in a loop and don't know it | Trigger: every 5 turns, force ORIENT |

## Quick Reference Decision Tree

```
Problem reported
  │
  ├─ Single system, reproducible test? → systematic-debugging
  │
  └─ Multi-system OR human-in-loop OR already stuck?
      │
      OBSERVE: What IS happening? What IS NOT?
      │
      ORIENT: What am I assuming? Can I verify?
      │
      DECIDE: Top falsifiable hypothesis. Best test.
      │
      ACT: One action. Capture result.
      │
      └─ Loop: Re-OBSERVE
           │
           ├─ 3+ failed fixes? → ORIENT (don't fix again)
           ├─ 3+ same approach? → Abandon approach
           ├─ 5+ turns no audit? → Force ORIENT
           └─ No new hypotheses? → Escalate (docs → GitHub → forums → flag ceiling)
```

## Extensibility

This skill grows as we discover what works. Add patterns, heuristics, and platform-specific rules here:

### Discovered Patterns

<!-- Add entries as: date, pattern, example -->
- **2026-12-22: A foreign OS onto a machine whose firmware you do not control.** Enumerate the firmware's own boot list first (its Boot tab, `bcdedit /enum firmware`, `efibootmgr`), then design. Firmware boots loaders from a system partition and only from a path it names; a plain FAT32 data partition is never offered, and Windows Boot Manager cannot chainload a Linux EFI loader on every board (0xc000007b through `bootapp`, `bootsector` and a retargeted `{bootmgr}` alike). What worked: the shim and grub at the ESP fallback path `\EFI\BOOT\BOOTX64.EFI`, which the firmware's own existing entry already points at, so no NVRAM write is needed. Related: bcdedit can write an NVRAM entry, but a firmware boot option has to point at a file on a partition, never into the BCD store.
- **2026-12-22: A config-validation error is not a disk failure.** Subiquity's "autoinstall config did not create needed bootloader partition" is raised before any disk work, so the disk is intact and the fix is one line (`grub_device: true` on the ESP partition, with a filesystem and a `/boot/efi` mount). Read the disk state before assuming damage: the installer's own shell lists it, and that list is the evidence.
- **2026-11-03: Strict-docs-build failures are almost always link rot after a reorg.** `mkdocs build --strict` (or any lint-as-CI) fails with N warnings that name the exact file:line. Fix the links, not the build: (1) a doc moved into `archive/` keeps root-relative links: prepend `../`; (2) a doc linking to a repo file outside `docs/` (e.g. `../bot/skills/x.md`) can't resolve, use the GitHub blob URL instead of copying the file into docs; (3) pages not listed in nav are INFO, not warnings, leave intentional orphans alone. Verify with the exact same local build command (`mkdocs build --strict`) BEFORE pushing; the CI re-run is then pure confirmation.
- **2026-10-22: Password/auth credential-source tracing.** When a service prompts for a password but no credential appears configured (no env var, no config file, no settings), trace the priority chain from most runtime-proximal to most abstract: (1) running process environment (`ps eww -p <pid> | tr ' ' '\n' | grep '^VAR='`), (2) process launcher/unit file (launchd plist `EnvironmentVariables`, systemd unit, Dockerfile `ENV`), (3) `.env` or shell profile sourced by the start script, (4) the service's config file declared in docs (settings.json, config.yaml), (5) the service's own source code (the fallback/default logic). Each layer either holds the value, cascades to the next, or defines how the next layer is resolved. The user's webui `.env` sourced `MCP_FOUNDRY_PASSWORD` for MCP tools but NOT `HERMES_WEBUI_PASSWORD` for its own auth (the start.sh sources `.env` via `set -a`; the password could live there but doesn't). The launchd plist and settings.json both lacked it; `api/auth.py` confirmed auth is off when both env var and hash are absent. The diagnostic chain proved the login page was a stale browser state issue, not a configured password that was lost.
- **2026-07-06: iPhone Mirroring trap.** Using screen sharing to debug a phone app's settings is an anti-pattern. It's a pixel stream with no accessibility tree: you can see but not touch. When the problem is "wrong value in a text field on a phone," the fix is getting the right value to the user through a different channel (clipboard sync, short URL, dictation), not squinting at a screen.
- **2026-07-07: iPhone Mirroring click loop (reinforcement).** Agent repeated the pixel-click pattern despite the skill explicitly warning against it. Root cause: the agent rationalized "this button is obvious, one click should work." Pattern: click → verify → "didn't land, adjust coords" → 5+ turns burned. **Hard rule: maximum 2 pixel-click attempts through iPhone Mirroring. After 2 failures, stop and tell the user what to tap on their phone.** Do not attempt a third coordinate.
- **2026-07-07: cua-driver fallback path.** When `computer_use(action="capture")` returns empty (0x0), switch to MCP cua-driver tools: `mcp_cua_driver_get_accessibility_tree` → `mcp_cua_driver_list_windows` → `mcp_cua_driver_get_window_state`. For full-screen captures, `mcp_cua_driver_set_config(capture_scope="desktop")` then `mcp_cua_driver_get_desktop_state`. Also: `mcp_cua_driver_get_window_state` with `include_screenshot=true` + `max_elements=50` is the most reliable single-call capture path.

### Custom Heuristics

<!-- Add entries as: condition → action -->
- **iPhone Mirroring pixel-click:** 2 failed clicks → ABANDON PIXEL PATH. Tell user what to tap on phone. Do NOT attempt a third.
- **Empty 0x0 captures from computer_use:** FAIL FAST. On the second empty capture, switch to MCP cua-driver tools. Don't retry computer_use.

### Platform-Specific Rules

<!-- Add entries as: platform, rule -->
- **iOS/iPhone:** Can't remotely type into iPhone text fields. Use Universal Clipboard, URL shorteners, or verbal instructions. Pixel-clicking through iPhone Mirroring is unreliable: maximum 2 attempts, then verbally tell the user what to tap.
