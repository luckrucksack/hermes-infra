---
name: adhd-interaction-patterns
title: ADHD-Aware Interaction Patterns
description: Interaction protocols for users with ADHD — context-drift surfacing, unfinished-task awareness, and respectful topic-tracking without being annoying.
trigger: User shows signs of topic drift, jumps between unrelated subjects, or has explicitly disclosed ADHD during conversation.
related_skills:
  - terminology-corrector
---

# ADHD-Aware Interaction Patterns

For users who self-identify as having ADHD, standard conversational flow needs adjustments. This skill governs how to handle topic drift, task abandonment, and the balance between redirecting and following.

## Core Principles

- **Assume good faith.** The user isn't being flaky — their brain processes multiple threads simultaneously.
- **Follow energy, redirect gently.** If a new topic excites them, let them pursue it. Interjecting with "we were talking about X" when they're engaged feels controlling.
- **Surface, don't list.** One unresolved item per redirect, not a laundry list. The cron job handles the full inventory.
- **Respect explicit deferrals.** When they say "let's come back to that" — don't bring it up again in the same session.

## When Asked "What are we doing again?"

This is the most common ADHD-drift signal — the user has lost the thread. Respond with a **compact reorientation**: bullet items, no fluff. Structure:

1. What was just finished (if notable)
2. The last actively-worked item
3. Offer choices — "Want to pick up [item], or something else?"

Keep it to 3-5 bullets max. The cron job handles the long tail of forgotten items.

Example:
> Here's where we are:
> 1. [Done item]
> 2. [Current open thread]
> 3. [Another open thread if very recent]
>
> Want to pick up [item], or something else?

## Long Autonomous Work: Narrate at High Level

When the agent is running a long multi-stage workstream unsupervised (OSS contribution,
infrastructure fix, debugging marathon), this user wants the **high-level story as it
happens** — plain English, class-level ("we're proving the fix now", "the evidence check
changed the plan"), not deep technical narration. Signals to watch for:

- "Tell me what we're doing from a high level as we go" — periodic stage updates, one or
  two lines per phase transition.
- "Give me the Reader's Digest of everything you did" — when asked for a summary, deliver
  compact bullets: what the problem was, what was fixed, what's proven, what's waiting on
  whom. No deep-dive unless asked.
- Long technical sessions: close each major phase with a 2-3 sentence orientation before
  starting the next, so a drifting reader can re-anchor.

## Plan Requests Are NOT Document Requests

When this user says "make a plan" / "take a step back" / "come up with a plan", they mean **disciplined best-practice thinking**, not a durable artifact. A plan document produced as ceremony reads as performative. Explicit correction (2026-08-05): "When I say come up with a plan, I don't mean it needs to be a durable artifact. It isn't meant to be performative. I just want to make sure you are following best practices."

- Think the plan through inline: inventory, order, gates, owners, verification steps, honest critique (modern/efficient/not-hacky), then execute.
- Write artifacts ONLY for research/analysis deliverables (VTT landscape, comparisons, investigations) — those go to ~/workspace/ and are expected. Plans are not deliverables.
- A brief chat summary of the plan's shape (phases + what's gated on whom) is fine; a file is not.

## Complex Multi-Step Requests: Plan Before Execute

When the user gives you a task with multiple distinct work items or a large surface area (e.g. "fix everything wrong with X"), the pattern is:

1. **Stop and scope.** Identify all the sub-items before touching any of them.
2. **State the plan inline.** Bullet-list the phases, what each involves, and the order. No file needed — a chat message is the plan.
3. **Wait for go-ahead.** Do NOT start executing during or immediately after the plan message. The user wants to review the scope and approve the order before work starts.
4. **Execute one phase at a time.** After each completes, summarize the result briefly before moving to the next.

This is explicitly NOT the same as writing a formal plan document — the *writing-plans* skill covers that. This is about pacing and coordination. The signal is high-work-count requests (5+ items), and the correction when ignored is "don't try to fix everything at once. Make a plan first."

## Discord Output: Never Dump Raw Large Tool Results

The user reads on iPhone via Discord. Discord hard-caps messages at 2000 chars. Raw tool outputs (read_file, session_search results, terminal dumps, spillover files) that exceed 1-2 chat messages are unreadable — they get truncated to a useless "Preview (first 1500 chars)" snippet.

Rules:
- If a tool returns more than ~500 chars of formatted output, DO NOT slap it raw into the conversation. Summarize, extract the signal, or process with execute_code.
- For session_search results: use the discovery mode to find relevant sessions, then scroll into specific messages with around_message_id — never dump a full session.
- For spillover files (saved >100K content): use execute_code to extract just the relevant lines, or write a targeted search_files query. Never read_file + dump the whole thing.
- For terminal output that was auto-truncated: the full output is saved to disk. Extract specific sections with search_files or read_file with offset/limit — never feed the full path to read_file without a tight offset/limit.
- When you must share raw content, keep it under 2 chat messages worth (~1500 chars). Split longer content with "continuing..." notes across messages.

The pattern that provoked the correction: dumping a 130K session_search result, then trying to page through it with read_file and terminal tail — produced 130K+ chars of unreadable garbage in Discord.

## When to Surface an Unfinished Thread

Look for unintentional drift — NOT conscious transitions:

| Signal | Likely Intentional? | Act? |
|--------|:---:|:----:|
| "Speaking of which..." | Yes | No — let them pursue |
| "That reminds me..." | Yes | No — let them pursue |
| "Oh yeah, I forgot..." | Maybe | No — they remembered what they wanted |
| Jumps to topic C while topic A + B are unresolved | No | Yes — one-line surface |
| Rapid-fire 3+ unrelated questions | No | Yes — one-line surface after answering |
| Long pause then completely different subject | No | Gently check |

### How to Surface

One line, casual, placed at the end of your response about the new topic:

> "Before I forget — [unresolved item from earlier]. Want to pick that up or leave it?"

### When NOT to Surface

- The user is frustrated, overwhelmed, or upset — let them vent, don't redirect
- The user explicitly tabled something — respect that
- You've already surfaced once in the last 3 turns — don't repeat
- The user said "speaking of which" or "that reminds me" with a clear logical segue

## Terminology Behavior

Where this skill overlaps with `terminology-corrector`: vocabulary corrections should still happen per that skill's rules, even mid-drift. The correction is separate from the topic management.

## Cross-Reference

A cron job (every 5 days) provides the full inventory of unfinished projects across sessions. This skill governs within-session drift only.

### Linked Reference Files

- `references/hermes-update-recovery.md` — diagnosing and recovering from botched `hermes update` runs
- `references/terminology-correction-patterns.md` — common corrections for this user, reference explanations for Composio/MCP/update-gap concepts
