# Verification and world readers

The bridge cache lies in both directions. This file says how to reach ground
truth before reporting any world state as fact.

### Verification, because the bridge lies in both directions

The MCP cache returns deleted documents and misses existing ones, and
`refresh_world_data` times out. Ground truth is the world's own LevelDB: copy
the directory under `Data/worlds/<world>/data/<collection>` and read it with
Foundry's bundled `classic-level` at
`/Applications/FoundryVTT.app/Contents/Resources/app/node_modules/classic-level`.
Do that before reporting any world state as fact.

Read the world through the readers, not the generic tools:

- `node bridge/foundry/read-world.cjs actor <id|name>` — HP, WP, SAN, breaking point,
  every skill proficiency, embedded items. The patched `get_actor_details`
  reports HP, WP and SAN too; breaking point, skills and items still need the
  reader.
- `node bridge/foundry/read-world.cjs journal <id|name>` — every page, full text.
- `node bridge/foundry/read-world.cjs scene <id|name>` — size, active flag, and every
  token with x, y, hidden, and actor id.
- `node bridge/foundry/read-world.cjs messages [--limit N]` — the chat and dice log,
  which is the table's own record of rolls.
- `node bridge/foundry/read-world.cjs list actors|items|journals|scenes|combats` — names
  and ids without opening each one.
- `node bridge/foundry/read-world.cjs combat` — round, turn, initiative order, defeated
  and hidden flags.

`read-actor.cjs` remains as an alias for the actor command.

## Fresh-spawn re-read

Ground truth for a write also comes from a fresh server spawn:
`python3 bridge/foundry/foundry-call.py <tool> '<json>'` (or `--file calls.json`).
Re-read through that script before reporting any write as failed or any delete
as a no-op. `refresh_world_data` timing out proves nothing.

## A rules claim names the source actually read

When the owner asks for "the printed rules", say which text was read. A fan rules summary or a
play reference is not the book, and the two disagree in places. Name the reference, name the
disagreement, and where a number has to reach a character sheet, prefer the value the running
system's own data model or compendium pack uses, read directly from the installed system.

## Reading journals off a copy of world data

On a stock server long pages truncate mid-sentence; author under ~450 chars per
page, or read full text from a copy of the world data with
`bridge/foundry/read-journals.py`.
