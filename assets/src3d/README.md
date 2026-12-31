# The 3D line

One folder for each family of models, one script, one command. [`docs/ART3D.md`](../../docs/ART3D.md) says what to make; this page says how.

```bash
assets/pack3d sample --draft --look    # while you work: half the pixels, and pictures
assets/pack3d sample --look            # finished: writes the game's files, and pictures
assets/pack3d --check                  # proves the contract, without Blender
```

`--look` writes to `/tmp/comarca-look/`: `<family>-sheet.png`, and next to it each picture at its full size. **Open the sheet and the 360 px pictures, say what is weakest, and improve it, at least twice.** Commit `assets/src3d/<family>/` and both `.glb` files together.

Build and pictures share one turn of `tools/slot --light`, so give both in one command. On two threads an atlas of 1024 px bakes in about 6 s and one of 2048 px in about 28 s, and the pictures take 25 to 60 s on a busy machine. The wait for the turn can take minutes. `--only terrain_forest_a` builds one node, always as a draft. `--look` alone takes pictures of what is there, and `--low` shows the low level.

**Which picture to trust.** `--look` is three.js in a software browser, with the files, the light and the camera of the game: judge by it. `--cycles` adds a soft render of the same baked model, `<family>-cycles.png`. Use it only to tell whether a fault is in the model or in the shadows of the browser.

## A complete example

[`sample/build.py`](sample/build.py) is a barrel with a gold hoop. This is the smallest useful script, a hut with a painted roof:

```python
from common import *


@once                                       # built and baked once, however many stand around
def bush():
    return blob(0.03, leaves(), seed=2)


def hut(low=False):
    rng = random.Random(7)                  # always a fixed seed
    walls = box(0.2, 0.18, 0.14, plaster(), cuts=2)
    jitter(walls, 0.003, 1)                 # cut by hand
    for x in (-0.1, 0.1):
        for y in (-0.09, 0.09):
            move(box(0.022, 0.022, 0.15, wood("oak_dark")), x, y, turn=rng.uniform(-4, 4))
    gable = [(-0.12, 0), (0.12, 0), (0, 0.11)]
    move(prism(gable, 0.22, player()), y=0.11, z=0.14, tilt=(90, 0))   # the player's colour
    if not low:
        for x, y in ((-0.1, -0.11), (0.11, -0.1), (0.1, 0.11)):
            tint(move(bush(), x, y, 0.03, turn=rng.uniform(0, 360)), rng.uniform(0.8, 1))


family("huts", {"settlement": hut, "settlement_low": partial(hut, low=True)}, size=1024)
```

Everything that a model function creates belongs to that model. `family()` does the rest: it finds a place for every part in one atlas, bakes, joins each model to one mesh and exports. Call it once, at the end. Faces that nobody can see (inside a wall, under a piece) are left out by themselves, so boxes may run into each other.

## Axes

You model as Blender has it: **X right, Y away from the player, Z up**. The front of a piece looks to **-Y**. The export turns it into Y up and Z towards the player. A point (x, z) of the contract is (x, -z) here, so the robber's place is still (-0.42, 0).

## What `common` gives you

| Shapes ([`mesh.py`](common/mesh.py)) | |
|---|---|
| `box(x, y, z, mat, taper, bevel, cuts)`, `cylinder(r, z, mat, top, sides)`, `prism(outline, z, mat)` | Stand on Z = 0. `top=0` makes a cone |
| `lathe(profile, mat, sides)` | Anything turned: pots, towers, hoops |
| `blob(r, mat, detail, rough, seed, squash)` | Bushes, sheep, rocks (`smooth=20`). `detail=1` has 80 triangles, 2 has 320 |
| `tube(points, r, mat, sides, end)` | Ropes, branches, handles |
| `from_bmesh(bm, name, mat)` | Your own mesh |
| `move(o, x, y, z, turn, tilt, scale)`, `join(a, b)`, `soft(o, angle)`, `jitter(o, amount, seed)` | |

| Tiles | |
|---|---|
| `tile(top, side, height, rings)` | The hexagon of the contract. `height(x, y)` lifts the ground and fades out by itself in the free places. 9 rings are 486 triangles, 4 are 96 |
| `scatter(count, gap, seed, size, robber, where)` | Points that leave the free places free by `size`, the radius of the thing. `robber=False` when it is lower than 0.12 |
| `room(x, y)`, `robber_room(x, y)` | Distance to the nearest free place |
| `ground.picture(seed, tones, earth, verge, spots, extra)`, `ground.paint(name, colour, height)` ([`ground.py`](common/ground.py)) | The painted top of a tile: broad calm strokes, the open middle, the way from the west past the robber, the worn verge. Import it with `from common import ground` |
| `copies(o, places)`, `@once` | Many of one thing. They share pixels, so 40 trees cost the atlas as much as one. Make 2 or 3 kinds, then turn, scale and `tint` them |

| Materials ([`paint.py`](common/paint.py)) | |
|---|---|
| `wood() bark() leaves() grass() wheat() thatch() wool()` | Plants |
| `soil() clay() plaster() stone() slate() snow() sand() water()` | Earth |
| `bone() painted(colour) iron() gold()` | Made by people |
| `player()` | The part in the player's colour |

Most take a colour: a name of [`palette.py`](common/palette.py) or `"#rrggbb"`. The marks of `wood`, `thatch`, `wheat` and `bark` run along the long side of the part, so make each plank its own part. You can write a material of your own with `@material` in the same way.

**What the bake adds by itself.** Paint that is worn on sharp edges, a dark wash in hollows, the shade between parts, and rounded edges in the normal picture. So do not paint light, do not model small bevels, and give each plank, stone and tile its own part: the gaps between parts are what makes it look carved.

## Rules that save you time

- **Contrast in marks of 0.02 to 0.1 units.** A tile is 105 px wide on a phone, so nothing smaller is visible.
- **Parts that touch should overlap** by about 0.005. Two faces in the same place flicker.
- `detail(o, 0.5)` gives a part fewer pixels: undersides, the rim of a tile. `detail(o, 2)` gives more. Nodes that end in `_low` get half.
- `size=1024` for a family of small things, `2048` for tiles.
- A script that uses `random` without a seed, the time, or a set of objects gives another file each time.

## Your own way in

A family that needs more than `family()` may call the steps of [`bake.py`](common/bake.py) itself: `build`, `drop_hidden`, `unwrap`, `bake`, `save_atlas`, `export`, with `pixels` and `MARGIN`. Their names stay. Or write `raw.glb`, `base.png`, `normal.png`, `orm.png` and `family.json` to `.build/<family>/` in another way: `pack.ts`, `--look` and `--check` ask for nothing else. UVs past 1 repeat the atlas.

## For the code of the game

| File | Content |
|---|---|
| `/assets3d/<family>.glb` | Every node (a family with `low_apart=True` leaves out its `_low`), and the colour picture at the full size. For high and medium |
| `/assets3d/<family>.low.glb` | For low: `x_low` in place of `x` where there is one, nothing that `notLow` in family.json names, and pictures of half the size, compressed more. Load one or the other, never both |

```ts
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/assets3d/sample.glb')
const barrel = scene.getObjectByName('sample_barrel')
```

- A node with both materials is a group of two meshes; with one it is a single mesh. Nodes have no transform, except where the contract gives a size over 1 (table, hall): use `matrixWorld` there.
- **The player's colour:** clone the material called `player` and set `color`. Its pictures are the atlas of the family, almost white there, so brush marks and shade stay. The second UV map (`uv1`) is for the pattern: units of the board, `uv1.x` level and `1 - uv1.y` up the face (glTF turns V over). A family may make its own: a UV map called `pattern` on the part, in units.
- `COLOR_0` carries the tint and shade of copies. `GLTFLoader` turns it on by itself.
- **Light:** [`common/look/hall-light.js`](common/look/hall-light.js) puts `/assets3d/hall_light.json`, the numbers of the family `hall`, into a scene. It is plain three.js without imports, so copy it. Models are judged under that light and from its `CAMERA`.
- **Why WebP and not KTX2.** The atlas of the barrel (three pictures of 1024 px) weighs 203 KB as WebP, 286 KB as KTX2 with ETC1S and 1,093 KB with UASTC, and KTX2 needs a decoder of 245 KB more. From a warm start they load in about 160, 400 and 585 ms in our software browser. The price is memory on the graphics card: a picture of 2048 px takes 21 MB with its smaller copies, one of 1024 px takes 5. That is why the normal and roughness pictures have half the size of the colour. meshopt's decoder is part of three.js and small.
- Paths carry no hash: let the browser ask again (`no-cache` with an ETag).
