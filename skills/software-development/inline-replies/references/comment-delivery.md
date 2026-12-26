# Comment delivery: what a receipt proves, and why a send is refused

## What a receipt does and does not prove

`POST /comment?t=<token>` answers 200 with `ok`, `session`, `chat`, `comment`, `items`, `admission_id` and `status: queued`.

- `admission_id` plus `queued` means the endpoint took the comment and handed it to the gateway. It does not mean a turn ran.
- The loop closes only when his words are readable in the receiving session's messages. Read that session and match them; a message count that moves while the text is absent means it went somewhere else or was dropped.
- A 502 with a reason is a refusal, not a broken page. Read the reason before changing anything.

## Refusals, and what each one wants

| Response | Cause | Fix |
|---|---|---|
| 403 `bad_token` | no or wrong guard token, or a page built under a different `HERMES_HOME` than the server runs under | re-render under the server's root; the token is `~/.hermes/cache/inline-comments/token`, mode 600 |
| 404 `artifact_not_found` | path missing | check the absolute path the page baked |
| 404 `unknown_session` | chat not in the store of the profile that owns it | correct `--session`; sessions are per profile |
| 400 `bad_items` / `no_items` | batch payload malformed | item numbers must be integers >= 1 with non-empty text |
| 502 `session_read_only` | chat mid-turn (guard working), or a stored chat the gateway reads but will not continue | mid-turn: wait for the reply, then retry once. Stored: re-render against a chat that is open |

## Telling the two `session_read_only` causes apart

- Mid-turn: a reply is in flight on that session. Check the session's activity, wait, retry once. Nothing is wrong with the page.
- Stored: the chat exists but is closed. The gateway detail says so in plain terms (`this stored conversation can be read but not continued; start a new chat`). The fix is on the target, not the transport: re-render the page with `--session` of a chat that is open. A page rendered against an old chat 502s every time and looks like a tool bug.

## Testing the loop end to end

1. `inline-comments render <file.md> --session <open chat id>` so the page bakes a target that can be continued.
2. POST one item to the endpoint with the token and that chat id as `session`; keep the receipt's `admission_id`.
3. Read the receiving session's messages and confirm the text is there verbatim. A receipt alone is not a delivery.
4. Test the phone path with the page's own `https://<machine>.<tailnet>.ts.net:8788/comment?t=…` URL, not the tailnet IP over plain HTTP: the tailnet proxy on that port terminates TLS, so a plain-HTTP POST gets `400 Client sent an HTTP request to an HTTPS server`. That 400 is a bad URL on your side, not a broken endpoint.
5. Batch proof: one POST carrying `items: [...]` must produce one turn, not one per item. Check the receiving session's turn count, not only that the text arrived.

## Guards that should hold

- A POST without the token is refused even on loopback.
- `render` runs `node --check` on the page script and refuses to write a page that would not run; a page that loads and does nothing is the failure to watch for.
