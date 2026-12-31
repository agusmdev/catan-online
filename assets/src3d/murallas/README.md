# Murallas y Estandartes: companies, walls, ruins, landmarks, the raid

The pieces of the expansion whose rules are in [contracts/murallas.md](../../../contracts/murallas.md). `assets/pack3d murallas` builds them into `murallas.glb` and `murallas.low.glb`. Only the games of the expansion load these files: their names match none of `STAGES` in `features/board3d/models.ts`, so the base game never asks for them until the code of the expansion does. Every shape is our own. No file from anybody else is used.

| Node | What it is | How one tells it |
|---|---|---|
| `banner_1`, `banner_2`, `banner_3` | A company on guard, rank 1 to 3 | One staff with a pennant to the right, a wide cloth on two staves, a high cloth over two pennants |
| `banner_1_resting`, `banner_2_resting`, `banner_3_resting` | The same at rest | The cloth is furled: one staff leans, two cross, three meet |
| `wall` | A ring with six gates and six towers around a city | Pale stone, lower than a third of the city |
| `ruin` | The city after the sack | Half as high as a city: a hollow fang, a low floor, a heap with the fallen shield |
| `landmark_works`, `landmark_fair`, `landmark_watch` | Torre del Reloj, Lonja Mayor, Ciudadela | Slender with a dial and a crane, broad with a striped roof, round with teeth and a fire |
| `raid` | The Company of the Raven | A black cloth, and a raven with spread wings on top |
| `raid_track` | The camp, five days and the gate | |
| `event_die` | The third die | Dark wood with an enamel disc on each face |

Each has a `_low`. Banners and ruin are wholly of the material `player`. Everything else is of `murallas`, and nobody's colour is on it.

## Where they stand

X right, Y up, Z to the player, in units of the board. Nothing is turned but the track and the die.

| Node | Place |
|---|---|
| `banner_*`, `wall`, `ruin` | The corner, Y = 0, as a settlement |
| `landmark_*` on a city, walled or not | The corner + (0, **0.47**, 0.055): on the keep, between its teeth |
| `landmark_*` in a ruin | The corner + (0, **0.15**, 0.055): on the floor of the broken keep |
| `raid_track` | (**-4.183**, 0.045, **-2.415**), `rotation.y` = -120°: on the left far side of the rim |
| `raid` on day *d*, from 0 to 6 | (-4.183 - 0.36 (*d* - 3), 0.115, -2.415 + 0.6235 (*d* - 3)), not turned |
| The same two on the island of 5 and 6 players | (**-5.482**, 0.045, **-3.165**) in place of (-4.183, 0.045, -2.415) |

- **The wall** fits around a city and nothing else. Its six gates look the six ways in which a road can come. A road of the board runs through the gate, so it needs no change.
- **A landmark** has a foot of 0.20 x 0.092, and nothing wider than that below 0.064. So it cuts neither the teeth of a city, nor the wall, nor what is left of a ruin.
- **The track** has day 0 (a tent) at the far end and day 6 (a gate) at the near one. On day *d* the raid stands on the disc with *d* studs. The rules attack on day 6, so there it stands only while the attack is shown.

### Why the track lies there

It is the side of the rim that stays free at 360 x 640, 390 x 844, 820 x 1180, 1280 x 720, 1440 x 900 and 1920 x 1080 px with four players. The near sides lie under the hand and the plates. The far side goes under the plate of the player across the table at 1280 and 1920 px. The right far side is as free, but harbours hide more of it. Two things to know:

- A sail can cover the foot of the marker on days 3 and 4. The raven looks over it.
- With 6 players at 360 px the round button at the top left covers day 3. The screen has to say the day in words too, as it must for a screen reader.

## The event die

Side 0.30, its middle at the origin, like `die`. The value *v* of a face is its place in the list, and its side is `FACES[v]` in `features/board3d/dice/roll.ts`, so `rollDice` can throw it as it is. These turns (Euler XYZ, degrees) bring a face up with its sign upright:

| Value | Face | Side | `rotation` | Sign and enamel |
|---|---|---|---|---|
| 1 | `march` | +Y | (0, 0, 0) | One black raven on ivory |
| 2 | `forced_march` | +Z | (-90, 0, 0) | Two pale ravens on red |
| 3 | `muster` | +X | (0, 0, 90) | A banner on ivory |
| 4 | `works` | -X | (0, 0, -90) | A trowel on blue |
| 5 | `fair` | -Z | (90, 0, 0) | An awning on ochre |
| 6 | `watch` | -Y | (180, 0, 0) | A horn on slate |

## The colour and the lines of a player

As for the pieces ([../pieces/README.md](../pieces/README.md)): multiply the material `player` by the colour, and put the mark of the player on `uv1`, in units. One mark every 0.15 along u lands on the middle of each cloth, along the furled ones, and on the fallen shield of the ruin. Everything else has v = 1, far from every mark.

The build writes the blocks for the outline to `frontend/src/features/board3d/outlines-murallas.json`, in the form of `outlines.json`, which the build of `pieces` writes alone. A cloth leans back, so it is a pile of level blocks. Wall, landmarks, raid, track and die have no line.

By night the windows of the hall, the beacon and the torches burn: the material `murallas` has the emissive picture that `pieces` has, with strength 0 in the file. Set `emissiveIntensity` to **0.7** by night, less than the 1.5 of the lantern: these flames are pale already, and at 1.5 they turn pink.

## Files

| File | What it is |
|---|---|
| `banners.py`, `walls.py`, `landmarks.py`, `raid.py` | The models, made with `../pieces/kit.py` |
| `glyphs.py` | The signs of the die, the cloth and the track. `../icons/murallas.py` paints with them too |
| `build.py` | Puts it together. `-- murallas --dry` through `../common/run.py` prints triangles and sizes in seconds, without a bake |
| `proof.ts` | `tools/slot --light bun assets/src3d/murallas/proof.ts`: every piece beside a settlement and a city, with the lines of the game, at the scale of a phone and of a laptop, the die, the track in its place |

**What it costs.** Measured on 31 December 2026 on `/dev/tablero3d?position=late`, the fullest table of 4 players, shadows included. The last column is what 16 banners of rank 3, 16 walled cities and everything else of this family add at most, by counting, if each node is drawn as instances: one call for it, one for the lines of banners and ruin, one for its shadow.

| Level | Base game | With this family, at most | Limit |
|---|---|---|---|
| Low, no shadows | 43,165 triangles, 36 calls | 58,300, 57 | 80,000, 60 |
| Medium and high | 215,037 triangles, 76 calls | 248,500, 111 | 250,000, 150 |

There is hardly any room left. A banner or a wall of more triangles breaks the budget 16 times, and so does code that draws them one by one.

**Change a piece.** Keep each carved part within 0.009 of the game mesh (`REACH` in `../pieces/carve.py`). The camera of a phone looks down at 64°, so what stands upright shows less than half of its height: that is why every staff leans back by 24°. Look at `phone-day.png` first.
