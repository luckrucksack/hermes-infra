# Inbox capture & review pipeline — RETIRED 2026-10-01

Deleted at the user's explicit request. Kept as a tombstone so it is not rebuilt.

**The entire system is deleted, at the user's explicit request. Do NOT rebuild any
part of it without a direct ask.** Both crons ("Inbox capture (daily)", "Weekly
inbox review"), `inbox-collect.py`, its state file, the hermes-infra symlink,
`docs/inbox.md`, `~/workspace/inbox.md`, both jobs' run records, and the usage rows
in `cron/usage_audit.jsonl` are gone — swept through the fire locks and notepad
rows, verified zero. The run SESSIONS in state.db were a leftover that kept
showing in the WebUI "Cron Jobs" project long after the definitions died —
that layer is deleted separately, see "Nuking cron completely" above.

**Why it died, in one line:** it was write-only by construction. The miner delivered
`local`, so 54 daily runs (~27.9M tokens — 96% of all cron token spend) never reached
the user; only the weekly digest ever surfaced, and it reported the same rotting
items for 80 days.

**The rule that outlives it:** a `deliver: local` job is invisible in practice — if
nobody opens `cron/output/<job-id>/`, the job is a no-op in the user's life. Any job
capturing information the user must act on has to deliver to a real platform channel.

Kanban is the surviving task list; board semantics, conversation mining, and repo
notes: `references/kanban-task-board.md`
