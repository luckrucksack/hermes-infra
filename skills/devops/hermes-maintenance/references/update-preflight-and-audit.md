# Pre-update research & breakage audit

Run this before `hermes update` on any install whose services matter. Verified 2026-08-22.

## Pre-Update Research

### Quick scan

```bash
cd ~/.hermes/hermes-agent && git fetch origin
git log HEAD..origin/main --oneline --grep="BREAKING\|deprecat\|retir" 
git log HEAD..origin/main --oneline --grep="deepseek\|provider\|memory\|cron\|gateway\|discord"
```

Check: model aliases valid? config version unchanged? memory deps ok?

### Full pre-update audit (verified 2026-08-22)

Before updating, diff the current tagged release against HEAD to assess breakage risk across every service this install runs.

**1. Count commits and scope**
```bash
cd ~/.hermes/hermes-agent

# How many commits behind?
git log --oneline HEAD..origin/main --no-decorate | wc -l

# What changed in Python files?
git diff --stat HEAD..origin/main | grep -c "\.py"

# Any config version bump?
git diff HEAD..origin/main -- hermes_cli/config_defaults.py | grep "_config_version"
```

**2. Service-impact check** -- diff each subsystem independently. Zero changes = no risk to that service:
```bash
diffstat() { git diff --stat HEAD..origin/main -- "$1" | tail -1; }

diffstat hermes_cli/gateway.py        # Gateway (Discord/Telegram/etc) -- SINGLE FILE now
 diffstat hermes_cli/cron.py           # Scheduler -- SINGLE FILE now
 diffstat hermes_cli/update_cmd.py     # Updater entry point
 diffstat hermes_cli/update_*.py       # Updater internals (fleet of modules)
 diffstat hermes_cli/config.py         # Config loader
 diffstat hermes_cli/config_defaults.py # Config schema version + new keys

diffstat agent/conversation_loop.py   # Core agent loop
diffstat agent/tool_executor.py       # Tool execution
diffstat agent/system_prompt.py       # System prompt builder
diffstat agent/memory_manager.py      # Memory provider wiring

diffstat plugins/memory/              # Memory providers (tencentdb etc)
diffstat plugins/platforms/discord/   # Discord adapter (moved from plugins/discord_platform/)
diffstat tools/terminal_tool.py       # Terminal tool + lifecycle guard
diffstat apps/desktop/                # Hermes Desktop (Electron)
```

**Verify the path list still exists before trusting any diffstat.** Paths move between
releases, and a MISSING path returns an EMPTY diff -- indistinguishable from "no
changes", i.e. a false all-clear on exactly the subsystem you were trying to check.
This cost a whole audit on 2026-09-28 (11k commits scanned against `hermes_cli/gateway/`
+ `hermes_cli/cron/` + `hermes_cli/update.py`, all three long gone). Probe first:

```bash
for p in hermes_cli/gateway.py hermes_cli/cron.py hermes_cli/update_cmd.py \
         agent/memory_manager.py plugins/memory/ plugins/platforms/discord/ \
         tools/terminal_tool.py hermes_cli/config_defaults.py apps/desktop/; do
  [ -e "$p" ] && echo "OK      $p" || echo "MISSING $p"
done
```

Key questions per subsystem:
- Gateway: any new/changed platform adapters or wire protocols?
- Cron: any scheduler lifecycle changes?
- Config: any migration warnings or new required keys?
- Agent loop: any empty-response handling changes, retry logic, interrupt handling?
- Desktop: mainly Electron UI changes -- safe for CLI/gateway sessions

**3. Inspect actual diff content for disruptive patterns**
```bash
cd ~/.hermes/hermes-agent

# Agent core -- look for: retry budget changes, system prompt injection,
# tool execution model changes, interrupt handling
git diff HEAD..origin/main -- agent/conversation_loop.py | head -200
git diff HEAD..origin/main -- agent/tool_executor.py | head -100
git diff HEAD..origin/main -- agent/system_prompt.py | head -100
git diff HEAD..origin/main -- hermes_cli/config_defaults.py | head -150
```

**4. Check running service inventory against engine changes**
Capture running processes (gateway, api server, webui, camofox, searxng, memory-tencentdb, desktop app). Cross-reference against the diffstat results -- any service whose directory shows zero changes is unaffected.

**5. Verify update safety config**
```bash
hermes config get updates.pre_update_backup
hermes config get updates.non_interactive_local_changes
hermes config get updates.backup_keep
```

**6. Check for known breakage patterns in git history**
```bash
cd ~/.hermes/hermes-agent
git log HEAD..origin/main --oneline --no-decorate | grep -iE "breaking|deprecat|migrat|remov|delete|config_version"
```

**Decision rules:**
- Config version unchanged: no migration needed, config loads as-is
- Gateway + cron directories empty diff: service unaffected
- Agent core changes to empty-response handling, interruptibility, bot-mode: net-positive improvements, no regression risk
- Installer/updater unchanged: update mechanism safe
- Pre-update backup enabled: rollback available
- On a tagged release with no local changes: clean update, no stashing needed
