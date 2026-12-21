# Hermex "reconnect" / phone 401 — cookie-auth diagnosis

Detail behind the 401 section of SKILL.md.

## Symptom

`hermes-webui.log` shows the phone's Tailscale IP hitting `GET /api/profiles` with `401` and the app sits on a reconnect screen. The server is usually fine — auth is cookie-only (`hermes_session`), so a dead cookie is indistinguishable from a wrong password on the phone side.

## Diagnose in this order, then stop guessing

1. `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8787/` → `302` means the server is up.
2. `curl -s http://127.0.0.1:8787/api/auth/status` → `password_auth_enabled: true` confirms the auth mode.
3. `POST /api/auth/login` with the `HERMES_WEBUI_PASSWORD` from `~/.hermes/.env` → `200` proves the password path works. If it returns 401, the env var is wrong; if 200, the phone's cookie is dead and only a re-login in the app fixes it. There is no bearer token or `?token=` handoff to mint.

## Prevention: session TTL

Session lifetime is `HERMES_WEBUI_SESSION_TTL` (seconds, clamped to 1 year) in `~/hermes-webui/.env`; default is 30 days, so an app that never re-auths drops out monthly. Set `31536000` and restart with `launchctl kickstart -k gui/$(id -u)/ai.hermes.webui`. Verify a fresh login lands at ~365 days in `~/.hermes/webui/.sessions.json`.

## Replaying webui API calls from the shell

Auth is COOKIE-based (`api.auth`), NOT bearer. Login with the password from `~/.hermes/.env` (`HERMES_WEBUI_PASSWORD` hex), save cookies with `curl -c`, replay with `-b`:

```bash
curl -c /tmp/wc.txt -X POST http://127.0.0.1:8787/api/auth/login \
  -H 'Content-Type: application/json' -d "{\"password\":\"$HERMES_WEBUI_PASSWORD\"}"
curl -b /tmp/wc.txt -X POST http://127.0.0.1:8787/api/chat/start \
  -H 'Content-Type: application/json' -d '{"session_id":"bogus_session_xyz"}'
```

A bogus session id is deliberate: it distinguishes guard-level failures from session-level ones without injecting a turn into a real conversation.

## Log freshness

`hermes-webui.log` `ts` fields are UTC; the FILE mtime can look stale after a kickstart. Check `launchctl list` PID + `ps -p PID -o lstart` before trusting log age.
