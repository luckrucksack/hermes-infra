#!/usr/bin/env bash
# Deterministic gate for the weekly memory-dream cron: "DUE" when the guard
# says a pass is due, "OK" otherwise. No timestamps — identical output skips
# the agent run entirely (zero LLM cost when memory is healthy).
#
# The forced disk sweep lives HERE, not in the job's pre-run script, because
# cron applies the monitor gate BEFORE it runs the script (cron/scheduler.py:
# _apply_monitor_gate, then the pre-run script). A sweep in the pre-run script
# would therefore only happen on weeks the dream was due — a weekly chore that
# silently skips most weeks. This file runs on every Sunday tick, gate or no
# gate, so the sweep is genuinely weekly and still costs nothing.
#
# The sweep must not touch the gate line: its output is hashed, and a line that
# changes every week would wake the agent every week. The guard reports through
# its own log and its own Conduit notify (100 MB floor), not through this line.
set -euo pipefail
# The cron gate suppresses the agent when this output is UNCHANGED from the last
# run. A bare "DUE" therefore deadlocked the job: it printed DUE on Nov 1, the
# agent ran, no pass was marked, and every later week compared DUE==DUE and was
# suppressed as "no_change" (verified 2026-11-10 — 9 days due, zero passes).
# The date makes the line differ per day, so a pass that is still due re-fires.
# "OK" stays constant, so a healthy week still costs nothing.
~/.hermes/scripts/disk/disk-guard.sh --force >/dev/null 2>&1 || true

if ~/.hermes/skills/memory-dream/scripts/should-dream.sh check >/dev/null 2>&1; then
  echo "DUE $(date +%F)"
else
  echo "OK"
fi
