# Camofox Transient 500 on /tabs — Troubleshooting

## Symptom

`browser_navigate(url)` returns:
```
Error: Navigation failed: 500 Server Error: Internal Server Error for url: http://localhost:9377/tabs
```

This looks like Camofox is down — but often the API server and browser are healthy. It's a transient session state issue.

## Diagnosis

Check the health endpoint separately — it bypasses the tab router:

```bash
curl -s http://localhost:9377/health
```

Expected healthy response:
```json
{"ok":true,"engine":"camoufox","browserConnected":true,"browserRunning":true,"activeTabs":1,"activeSessions":1,...}
```

If health returns OK, the server *is* running. The 500 on `/tabs` is a stale/glitched session — not a service outage.

## Fix

Simply retry the `browser_navigate` call. The next attempt typically succeeds.

If it fails repeatedly:
1. `curl -s http://localhost:9377/tabs | python3 -m json.tool` — see if tabs are actually empty
2. Try navigating to a different URL first to seed a new session
3. Restart Camofox: `launchctl restart com.hermes.camofox` or kill and re-launch the node process

## Root cause

Camofox's `/tabs` endpoint creates a new browser session if one doesn't exist. The 500 can fire when session creation races with the tab being established in the Camoufox binary. A retry lets the session settle.