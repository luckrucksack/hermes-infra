# Provisioning adventure content into a Foundry world

## A world is empty until you install content

A freshly created world has `"modules": []` in `world.json` and zero
actors/items/journals — nothing to GM. Confirm the world summary *and*
`world.json` before assuming content exists. The bridge being live does not mean
it can reach adventure content.

## Purchased Foundry modules

A **license key is redeemed outside the world** (foundryvtt.com → Premium
Content, or the publisher's redemption page). It is NOT entered into the world
and cannot be used through the MCP bridge — that key only makes the module
*downloadable*. To load it:

1. Redeem the key on the publisher/Foundry site.
2. Foundry setup screen → Add-on Modules → Install (the module appears once
   redeemed).
3. Enable the module in the world (Game Settings → Manage Modules). Confirm
   `world.json`'s `modules` array now lists it.
4. Read content live via `search_compendium` — it reaches installed packs
   *without* importing — or import the content into the world.

A license key pasted into chat is exposed — flag it and do not echo it back.

## PDF adventures (no premium module)

Use the repo pipeline:
```
python3 -m adventurekit convert <adventure.pdf> --system deltagreen --backend foundry
python3 -m adventurekit install <build>/modules/<name>   # copies it into Foundry's Data/modules
```
Foundry writes happen through the MCP client. Actors and roll tables import
manually because the bridge has no `create_actor` tool.

## System installed ≠ module enabled

The game **system** (e.g. a ruleset) can be installed while the world has the
adventure **module** neither installed nor enabled. Verify both — a live bridge
reports a healthy world even when it has no content to play.
