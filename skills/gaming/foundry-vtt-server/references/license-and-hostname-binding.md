# Foundry v14 licence — signature flow & hostname binding

Depth behind the Licence section of SKILL.md. Verified against Foundry
v14.365 on macOS (launchd service, port 30000).

## Why a raw key is not enough

A raw key in `Config/license.json` is NOT sufficient. The server logs
`Software license requires signature` and redirects `/setup` → `/license`.
The flow is two HTTP POSTs to the running server (server-side, no browser
needed):

```bash
# 1. submit the key (key lives in ttrpg profile .env, never echo it)
curl -X POST http://127.0.0.1:30000/license -H 'Content-Type: application/json' \
  -d '{"licenseKey": "<KEY>"}'
# 2. accept the EULA — this triggers sign() against Foundry's license server
curl -X POST http://127.0.0.1:30000/license -H 'Content-Type: application/json' -d '{}'
# success → redirect to /setup; failure → error + back to /license
```

Success log line to confirm: `Software license verification succeeded`.

Step semantics (from `dist/server/views/license.mjs`):

- No licence applied → render the "key" step; body `{"licenseKey": "<KEY>"}`
  calls `config.license.applyLicense(key)` → re-renders as the "eula" step.
- Licence present → render the "eula" step; body `{}` (or `{"decline": ...}`
  to quit) calls `config.license.sign()` against Foundry's licensing server.
  Success → redirect `/setup`; error → `applyLicense(null)` + redirect back
  to `/license`.

## License verification is bound to the machine HOSTNAME (verified 2026-10-20)

The stored signature verifies over exactly `{host, license, version}` where
`host` is `os.hostname()` at server start (`dist/core/config.mjs`: service id
= `os.hostname()` unless a serviceKey is set). A macOS hostname change
silently breaks an otherwise-valid licence: the log shows `Software license
verification failed` (NOT "requires signature"), the world won't load, and
foundryvtt.com remains reachable — so network is the wrong place to look.

Diagnose: compare `hostname` / `socket.gethostname()` against the `host`
field in `Config/license.json`. Mismatch = the binding broke, not the key.
(This exact case: licence signed for `chriss-air.lan`, machine now
`Chriss-MacBook-Air.local`.)

## Fix — re-sign via Foundry's own licence API

No browser, no server-side flow. The URL and API key are public constants in
the installed bundle; the body is exactly what `License.sign()` sends:

```bash
KEY=$(python3 -c "import json;print(json.load(open('$HOME/Library/Application Support/FoundryVTT/Config/license.json'))['license'])")
HOST=$(hostname)   # must equal the os.hostname() the server will compute
curl -s -X POST https://api.foundryvtt.com/_api/license/sign/ \
  -H 'Content-Type: application/json' \
  -H 'Authorization: APIKey...fbg3' \
  -d "{\"host\": \"$HOST\", \"license\": \"$KEY\", \"version\": \"11.293\"}"
# → {"status":"success","signature":"<base64>"} — write host/license/version/signature
#   back to Config/license.json (same shape License.write() produces), restart Foundry,
#   confirm /api/status shows active:true + the world.
```

The `version` in the payload is the bundle's `EULA_VERSION` constant — read
it from `dist/core/license.mjs` rather than hardcoding. Any future rename
breaks the licence again: after a macOS rename, expect to re-run this.

## Verify

- `Config/license.json` now holds `host`, `license`, `version`, `signature`.
- Restart the service, then `curl -s http://127.0.0.1:30000/api/status` —
  `{"active":true,...,"world":"deltagreen",...}`.
- `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:30000/` must NOT
  redirect to `/license` (302 → `/join` or `/game` is healthy).
- Log line `Software license verification succeeded` is the confirmation.
