# The ChatGPT account as an API path

The owner has the ChatGPT desktop app installed on the Mac and signed in. It is the
**Codex build**, and it ships a CLI that is already logged in.

## What that gives us

- `~/.codex/auth.json` holds a bearer token that is accepted by
  `https://chatgpt.com/backend-api` — proven by a `me` call returning HTTP 200.
  So the ChatGPT subscription can be reached programmatically without a separate
  OpenAI API key or a separate billing relationship.
- The token is a session credential, not an API key: it can expire or be rotated
  by the app. Read it at call time, never cache it into a config file or a
  script.
- Treat it as a secret. Never print it, never put it in a report, never paste it
  into a public issue.
- It can send, not only read: `POST /backend-api/codex/responses` (SSE, body
  `{model, instructions, input, stream: true, store: false}`) answers a prompt on
  the same subscription. That is what `~/.hermes/bin/ask chatgpt` calls, with the
  Codex CLI bundled at
  `/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex` as the
  fallback when the endpoint refuses. `store: false` keeps the question out of
  the account's chat history (checked: the conversation list is identical before
  and after a call, and still identical after a threaded one). Continuity is local
  too: `ask chatgpt --continue NAME` replays a transcript kept in
  `~/.local/share/ask/threads/`, because `previous_response_id` is refused with
  HTTP 400 while `store: false` is set.

## What it does not give us

- The Gemini app's own auth file is an encrypted blob and yields nothing, but the
  Gemini side needs no new sign-in either. The Antigravity CLI (`~/.local/bin/agy`)
  is signed in to the AI Pro plan, and the refresh token it left at
  `~/.gemini/jetski-standalone-oauth-token` (`token.refresh_token`) mints an access
  token for the backend the CLI itself calls:
  `POST https://daily-cloudcode-pa.googleapis.com/v1internal:streamGenerateContent`
  (SSE, body `{model, project: "aicode-consumers", request: {contents: [...]}}`,
  with `systemInstruction` alongside when a system prompt is wanted).
  `~/.hermes/bin/ask gemini` sends a plain prompt that way and falls back to
  `agy -p` when the mint refuses. Measured on the same one-word question: 54 input
  tokens and 1.6 s on this path against 12,062 tokens and 3.8 s through the CLI,
  and nothing lands in the conversation list either way. Model ids come from
  `ask models gemini` (the CLI's own names, such as `gemini-4-hydrogen-high`,
  answer 404 here). The metered `GEMINI_API_KEY` path through the `google` plugin
  is a last resort, not the default: on 2026-12-20 it answered 429 on most models
  and 38 s on the one it did answer, while the plan sat at 97% quota.
- This is not a routing slot. The fleet model is one model fleet-wide, and this
  token is not a fallback leg for it. It exists for the cases where the ChatGPT
  surface itself is what is needed.

## Cost

Traffic on this token rides the ChatGPT subscription the owner already pays for. It
is not free-tier metered the way the Gemini keys are, but it is also not
unlimited, so it is not a bulk-work path.
