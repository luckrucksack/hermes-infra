# Approval forensics: what did the user approve, and why the nag

When the user says "I just okayed something" or complains about a recurring approval prompt.

When the user says "I just okayed something" or complains about a recurring
approval nag, the decision is discoverable:

- **`hermes approvals suggest`** mines the last 90 days of approval
  decisions from the session DB and proposes `command_allowlist` entries,
  grouped by class with approval counts and example commands — the fastest
  way to see which command class (e.g. `python3 *`) keeps prompting.
- **WebUI approval clicks leave no `approval.request` event in
  `_run_journal/*.jsonl`** — that journal records tool calls/reasoning/
  tokens only. To find what the user actually approved, check
  `stat ~/.hermes/config.yaml` (mtime = when an approval wrote an
  allowlist/mode change) and grep `~/.hermes/logs/agent.log` around that
  timestamp.
- **`approvals.mode` YAML gotcha:** `approvals.mode: false` parses as
  boolean False and `_normalize_approval_mode(False)` returns `"off"`
  (full bypass). Bare `mode: off` also parses as False → "off". A config
  that looks like it should prompt is actually bypassing everything.
- Google Drive read-free/write-gated policy + MCP `trust: untrusted`
  lever: see `references/drive-approval-policy.md` (copied here from `google-integrations-hermes`).
