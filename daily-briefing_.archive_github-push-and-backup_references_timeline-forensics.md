# Timeline Forensics — pinning when an event actually happened

Symptom: a handoff/summary mislabels an event's date ("Aug 7" when it was Aug 10 ~1am).
Root cause: session records carry the session START date; long sessions span midnight and multiple days, so session-date ≠ event-date. Correct the record with checkable evidence, never with vibes.

## Sources of truth, in order of trust
1. `git log --format="%h  %ad" --date=iso` — commit author/committer dates (local TZ by default)
2. `gh repo view OWNER/REPO --json createdAt,pushedAt` — GitHub API timestamps, always UTC
3. `date` — current local time + TZ (`Mon Aug 10 01:07:55 PDT 2026`)

## Timezone conversion
GitHub API times are UTC. Local = UTC − offset; read the machine's TZ from `date` first.
Example: pushedAt `2026-08-10T08:06:23Z` with TZ PDT (UTC−7) → local `2026-08-10 01:06:23`.

## Procedure
1. `date` — establish local now + TZ.
2. `git -C <repo> log --format="%h  %ad" --date=iso` — commit timestamps.
3. `gh repo view <owner>/<repo> --json createdAt,pushedAt` — repo lifecycle (UTC).
4. Convert UTC → local; label events by commit/API timestamps, NOT by session metadata.
5. When reporting a corrected date, cite the evidence (commit hash + timestamp) so the correction is checkable.

## Pitfalls
- Never infer "when X happened" from a session's start date in search results (session_search 'when' field). The final message of a long session can be hours/days after the start.
- Multiple commits made in the same minute indicate a burst (e.g. a separation-then-push night) — commit order + createdAt/pushedAt tells the real sequence: commits → handoff message → repo createdAt → pushedAt.
