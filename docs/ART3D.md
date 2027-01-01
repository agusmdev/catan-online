# The 3D table

The game is an immersive table in 3D. This file is the contract between everybody who builds it. It wins over `DESIGN.md` for the game screen, the art and the look of panels; `DESIGN.md` keeps its rules on type, touch, large text and access.

## What it must feel like

You sit at a heavy oak table in a medieval hall. In front of you lies an island that a master craftsman carved and painted by hand: real little trees, brick kilns, sheep, wheat that catches the light, snow on the peaks, a sea with depth and small ships at the harbours. Pieces have weight and throw shadows. Dice of bone roll over the wood. By day the light of a high window falls across the table; at night candles and a fire do it.

- **A painted miniature, seen from close by.** Rich materials (wood grain, wool, clay, stone, gold leaf), crisp silhouettes, small stories in the details. Not plastic, not flat cartoon, not a photo.
- **Readable first.** From the normal camera at 360 px wide everybody tells the six terrains, the numbers, whose piece it is and where the robber stands, in one second. Colour is never the only signal: each player keeps their pattern and crest.
- **One world.** Cards, icons, dice, pieces and panels come from the same hands: the same resources look the same everywhere.
- **Our own art.** Never the logo, artwork, card designs, piece shapes or layouts of CATAN editions. Free sources with a CC0 licence (for example Poly Haven or ambientCG for textures) may be used as raw material; list each file in `assets/LICENSES.md`. No other licence, no paid source, no picture from a search.

The rules, the server and what a player may know do not change in any way.

## How it is built

- **three.js with @react-three/fiber**, exact versions pinned, in `frontend/src/features/board3d/`. It loads only on a page that shows the table, never on the first load of the site.
- **`Board3D` takes the same props and handle as `Board`** (`features/board/Board.tsx`: `view`, `targets`, `quiet`, `selection`, `onPick`, `onAim`, `pending`, `insets`, `children`, `ref`). The game screen, placing and the tutorial do not care which one they get.
- **The flat board stays** as "vista sencilla": for browsers without WebGL2, when the 3D view fails or is too slow, and for who prefers it in the settings. A lost graphics context recovers or falls back, and the game goes on.
- **What stands on the table stands beside the panels.** `PROPS` in `assets/src3d/hall/models.py` has the places that no plate covers at 1280, 1440 and 1920 px. After a change of the camera or of a plate look at all three.
- **Access stays in HTML.** Targets are real buttons placed over the scene by projecting their points, with the same names, order and keyboard rules as today. The canvas is hidden from screen readers.
- **Draw only when something changes.** A still table uses no processor and no battery. Small living details (water, candle, smoke, sheep) are rare, cheap, and off with reduced motion and in the low level.
- **Three levels**, chosen by measuring the device and changeable in the settings: low, medium, high. Shadows, size of textures, details and the hall depend on it, never what a player can see or do.

| Budget | Low | High |
|---|---|---|
| Triangles in view, whole board full of pieces | 80,000 | 250,000 |
| Draw calls | 60 | 150 |
| Download for the table, code included, compressed | 3 MB | 7 MB |
| Frame while the camera moves | 33 ms on a cheap phone | 16 ms on a laptop with integrated graphics |

Triangles and draw calls count everything of one frame, the shadow pass too: the card draws it as well. Medium has the budget of high, because it draws the same models. The shadow pass leaves out the triangles that lie flat (`shadows.ts`), and a piece that something else stands in for is not drawn. `e2e/look3d.spec.ts` measures the fullest table. While something moves, dice and goods in the air come on top, so leave room for them.

**Five and six players: a debt.** Their island has 30 hexagons in place of 19. At the medium and high levels a frame that draws the shadows again is over the budget of 250,000 triangles, without an expansion too. Shadows are drawn again only when something changes. The other frames of these tables keep the budget, and so does the low level. By itself the game gives a slow device the low level, or the flat board if that is still too slow (`level.ts`). Measured on 31 December 2026:

| Table of six | Still frame | With its shadows drawn again |
|---|---|---|
| 24 cities, no expansion | 190,020 triangles, 45 calls | 305,438, 79 |
| The same with all that Murallas can add | 212,756, 66 | 345,754, 114 |

The second took 9.6 ms at the high level in Chrome on an Apple M2 Pro, at 1440 x 900 with 2 pixels for each. Nobody has measured a laptop with integrated graphics or a phone. `e2e/murallas3d.spec.ts` guards the second table at the medium level: its still frames against the budget, and the others against growing. Most of the shadow pass is the terrain: simpler shapes for the shadows of this island would pay the debt.

**How the table comes.** First the island with its pieces and numbers, then the sea, then the hall, one file after the other. The sea is in the first picture only if it comes within 0.4 s, and the hall always joins later. Until the island is whole a player reads "Preparando la mesa…", and never sees simple shapes in place of the models. Who has to act gets the flat board after 4 seconds, and the 3D table takes its place when their move is over. A file that fails is asked for three times more, with growing pauses. If a part of the island never comes, the flat board stays. Without the sea or the hall a plain sea, a plain frame and plain planks stay.

## Measures

One unit is the side of a hexagon, which is also the distance from its centre to a corner. Hexagons stand on a point. In the browser and in the files: X right, Y up, Z towards the player (Blender: export with "+Y up"). `features/board/geometry.ts` has the places; a point (x, y) there is (x, 0, z) here.

| Thing | Origin | Size |
|---|---|---|
| Terrain tile | centre of the top surface, Y = 0 | hexagon of side 0.97, body down to Y = -0.14, details up to 0.55 |
| Free of details on a tile | | circle of 0.31 in the centre (number), circle of 0.24 around each corner (house), band of 0.13 along each side (road) |
| Place of the robber | (-0.42, 0) from the centre of the tile | circle of 0.17 kept low: no detail above 0.12 there |
| Number token | centre of its bottom | radius 0.27, height 0.06, tilted towards the camera by the code |
| Road | middle of its bottom, along X | 0.83 long, 0.15 wide, 0.09 high: it ends under the houses, and short of the other roads of its corner |
| Settlement | centre of its bottom, front towards +Z | fits 0.40 x 0.34, 0.42 high. A house with its gable to the player |
| City | the same | fits 0.52 x 0.34, 0.56 high. A castle with teeth and without a roof. What is high stands in front, so that it does not cover the number behind it |
| Robber | the same | circle of 0.15, 0.60 high. The code draws a pale edge around him, at least 1.8 px wide, because he is as dark as forest and rock |
| Ship or harbour | centre of the sea hexagon's near half | fits a circle of 0.42, 0.7 high |
| Ship of a player (Mareas) | middle of its waterline, along X, bow to +X | 0.83 long, 0.15 wide, 0.34 high at most |
| Corsair, lighthouse (Mareas) | centre of the sea hexagon, on the water | circle of 0.30; 0.62 and 0.75 high |
| Lair and its ruin (Mareas) | the same | circle of 0.42, 0.70 high |
| Fog (Mareas) | centre of the hexagon, Y = 0 as a terrain tile | hexagon of side 1.00, down to Y = -0.13, 0.35 high |
| Shore (Mareas) | the same | from the hexagon of side 1 to 0.47 outside of it. It only falls as it goes out, so neighbours may overlap |
| Flag (Mareas) | foot of its pole, beside a building | the cloth reaches 0.21 to +X, 0.35 high |
| Wharf | centre of its bottom, front towards +Z | fits 0.52 x 0.40, 0.50 high. A small boathouse with a derrick beside it: neither the lone gable of a settlement nor the teeth of a city |
| Voyager (ship of a player) | centre of its bottom, bow at +X. It stands on the water | fits 0.42 x 0.24, 0.42 high. Up to six on one hexagon. The three holds on its deck: `assets/src3d/voyages/README.md` |
| Cargo | centre of its bottom | crew, crate and bloom fit 0.09 x 0.09, 0.13 high, and take one hold. Settlers fit 0.17 x 0.10, 0.10 high, and take two |
| Crew marker | centre of its bottom | fits 0.12 x 0.12, 0.20 high |
| Raider | centre of its bottom, bow at +X. It stands on the water | fits 0.58 x 0.20, 0.49 high |
| Fever | centre of its bottom, in the place of the robber | circle of 0.26, 0.40 high. Only its smoke is that wide, and it goes to -X, away from the number: to +X it ends at 0.12 |
| Uncharted hexagon, den, grove, village | as a terrain tile | as a terrain tile, with the same free places. Crews wait at a den in the place of the robber. Only `tile_uncharted` may be turned, by sixths of a circle |
| Banner (`banner_1` to `banner_3`) | centre of its bottom | fits 0.40 x 0.34, 0.60 high, and stands on a hexagon at 0.9 or 0.8 of that. Its rank shows in its outline |
| Wall | centre of the city | ring of radius 0.34, 0.19 high, with a gate for each way a road can come |
| Ruin | centre of its bottom | fits 0.52 x 0.34 as the city, 0.36 high |
| Landmark | middle of its foot, which stands at Y = 0.47 on a city and at 0.15 in a ruin, both at Z + 0.055 | fits 0.35 x 0.25, 0.36 high. Its foot is 0.20 x 0.092 up to 0.064, so it goes between the teeth of a city |
| Quarter (`quarter_works`, `_fair`, `_watch`) | centre of its bottom, on the ground. Its block of stone goes 0.10 deeper | fits 0.22 x 0.22, 0.27 high |
| Pennant of the raid | centre of its foot | a foot of radius 0.092; its cloth reaches 0.20 to +X, 0.54 high |
| Raid | centre of its bottom | a foot of radius 0.19; with its wings it fits 0.44 x 0.40, 0.65 high |
| Track of the raid | middle of its bottom, along X | 4.95 x 0.36, 0.08 high. Its place on the rim of the sea is in `assets/src3d/murallas/README.md` |
| Die | centre | side 0.30; on a small screen the code makes it larger, so that it is at least 26 px wide (`readableSide()` in `board3d/dice/`) |

## The pieces of Caravanas y Fronteras

`assets/src3d/caravanas/` builds `caravanas.glb` and `caravanas.low.glb`. Only a game of the expansion loads them. X right, Y up, Z towards the player, as everywhere. "Player" means that the piece has the material `player` and blocks in `outlines.caravanas.json`.

| Node | Player | Origin | Size | Triangles at most, high and low |
|---|---|---|---|---|
| `river` | | middle of the edge, along X, Y = 0 | 1.00 long from corner to corner, 0.26 wide, water at 0.010 | 200, 60 |
| `river_joint` | | the corner. +X along the edge that has **no** river | 120 degrees of a pool of radius 0.15 | 100, 30 |
| `river_mouth` | | the corner on the coast. +X out to sea, away from the river | 240 degrees of the same pool, and 0.40 down the beach | 200, 70 |
| `lake` | | as a terrain tile | as a terrain tile. Land under the robber, water in the middle | 5,000, 1,200 |
| `bridge` | yes | as a road | 0.83 x 0.15, 0.133 high in the middle, 0.10 at its ends | 400, 100 |
| `mill` | | centre of its bottom, beside a building: see below | 0.26 x 0.25, 0.27 high | 900, 225 |
| `caravan` | | centre of its bottom. It goes to +X | 0.50 x 0.18, 0.44 high | 2,000, 500 |
| `fair` | | centre of the tile. A pale one stands where it goes next | keeps the free places of a tile and the robber's, 0.50 high | 2,500, 625 |
| `cargo` | | centre of its bottom, looks at the player. One bundle: two on a hex are the same node twice | circle of 0.145, 0.25 high | 500, 125 |
| `beacon` | yes | the same | circle of 0.12, 0.42 high | 600, 150 |
| `rider` | yes | the same. It rides to +X | circle of 0.14, but only 0.10 wide across X, 0.42 high | 1,200, 300 |
| `workshop_1` to `workshop_6` | | the corner, front towards +Z | fits 0.52 x 0.34, 0.55 high | 1,800, 450 |
| `wagon` | yes | centre of its bottom. It goes to +X | 0.29 x 0.17, 0.15 high | 900, 225 |
| `wagon_load` | | centre of the bottom of the crate | 0.09 x 0.09, 0.09 high | 150, 40 |
| `paving` | | **the origin of the road under it** | on the deck of a road, up to Y = 0.10 | 150, 40 |
| `settler_settlement`, `settler_road` | only blocks for the lines | as `settlement` and `road` | the same | 1,000 and 200, 250 and 50 |

The workshops are 1 potter, 2 weaver, 3 bookbinder, 4 cooper, 5 glazier, 6 smith.

**Where the code puts them.** `features/expansions/caravanas/places3d.ts`. Places are (x, z) from the corner, or from the centre of the tile.

| Piece | Place |
|---|---|
| River | `river` on each river edge. At each river corner inside the island a `river_joint` for each edge without river: one at a bend, two at the spring. At the end on the coast one `river_mouth` and no joint |
| Mill | X = -0.36 beside a settlement and -0.42 beside a city, or the same with plus X where the sea is on the left: on the right side comes the robber of the next tile. Z = -0.05 at a corner whose edges leave to the front left and front right, and 0.10 at one whose edges leave to the back. It never turns |
| Caravan | (0, 0) on an empty corner, (0, 0.28) in front of a building. Where a road passes under it Y is 0.088 |
| Wagon beside a building or a workshop | Where edges leave to the front left and front right: (0.44, 0.10) or (-0.44, 0.10). Where one edge leaves to the front: (0, 0.29) on that edge, or two side by side at (0.10, 0.33) and (-0.10, 0.33), turned by 90 degrees. On a road Y is 0.088. There the land hides it least. Up to six meet: the other places are `SLOTS` in `places3d.ts`, and those on land come first |
| Load | in the wagon, Y = 0.068, at X = -0.024 for one, and at X = -0.070 and 0.022 for two |
| Wagon on an empty corner | (0, 0) |
| Rider | the middle of the edge, 0.13 to the side that looks at the player, turned as the edge. On an edge without a road (0, 0) |
| Cargo and beacon on a tile | cargo (-0.25, 0.55) and (0.02, 0.62), beacon (0.38, 0.52): the ground is lowest there on all twelve tiles. On the far tiles a beacon nearer to the middle touches the number |

The cargo, the mill and the caravan have the pale edge that the code draws around the robber (`Rimmed.tsx`): without it they are lost on a crowded land.

**By night** lanterns, embers, windows and the glass of `workshop_5` burn: the material `caravanas` has an emissive picture with strength 0, as that of `pieces`, and `models.ts` gives both the same `emissiveIntensity` (`SHINING`).

## Where the code puts the things of Voyages

`frontend/src/features/expansions/voyages/Scene3D.tsx`. Places are (x, z) from the centre of the hexagon.

| Thing | Place |
|---|---|
| Uncharted hexagon | turned by its number, in sixths: never by what lies there |
| Ships and raiders | `afloat.ts`, on the water at Y = -0.10. Each has room of its own, up to six ships and a raider on one hexagon, where four ships or more are smaller. The raider lies behind, with the pale edge of the robber |
| Crews at a den | around (-0.45, 0), two places. The garrison has the colour of its holder, and is dark while it is of nobody. A pale ring is room for one more |
| Fever | (-0.42, 0) on the land that is sick, as the robber, never turned. The land lies in the shade too (`isDim`) |
| Signs | square plaques on the middle of a village (what it wants) and of a grove (its blooms), which lean as the numbers do. A den has its number as every land |

With up to 40 hexagons that are not water, all trees and all wheat would cost some 300,000 triangles. So forests have the plain shape of the low level on every level, and on the large map the fields and the mountains too: `land` in `Scene3D.tsx`.

## Files

- The island of 5 and 6 players has its own water, shore and rim: `sea_large`, `coast_large` and `frame_large` in `sea_large.glb`, built by `assets/src3d/sea_large/build.py` with the scripts of `sea`. Only those games load it. The flat board has `board/page-large`.
- The expansion Mareas has two families of its own, which only its games load: `mareas` (its pieces, the tile of the fair, fog, and a shore for each land hexagon) and `mareas_sea` (water and rim of its two boards, built with the scripts of `sea`). Places, offsets and scale factors for the code: `assets/src3d/mareas/README.md`.
- The expansion `voyages` has three families, which only its games load: `voyages` (pieces, cargo, raider, fever, sites and villages), `voyages_sea` (water and rim of its two boards) and `voyages_shore` (the shore of a land hexagon). It has no harbours, so its games do not load `sea`.
- So has `caravanas`, in `caravanas.glb`: its nodes are in the table above.
- And `murallas`, in `murallas.glb`: banners, wall, quarters, ruin, landmarks, the raid with its track and its pennant. Where each one stands: `assets/src3d/murallas/README.md`. The lines around banners and ruins come from `outlines-murallas.json`.
- Models are Blender scripts, one folder for each family: `assets/src3d/<family>/build.py`. Running it writes the same file every time. Shared materials, colours, light, export and preview are in `assets/src3d/common/`.
- They export `frontend/public/assets3d/<family>.glb` with these node names: `terrain_forest`, `terrain_hills`, `terrain_pasture`, `terrain_fields`, `terrain_mountains`, `terrain_desert`, `terrain_fair`, each with variants `_a` and `_b`, and `_low` for the low level; `road`, `settlement`, `city`, `robber`, `token`, `die`, `port_<resource>`, `port_any`, `sea`, `frame_<n>`, `table`, `hall`; for Mareas `ship`, `corsair`, `fog`, `lighthouse`, `lighthouse_flame`, `lair`, `lair_ruin`, `flag`, `shore`, `sea_mareas_<size>`, `frame_mareas_<size>`; and of the voyages `wharf`, `voyager`, `crew_marker`, `cargo_settlers`, `cargo_crew`, `cargo_crate`, `cargo_bloom`, `raider`, `fever`, `tile_uncharted`, `tile_den`, `tile_grove`, `tile_village_<people>`, `shore_voyages`, `sea_voyages_<size>`, `frame_voyages_<size>`, each also with `_low`.
- One material for each family with one atlas: base colour, normal, and roughness with metal and occlusion in one picture. 2048 px at most, 1024 for the low level. Light is not painted into the base colour, only soft occlusion.
- The colour of a player is a second material called `player`, white in the file. The code sets colour and pattern. Road, settlement, city, wharf, voyager and crew marker are of nothing else: windows, planks and stones are relief and shade, never another colour. `PLAYER` in `frontend/src/features/board3d/palette.ts` is the one place for the four colours, and a piece takes only its brightness from the light (`player.light.glsl`), so that candles do not turn orange brown.
- The code draws a dark line and a pale one around the pieces of a player (`outline.ts`), at least 2.4 px together. That is what parts red from clay and orange from wheat for who does not tell them apart by colour.
- Triangles at most: terrain tile 5,000 (low 1,200), road 200, settlement 1,000, city 2,200, robber 1,500, token 300, die 400, port 2,500, table and hall 20,000 together; wharf 600 (low 260), voyager 700 (low 280), crew marker 400 (low 180), each cargo 250 (low 180), raider 1,000 (low 550), fever 400 (low 180), site or village 5,000 (low 1,200), uncharted hexagon 1,000 (low 300), because it can cover half of a table. Mareas: ship 700 (low 250), corsair and lighthouse 1,500, lair 2,500, fog and shore 600 (low 200), flag 200.
- Drawings for cards, icons and panels are pictures: `assets/src3d/<family>/`, rendered or painted by script, written to `frontend/public/assets3d/art/` as WebP in one and two sizes.
- `assets/pack3d --check` proves names, sizes and budgets without opening Blender. It adds up the download of each kind of table: `tables` in `assets/src3d/common/contract.json` says which families a game never loads. The tables of Caravanas y Fronteras keep the limit of the low level, which is for phones and slow lines, and have one of their own for the high level: its pieces come on top of a whole table.

## Sound

The table sounds like what it is made of: dice of bone on oak, wood that is set down, paper, a pouch of silver, stone. All sounds are our own, made by `assets/sound/` (the same rules as for the art: a source, a build, a check). They follow the movements and are cut with them. Effects are on at a moderate volume; the fire and the sea of the hall wait until somebody asks. Nothing is told by sound alone, and no sound tells what the player may not know.

## Proof

A family is done when its preview sheet shows it from the game's camera at 360 and 1440 px by day and by night, next to its neighbours, and the one who made it has LOOKED at the picture, said what is weakest, and improved it at least twice. Ask: would a stranger take this for a finished commercial game? If not, it is not done.

Blender and other heavy renders run through `tools/slot --light` with two threads (`-t 2`); a preview takes seconds with few samples. Final renders are the exception, not the way to look at a model.
