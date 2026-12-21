# Putting the table on screen (canvas operations)

How the GM manipulates scenes, tokens and annotations as opposed to reading and
writing documents. Pair this with the doctrine file that says what a human GM
does with a canvas and in what order (`bot/skills/ttrpg-vtt-table.md` in the
campaign repo); this file is the machinery.

## Architecture: the client executes, never the bridge

The MCP server has no scene, token, drawing, ping or chat operations, and it
must not write world files behind a running Foundry. The working pattern is a
command queue beside the existing roll queue:

- `bridge/foundry/events.py` keeps an exec queue with the same shape as its roll queue:
  `POST /exec/request` parks an operation and blocks, `GET /exec/queue` hands
  uncollected operations to a client that identifies itself with
  `x-foundry-client: 1`, `POST /exec/result` resolves it.
- The Foundry module (`bridge/ttrpg-gm-bridge/scripts/module.js`) polls that
  queue about once a second on a GM client and runs each operation with
  Foundry's own API, then reports the outcome.
- `bridge/foundry/vtt.py` is the command surface a session actually types.

Consequences worth knowing: no connected GM client means every operation
returns 503 with a plain message, which is correct (a faked scene is worse than
a missing one); a module edit needs a page reload before the new operations
exist; and the module code path that matters is `game.user.isGM`, so a player
client will never pick the queue up.

## Coordinates are fractions

The caller points at an image the way a person points at a screen. Every command
takes 0–1 across the image and the client converts against the scene's own
width and height. Do not hand-compute pixels at call sites; a fraction silently
treated as a pixel lands at 0,1 and looks like a broken tool.

## Grid and token sizing come from the map's ground scale

OpenStreetMap tiles have a known scale:

    metres per pixel = 156543.03392 * cos(latitude) / 2^zoom

Pick a square size from round candidates (1.5, 3, 5, 10, 15, 30, 50, 100, 150,
250, 500, 1000, 2000, 5000 m) such that the square lands between 48 and 128
pixels: large enough to see, small enough to count.

A token's width in squares is its real footprint over the square size — a person
is 1.5 m, a car 5 m, a container 12 m. On a city-scale map a person is a
fraction of a square and clamps to a small legible floor, which is the same
abstraction a human GM makes when they drop a party pin on a street map. Store
the scale you used in scene flags so a later session can recover what a square
meant.

Scene classes that behave differently:

- Tactical map (module floorplan, battle map): person-scale squares, tokens
  true to size, fog and walls matter.
- Street or district map: 100–500 m squares, tokens are markers, no fog.
- Regional map: 1–2 km squares, tokens mark where the party is, nothing else.

## The operation surface

```bash
V=~/ttrpg_gm/bridge/foundry/vtt.py
python3 $V status                          # receiver health, is a client listening
python3 $V scene list                      # ids, grids, active marked *
python3 $V scene create --name X --image map.png --zoom 16 --lat 46.58 \
    --foundry-path worlds/<world>/assets/maps/x.png
python3 $V scene patch  --id <id> --json '{"background":{"src":"worlds/<world>/assets/..."}}'
python3 $V scene rename --id <id> --name "Helena · LEC"
python3 $V scene activate --name X
python3 $V token add --scene X --actor "Name" --x 0.47 --y 0.55 --footprint-m 1.5 --square-m 2000
python3 $V draw circle --scene X --x 0.5 --y 0.45 --r 0.07
python3 $V draw arrow  --scene X --from 0.2,0.8 --to 0.45,0.6
python3 $V ping --x 0.5 --y 0.55
python3 $V chat --content "..."
python3 $V unpause
python3 $V burn                             # one scene per map in maps/coords.json
```

Name scenes with a place prefix (`Helena · ...`, `York · ...`) so the directory
sorts by location rather than by creation order, and rename module-supplied
scenes into the same scheme so two scenes never share a name.

## Shapes this canvas accepts

Verified by trial against v14: `r` rectangle, `e` ellipse, `p` polygon all
create; `c` with a radius throws, `c` with width and height creates nothing, and
text (`t`) creates nothing no matter which fields are attached. A circle is an
ellipse with equal axes. An arrow is a polygon with seven points (shaft, then a
head computed from the angle). Labels go into chat.

## Verifying a canvas change

A write that returns `ok` is not proof. Read back the thing you changed:
`canvas.scene.name`, `scene.levels.contents[0].background.src`,
`scene.tokens.size`, `scene.drawings.size`, `game.paused`. Then look at it: a
screenshot with a vision pass confirms the map, the pieces and the marks are
actually visible, which is the only check that catches a correct object that is
too small, off-canvas, or hidden behind the pause overlay.

## Maps to put on the table

Stitch OpenStreetMap tiles into a single square image per site (three-by-three
tiles at 256 px is 768 px, which fits a scene without zooming) and draw a small
crosshair at the centre so the caller can see where the coordinates landed.
Fetch tiles with an ordinary browser user agent; the tile server rejects spare
or obviously synthetic agents.

Geocode with the maps skill's own client rather than hand-rolled requests to the
geocoder — it sets the required agent and rate limit, which hand-rolled calls
skip and get refused for. Then confirm every coordinate with a **reverse**
geocode: a place-name search resolves to the postal locality, not to the thing
you meant, and can land in the wrong county — which changes who has jurisdiction
when the scene turns legal. Record the reverse-geocoded name next to the
coordinate; it is the citation that proves the site is where the fiction says.
