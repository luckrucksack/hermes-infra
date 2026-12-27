# Gmail connection plan (via existing Composio project)

Status 2026-08-11: direction decided (v1 = `gmail.readonly`), NOT executed.
Awaiting user go-ahead + consent click. Full decision record:
`~/workspace/gmail-connection-decision.md`.

## Why read-only first

- Covers the actual use case (email-cron: daily prioritized summary, identify
  needs-response) with zero mailbox-write capability.
- Escalation to drafts later = 2-minute re-auth, not a migration.
- Least privilege + trust escalation (user principle).

## Gmail OAuth scope granularity (durable fact)

- `gmail.readonly` — search/read/threads only, no writes
- `gmail.compose` — drafts AND send (inseparable at the scope level)
- `gmail.send` — send only
- `gmail.modify` — everything (delete, archive, labels, spam)

"Never send" is therefore a POLICY rule whenever compose is granted, not an
access control. Perplexity's "draft but never send" framing is not expressible.

## Connection flow (same as GitHub toolkit — see composio-github-connection.md)

1. `GET /api/v3/auth_configs` — reuse or create a Gmail auth config
   (scopes `gmail.readonly` + `userinfo.email`, composio-managed OAuth).
2. `POST /api/v3/connected_accounts/link` → `redirect_url` from the response.
3. Hand the URL to the user — the Google consent click is ALWAYS the user's
   (identity surface; agent never fumbles it).
4. `hermes gateway restart`; fresh session (`/reset`) registers GMail_* tools.
   Expect ~61 GMail_* tools + 2 triggers (stock gmail toolkit, verified via
   `/api/v3/toolkits`).
5. Run the read-only test prompt (below) before any standing policy.

## Read-only test prompt

"Test my Gmail connection. Search only unread mail from the last 7 days. Give
me a prioritized summary and identify messages that need a response. Do not
send, draft, archive, delete, mark spam, change labels, or otherwise modify
anything."

## Standing policy placement

"Paste as ongoing operating rules" is under-specified for Hermes. Right home =
a skill (e.g. `gmail-access`) loaded on demand; a cron job can load it per run.
NOT the global system prompt (context tax for non-email sessions) and NOT
memory (injected every turn; store is ~full). Reply drafting v1 = text in chat
for the user to send.

## Corrections to the Perplexity plan (why)

- "Hermes will open the authorization flow" — false in this install; the REST
  link pattern above is how it actually works.
- The scoped-permission sentence is only enforceable via the OAuth consent
  screen + auth-config scopes, not via chat instruction.
- The cited Composio guide page is marketing copy; the real procedure lives in
  the google-integrations-hermes / composio-drive-bridge skills.
- Context missed: the email-cron blocked on user inputs (accounts, importance
  criteria, delivery channel) since Aug 2026 is the actual driver.
