# Development cards, awards and the board of costs

Nine development cards, their back, six awards and a panel. Blender models and lights a scene, then the painter of the resource cards (`../cards/paint.py`) paints it with strokes that follow the forms. Frame, sizes and limits come from `../cards` too, so both decks are from one hand. Here the enamel of the frame is plum.

```bash
eval "$(tools/setup-machine --env)"
uv run --script assets/src3d/devcards/build.py                        # everything, final. Takes its own turns of tools/slot
uv run --script assets/src3d/devcards/build.py --draft --only knight   # a quick look, into /tmp/art3d/devcards/draft
uv run --script assets/src3d/devcards/build.py --paint                 # paint again, without Blender
uv run --script assets/src3d/devcards/proof.py                         # sheets to look at, in /tmp/art3d/devcards
```

| File in `frontend/public/assets3d/art/` | Size in px, `@2x` and `@1x` | For |
|---|---|---|
| `cards/knight`, `road-building`, `year-of-plenty`, `monopoly` | 420 x 630, 210 x 315 | The cards that are played |
| `cards/victory-point-<fountain, belfry, bridge, inn, dovecote>` | the same | One drawing for each building, in the order of `VICTORY_POINTS` |
| `cards/back-development` | the same | The common back |
| `awards/longest-road`, `awards/largest-army` | 512 x 512, 256 x 256 | The award as an object, transparent |
| `awards/longest-road-small`, `awards/largest-army-small` | 128 x 128, 64 x 64 | A simpler one for a player's plate, from 24 px up |
| `awards/landmark-<works, fair, watch>`, `awards/laurel`, each with `-small` | the same four sizes | The landmarks and the laurel of Murallas y Estandartes. Only its games load them. They use no file from anybody else, so `--only award-works,award-fair,award-watch,award-laurel` downloads nothing |
| `panels/costs` | 524 x 640, 262 x 320 | Behind the costs, see below |

- **No words in a picture.** The names keep the codes of today's `cards/` and `awards/`.
- **The lower fifth** of a card is darker and quiet, for a name or a count.
- **The panel is cut in nine**, because its height follows the text: `border-image: url(costs@2x.webp) 196 44 44 44 fill / 98px 22px 22px 22px`. The top part holds the painted strip and the corners. The parchment in the middle may stretch. Text on it is dark ink.

## Files

| File | What it does |
|---|---|
| `sources.json`, `fetch.py` | The CC0 raw material, by address and checksum. Not in Git |
| `kit.py` | Materials from scans, masonry, arches, roofs, props, light |
| `arms.py` | Shields, swords, plume and carved rope, for the knight and for the award |
| `people.py` | Posed people on Blender Studio's CC0 body: skeleton, hands, cloth that falls, plate armour |
| `scenes/` | One scene for each picture. `build()` returns the settings of the painter |
| `render.py`, `card.py`, `build.py`, `proof.py` | Render, paint and pack, all of it, look at it |

A person takes half a minute to dress, so `kept()` stores them in `~/.cache/comarca-art3d/devcards/cloth`. A change of the pose or of `people.py` makes them anew.

## The look of the cards

A painting like an old master: the hero crisp, the brush visible on cloth, walls and depth. Monopolio is the measure.

- **Painter.** The hand `master` of `../cards/paint.py`, on renders 840 px wide. How much of the brush shows depends on `pass_index`; `SHARE` in `card.py` says what a card wants otherwise: 10 and more for the hero, 5 to 9 for what must be read from far (a wheel behind a window), 1 to 4 for walls and distance. Give each thing its own number, because a stroke never crosses from one to the next.
- **Light.** One warm key from one side, close to the hero; one cool edge from behind on the other side; a fill about a tenth of the key. The background gets almost none. `kit.only()` keeps a lamp for the hero alone, so that the walls stay dark.
- **Numbers for a hero about 1 m high:** key 26 W, colour 1.0 0.80 0.52; edge 15 W, colour 0.55 0.66 1.0; fill 2.2 W. For a scene k times as large: distances times k, watts times k squared.
- **Colour.** Sheen of cloth at most 0.2, or it turns grey. Flames in orange (`#ff9a34`), or the painter turns them green.
- **On a phone** a card is 56 px wide, and in a fan only its left third shows. Look at `hand.png` of `proof.py` before you land.
