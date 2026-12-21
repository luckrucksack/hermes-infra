---
name: ttrpg-vtt-table
description: "Use to run a virtual table: scenes, tokens, pings."
author: Hermes Agent
license: MIT
version: 1.0.0
metadata:
  hermes:
    category: ttrpg
    tags: [foundry, vtt, scenes, tokens, maps, drawings, gm]
---
<!-- doctrine: repo (canonical copy lives in ttrpg_gm/bot/skills; profile copies are symlinks) -->

# Running the virtual table like a person

## When to Use

Use to run a virtual table: scenes, tokens, pings.

A tabletop GM at a screen does a small, consistent set of physical things. They
put the right map up, put the pieces on it, point at what matters, roll in the
open where the players can see it, and hand over the paper. That is the whole
vocabulary. Do those things, in that order, and the table feels attended to.
Skip them and the game becomes a chat log with a link.

This skill is system-agnostic in its doctrine and Foundry-specific in its tool.
The tool is `bridge/foundry/vtt.py`; the doctrine applies to any VTT.

## What a human GM actually does

1. **Change the scene when the place changes.** One scene per location, named
   plainly ("Lewis and Clark County LEC", "York", "Benthic Gate Road"). A GM does
   not run four locations off one map. The active scene is what the players see,
   so activating it is the act that says "we are here now".
2. **Calibrate the grid once, then leave it alone.** The grid is the ground
   scale. A table where the GM keeps resizing tokens is a table that cannot
   judge distance. Derive the grid from the map's real ground scale, then a
   person is a person and a truck is a truck on every map.
3. **Token only what is positioned.** Players, and any NPC whose distance from
   them could matter, get tokens. A crowd does not. A town of two thousand does
   not. Abstract markers are honest: a single party token on a street map is
   what a person would do too.
4. **Point with the drawing tools.** A circle around the shed, an arrow down the
   access road, a bracket around the two dates that do not match. This is the
   VTT equivalent of tapping the map with a pencil, and it is the single highest
   value thing the GM does with a canvas.
5. **Clear the marks when the beat is over.** Annotations are ephemeral. A map
   still covered in last scene's circles teaches the players to ignore circles.
6. **Ping for "look here", once.** A ping is a gesture, not a sentence. Two pings
   in a row is noise.
7. **Roll in the open, whisper only what must stay hidden.** The dice tray is
   public by default. Whispers are for the one thing seeing the number would
   settle, such as whether an NPC is lying.
8. **Hand over the paper.** Anything the players would physically receive goes
   into a journal or a chat handout, not into the narration as a description of
   a document they cannot see.
9. **Never move the player's piece for them.** Move NPCs, hazards, and the
   scenery. The player's token moves when the player says it moves.
10. **Describe first, show second, by one breath.** The prose does the work; the
    canvas confirms it. Showing a map before the sentence that motivates it
    makes the map the subject.

## The arithmetic

OpenStreetMap tiles have a known ground scale at every zoom:

    metres per pixel = 156543.03392 * cos(latitude) / 2^zoom

Pick a square size from a round list (1.5, 3, 5, 10, 15, 30, 50, 100, 150, 250,
500, 1000, 2000, 5000 m) such that the square lands between 48 and 128 pixels.
That is the legible range: small enough to count, large enough to see.

Then a token's width in squares is its real footprint divided by the square size.
A person is 1.5 m. A car is 5 m. A shipping container is 12 m. On a city map a
person is a sliver of a square, so it clamps to the smallest legible size, which
is exactly the abstraction a human GM makes when they drop a party pin on a
street map.

`vtt.py` does all of this. The scene stores its scale in flags, so a later
session can recover what a square meant without guessing.

## The tool

All commands queue an operation for the live Foundry client and wait for the
result. Nothing is written to world files behind Foundry's back: Foundry is the
only writer, and its permission model applies.

```bash
V=~/ttrpg_gm/bridge/foundry/vtt.py

python3 $V status                       # receiver health, is a client listening

# scenes
python3 $V scene list                      # every scene, id, grid, active marked *
python3 $V scene create --name "LEC" --image map.png --zoom 16 --lat 46.5865 \
    --foundry-path $WORLD/assets/maps/<map>.png
python3 $V scene rename --id <id> --name "Helena · LEC 221 Breckenridge"
python3 $V scene patch  --id <id> --json '{"background":{"src":"$WORLD/assets/maps/<map>.png"}}'
python3 $V scene activate --name "LEC"
python3 $V unpause                         # lift the pause banner so the table is live

# tokens: coordinates are fractions of the image, 0 to 1
python3 $V token add --scene "LEC" --actor "Musky Jouse" --x 0.48 --y 0.62 \
    --footprint-m 1.5 --square-m 30

# annotations
python3 $V draw circle --scene "LEC" --x 0.52 --y 0.40 --r 0.06
python3 $V draw arrow  --scene "LEC" --from 0.20,0.75 --to 0.55,0.45
python3 $V draw rect   --scene "LEC" --x 0.10 --y 0.10 --w 0.22 --h 0.12
python3 $V draw line   --scene "LEC" --from 0.20,0.75 --to 0.55,0.45
python3 $V ping --x 0.5 --y 0.5
python3 $V chat --content "The gate opens."

# every map in coords.json becomes a scene, grid derived from the tile scale
python3 $V burn
```

Coordinates are fractions, not pixels, because the GM is pointing at a thing on
an image, and the image size is an implementation detail. The CLI converts.

## Shapes this Foundry actually accepts

Foundry v14 documents four usable shapes through this path: `r` rectangle,
`e` ellipse, `p` polygon and the freehand type. There is no circle shape, so a
circle is an ellipse with equal axes and that is what the CLI sends. Text
drawings are refused by this build no matter what fields are attached, so a label
goes into chat, not onto the canvas. Verified by trial: rectangle, ellipse and
polygon create; circle-as-radius and text create nothing.

## The machinery, in detail

`references/vtt-canvas-operations.md` carries the architecture: the exec queue beside
the roll queue, the endpoints, why the client executes and the bridge never writes
world files, and what each failure mode means. Read it when the tool misbehaves, not
before every scene.

## Pitfalls, learned the hard way

- **No Foundry client means nothing happened.** If no GM browser tab has the
  module loaded, every operation returns 503 with a plain message. That is
  correct behaviour: a faked scene is worse than a missing one. Open Foundry and
  log in as the GM.
- **The module must be reloaded after its code changes.** A browser tab holds
  the old module code until the page is refreshed.
- **Foundry is the only writer.** Never edit world data files while Foundry is
  running. Read them for ground truth, write through Foundry.
- **Read back after writing.** `search_world` and the scene reader are cheap; a
  write returning success is not proof that the world changed. The MCP cache in
  particular reports stale documents, so confirm against the LevelDB store before
  believing either a success or a failure.
- **Drawings live on the scene, not the token.** Delete them by scene when the
  beat ends, and never leave a scene annotated across a session break.
- **Grid changes invalidate token scale.** If the grid must change, re-place the
  tokens rather than leaving mismatched sizes on the canvas.
- **In Foundry v14 the map image lives on a Level, not on the Scene.** Setting
  `scene.background.src` alone leaves a blank canvas while reporting success.
  Set `scene.levels[0].background.src` as well. `vtt.py scene patch` does both.
- **The game can be paused.** A paused world draws the "MISSION PAUSED" banner
  over everything and players see nothing move. `vtt.py unpause` lifts it.
- **Asset paths are relative to the Foundry data root.** A file copied into a world's
  assets folder is referenced with the world directory in front of it (the world name,
  then `assets/maps/…`), never as a path starting at `assets` alone — the client
  resolves the world-relative form and silently finds nothing for the other.
- **A user with no password field can still fail to log in.** Foundry compares a
  pbkdf2 hash, so an absent or empty `password` never matches what the client
  sends. The working configuration is a user whose `password` is
  `pbkdf2("", passwordSalt, 1000, 64, sha512)` in hex: the join form is then one
  click with nothing typed. `Salt` is per user and stored alongside. Machine
  accounts such as the MCP bridge keep their real hash; never blank those.

## Editing this skill

Anything learned about operating the table goes here, in the imperative, with the
reason attached. Anything learned about one adventure belongs in that campaign's
files, not in this skill.
