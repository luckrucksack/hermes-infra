# Diagnosing Hermex failures (log-first)

Detail behind the "Diagnosing Hermex failures" section of SKILL.md.

## 0. Right after an agent update, check who owns :8787 BEFORE anything else

The update regenerates the `ai.hermes.dashboard` launchd job (`hermes dashboard --port 8787`), which races the webui for the port and usually wins — Hermex then hits a dead webui and reports "offline" while every log looks clean (the webui failed to bind and exited).

`lsof -iTCP:8787 -sTCP:LISTEN`: the listener's command line names `webui` or `dashboard`. If dashboard:

```bash
launchctl disable gui/$(id -u)/ai.hermes.dashboard
launchctl kill SIGTERM gui/$(id -u)/ai.hermes.dashboard
launchctl kickstart -k gui/$(id -u)/ai.hermes.webui
```

then confirm the webui PID is the :8787 listener again. `bootout`/`bootstrap` are blocked inside the gateway; the permanent dashboard-port change needs a real shell (see `hermes-maintenance`: Dashboard Recovery).

## 1-3. Log-first, lineage-second

1. Believe the gateway log, not the surface error. Hermex renders HTTP-200-with-in-stream-error as cryptic text; the real error is in `agent.log`/`gateway.log` at the same minute as the user's attempt.
2. Check disk/file-permissions only if logs show write errors — they are usually red herrings here.
3. Trace the lineage and find the live continuation (`ended_at IS NULL`): `scripts/trace-session-lineage.sh`.
4. A client holding a stale snapshot id gets redirected only by the patched webui; unpatched versions fail with `session_persistence_failed` (see `session-store-architecture.md`).

## Log freshness

`hermes-webui.log` `ts` fields are UTC; the FILE mtime can look stale after a kickstart. Check `launchctl list` PID + `ps -p PID -o lstart` before trusting log age.
