# Installing a secret when the clipboard is unreadable

## The clipboard is unreadable from inside the agent

macOS gates pasteboard reads to the login session, so `pbpaste` and `osascript -e 'the clipboard'`
return empty (0 chars, exit 0) even while the user's own copy works. A background launchd process
sees a different pasteboard entirely. This is not a permission you can grant your way out of, and it
is not a bug in the agent.

Never retry the clipboard and never paste via synthetic keys.

## The path that works: a bound one-time form

```bash
~/.hermes/bin/key-form <VAR> --bind <tailnet-ip> --port 8899
```

Hand the user that URL and let them paste into the page themselves. It:

- writes the value to `~/.hermes/.env`,
- live-checks it (HTTP 200) and exits on success,
- is nonce-protected and expires on `--ttl`.

## A new `.env` key needs no gateway restart

`.env` keys resolve at call time (`resolve_provider_secret` → `_dotenv_value`), so verify with the
resolver rather than by reading the process environment — the memory gateway carries its own
environment and will not show the key.
