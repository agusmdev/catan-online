# The voyages: ships, sites and villages of "Aguas sin nombre"

`assets/pack3d voyages --look` builds them. The measures are in [docs/ART3D.md](../../../docs/ART3D.md), and what each thing is in [contracts/voyages.md](../../../contracts/voyages.md).

| File | What it is |
|---|---|
| `pieces.py` | What is moved: `wharf`, `voyager`, `crew_marker`, the four `cargo_*`, `raider` and `fever` |
| `homes.py` | What stands on the tiles: homes, crafts, rocks, flowers |
| `tiles.py` | Where it stands |
| `grounds.py` | The painted ground, and the shape of the waters |
| `shapes.py`, `brushes.py` | Hulls, roofs, cloth and flat water; the paints |
| `build.py` | Puts it together. The carving tools, trees and stones are those of `../terrain_a` |

Everything is original and made by these scripts. No file of others is used.

## The holds of a ship

`voyager` has its bow at +X. Its deck has three holds in a row, and each thing of the cargo stands with its origin at one of them. Places are those of the file and of the game: X right, Y up, Z towards the player.

| Hold | Place | |
|---|---|---|
| 1 | (0.030, 0.066, 0.018) | next to the bow |
| 2 | (-0.055, 0.066, 0.018) | amidships |
| 3 | (-0.140, 0.066, 0.018) | at the stern |

`cargo_settlers` takes two holds and stands in the middle between them: x = -0.0125 for 1 and 2, or -0.0975 for 2 and 3. Fill them from 1 to 3. The sail hangs over the deck and leaves the cargo free as long as the ship points to the right or to the left, up to about 35 degrees off.

## The colour of a player

`wharf`, `voyager` and `crew_marker` are wholly of the material `player`, as road and settlement are. The second UV map is for the mark, in units: on both slopes of the roof of the boathouse and on both sides of the sail, with (0, 0) near the middle. Everything else has v = 1, far from every mark. The outline of the game goes around plain blocks, not around the mesh: `m.solid(front, near, far)` in `pieces.py` adds one, and the build writes all of them to `frontend/src/features/board3d/outlines.voyages.json`. A part that sticks out of every block has no line there.

## The four peoples

They are invented, and nothing here points to a real culture. Each has one building, one craft and one colour that nobody else has, so that a player tells them apart from far away:

| Tile | Building | Craft | Colour |
|---|---|---|---|
| `tile_village_nerevi` | Round roofs on posts over the channels | Poles with streamers, a wheel in the current, skiffs | Teal on pale sand |
| `tile_village_oskani` | A long hall with a woven roof | A loom as high as a house, a store in order, vats of dye | Red cloth on warm earth |
| `tile_village_veluma` | Round houses with a garden for a roof | Three terraces, a runnel, bees | Bright green with orange fruit |
| `tile_village_tirrun` | Slender towers with a room of light | A spyglass, plain cloths as signals | Saffron on heather |

## Rules that are easy to break

- `fever` stands in the low place of a terrain tile. Its smoke arches to the left and comes down again. Smoke that stays up over the bowl looks like a tree in bloom from far away.
- Tiles have the free places of every terrain tile. The low place at (-0.42, 0) is where the crews wait at a den.
- `tile_uncharted` can cover half of a table. Keep it light, and let it look well turned by any sixth of a circle, so that the code can turn it.
- The water on a tile is flat, 0.007 or 0.008 above the ground, and runs to the edge of the tile. `CHANNELS` in `grounds.py` is the one list for the water and for the banks painted along it.
- `--look voyages` shows a table of its own (`VOYAGES` in `../common/look/page.js`), without the water, the shore and the rim. See those on `/dev/tablero3d?position=voyagesLarge`.

## The two boards

| Family | What it is |
|---|---|
| `voyages_sea` | `sea_voyages_small`, `sea_voyages_large` and their rims `frame_voyages_small`, `frame_voyages_large`: `open_sea()` and `frame()` of [`../sea/coast.py`](../sea/coast.py), as those of Mareas |
| `voyages_shore` | `shore_voyages`: the `shore` of [`../mareas/water.py`](../mareas/README.md), in a file of its own. One lies under each hexagon that is neither sea nor uncharted, at Y = 0. It needs no offset where two meet |

Any hexagon may turn out to be land, so the water is deep everywhere and the shallows come with each shore. The table and the walls stay as they are. `frontend/src/features/expansions/voyages/stage.ts` has the rest of these numbers:

| | small: rows of 6 to 9 to 6 | large: rows of 8 to 11 to 8 |
|---|---|---|
| Inner face of the rim from the middle: near and far side / slanted sides | 6.16 / 7.66 | 6.16 / 9.16 |
| Its corners at the left and right end, x | 8.85 | 10.58 |
| Lamps, against the island of 3 and 4 | 1.63 | 1.93 |
