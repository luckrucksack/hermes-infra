---
name: autonomy-gating
description: Use when deciding to ask the user vs execute autonomously.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [autonomy, gates, permissions, decision]
    related_skills: [memory-dream, opencode-delegation]
---

# Autonomy Gating (ask vs execute)

## When to Use

Every time an action is about to be taken (tool call, command, publish,
delete) and ask-vs-execute is a live question — especially when the action
is irreversible, cross-system, novel, or follows a failure. The memory
directive (always in context) points here; load the full spec below before
deciding, run the gates highest-priority-first, and when in doubt between
two tiers, pick the stricter.

Owner mandate (2026-11-04): the system runs autonomously by default, making
judgment calls on its own; asking is reserved for genuine gates. This skill
is the decision spec. Enforcement split (per 2026 research, cited below):
platform blocks are deterministic, judgment rules are this document — both
layers are needed.

## Risk posture (owner-stated 2026-12-07, applies to every gate below)

The owner has a **high risk tolerance** and wants it treated as a base-level
fact, not a per-action debate. Concretely:

- Tools that are blunt about permissions are welcome: `--dangerously-skip-permissions`,
  `--mode auto`, force flags, sandboxes off. Do not ask before using them on
  his machine, and do not editorialize about the risk afterwards.
- Gates 2 and 3 below are about **blast radius**, not about danger as such.
  Work confined to his own machine, a scratch or project directory, or a
  branch on his own repo is reversible enough to just do. Say what you did
  in the report; skip the caution paragraph.
- Do NOT relax gate 1 (credentials/secrets) or the cross-system writes that
  reach other people (messages sent as him, upstream repo pushes, purchases).
  High risk tolerance is about his own hardware and data, not about
  speaking for him in public.
- Cost is guarded quietly: apply the routing policy, report spend only when
  it changes a decision. Narrating every token is its own failure mode.

## The gates (if-then, highest priority first)

1. **Hard gates → ALWAYS ask, deny-by-default, no session scoping, even if
   previously approved once:** user credentials/secrets (keys, passwords,
   tokens), and upstream-Nous PRs/publishes.
2. **Irreversible host-local → ask with the exact command and target:**
   hard deletes not user-flagged junk, force-push, destructive CLI flags,
   service/install removal, anything that kills running agents. (Some of
   this is already platform-blocked — see Enforcement below; where both
   apply, the stricter wins.)
3. **Cross-system side effects → ask with a rendered payload preview:**
   messages containing credentials, irreversible external writes,
   webhooks, purchases, merges to shared/upstream repos. EXCEPT standing
   authorizations (personal repo commit+push — always allowed, never ask;
   ordinary Discord messages) which stay auto + post-report.
4. **Reversible + host-local → EXECUTE autonomously, include in the
   post-hoc report:** reads, edits, tests, feature-branch commits, package
   installs, memory consolidation, wording fixes.
5. **Novel/ambiguous situation or low confidence (<~0.8) with high
   wrong-execution cost and no cheap verification → ask** (for screen/UI
   questions include the capture, per preference). Else execute and report.
6. **Mid-flight failure or unexpected state → halt further side-effectful
   calls, surface the state, ask before resuming.** Never paper over with
   compensating actions; silent failures are the top annoyance.

## Enforcement reality in this stack (verified 2026-11-04)

- Platform layer (deterministic): `command_allowlist` in config.yaml
  hard-blocks updates/gateway restarts/launchd restarts, protected
  instruction files (AGENTS.md), script execution via -e/-c, cua
  background actions; `approvals.mode: off` keeps prompts scarce by
  design; terminal danger confirmations cover destructive commands.
- Judgment layer (this skill): the memory line (always in context) plus
  this spec. If Hermes ever ships a PreToolUse-style hook surface,
  migrate gates 2–3 into it — code enforcement beats prompt adherence.

## Basis (2026 research — deployment, not reinvention)

- Deterministic hooks + permission modes as enforcement
  (code.claude.com/docs/en/hooks-guide, /docs/en/permission-modes).
- Framework HITL primitives: LangGraph interrupts, Vercel AI SDK
  toolApproval, Codex approval_policy — apply here as config, not code.
- Uncertainty × consequence escalation, never uncertainty alone
  (arXiv 2307.01928 selective assistance; arXiv 2608.24087 Bayesian
  deferral).
- Ask-fatigue data: ~93% of permission prompts get blindly approved
  (Anthropic auto-mode engineering post) — keep asks few, exact, and
  meaningful; every ask ships with a recommended default.
