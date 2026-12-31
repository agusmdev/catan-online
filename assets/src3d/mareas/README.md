# Mareas: ships, islands and fog

Two families, both only for games of the expansion ([contracts/mareas.md](../../../contracts/mareas.md)).

| Command | Writes to `frontend/public/assets3d/` |
|---|---|
| `assets/pack3d mareas` | `mareas.glb`, `mareas.low.glb`: pieces, tiles, fog, shore |
| `assets/pack3d mareas_sea` | `mareas_sea.glb`, `mareas_sea.low.glb`: water and rim of the two boards |
| `assets/pack3d --look mareas mareas_sea [--large] [--low]` | Pictures of a whole archipelago in `/tmp/comarca-look/`. `--views near,sea` takes only those |

| File | What is in it |
|---|---|
| `ships.py` | The ship of a player, the corsair, and the corsair's sign: two horns around a narrow eye |
| `places.py` | Lighthouse and flame, lair and ruin, flag |
| `fair.py` | The two tiles of the fair |
| `water.py` | Shore and fog |
| `kit.py` | Shapes and paints that they share: hull, sail, crag, surf |
| `../sea/coast.py` | `open_sea()` and `frame()` of `mareas_sea`: `../mareas_sea/build.py` only calls them |

`archipelago()` in [`../common/look/page.js`](../common/look/page.js) uses every number below on a real board. Copy from there.

## Load them only in Mareas

`mareas.glb` holds `terrain_fair_a`, and `STAGES[0]` in `board3d/models.ts` takes every file with a `terrain_` for a part of the island. Without a change **every** game would download it. `filesFor` must leave out the files with `ship` or `sea_mareas_small` when the game has no Mareas, as it does with `sea_large`. A game of Mareas needs both files and `sea` (for the harbours), and not `sea_large`.

## Nodes and places

Each node also exists as `_low`, except the two seas. The `_low` ones are only in the `.low.glb` files. X right, Y up, Z to the player. The water is at Y = **-0.10**.

| Node | Origin | Put it at Y | Turn | Size |
|---|---|---|---|---|
| `ship` | middle of the waterline, bow to +X | **-0.10** on an edge with sea on both sides, **-0.035** on a coast (it lies on the beach) | along the edge, **always more than -90 and at most +90 degrees** (below) | 0.73 long, 0.15 wide, 0.34 high |
| `corsair` | centre of a sea hex | -0.10 | 0: its sail looks to the player | circle of 0.30, 0.60 high |
| `corsair` beside a lighthouse, the lair or a harbour | 0.60 from the centre towards a corner: right and near, or the one farthest from the harbour | -0.10 | 0 | touches neither that nor the ships on the edges |
| `lighthouse` | centre of a sea hex | -0.10 | 0 | circle of 0.30, 0.58 high |
| `lighthouse_flame` | the same as its lighthouse | -0.10 | 0 | up to 0.72 high |
| `lair`, `lair_ruin` | 0.12 from the centre of a sea hex, to the left and away from the player | -0.10 | 0 | circle of 0.42; 0.69 and 0.34 high |
| `flag` | foot of its pole | 0 | 0: the cloth flies to +X | 0.20 wide, 0.34 high |
| `terrain_fair_a`, `terrain_fair_b` | as every terrain | 0 | 0 | as every terrain |
| `fog` | centre of its hex | 0 | any multiple of 60 degrees: `(hex % 6) * 60` hides that all are one model | hexagon of side 1.00, 0.33 high, foot at -0.13 |
| `shore` | centre of its **land** hex | 0 | the same | reaches 0.47 from the hexagon |
| `sea_mareas_small`, `sea_mareas_large` | middle of the board | 0 | 0 | to the rim |
| `frame_mareas_small`, `frame_mareas_large` | middle of the board | 0 | 0 | see below |

**The ship** has its sail on a slant, so that players see its colour from above. An edge looks the same after half a turn, but the ship does not: outside of -90 to +90 degrees the sail turns its thin side to the player. `turn` of `edgeSpots` in `world.ts` may be any angle, so bring it into that range: `turn > Math.PI / 2 ? turn - Math.PI : turn <= -Math.PI / 2 ? turn + Math.PI : turn`.

**The flag** stands beside its building at x = **+0.23** from the corner (+0.30 for a city). At a corner whose straight edge goes away from the player z = **-0.06**, at one whose straight edge comes to the player z = **+0.06**. So it is on no road.

**The shore needs no offset.** Its height is only a matter of how far a point is from its hexagon, and it always falls: 0 → -0.02, 0.17 → -0.052, 0.255 → -0.088 (the waterline), 0.47 → -0.0965. Where shores of neighbours overlap, the nearer hexagon is the higher one, so they cross in a clean line. The painted foam is the same from both ends of a side inwards and meets on that line. `assets/pack3d --check` proves the fall. Never scale a shore, never lift one more than another, and keep all at Y = 0. Put one under each land hex, also in the middle of an island: it fills the grooves between the tiles. None under fog, sea, lair or lighthouse.

**Fog** covers all of its hex. No piece, number or shore may be under it.

## Colours and light

- `ship`, `lighthouse` and `flag` have parts with the material `player`. The mark of the player (`uv1`) lies on the sail and on the cloth, and nowhere else.
- **A dark lighthouse:** paint its `player` part `#8b8478` (stone) with no mark, and leave out `lighthouse_flame`.
- **A lit one:** the colour of who lit it, and the flame. Clone the material of the flame and set `emissive` to white, `emissiveMap` to its `map` and `emissiveIntensity` to 0.7 by day and 1.1 by night. It throws no shadow.
- The corsair is dark, like the robber. The pale rim that the code draws around the robber helps here too.

## The two boards

Both rims are hexagons with six equal angles, but the near and the far side are nearer than the four slanted ones.

| | `small` (3 and 4 players) | `large` (5 and 6) |
|---|---|---|
| Inner face of the rim from the middle: near and far side / slanted sides | 6.16 / 6.91 | 6.16 / 8.41 |
| Its corners at the left and right end, x | 7.98 | 9.71 |
| Outermost points: x / z | 8.48 / 6.59 | 10.21 / 6.59 |
| **Factor against the island of 3 and 4** | **1.48** | **1.80** |

For `Room.tsx`:

- **Table and walls stay at scale 1.** The table is 32 wide and 21 deep: both rims lie on it.
- **The lamps need the factor.** The light of a spot covers only the island of 3 and 4 and fades to its edge, so the ends of these boards would be dark, most of all by night. For each `spot` multiply `position`, `shadow.near` and `shadow.far` by the factor. Angle and strength stay (`decay` is 0).
- **The things on the table must make room.** The rim would run through them. Add to x and z of each:

| Node | `small` | `large` |
|---|---|---|
| `candle`, `flame` and the point light `flame` | +1.2, -0.4 | +3.0, -0.6 |
| `coins` | +0.5, +0.2 | +2.0, +0.6 |
| `map` | -0.7, -0.2 | -2.4, -0.4 |
| `nuts` | -3.0, 0 | -4.8, 0 |
| `tankard` | 0 | +1.7, 0 |
| `dicecup` | +0.9, 0 | +2.7, 0 |

- **The plain sea** that stands in until the file comes is a regular hexagon (`SEA_SIDE * scale`). Here it needs the corners of the table above.
- The moving waves of `Water` work as they are: they take their UVs from the place.
