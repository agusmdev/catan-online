# Murallas y Estandartes: companies, walls, quarters, ruins, landmarks, the raid

The pieces of the expansion whose rules are in [contracts/murallas.md](../../../contracts/murallas.md). `assets/pack3d murallas` builds them into `murallas.glb` and `murallas.low.glb`. Only the games of the expansion load these files: `Layer3D` of the expansion names them, and the scene is `features/expansions/murallas/Scene3D.tsx`. Every shape is our own. No file from anybody else is used.

| Node | What it is | How one tells it |
|---|---|---|
| `banner_1`, `banner_2`, `banner_3` | A company, rank 1 to 3 | One staff with a pennant to the right, a wide cloth on two staves, a high cloth over two pennants |
| `wall` | A ring with six gates and six towers around a city | Pale stone, lower than a third of the city |
| `ruin` | The city after the sack | Half as high as a city: a hollow fang, a low floor, a heap with the fallen shield |
| `landmark_works`, `landmark_fair`, `landmark_watch` | Torre del Reloj, Lonja Mayor, Ciudadela | Slender with a dial and a crane, broad with a striped roof, round with teeth and a fire |
| `quarter_works`, `quarter_fair`, `quarter_watch` | What a city has opened | A round red kiln, a wide striped awning, a dark roof that stands on its corner |
| `raid` | The Company of the Raven | A black cloth, and a raven with spread wings on top |
| `raid_track` | The camp, five days and the gate | |
| `raid_pennant` | It names a city | A black swallowtail with a red hem |

Each has a `_low`. Banners and ruin are wholly of the material `player`. Everything else is of `murallas`, and nobody's colour is on it.

## Where they stand

X right, Y up, Z to the player, in units of the board. Nothing is turned but the track. The code is `features/expansions/murallas/places3d.ts`.

| Node | Place |
|---|---|
| `wall`, `ruin` | The corner, Y = 0, as a settlement |
| `banner_*` with up to 4 players | From the middle of the hexagon (±0.47, ±0.32), at 0.9 of its size. Seats 0 and 1 are the far ones, left and right |
| `banner_*` with 5 and 6 | (±0.48, -0.38, 0 or 0.38), at 0.8 of its size |
| `quarter_*`, where one land lies before the city | From the corner (-0.218, 0.3625), (0, 0.41), (0.218, 0.3625) |
| `quarter_*`, where a road leaves to the front | From the corner (-0.205, 0.65), (-0.205, 0.37), (0.205, 0.37) |
| `raid_pennant` | The far end of the upright edge of the named city, where nobody can build. On the coast without that edge, in the water |
| `landmark_*` on a city, walled or not | The corner + (0, **0.47**, 0.055): on the keep, between its teeth |
| `landmark_*` in a ruin | The corner + (0, **0.15**, 0.055): on the floor of the broken keep |
| `raid_track` | (**-4.183**, 0.045, **-2.415**), `rotation.y` = -120°: on the left far side of the rim |
| `raid` on day *d*, from 0 to 6 | (-4.183 - 0.36 (*d* - 3), 0.115, -2.415 + 0.6235 (*d* - 3)), not turned |
| The same two on the island of 5 and 6 players | (**-5.482**, 0.045, **-3.165**) in place of (-4.183, 0.045, -2.415) |

- **Banners and quarters stand on land that has trees, rocks and animals.** `clearings` of `Scene3D` lists all those places. What stands apart on one that is taken makes way (`features/board3d/clearing.ts`). Terraces, wheat and mountains stay, and the piece stands on them, a banner at Y = 0.30 at most. A land with a taken place does not sway when it gives.
- **A quarter goes 0.10 into the ground**, for slopes. On the coast that block of stone stands in the water. Its place is fixed for each corner, away from harbours.
- **Closed quarters and landmarks** of a ruin are the same models with `shade` 0.3: no light and no more calls.
- **The wall** fits around a city and nothing else. Its six gates look the six ways in which a road can come. A road of the board runs through the gate, so it needs no change.
- **A landmark** has a foot of 0.20 x 0.092, and nothing wider than that below 0.064. So it cuts neither the teeth of a city, nor the wall, nor what is left of a ruin.
- **The track** has day 0 (a tent) at the far end and day 6 (a gate) at the near one. On day *d* the raid stands on the disc with *d* studs. The rules attack on day 6, so there it stands only while the attack is shown: `movements3d.ts` compares two states of the game and moves what changed.

### Why the track lies there

It is the side of the rim that stays free at 360 x 640, 390 x 844, 820 x 1180, 1280 x 720, 1440 x 900 and 1920 x 1080 px with four players. The near sides lie under the hand and the plates. The far side goes under the plate of the player across the table at 1280 and 1920 px. The right far side is as free, but harbours hide more of it. Two things to know:

- A sail can cover the foot of the marker on days 3 and 4. The raven looks over it.
- With 6 players at 360 px the round button at the top left covers day 3. The screen has to say the day in words too, as it must for a screen reader.

## The colour and the lines of a player

As for the pieces ([../pieces/README.md](../pieces/README.md)): multiply the material `player` by the colour, and put the mark of the player on `uv1`, in units. One mark every 0.15 along u lands on the middle of each cloth and on the fallen shield of the ruin. Everything else has v = 1, far from every mark.

The build writes the blocks for the outline to `frontend/src/features/board3d/outlines-murallas.json`, in the form of `outlines.json`, which the build of `pieces` writes alone. A cloth leans back, so it is a pile of level blocks. Wall, landmarks, quarters, raid and track have no line.

By night the windows of the hall, the beacon and the torches burn: the material `murallas` has the emissive picture that `pieces` has, with strength 0 in the file. `SHINING` in `features/board3d/models.ts` sets `emissiveIntensity` to **0.7** by night, less than the 1.5 of the lantern: these flames are pale already, and at 1.5 they turn pink.

## Files

| File | What it is |
|---|---|
| `banners.py`, `walls.py`, `quarters.py`, `landmarks.py`, `raid.py` | The models, made with `../pieces/kit.py` |
| `glyphs.py` | The signs of the cloths and the track. `../icons/murallas.py` paints with them too |
| `build.py` | Puts it together. `-- murallas --dry` through `../common/run.py` prints triangles and sizes in seconds, without a bake |
| `proof.ts` | `tools/slot --light bun assets/src3d/murallas/proof.ts`: every piece beside a settlement and a city, with the lines of the game, at the scale of a phone and of a laptop, the track in its place |

**What it costs.** Measured on 31 December 2026 on `/dev/tablero3d?position=walls_full` and `walls_full_large`, shadows included. There every player has 12 points, nearly all in walled cities with their quarters, all roads and all banners (`features/expansions/murallas/dev/tables.ts`). `plain=true` gives the first number.

| Table | Level | Without this family | With it | Limit |
|---|---|---|---|---|
| 4 players | Low, no shadows | 47,059 triangles, 36 calls | 56,511 triangles, 57 calls | 80,000, 60 |
| 4 players | Medium and high | 220,097, 76 | 247,415, 111 | 250,000, 150 |
| 6 players | Low, no shadows | 65,653, 37 | 79,351, 58 | 80,000, 60 |
| 6 players | Medium and high | 305,246, 78 | 345,562, 113 | 250,000, 150 |

The land of the island of 5 and 6 alone breaks the last limit, with every expansion and without one. There is hardly any room left elsewhere. A banner, a wall or a quarter of more triangles breaks the budget up to 69 times, and so does code that draws them one by one. The low level has two or three calls left: the wave of an attack fits, but a banner on trial with its gold marks takes six while it is there, over the limit on a table as full as this one.

**Change a piece.** Keep each carved part within 0.009 of the game mesh (`REACH` in `../pieces/carve.py`). The camera of a phone looks down at 64°, so what stands upright shows less than half of its height: that is why every staff leans back by 24°. Look at `phone-day.png` first.
