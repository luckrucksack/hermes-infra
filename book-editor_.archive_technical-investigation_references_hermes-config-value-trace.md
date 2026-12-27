# Tracing Hermes Config Values Through Source Code

When a Hermes config setting isn't taking effect, the debugging path is to trace how the value is (and isn't) read in the source code. This is useful for any "I set X in config.yaml but it's not working" issue.

## The Trace Pattern

1. **Check the config file** — `~/.hermes/config.yaml`, find the exact key. Note the value and data type (boolean vs string).

2. **Search the source** — Look for the key name across the hermes-agent source under `~/.hermes/hermes-agent/`. Search variations: dots replaced with underscores (`tool_progress`), dict access patterns (`["tool_progress"]`), dot notation in YAML docs.

3. **Identify WHERE it IS consumed** — find the functions that parse this config key. Examples:
   - `tui_gateway/server.py` → `_load_tool_progress_mode()` reads from config dict, handles `False` → `"off"` conversion.
   - `gateway/display_config.py` → `resolve_display_setting()` with per-platform overrides.
   - `hermes_cli/config.py` → `cfg_get()` and `load_config()` utilities.

4. **Identify WHERE it SHOULD BE consumed but isn't** — find code paths that emit related output/events but never check the config. Check the gateway platform adapters (`gateway/platforms/`), the TUI gateway, the CLI.

5. **Trace the callback wiring** — handlers pass callbacks through multiple layers:
   - `_run_agent()` passes callbacks to `_create_agent()` which passes to `AIAgent()`.
   - `tool_executor.py` gates different callbacks differently.
   - Some paths use `tool_start_callback`/`tool_complete_callback` (e.g., API server streaming endpoint).
   - Others use `tool_progress_callback` (session chat stream, TUI gateway).
   - Both can emit the same content — check which one YOUR path uses.

## Key Files for Hermes Debugging

| File | Role |
|------|------|
| `~/.hermes/config.yaml` | Source of truth |
| `hermes_cli/config.py` | Config loading (`load_config`, `cfg_get`) |
| `gateway/display_config.py` | Per-platform display setting resolution |
| `tui_gateway/server.py` | `_load_tool_progress_mode()`, `_tool_progress_enabled()` |
| `gateway/platforms/api_server.py` | SSE streaming chat completions handler |
| `agent/tool_executor.py` | Tool execution, callback routing |
| `agent/agent_init.py` | Agent initialization, attribute setup |
| `run_agent.py` | Agent conversation loop, callback passthrough |

## Config Value Parsing

YAML config keys that accept both booleans and strings need special handling:
```python
raw = cfg.get("display", {}).get("tool_progress", "all")
if raw is False:
    mode = "off"
elif isinstance(raw, str):
    mode = raw.strip().lower()
```
Always check both representations when reading config in a new code path.

## The SSE Event Leak Fix

The API server's `/v1/chat/completions` streaming endpoint unconditionally emitted `event: hermes.tool.progress` SSE events regardless of `display.tool_progress` in config. Fix: read the config at the start of the streaming block and gate `_on_tool_start` / `_on_tool_complete` callbacks on the value. When set to `false` or `"off"`, return immediately without emitting.
