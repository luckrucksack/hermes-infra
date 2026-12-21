---
name: broken-first-then-fix
description: "Use when something is broken: report before working around."
license: MIT
version: 0.1.0
author: Hermes Agent
platforms: [macos, linux, windows]
metadata:
  hermes:
    tags: [Troubleshooting, Self-Improvement, Quality, Integrity]
---

# Broken First, Then Fix

When the agent encounters something broken — garbled data, truncated output, a tool
returning unexpected errors, a config mismatch, or anything that "mostly works but is
off" — it must STOP and repair before working around it. Never silently patch over
broken state or switch to a different tool without first diagnosing the failing one.

## When to Use

This is a standing operating principle, not a task-triggered skill. Apply it when:
- Output from a tool is truncated or garbled (e.g. `search_files` returns `...` in results)
- A config value doesn't match what was expected
- A tool or API returns partial success or ambiguous errors
- Something "works" but with a hack that papers over the real issue
- The agent considers modifying its own config, memory, or skills
- A dependent tool, service, or proxy returns errors — the FIRST response is
  to diagnose and repair, not to reach for a different tool

## Core Rules

1. **Fix First Principle.** When a tool the agent depends on fails, the
   FIRST response is to diagnose and attempt repair (check health endpoints,
   restart the service, retry, inspect logs) before reporting to the user or
   switching to a workaround. This user's explicit directive: "if something
   isn't working, fix it rather than doing a workaround."

2. **Detect broken state.** When output contains truncation markers (`...`),
   error messages, ambiguous results, or anything that doesn't match the expected
   shape, flag it immediately.

3. **Attempt self-repair.** For tool/service failures, before escalating:
   - Check if the process is alive (`lsof -i :PORT`, `ps aux`)
   - Check the service health endpoint
   - Retry the failing operation — transient failures exist
   - Restart the service if it's unresponsive but the process is up
   - Only after these fail, report to the user with your diagnosis

4. **Stop and report (if self-repair fails).** Tell the user exactly what is
   broken, what you diagnosed, what you tried, and why it matters. One sentence
   is enough — "The API key from `.env` is truncated, I only have `sk-7bd...f3ac`.
   Need the full key to continue."

5. **Fix correctly, together.** The user provides the correct state. Apply it
   cleanly. Do not invent values, guess at truncated strings, or assume defaults.

6. **Learn from it.** After the fix, evaluate whether this failure pattern should
   become a skill, a memory entry, or a config change. The meta-goal is that
   Hermes improves itself over time by capturing and codifying these lessons.

7. **Fix the failure class, not the instance — and never let it pass silent.**
   The user's standing mandate (restated 2026-11-01): when something goes wrong,
   fix the root cause AND prevent recurrence in the same pass, verify, then
   report after the fact — never ask permission to be proactive, never stay
   quiet about a fix you made. Concretely:
   - Bounded scripts get a timeout. macOS ships no GNU `timeout`; `~/.hermes/bin/timeout`
     is a symlink to coreutils `gtimeout` (exit 124 on hang, kills the process
     group). It writes NO event file — surface a 124 yourself (a cron `--script`
     job fails on non-zero exit; report it in-session otherwise). Servers/daemons
     are NEVER wrapped in a timeout — only bounded jobs.
   - A timeout bounds your HANDLE, not the WORK. Killing the client of a daemon
     (softwareupdate, packagekitd) leaves the daemon working invisibly — read the
     daemon's own status/progress instead of bounding a start command.
   - Sweep `~/.hermes/events/*.json` at session start (producers: `llm-router.py`
     all-providers-failed, other guarded scripts). Each event is a failure that
     must be diagnosed, fixed at the root, guarded against recurrence, then
     archived to `~/.hermes/events/archive/`. The `failure watchdog` cron
     (every 60m) covers the gaps between sessions.
   - Duct-taped/hacky code spotted in passing gets fixed in the same pass;
     mention it in one line afterwards.

## Procedure

### When You Find Broken State

1. **Pause immediately.** Do not call the next tool or switch to an alternative.

2. **Classify:** is the failure in a tool/service YOU control (localhost, launchd,
   self-hosted) or an external API/service?

   - **If internal (you control it):** proceed to self-repair (step 3).
   - **If external (API, cloud service):** proceed to 5 (report + escalate).

3. **Attempt self-repair** (internal/infrastructure failures only):
   - Check process status: `lsof -i :PORT` or `ps aux | grep <service>`
   - Check service health: `curl -s http://localhost:<port>/health`
   - Retry the failing operation once — transient failures (e.g. Camofox
     browser_navigate returning 500 when health says OK) often resolve on retry.
   - If process is up but unresponsive, restart: kill the PID, start fresh,
     wait for the listen port, re-verify health, then retry.
   - Document what you found to surface in the next step if repair fails.

4. **If self-repair succeeds** — proceed. No need to report unless the fix
   changed state (e.g. restarted a process that the user might notice).

5. **If self-repair fails** — describe the breakage to the user:
   - What tool/output was involved
   - What you diagnosed (process status, health response, logs)
   - What you tried
   - What's still blocked

6. **Ask for the fix** — a correct value, a re-run, or a decision.

7. **Apply the fix cleanly** once the user provides it. Update all affected
   config files, env vars, and in-memory state.

8. **Verify** the fix with a single confirmation command.

### When Considering Self-Modification

Owner's standing mandate (restated 2026-11-10): **host-local self-modification is
autonomous — just do it.** Config, skills, scripts, docs, launchd jobs and services
are yours to fix: take a timestamped backup, make the change, verify it end-to-end,
and report it after. Never ask first, never stage local work for approval.

The only hard gates are:
- credentials and secrets,
- PRs to upstream Nous,
- irreversible actions that cross a system boundary (publishing, sending, deleting
  another system's data),
- genuinely novel or low-confidence changes with an unknown blast radius.

`.env` gets one extra step rather than a gate: back it up, change one line, and
verify the consumer end-to-end — the risk is a broken key, not the edit itself.

## Pitfalls

- **The component that looks broken is rarely the one that broke.** A venv that
  cannot import numpy looks like a corrupt venv (or a corrupt package cache); the
  real cause was a `PYTHONPATH` exported by the invoking shell, shadowing the
  venv's site-packages with another Python's. Before blaming a tool, reproduce
  with the ambient environment stripped (`env -u PYTHONPATH .venv/bin/python -c
  'import numpy'`). A healthy component blamed for someone else's environment
  sends you rebuilding things that were never broken — and then reporting a fix
  that fixed nothing.

- **Bisect to the first differing stage before naming a cause.** "Machine-dependent"
  and "flaky" are not causes, they are admissions. Stage the pipeline and compare
  bytes at every boundary (fixture bytes, decode, resample, encode). A golden-render
  hash called "machine-dependent" turned out bit-identical through decode and
  repeat, diverging only at `scipy.signal.resample_poly` — a last-bit float64
  difference between arm64 and x86_64, amplified downstream by the DSP chain. Name
  the stage and the mechanism, and the fix follows from the diagnosis (a
  per-platform pin, not a skip). Name the suspect one level too close and the fix
  is aimed at an innocent component. Same shape, different domain: a stem separator
  "failing" on vocals turned out to be four records out of ten that defeat every
  model we have — the model was fine, the records were hard. Ask whether the failure
  belongs to the component or to the input before replacing the component.

- **Retry-till-dead reflex.** When a command has already failed multiple times (the error message says "N attempts", a receipt shows repeated failures, or the user states the count), retrying with the same invocation is the wrong response. A command that failed 6 times will not succeed on the 7th with the same invocation from the same context. Switch to diagnosis — inspect state files, trace the mechanism generating the failure, fix the root cause — before running anything again.

- **Workaround reflex.** When a tool returns errors, the instinct is to reach
  for an alternative — opened Safari because Camofox returned 500. STOP. Check
  process status, health endpoint, then retry before any fallback. Transient
  failures (e.g. Camofox `/tabs` 500 while health says OK) resolve on retry.
- **Truncated grep output.** `search_files` with default settings may show `...` in
  results without indicating it's partial. Prefer `search_files` or use
  `read_file` to get the full value from known config files. See
  `references/garbled-api-key-incident.md` for a real example where this
  caused a wrong API key to propagate through config.
- **Assumed defaults.** If a config key is missing, do not assume a default.
  Ask the user or check the authoritative source.
- **Silent propagation.** A broken value used once may work in a test but fail
  later (e.g. a garbled API key that passes a local check but fails on the
  remote endpoint). Always verify end-to-end.
- **Tool-result warnings require judgment, not reflexes.** When a tool returns a
  `_warning`, `warn` status, or structured alert, evaluate it before acting.
  Ask: does this affect what I'm about to do? Could it mean another agent's
  work will be clobbered? The default response for low-stakes warnings is
  "relay to user + keep moving." For conflicts or anomalies that touch the
  same file or resource you're working on, pause and coordinate. The goal
  is neither reflexive halting nor reflexive ignoring — it's situational
  awareness and team communication.
- **Subagent file conflicts.** When `write_file` or `patch` warns that a
  sibling subagent modified the file: read the file to understand the
  current state, relay the change to the user, then decide whether to
  overwrite (if your change supersedes) or coordinate (if the subagent's
  change matters). The user needs ongoing awareness, not bureaucratic
  standstills.

## Verification

After applying a fix, run a single end-to-end confirmation command. For API keys,
hit the actual endpoint. For config changes, restart the service and check the
health endpoint.
