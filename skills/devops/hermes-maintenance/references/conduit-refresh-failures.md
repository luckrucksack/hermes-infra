# Conduit "unable to refresh this conversation"

Verified 2026-11-01. Conduit (iPhone) chats ride the TUI gateway inside the desktop backend.

Conduit (iPhone) chats ride the TUI gateway INSIDE the desktop backend
(`hermes serve`, tui_gateway logs in gui.log). Any desktop-backend/gateway
RESTART drops Conduit's websocket -> the app shows "unable to refresh this
conversation" (+ one fleeting error toast) until it reconnects; ws close
code 1006 in gui.log is the drop. Discord is a separate adapter and keeps
working throughout — messages keep arriving there.

Diagnose with `~/.hermes/logs/gateway-exit-diag.log` (restart journal:
SystemExit code 75 = planned tempfail -> supervisor respawns) and process
stability since the last restart. Model/settings edits cause these restarts:
a config.yaml mtime at an unexpected hour means someone wrote it — check for
new aliases/fallback entries and validate each against a LIVE key. Aliases
pointing at nonexistent providers and dead-key fallback entries are
landmines: the moment a session/send path resolves them, refresh fails
client-side with no server error in any log. Conduit-side fix: force-quit +
reopen the app. Sessions/pins live in state.db — restarts lose nothing.
