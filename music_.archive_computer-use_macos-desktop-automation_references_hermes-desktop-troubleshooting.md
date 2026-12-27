# Hermes Desktop App Troubleshooting (macOS)

## The Dashboard.html Trap

Older Hermes installs may leave a **`Hermes Agent Dasboard.html`** file on
the Desktop. This is NOT the app — it's a stale browser-based launcher from
the pre-Electron era (often from May 2025 or earlier). Clicking it does
nothing useful and may produce a "Resource deadlock avoided" error from
macOS file locking.

**Fix:** Delete it:
```bash
rm -rf ~/Desktop/Hermes\ Agent\ Dasboard.html ~/Desktop/Hermes\ Agent\ Dasboard_files
```

## The Real App

The Hermes desktop app is an **Electron app** located at:
```
~/.hermes/hermes-agent/apps/desktop/release/mac-arm64/Hermes.app
```

It does NOT live in `/Applications` by default. You can:
- Open it from Finder: navigate to `~/.hermes/hermes-agent/apps/desktop/release/mac-arm64/` and double-click `Hermes.app`
- Pin it to the Dock after opening
- Launch from terminal: `hermes desktop`

## Launch Sequence (what `hermes desktop` does)

1. Installs workspace Node dependencies
2. Runs `npm run pack` to build the Electron app
3. Launches the packaged `Hermes.app`

Step 2 can take **1-2 minutes** on first run and may use significant CPU.
The process runs as a child `npm run pack` under the parent `hermes desktop`
Python process.

## Build Hangs (or Apparent Hangs)

If `hermes desktop` appears stuck (process in SN state, no CPU for 30+
seconds), check for child processes first:

```bash
ps -eo pid,ppid,stat,command | grep "hermes.*desktop"
```

If a child `npm run pack` process is still alive, the build is ongoing — the
parent Python process goes idle while waiting for npm. **Do not kill it**;
wait (up to 2-3 minutes). The build will eventually complete and launch.

If the child is gone and the parent has been idle for 60+ seconds:

1. Kill the process: `kill <pid>` (and any orphaned child processes)
2. Retry: `hermes desktop`

The Electron build (`npm run pack`) can hang on resource contention or npm
network issues. A kill + retry usually resolves it. In one observed case, the
parent was stuck in SN state for 60+ seconds but the desktop launched
moments after kill — the build had actually completed and the parent was
waiting on a pipe/signal that never arrived.
network issues. A kill + retry usually resolves it.

## Verifying the Desktop Is Running

```bash
# Check for Electron processes
ps aux | grep -i "[e]lectron" | grep -v grep

# Check the gateway log for websocket connections
grep "ws accepted" ~/.hermes/logs/gui.log | tail -1
# Expected: ws accepted peer=127.0.0.1:<port>

# Check the desktop serves its own Python backend
ps aux | grep "[h]ermes.*serve" | grep -v grep
```

A working desktop has at minimum:
- `Hermes.app` (main process)
- `Hermes Helper (Renderer)` 
- `Hermes Helper (GPU)`
- `hermes serve --host 127.0.0.1 --port 0` (backend subprocess)

## The Gateway Must Be Running

The desktop app connects to the Hermes gateway via websocket. If the
gateway isn't running, the desktop UI will show connection errors. Start
it first:

```bash
hermes gateway start
```

Verify with: `hermes status`
