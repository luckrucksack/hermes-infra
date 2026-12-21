# Post-update verification & service restarts

After every agent update, three separate things go stale: the webui, the Desktop-owned backend,
and (if it was running) the Electron bundle. None of them is a fault; each has its own restart.

## Post-Update Verification

```bash
hermes config get model.default && hermes config get fallback_providers
curl -s http://127.0.0.1:8420/health
hermes cron list && hermes --profile ttrpg cron list
hermes config check && hermes gateway status
```

### WebUI goes stale after every agent update (agent_runtime_stale)

`hermes update` (or any gateway kickstart) moves the agent git revision the
webui imports at boot. The webui's fail-closed guard then 409s every
chat/start with `agent_runtime_stale` until the WEBUI restarts — the gateway
is fine. This is EXPECTED, not a fault: restart the webui after every update:

```bash
launchctl kickstart -k gui/$(id -u)/ai.hermes.webui
```

A watchdog cron auto-heals this within 10 minutes: script
`~/.hermes/scripts/webui-stale-watchdog.sh` (job `95705c502bf8`, every 10
min) compares the agent HEAD commit time against the webui process start
time and kickstarts the webui when stale. Safe by construction: while stale,
the guard refuses every turn, so a kick can never drop an in-flight turn.
Silent when healthy; prints one line when it acts. Testable via `DRY_RUN=1`
and `AGENT_DIR`/`LABEL` env overrides.

### Desktop backend (`hermes serve`) goes stale after every agent update

The Desktop app (Hermes.app) spawns its own backend child —
`venv/bin/python -m hermes_cli.main serve --host 127.0.0.1 --port 0` — learns
the OS-assigned port from that child's stdout, and mints a fresh
`HERMES_DASHBOARD_SESSION_TOKEN` per spawn. That child (not the launchd
gateway) runs the cron tick loop for desktop sessions, and logs to
`~/.hermes/logs/gui.log` (`tui_gateway.ws` + `hermes_cli.web_server` lines).

Symptom: the app's model picker refuses with "This process is running code
from X but the checkout on disk is now Y — restart the Desktop-owned backend",
and the app shows a backend/engine update offer. `hermes update --plan` is the
READ-ONLY inventory; it lists the restart mechanism it would use (this install
reports `manual-serve` → "stop before code swap, relaunch with recorded launch
args").

Restart by killing the child — the app respawns its own:

```bash
ps -axo pid,etime,args | grep 'hermes_cli.main serve'   # find the child
kill -TERM <pid>                                        # clean TERM is enough
# the app spawns a fresh child within ~30s: new pid, new port, new token
```

Verify all four: new pid with a fresh start time whose parent is the app;
`lsof -nP -iTCP` shows the app ESTABLISHED to the new port; gui.log shows
`Desktop cron scheduler started` + `ws accepted`; and the served code is
current:

```bash
TOK=$(ps eww -p <new_pid> | tr ' ' '\n' | grep '^HERMES_DASHBOARD_SESSION_TOKEN=' | cut -d= -f2-)
curl -s -H "Authorization: Bearer $TOK" "http://127.0.0.1:<port>/api/model/options" | head -c 200
```

Model-list JSON = current code; the stale-refusal string = still stale. The
token is a secret — never echo it, not even to compare against an older one.

Do not hand-spawn a replacement on the old port: the token rotates per spawn,
so a hand-made process would need the old port AND the captured old token to
be accepted — make the app respawn instead. If it has not within a minute, the
in-app "Restart backend" (or quit-and-reopen) is the next rung. If a respawn
never took despite the user allowing a dialog, see `macos-tcc-permissions`: a
permission dialog freezes the process it blocks, so the spawn times out and is
reaped — Allow alone does not resume it; the flow must be re-triggered.

### The Electron app bundle is a separate artifact from the agent

A long-running desktop process executes the build that was loaded when it launched, so a feature shipped after that launch (an entire tab, a dialog, a settings pane) is simply ABSENT from the window — no error, nothing broken on disk, and no config change will conjure it. Diagnose by comparing the process start time against the bundle's mtime; the remedy is quit-and-reopen, not repair:

```bash
ps -o lstart= -p <pid>                                        # when this process started
stat -f "%Sm  %N" <path>/Hermes.app/Contents/Resources/app.asar  # when the on-disk build was built
```

- **Resolve the launchable bundle from the running process path, not from `/Applications`.** The `/Applications` entry can be a setup/installer stub (`CFBundleExecutable: <Product>-Setup`, version 0.0.1, holding little more than an icon) — pointing the user there launches the installer instead of the app. Read the live process args and hand them that bundle.
- **Prove a feature exists in a packaged build with a format-aware tool, never a raw byte count.** Grepping the archive's bytes for a known string can return 0 for content that is present; list and extract the entry instead (`npx --no-install asar list <app.asar>`, `npx --no-install asar extract-file <app.asar> <inner-path>`), then grep the extracted file. A raw search is not evidence of absence.
- Before recommending an app restart that closes a window the user may be looking at, say what will close and offer it; the app's own restart path (`Restart backend`, quit-and-reopen) is theirs to trigger.
