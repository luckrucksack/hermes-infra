# foundryvtt-mcp bridge — verified tool surface & traps (2026-09-09)

Audited `laurigates/foundryvtt-mcp` **v1.5.2** (MIT) against a live Foundry
v14.365 / world `deltagreen`. Ground truth came from the installed package
(`dist/tools/definitions.js` → `getAllTools()`), NOT the README.

## How to re-verify after an upgrade

1. `npm pack foundryvtt-mcp@<ver>` into a scratch dir, extract,
   `npm install --omit=dev`.
2. Dump the real schemas:
   `node -e "import('./dist/tools/definitions.js').then(m => console.log(JSON.stringify(m.getAllTools(), null, 2)))"`
3. Handshake it for real — use `scripts/mcp-stdio-probe.py` from THIS skill:
   `python3 <skill_dir>/scripts/mcp-stdio-probe.py --cwd /tmp -- npx -y foundryvtt-mcp@1.5.2`
   (it filters the subprocess env the same way Hermes does, and prints the
   server's stderr on failure). Otherwise drive JSON-RPC over stdin/stdout
   yourself — macOS has no GNU `timeout`.
4. Diff against the repo's bridge docs AND the skill file the GM bot reads.

## Surface: 33 tools (the docs said "25+")

- Actors/items: `get_actor_details`, `update_actor_attributes`,
  `apply_status_effect`, `generate_npc`, `generate_loot`
- World/search: `get_world_summary`, `search_world`, `search_compendium`,
  `lookup_rule`, `refresh_world_data`, `get_users`, `get_chat_messages`,
  `get_scene_info`, `diagnose_errors`
- Journals: `create_journal_entry` (pages take `{name, content}`)
- Combat/tokens: `start_combat`, `next_turn`, `set_initiative`, `move_token`

## Doc drift found (why you must ground against the package)

The repo's bridge docs and the bot skill contained **9 wrong parameter names**
(snake_case where the schema wants camelCase — `actorId`, not `actor_id`),
documented a **nonexistent `create_actor` tool**, and omitted
**`search_compendium`** — the one tool that searches INSTALLED adventure
modules, i.e. exactly the capability needed for purchased content. All
corrections now live in `bot/skills/ttrpg-foundry-bridge.md`.

## Schema traps

- `update_actor_attributes` :: required `[actorId, patch]`; patch keys are
  **`actor.system`-relative** (`"attributes.hp.value"`, not
  `"system.attributes.hp.value"`).
- Journal `pages` entries take `{name, content}` — NOT Foundry's internal
  `{type, text}` document shape.
- `create_journal_entry` defaults to **GM-only** unless `visibility` is passed.
- `lookup_rule` and `diagnose_errors` are upstream **stubs** returning
  placeholder text; the diagnostics family needs a REST module and this world
  has **zero modules** (`world.json` → `modules: []`). Treat their output as
  unusable until a module exists.

## Verified failure mode + config shape

Missing service account ⇒ `User "mcp-api" not found` and the server **exits
entirely** rather than degrading ⇒ zero tools registered. Config-side: pin the
version in `args` (`foundryvtt-mcp@1.5.2`) and pass the password via
`"${MCP_FOUNDRY_PASSWORD}"` interpolation, never plaintext.

## Verification harness (the durable artifact)

`bridge/check.sh` in the ttrpg repo proves the whole chain in order:
Foundry HTTP up → secret present → credentials authenticate → tools register.
It fails CLEANLY and names the missing link. Prefer it over a one-off fix:
it is re-runnable after any Foundry or package upgrade. It also pins the
probe's cwd to the bridge dir and prints the server's stderr on failure —
the opaque `Connection closed` is what made the original hunt expensive.
Build harnesses that surface the child process's own errors.

## Launch environment traps (verified 2026-09-09)

The server calls `dotenv.config()` at startup, which reads `.env` from its
**working directory** — not from the package dir, not from your shell. Hermes
passes only a baseline env to stdio servers (`PATH/HOME/USER/LANG/LC_ALL/TERM/
SHELL/TMPDIR` + `XDG_*`) plus the `env:` block, so a stray variable can only
enter through the cwd `.env`.

Symptom: Hermes reports `Connection failed: Connection closed` with no detail
and registers zero tools. The server's own stderr says:

    logLevel: Invalid option: expected one of "debug"|"info"|"warn"|"error"

Root cause: the repo `.env` carried `LOG_LEVEL=INFO`; the package schema accepts
only lowercase, so `INFO` killed the process before the handshake.

Two-part fix (do both):

1. Pin `cwd: /Users/chriscoon/ttrpg_gm/bridge` in the `mcp_servers.foundry`
   block — the bridge never inherits an arbitrary directory again.
2. `LOG_LEVEL=INFO` → `info` in the repo `.env` (nothing in the repo reads that
   variable; it was orphaned and only ever a trap).

Diagnosis recipe: A/B the identical command from two cwds —
`scripts/mcp-stdio-probe.py --cwd <suspect>` vs `--cwd /tmp`. If the outcome
flips, the launch environment is the variable. Then confirm through Hermes:
`hermes mcp test foundry --profile ttrpg` must list all 33 tools.

## Config shape + verdict (why this one wins)

- Hermes native MCP client over stdio — a standard `mcp_servers` entry.
- **Pin the version in `args`** (`foundryvtt-mcp@1.5.2`); an unpinned `npx`
  silently upgrades and can rename tools.
- Tool prefix follows the config KEY, so an entry named `foundry` registers
  `mcp_foundry_*`.
- Pass the password as `"${MCP_FOUNDRY_PASSWORD}"` (Hermes interpolates it) —
  never plaintext.
- **Tool-count drift is normal:** ~33-34 tools depending on package version.
  Ground truth is the installed package's `dist/tools/definitions.js` →
  `getAllTools()`, or `bash bridge/check.sh`'s PASS line — NOT the README,
  which lags.
- **Verdict: PREFERRED** — MIT, zero cloud, server-side, no browser. Its
  upstream docs are not trustworthy; the package is.

Rejected alternatives (foundry-mcp's Patreon-gated cloud relay, ThreeHats'
client-side relay, a custom server-side module): see
`references/ai-dm-bridge-landscape.md`.

Where the server's stderr lives: `~/.hermes/logs/mcp-stderr.log` (default
profile) or `~/.hermes/profiles/<name>/logs/mcp-stderr.log`.
