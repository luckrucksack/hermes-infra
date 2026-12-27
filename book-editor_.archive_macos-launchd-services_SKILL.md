---
name: macos-launchd-services
description: Wrap arbitrary Hermes processes (gateways, servers, daemons) in launchd plists so they auto-start on boot and auto-restart on crash. Covers process discovery, plist authoring, loading/unloading, and debugging.
---

# macOS launchd for Hermes Services

Make any Hermes sub-process survive reboots by wrapping it in a macOS launchd plist. The gateway cron, and background daemons all benefit from this pattern.

## Triggers

- "Make X auto-start on boot"
- "Set up launchd for Y"
- "X should come back after reboot"
- Any request to make an arbitrary process persistent

## Workflow

### 1. Discover the exact running command

The #1 mistake: guessing the command. Use `ps aux` to find the actual argv:

```bash
ps aux | grep <process-name> | grep -v grep
```

Note every detail: the full path to the binary, flags, positional args, and working directory.

### 2. Find the working directory

```bash
lsof -p <PID> | grep cwd
```

This is critical — processes that use relative paths in their args resolve them against cwd.

### 3. Determine environment variables

Check what env vars the process needs. Common sources:

- `.env` files (`~/.hermes/.env`)
- Config files referenced by the process
- `TDAI_*` vars for the TencentDB gateway
- API keys, base URLs, model names

### 3b. Preferred: wrapper script sourcing .env

**Do not hardcode API keys in the plist.** launchd plists are plain XML readable by any process running as your user. The industry-standard pattern is a small bash wrapper that sources the .env at runtime:

Create `~/.hermes/scripts/start-<service>.sh`:

```bash
#!/bin/bash
set -o allexport
if [ -f "$HOME/.hermes/.env" ]; then
  source "$HOME/.hermes/.env"
fi
set +o allexport

# Set any defaults not in .env
export EXTRA_VAR="${EXTRA_VAR:-default-value}"

exec /full/path/to/binary --flag arg
```

Then the plist's `ProgramArguments` just calls the wrapper:

```xml
<key>ProgramArguments</key>
<array>
    <string>/bin/bash</string>
    <string>/Users/chriscoon/.hermes/scripts/start-<service>.sh</string>
</array>
```

No `EnvironmentVariables` dict needed in the plist. The `exec` in the wrapper replaces the shell process with the service, so process trees stay clean.

**Fallback (secrets in plist):** Only when there's no alternative. Secrets in the plist are visible to anyone who can read `~/Library/LaunchAgents/` (any process running as your user, plus root). This is acceptable for low-sensitivity keys on a single-user machine.

### 4. Create the plist

Template at `~/Library/LaunchAgents/com.hermes.<service-name>.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.hermes.<service-name></string>

    <key>ProgramArguments</key>
    <array>
        <!-- Match the EXACT argv from ps aux, one element per arg -->
        <string>/full/path/to/binary</string>
        <string>--flag</string>
        <string>arg-value</string>
        <string>/absolute/path/to/target</string>
    </array>

    <key>WorkingDirectory</key>
    <string>/absolute/path/to/cwd</string>

    <key>EnvironmentVariables</key>
    <dict>
        <key>API_KEY_NAME</key>
        <string>actual-secret-value</string>
        <key>OTHER_VAR</key>
        <string>value</string>
    </dict>

    <key>RunAtLoad</key>
    <true/>

    <key>KeepAlive</key>
    <true/>

    <key>StandardOutPath</key>
    <string>/Users/chriscoon/.hermes/logs/<service-name>.log</string>

    <key>StandardErrorPath</key>
    <string>/Users/chriscoon/.hermes/logs/<service-name>.error.log</string>
</dict>
</plist>
```

Key points:

- **Use ABSOLUTE paths** in ProgramArguments. Relative paths like `src/gateway/server.ts` resolve differently under launchd than they do in your shell (launchd may set cwd to `/` before WorkingDirectory takes effect). Prefer `binary arg /absolute/path/to/file.ts` over `binary` with a relative arg.
- **WorkingDirectory** is respected by launchd, but for ESM/TypeScript tools (tsx, ts-node), provide the full file path to avoid resolution failures.
- **tsx spawns two processes** — the launchd-managed `tsx` wrapper and a child Node.js process running the actual server. This is normal. The child inherits the `--require` and `--import` preflight hooks from tsx's own `ProgramArguments`. Check `lsof -i :<port>` to verify which PID holds the port.
- **KeepAlive=true** means launchd restarts the process automatically if it crashes. For port-bound services, this can cause port conflicts if you also start a manual copy — `launchctl unload` before debugging manually.
- **Production keys to add:** `ThrottleInterval` (seconds between restart attempts — prevents rapid crash-loops) and `ExitTimeOut` (seconds to wait for graceful shutdown before SIGKILL). Set `KeepAlive <true/>` (always restart) not a conditional dict unless you have a specific reason.

### 5. Validate and load

```bash
# Validate XML
plutil -lint ~/Library/LaunchAgents/com.hermes.<service-name>.plist

# Load
launchctl load ~/Library/LaunchAgents/com.hermes.<service-name>.plist

# Check status (LastExitStatus=0 and PID=number = running)
launchctl list com.hermes.<service-name>
```

### 6. Verify the service is running

```bash
# Health check
curl -s http://127.0.0.1:<port>/health

# Check logs
cat ~/.hermes/logs/<service-name>.log | tail -10
cat ~/.hermes/logs/<service-name>.error.log | tail -10
```

**`kickstart -k` restarts the process; it does NOT re-read the plist.** Any
change to `ProgramArguments`, `EnvironmentVariables`, `WorkingDirectory`, etc.
needs a reload — modern form: `launchctl bootout gui/$(id -u)/<label>` then
`launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/<label>.plist`
(`unload`/`load` are the legacy spelling of the same thing).

Verify the change actually reached the process — exec-time env, not the shell's:

```bash
ps eww <pid> | tr ' ' '\n' | grep MY_VAR
```

Env for a service comes from two places, and they are not interchangeable:
variables the process must see BEFORE it loads its own config (watchdog limits,
timeouts, feature flags) belong in the plist `EnvironmentVariables`; app-level
secrets usually belong in the `.env` the app loads itself. A shell `export`
reaches neither.

## WatchPaths (event-driven jobs, not persistent services)

When the task is "run X the moment file(s) change" (e.g. restart a service
when a git checkout moves), use a **WatchPaths** job — launchd fires the
program on every change event, no polling, no KeepAlive. This is the native
macOS version of `systemd PathChanged=` / nodemon.

Full recipe, plist shape, caveats, and the verified A/B test procedure:
`references/watchpaths-jobs.md`

Key points in brief:
- **Watch FILES, not directories** — a directory's mtime does not change
  when a file inside is rewritten; list the exact paths (e.g. `.git/HEAD`,
  `.git/refs/heads/main`, `.git/packed-refs`).
- **`ThrottleInterval` minimum is 10s**; omit `KeepAlive` (OnDemand is the
  point). `RunAtLoad` = run once at load (handy for a boot-time check).
- Point the job at an existing stateful watchdog script (e.g. the
  stale-runtime watchdog in `references/stale-runtime-watchdog.md`) —
  WatchPaths replaces the *trigger*, not the *logic*; keep the slow cron
  as a backstop.
- **Verify with an A/B touch test**: `touch` a watched file, then confirm
  the script's state file mtime updates within the throttle window and the
  job stays silent when healthy (no log output, no kick). Do this BEFORE
  trusting it in production.

## Pitfalls

### launchd caches plists

After editing a plist, you MUST reload it — `launchctl bootout gui/$(id -u)/<label>` then `launchctl bootstrap gui/$(id -u) <plist>` (or the legacy `unload`/`load`) — for changes to take effect. Killing the process, `kickstart -k`, or restarting the Mac all use the originally-loaded plist: the classic silent failure is editing `EnvironmentVariables`, restarting with kickstart, and still running the old env.

### `launchctl list` columns

Columns are `<PID>  <last exit status>  <label>`. A nonzero status next to a live PID is the PREVIOUS run's exit code (e.g. `-9` right after a kickstart killed the old instance) — not a current fault. Check the PID column plus a health probe before declaring a service down; misreading that column produces false outage reports.

### Port conflicts with KeepAlive

With `KeepAlive=true`, killing the launchd-managed process causes it to restart immediately. If you also have a manual instance running on the same port, you'll get "address already in use". Always `launchctl unload` before manual debugging, then re-`load` when done.

### ESM/TypeScript paths

Node ESM loaders (tsx, ts-node) use `import.meta.resolve()` which follows symlinks. If running through `node_modules/.bin/tsx`, the path to `server.ts` must be the final resolved path, not a symlink. Running tsx with `--require` and `--import` preflight hooks (as some projects do) changes how modules resolve — match the exact argv from `ps aux` for these.

### ERR_MODULE_NOT_FOUND

If launchd logs show `ERR_MODULE_NOT_FOUND: Cannot find module '.../src/...'`, the ProgramArguments have a relative path that resolution can't find. Fix: use the full absolute path to the `.ts` or `.js` file.

### Exit code 256

`LastExitStatus=256` in `launchctl list` means the process exited with signal 0 (a clean exit, but interpreted as failure by launchd). Check error logs for the actual cause. Common causes:

- Port already in use (another process holding the port)
- Missing env var (load fails silently)
- Working directory doesn't exist
- Binary not found

### API keys in plists are visible to root

launchd plists in `~/Library/LaunchAgents/` are readable by the user who created them and root. They are NOT encrypted at rest. For sensitive secrets, prefer having the process read from an env file or a secrets manager at startup instead of baking the literal key into the plist.

### Already-running services

If the process is already running manually when you load the launchd plist, launchd may fail to start (port conflict). Kill the manual instance first, then load the plist. The plist will start a fresh copy.

## Verification checklist

After setting up launchd for any service:

- [ ] `plutil -lint` passes
- [ ] `launchctl load` succeeds (no error output)
- [ ] `launchctl list <label>` shows `PID = <number>` and `LastExitStatus = 0` (or 15 for SIGTERM-managed exits)
- [ ] `OnDemand = false` (means KeepAlive is working as a persistent service, not a one-shot)
- [ ] Service health endpoint responds (or process is visible on its expected port via `lsof -i :<port>`)
- [ ] Service logs show clean startup (no errors)
- [ ] If using wrapper script: verify it can source `.env` without errors: `bash ~/.hermes/scripts/start-<service>.sh` (will start the process — cancel with Ctrl+C)
- [ ] If using tsx: expect 2 processes — the tsx wrapper (launchd-managed) and a child Node process (the actual server). Both are normal. Verify the child holds the port.
- [ ] Boot test (ideal but optional): `launchctl unload` → reboot → after login, `launchctl list <label>` shows the service running with a clean exit code
