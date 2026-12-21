# Profile Gateway Isolation — ttrpg instance (verified 2026-08-05)

Concrete layout of the isolated D&D profile on this machine. Use as the
template for any future "separate agent" profile.

## Layout

- Profile home: `~/.hermes/profiles/ttrpg/` — own `config.yaml`, `state.db`,
  `cron/`, `memories/`, `skills/`, `workspace/`.
- Model: `model.default: deepseek-flash` (set independently in the profile's
  config; matches the default profile since the 2026-09-14 model switch).
- Memory: `memory_tencentdb` provider, gateway **8421**,
  `TDAI_DATA_DIR=~/.memory-tencentdb/ttrpg-memory` (own vectors.db,
  conversations, scene_blocks — pristine until the profile activates).
  Spawned on demand via `MEMORY_TENCENTDB_GATEWAY_CMD` in the profile `.env`.
- Skills: user skills are NOT shared across profiles — a skill needed only
  in this profile must live in `profiles/ttrpg/skills/`.

## State found 2026-08-05 (before activation)

- No ttrpg gateway process → port 8421 refused, cron executions table EMPTY
  (job never fired since creation), store untouched since Jul 26.
- D&D campaign content had accumulated in the DEFAULT store (persona chapter,
  scene blocks, L0 messages) — purged via the v2 admin API
  (see hermes-memory-config `references/v2-admin-api.md`).

## Activation checklist (designed, not yet executed)

1. Discord bot (Developer Portal) → token in `profiles/ttrpg/.env` as
   `DISCORD_BOT_TOKEN`; invite to the game server. Nothing touches the
   default profile's token.
2. `hermes gateway install --profile ttrpg` → own launchd service; gateway
   serves Discord bot + api_server for that profile.
3. Second webui instance:
   `HERMES_HOME=~/.hermes/profiles/ttrpg HERMES_WEBUI_PORT=8788` under its
   own launchd label → Hermex-compatible phone surface, no char limits.
4. Surface split by constraint: DM long inputs via webui 8788; player-facing
   narration via Discord bot (2000-char chunks, gateway auto-chunks).

## Pitfalls

- The launchd TencentDB wrapper (`~/.hermes/scripts/start-tencentdb-gateway.sh`)
  sources ONLY `~/.hermes/.env` — it starts the default instance only. The
  ttrpg instance is on-demand (plugin spawn) or needs its own service.
- "Purge default store" ≠ "stop re-entering": D&D talk in a default-profile
  session keeps capturing into the default L0 until it happens in ttrpg
  sessions instead.
