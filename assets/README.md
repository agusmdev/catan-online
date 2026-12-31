# Catan assets

Every image is drawn by a Python script and rendered by Blender without a screen. Scripts are in `src/`, finished sprites in `sprites/`, test boards in `proof/`. The style is **Beato**, an illuminated Mozarabic page: flat pigment, pen lines, matte gold. `src/directions/` is the closed study that led to it. Do not import from there.

## Make a sprite

Put your file in your own folder under `src/`, for example `src/terrains/desert.py`:

```python
from shared.sprite import sprite
from shared.tile import frame, ground

@sprite("tiles/desert-a", layer="tile", clip=True)
def desert_a(p):
    ground(p, "desert")                      # first
    p.fill([(-0.2, 0.2), (0.2, 0.2), (0, 0.4)], "#efb63a")   # colour with a pen contour
    p.line([(-0.3, -0.2), (0.3, -0.2)])      # pen line
    frame(p)                                 # last
```

| Command | Result |
|---|---|
| `assets/src/shared/render.sh FILE... --preview` | Rough 1x sprites in `/tmp/comarca-preview/`, about a second each |
| `assets/src/shared/render.sh FILE...` | Final 1x and 2x sprites in `assets/sprites/` |
| `assets/src/shared/render.sh FILE... --only 'pieces/city-*'` | Only the sprites that match |
| `uv run --script assets/src/shared/manifest.py` | Updates `sprites/manifest.json`. Run it after every final render |
| `uv run --script assets/src/shared/compose.py` | The official fixed board and the other proof images, in `assets/proof/`, plus the checks that no piece covers a shield or a harbour and no two ships touch |
| `uv run --script assets/src/shared/check_palette.py` | Contrast and colour-blindness numbers. Fails when a rule breaks |

| `uv run --script assets/src/voyages/proof.py` | The expansion on its own maps, `assets/proof/voyages-*.webp`, and its checks |

First run `eval "$(tools/setup-machine --env)"`. `render.sh` uses 2 threads and waits for any other render on the machine, through `~/.cache/comarca-render.lock`. Commit the script, its sprites and the manifest together. After a merge conflict in the manifest, take either side and run `manifest.py` again.

**Look at your sprite on the board at 360 px before you land it.** A good close-up proves nothing.

## Coordinates and scale

- **W is the width of one hexagon, and the only unit.** x points right, y points up. All numbers are in [`src/shared/spec.py`](src/shared/spec.py). Import them, do not copy them.
- **1x is W = 160 px. 2x is W = 320 px.** On screen, W is about 61 px at 360 px wide, 66 px at 390 px, 130 px on an upright tablet and 143 px on a 1440 x 900 desktop. The browser scales down.
- The board is seen at a slant, so a hexagon is 1 W wide and 0.979 W high. Its corners are at (0, ±0.490) and (±0.5, ±0.245).
- Tile `(q, r)` has its centre at `x = q + r/2`, `y = -0.7344 r`.
- Draw everything already facing the viewer. There is no perspective to correct.

## Anchors

The origin of the pen is the anchor: the point the app puts on the board.

| Sprite | Anchor |
|---|---|
| Tile, number shield | Centre of the tile |
| Settlement, city | Corner of the board |
| Road | Middle of the edge |
| Robber | Its foot, at `spec.ROBBER` = (0.325, -0.175) from the tile centre |
| Wharf | Corner of the board, as a settlement |
| Fever | Its foot, at `spec.ROBBER`, as the robber |
| Voyager, raider | About the middle of its hull and sail, at a place of `board.voyages` |
| Crew | Its foot, at a place of `board.voyages.crews` |
| Pier | Middle of the coast edge. Both planks end exactly at the harbour corners |
| Ship | Middle of the sail, `spec.PORT[side]` from the pier's anchor |
| Die, resource sign | Its middle |
| Page | Centre of the middle tile |
| Lake, fair, cargo, beacon | Centre of the tile |
| Workshop, cabin of the settlers | Corner of the board |
| River, bridge, paving, road of the settlers | Middle of the edge |
| Caravan, mill, wagon, rider | Its foot. `board.caravanas` says where that is, see below |

## The manifest

[`sprites/manifest.json`](sprites/manifest.json) is all the board code needs. Cards, icons, crests and avatars are SVG and have their own index, [`sprites/interface.json`](sprites/interface.json), described in [`src/cards/README.md`](src/cards/README.md). The board code should hold no art numbers of its own.

| Key | Content |
|---|---|
| `sprites.<name>` | `layer`, `size` and `anchor` in px at 1x and 2x, `box` in W, `kb`, and `shadow` if it has one |
| `board.grid` | Turns the integer `x`, `y` of `contracts/board.json` into W: `(x - origin[0]) * step[0]`, `(y - origin[1]) * step[1]` |
| `board.hex`, `board.token`, `board.robber` | Tile corners, and where the shield and the robber go, from the tile centre |
| `board.corsair` | Where the corsair of Mareas goes, from the tile centre: `alone`, `beside` something, or at a `harbour` |
| `board.ports.<side>` | Middle of the coast edge from the tile centre, and the ship from that point |
| `board.variants` | Variants of a terrain, in order. The first forest is `a`, the next `b`, then `c`, then `a`. The desert has only `a` |
| `board.caravanas` | Where the caravan, the mill, the wagons and the riders stand, see below |
| `board.voyages` | Where the things of a hex of the expansion stand: see "Aguas sin nombre" |
| `board.layers`, `blocked`, `ghost`, `fit`, `dice`, `coast` | Explained below |

In the manifest **y points down**. `box` is `[x0, y0, x1, y1]` from the anchor, so for an anchor at X, Y on screen:

```js
left = X + box[0] * W;  top = Y + box[1] * W;  width = (box[2] - box[0]) * W;  height = (box[3] - box[1]) * W
```

`shared/compose.py` is a complete working example. It reads only `contracts/` and the manifest.

## Layers, bottom to top

`table`, `board`, `shallows`, `shore`, `tile`, `blocked`, `bank`, `river`, `pier`, `road`, `ship`, `token`, `piece`, `robber`. `die`, `card` and `icon` are for interface art and are not on the board. Inside a layer, paint the highest on screen first.

- **Shadow:** `shadow=True` writes a second sprite, `<name>-shadow`, with its own box. Paint it just before its owner. It is 30% ink and falls 0.07 W to the lower right.
- **Blocked tile:** no image. The app draws the hexagon at 0.90 size in `spec.BLOCKED`.
- **Outline:** `outline=True` adds the ink contour (0.015 W) and the vellum line around it (0.020 W); a number, as 1.2 for the pieces of the players, makes both wider. Use both flags for anything that stands on the board, and do not draw your own contour.

## States of a piece

- **You can build here (ghost):** no extra image. Show the player's own sprite without its shadow at `board.ghost.opacity` (0.6), and at 0.9 under the pointer or finger. For a city, hide the settlement it would replace. For a road, name the sprite by the edge.
- **Selected:** paint `pieces/<settlement|city|robber>-selected` or `pieces/road-selected-<v|up|down>` at the same anchor, just before the piece. It is a gold halo with an ink edge, the same for every colour. To pulse it, animate its opacity between 0.6 and 1.
- **Robber:** its shadow is `pieces/robber-shadow`. While it is being moved, raise the robber 0.06 W and leave the shadow where it is.

## Caravanas y Fronteras

The scripts are in `src/caravanas/`, the sprites are `caravanas/*`, and the rules in `contracts/caravanas.md`. Its cards, icons, award and emblems: [`src/cards/README.md`](src/cards/README.md).

- **River:** paint `river-bank-<v|up|down>` of every river edge first, in the layer `bank`, and then every `river-<v|up|down>`. So stretches that share a corner become one, without a line across the bend. A bridge goes on top, in the layer `road`.
- **Lake:** it takes the place of `tiles/desert-a`. Without a shield, as the desert.
- **Paving:** paint it just after the road, in the same layer. It covers the edges of the road, never its marks.
- **Beside a corner:** the room between the shields depends on the upright edge of the corner. `above` means that this edge goes up from the corner, which is then the top of a tile; `below` that it goes down. `board.caravanas` has the way from the corner to the foot: `caravan.<free|above|below>`, with `free` for a corner where nothing else stands, `mill.<above|below>`, and `wagons.<above|below>`, six places that are filled in order.
- **Rider:** `board.caravanas.rider.<v|up|down>` is the way from the middle of the edge to its foot. It stands on the road and leaves a part of it in view.
- **On a tile:** the fair, the cargo and the beacons have the centre of the tile as anchor and stand left of the shield. For the order inside the layer `piece` add `board.caravanas.onTile.<beacon|cargo|fair>` to the y of the centre: that is where they stand.

`uv run --script assets/src/caravanas/proof.py` puts each scenario on the board, in `proof/caravanas-*`, and fails when a piece covers a shield or the place of the robber. Run it after `manifest.py`.

## Placing the page and the table

- **Table:** one fixed image behind everything, `background: url(board/table) center / cover`. It may be cropped or enlarged; it has no pattern that breaks.
- **Page:** one image, placed by its anchor and scaled with W like any sprite. Never stretch, tile or slice it. The braid stays whole because the page is only scaled, and the screen edge crops it.
- **Choosing W** (`board.fit`):
  1. Try the whole page: `W = min(w / pageWidth, h / pageHeight)`. If W is at least `wholePageMinW` (110 px), use it and centre the page. This covers laptops, wide desktops and tablets on their side.
  2. Otherwise fit the island and its ships into the space the panels leave free. Take the union of `board.coast` and the `box` of each ship, add `margin` on every side, and centre that. The sides of the page run off the screen, and the braid still closes the sea above and below. This covers phones and upright tablets.
- The ships are in different places in each variable game, so work out step 2 for every game.

## Rolling the dice

Two dice: `dice/ivory-<1..6>` and `dice/red-<1..6>`, with `roll-1` to `roll-3` for each. Preload all of them. One roll takes 1.07 s:

| Time | What happens |
|---|---|
| 0 ms | The ivory die starts. The red one starts 90 ms later (`secondDelayMs`) |
| 0 to 760 ms (`rollMs`) | Swap `roll-1`, `roll-2`, `roll-3` every 70 ms (`frameMs`). Meanwhile `transform` moves the die 2.5 die widths to its place, ease-out, and turns it 200 degrees in all. It hops twice, 0.5 and then 0.2 die widths high |
| 760 ms | Swap to the face the server sent, upright. Never swap to a random face |
| 760 to 980 ms (`settleMs`) | Scale from 1.08 to 1, and fade the shadow sprite in |

With `prefers-reduced-motion`, show the two final faces at once. The roll can be skipped: jump to the final faces.

## Names

`<group>/<thing>-<version>@<1x|2x>.webp`, in lower case.

- `tiles/<forest|pasture|fields|hills|mountains>-<a|b|c>`, `tiles/desert-a`
- `tokens/shield-<number>`
- `pieces/<settlement|city>-<colour>`, `pieces/road-<colour>-<v|up|down>`, `pieces/robber`. Colours are `blue`, `orange`, `red`, `white`, as in the contract. A road is named by how it runs on screen: `v` is |, `up` is /, `down` is \
- `ports/ship-<any|wood|brick|wool|wheat|ore>`, `ports/pier-<ne|nw|w|sw|se|e>`
- `dice/<ivory|red>-<1..6>`, `dice/<ivory|red>-roll-<1..3>`
- `caravanas/`: `lake`, `river-<v|up|down>`, `river-bank-<v|up|down>`, `bridge-<colour>-<v|up|down>`, `paving-<v|up|down>`, `mill`, `caravan`, `fair`, `cargo-<1|2>` (one bundle on the beach, or two), `beacon-<colour>`, `rider-<colour>`, `wagon-<colour>`, `workshop-<1..6>` (potter, weaver, bookbinder, cooper, glazier, smith), `settler-settlement`, `settler-road-<v|up|down>`. `caravan-selected`, `rider-selected` and `wagon-selected` are the halos
- `resources/<wood|brick|wool|wheat|ore>`, as WebP and as SVG. The app gets the SVG
- `board/page`, `board/table`
- `murallas/...` and `voyages/...`, the expansions: next sections
- `pieces/ship-<colour>-<v|up|down>`, `pieces/corsair`, `pieces/flag-<colour>`, `tiles/fair-<a|b>`, `tiles/fog`, `tiles/shallows`, `tiles/shore`, `sea/...`, `board/page-mareas-<small|large>`: Mareas, the section after them
- `board/page-voyages-<small|large>`: the sea of Aguas sin nombre

## Murallas y Estandartes

The scripts are in `src/murallas/`, and the signs they share with the cards in `src/shared/murallas.py`. Cards, awards and icons: [`src/cards/README.md`](src/cards/README.md).

| Name | What | Anchor and order |
|---|---|---|
| `murallas/banner-<1, 2, 3>-<ready, resting>-<colour>` | A banner. The rank is the number of tails of its cloth. Ready, it flies from a tall pole; resting, it hangs from a low rack | The corner |
| `murallas/banner-<rank>-<state>-selected` | Its halo, one for all colours. Paint it just before the banner | The corner |
| `murallas/ruin-<colour>`, `murallas/ruin-selected` | In place of `pieces/city-<colour>` | The corner |
| `murallas/landmark-<works, fair, watch>` | Clock tower, exchange, citadel. Neutral. For a city, a walled city and a ruin | The corner. Paint it before the city or the ruin |
| `murallas/wall` | The front of a ring, neutral. It leaves the mark of the player free, so it has no shadow | The corner. Paint it after the city |
| `murallas/raid`, `murallas/raid-selected` | The marker of the raid | Its foot |
| `murallas/die-<march, forced-march, muster, works, fair, watch>`, `murallas/die-roll-<1, 2, 3>` | The event die, gold. It rolls like the other two. One raven is one day, two are two | The middle |
| `resources/<tile, ale, steel>` | The goods. WebP and SVG, like the resources | The middle |

A stack is: shadow of the landmark, landmark, shadow of the city, city, wall. `uv run --script src/murallas/proof.py --out DIR` paints all of them on a late board at 360 px, and fails when one covers a number.

## Aguas sin nombre

The scripts are in `src/voyages/`, and the rules in `contracts/voyages.md`. Crests of the peoples and icons: [`src/cards/README.md`](src/cards/README.md).

- **A hex nobody has seen** is `voyages/uncharted-<a|b|c>`: bare vellum, pen lines and a broken edge. It has no pigment and no gold, so it is never a terrain or water. Choose the variant by the number of the hex, never by what lies there.
- **Sites:** `voyages/den`, `voyages/grove`, `voyages/village-<nerevi|oskani|veluma|tirrun>`. The four peoples are invented. A village shows homes and the craft that people teaches: keep it so.
- **Pieces:** `voyages/<wharf|voyager|crew>-<colour>` with one `-selected` for all colours, `voyages/raider` and `voyages/raider-selected`.
- **A land that is sick:** `voyages/fever`, in the layer of the robber, with its foot at `board.robber` from the centre of the hex. Its smoke goes around the shield and leaves the number free. Paint its shadow before it.
- **The sea:** `board/page-voyages-<small|large>` is the page with water only, for the frames of 6 to 9 and of 8 to 11 hexes in a row. `voyages/shallows` and then `voyages/shore` go under every hex that somebody has seen and that is not sea, in two rounds: see Mareas, which has the same shore. A hex nobody has seen has no shore.
- **Places on a hex.** Every entry of `board.voyages` is `[x, y, scale]` from the centre of the hex, in W with y down. Draw the sprite at `scale` times its size.

| Key | For |
|---|---|
| `ships["1".."6"]` | The ships on one hex, by how many there are |
| `raider` | A raider alone |
| `raiderAmongShips`, `shipsUnderRaider["1".."6"]` | A raider with ships on its hex |
| `denToken`, `crews["1".."4"]` | The disc of a den, and a place for each crew, by how many there are |
| `plaque` | The empty plaque of a village, for the sign of the resource it asks for, and of a grove, for the number of blooms left. Its third number is not a scale but the width of the sign, in W |

`uv run --script src/voyages/proof.py` paints two maps of the rules at 360 px, and fails when a piece hides a disc or a ship. With `fever` after it, it paints only the fever: on every terrain, at 40 and 80 px, in grey and for who confuses red and green.

## Mareas

The scripts are in `src/mareas/`, and the pages in `src/board/page.py`. Icons: [`src/cards/README.md`](src/cards/README.md) and [`src3d/icons/README.md`](src3d/icons/README.md).

| Name | What | Anchor and order |
|---|---|---|
| `board/page-mareas-<small, large>` | The page with water only, for the frames of 5 to 8 and of 7 to 10 hexes in a row. Thin lines show the hexes of the sea | The middle of the frame |
| `tiles/shallows`, then `tiles/shore` | Shallow water, then sand and foam, around one hex of land | The centre of the hex |
| `tiles/fair-<a, b>` | The market. The first fair gets `a`, the next `b`, then `a` | The centre |
| `tiles/fog` | A hex that nobody has seen. It has no shore, and no hex next to it shows one for it | The centre |
| `pieces/ship-<colour>-<v, up, down>`, `pieces/ship-selected-<v, up, down>` | A ship, and its halo. Named by how the edge runs, as a road, in the layer of the roads | The middle of the edge |
| `pieces/flag-<colour>` | The pennant of a new island. Paint it just after the settlement or city. It has no shadow | The corner |
| `pieces/corsair`, `pieces/corsair-selected` | The corsair, in the layer of the robber | The centre, or `board.corsair.beside` or `.harbour` from it |
| `sea/lighthouse-dark`, `sea/lighthouse-<colour>` | Nobody lit it, or this player did | The centre |
| `sea/lair`, `sea/lair-fallen` | The den of the corsair, and what is left of it | The centre |

**The shore takes two rounds.** First paint `tiles/shallows` for every hex of land, then `tiles/shore` for every hex of land, then the tiles. In one round, hex by hex, the shallow water of a hex would cover the sand of its neighbour. Within a round the order does not matter. A fair and a desert are land; fog and sea are not.

**The corsair has three places.** Alone it lies in the middle of its hex. If a lighthouse or the lair is there, move it by `board.corsair.beside`, and if a harbour ship is there by `board.corsair.harbour`.

`uv run --script src/mareas/proof.py --out proof/mareas` paints all of this on an archipelago: the whole frame at 360 px (W = 42 px), a part of it at W = 61 px, and every piece in every colour. It fails when a ship or a flag covers a number.

## Size limits

`render.sh` lowers the quality step by step, and fails if a sprite is still too big. Limits in KB:

| Layer | 1x | 2x |
|---|---|---|
| tile | 14 | 34 |
| shallows | 4 | 9 |
| shore | 9 | 22 |
| token, piece, robber, icon | 6 | 14 |
| card | 30 | 75 |
| road, pier, bank, river | 4 | 9 |
| ship | 9 | 22 |
| die | 7 | 16 |
| board | 190 | 480 |
| table | 60 | 150 |

The art of the first board view weighs 317 KB at 1x or 655 KB at 2x, with crests, icons and resource signs. Its limits are 380 KB and 750 KB. The whole first view has 3 MB, including fonts, engine and code.

## Packing for the app

`assets/pack` puts the art into the frontend: `frontend/public/assets/art/` and the module `frontend/src/lib/art.ts`. Both are generated. Run it after every change of art, and commit the result with the art. The order is `render.sh` or `cards/build.py`, then `manifest.py`, then `assets/pack`.

App code imports from `@/lib/art` and never writes a path:

| Import | For |
|---|---|
| `sprite(name, density)` | Board sprites and dice: `style` for a `<div>`, `box` in W, `size` and `anchor` in px, and the `url` of the file |
| `shadowOf(name)`, `isSprite(name)` | The shadow to paint first, and a check for names built at run time |
| `densityFor(hexWidth, devicePixelRatio)` | `1x` or `2x` |
| `BOARD_ART` | `board` of the manifest |
| `pictureUrl(name)`, `isPicture(name)` | SVG art for an `<img>`: `cards/`, `awards/`, `crests/`, `avatars/`, `resources/`, `emblem/`, `scenarios/` |
| `iconUrl(name)` | `<svg><use href={iconUrl('dice')} /></svg>`. Icons of an expansion have its name first: `murallas/banner`. Those of Caravanas y Fronteras are in the common sheet, without it: `coin` |
| `boardPreload(density, isLarge, expansion)`, `gamePreload(density)` | What to load before the board, and just after it. With `'mareas'` it has the page of that frame in place of the one of the base game |
| `expansionPreload(name, density)` | What a game of an expansion loads too |

A sprite is part of a sheet, so paint it as a background. The box gives the place and the size:

```tsx
const { box: [left, top, right, bottom], style } = sprite('pieces/city-blue', density)
<div style={{ position: 'absolute', left: (x + left) * W, top: (y + top) * W, width: (right - left) * W, height: (bottom - top) * W, ...style }} />
```

**An expansion loads its own art.** `assets/pack` lists it: `EXPANSION_SPRITES` has the sprites of its sheet, wherever their names begin, and `EXPANSIONS` its pictures. None of it is in `boardPreload` or `gamePreload`, so the first view of the base game stays as it is. A game of the expansion also loads `expansionPreload('murallas', density)`. It has a limit of its own, `EXPANSION_LIMIT`. A page of an expansion is a file of its own, `page_<name>_<small|large>`, with the limit of its layer.

**Why sheets.** Measured in Chromium with a cold cache, best of the runs. Our server speaks HTTP/1.1, where a browser asks for six files at a time.

| Page, table and board sprites | 91 single files | 2 pictures and 1 sheet |
|---|---|---|
| Weight at 1x, at 2x | 355 KB, 713 KB | 295 KB, 631 KB |
| Slow 4G (150 ms, 1.6 Mb/s), 1x, 2x | 4.8 s, 5.4 s | 2.0 s, 4.0 s |
| Slow 4G over HTTP/2, 1x, 2x | 3.4 s, 4.5 s | 2.0 s, 3.8 s |
| 4G (60 ms, 9 Mb/s), 1x, 2x | 1.7 s, 1.9 s | 0.5 s, 0.8 s |

The dice have their own sheet, because nobody rolls in the first second. Interface art stays in single SVG files, so a screen loads only the pictures it shows.

**Checks.** `assets/pack --check` runs in CI and in `tools/land`, in about a second. It fails when the packed files do not match the art, when a file is over the limit of its kind, or when the first board view is too heavy. The limits are at the top of the script. Fonts are always weighed. `engine.wasm` and the JavaScript are weighed when they have been built on that machine, and counted at their limit when not. After `bun run build` it also checks that the JavaScript has compressed copies.

## Rules of the style

1. Big shapes first. On a tile, the shield covers the middle and buildings cover the corners, so the main motif stands left and right of the shield, at `tile.SIDE`.
2. Lines on tiles are at least `MIN_LINE`, 1.5 px on a 390 px phone. Finer lines are for details nobody needs.
3. The three variants of a terrain change the drawing, never the main silhouette or the ground colour.
4. Nothing crosses the edge of a hexagon. `clip=True` cuts it.
5. Nothing important lies within 0.15 W of a corner, because pieces stand there.
6. One soft key light from the upper left, set in `scene.py`. No glints, no baked glow and no cast shadows between tiles. Sparkle is a later overlay.
7. Colour is never the only signal. Each player has a mark on roofs and roads: blue bars, orange chevron, red line, white dot. Use `motifs.crest`. Roads, settlements and cities are wholly in the colour of the player, and the mark stays thin. The colours are those of `PLAYER` in `frontend/src/features/board3d/palette.ts`; `assets/pack --check` compares them.
8. A resource looks the same everywhere. Draw it with `sign(p, "wool", x, y, size)` from `shared/resources.py`, at any size from 16 px up. Ready sprites are `resources/<wood|brick|wool|wheat|ore>`. The drawings in `motifs.py` are scenery for tiles.

A change in `src/shared/` changes everyone's sprites. Look at all of them after it.
