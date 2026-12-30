# Interface art

Cards, awards, crests, avatars, icons and the app emblem: everything around the board. All of it is SVG, drawn by the scripts in this folder.

```bash
uv run --script assets/src/cards/build.py     # assets/sprites/<group>/<name>.svg and interface.json
uv run --script assets/src/cards/proof.py     # sheets to look at, in assets/src/cards/proof/
```

**Why SVG.** The board needs Blender for its relief, grain and shadows. These pictures are flat pigment and pen lines, and players see each one at many sizes, from a 20 px seal to a 200 px card. One SVG is sharp at all of them and weighs less than one WebP size. `svgpen.py` takes the same calls as the shared pen, so the resource signs and the player marks come from the same code as on the board. Only the app icons and the picture for shared links are PNG, because phones and chat apps ask for it.

| Group | Names | Shape |
|---|---|---|
| `cards/` | the five resource codes; `knight`, `road-building`, `year-of-plenty`, `monopoly`; `victory-point-<fountain, belfry, bridge, inn, dovecote>`; `back-resource`, `back-development` | 2:3 |
| `awards/` | `longest-road`, `largest-army` | 1:1 |
| `crests/` | `shield-<colour>`, `seal-<colour>`. Use the seal below 32 px | 1:1.05 and 1:1 |
| `avatars/` | the keys of `backend/app/user/profile.py`. Full square, safe to crop to a circle | 1:1 |
| `icons/` | see `icons.py`. `host` is the crown | 24 grid |
| `emblem/` | `emblem` in the app, `app-icon` for phones | 1:1 |

**Icons follow the text colour**, so put them inline or use the sheet: `<svg><use href="…/icons/sheet.svg#dice"/></svg>`. An `<img>` shows them in black. The sheet and the single files hold the same icons: load one or the other.

**In a hand,** show at least the left third or the top third of a card. The sign lives there: a square one for resources, a round one for development cards.

`assets/sprites/interface.json` lists every file with its layer, its box in the form of the board sprites, and its weight in KB, as a file and compressed. The box is in units of the picture's own width, not in tiles.

No picture holds words, so the interface must name each one in its text or `alt`.
