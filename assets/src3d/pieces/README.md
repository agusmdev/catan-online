# The pieces: road, settlement, city, robber

`assets/pack3d pieces` builds them, each also as `_low`. The measures are in [docs/ART3D.md](../../../docs/ART3D.md).

| File | What it is |
|---|---|
| `models.py` | The four pieces. Each part goes to one or more levels: `h` carved original, `m` game mesh, `l` low level |
| `kit.py` | The shapes, and the carved surfaces: `stones`, `shingles`. It needs only `mathutils` |
| `carve.py` | Bakes the carved original (up to 70,000 triangles: single stones, beams, shingles) onto the game mesh |
| `build.py` | Puts it together. Atlas, washes, export and packing are those of `../common` |
| `proof.ts` | `tools/slot bun assets/src3d/pieces/proof.ts`: every player on every terrain at the scale of a 360 px phone, also without red or green cones, and close pictures |

## The colour of a player

Road, settlement and city are wholly of the material `player`: white, with only relief, shade and wear. Multiply it by the colour of the player. They are signs first, a house and a castle that nobody confuses at 12 px, so keep them large and simple.

Its second UV map (`TEXCOORD_1`, `uv1` in three.js) is for the mark of the player. It is in units, not from 0 to 1, and glTF turns V over, so v is `1 - uv1.y`:

- On a roof, u runs level and v runs up the slope. (0, 0) is a little below the middle of each slope.
- On a road, u runs along it and v across it. (0, 0) is its middle.
- On the shield over the gate of the castle, (0, 0) is its middle.
- Everything else has v = 1, far from every mark: it shows only the colour. Do not repeat the mark along v.

One mark every 0.15 along u, about 0.09 wide, puts one on the big roof of each building and five on a road. `paint` in `proof.page.js` does it in a few lines of shader and draws the four marks of the flat art: bars, line, chevron, dot.

## The outline

The game draws two lines around road, settlement and city. They go around plain convex blocks, not around the mesh: `m.solid(front, near, far)` in `models.py` adds one next to each part, and the build writes all of them to `frontend/src/features/board3d/outlines.json`. The family `murallas` is made with the same kit and writes its own `outlines-murallas.json`. A part that sticks out of every block has no line there.

## The lights by night

The glass of the lantern burns. Only the robber has the material `pieces`, with a small emissive picture (`glow.png`, 256 px, black outside the lights), and its strength in the file is 0, so nothing burns by day. The game sets one number on that material: `emissiveIntensity` = 0 by day and 1.5 by night. From 2 on it turns white.

`LIGHTS` in `carve.py` has the colours. The lantern has the colour of its pool of light on the ground, which is `glow` in `features/board3d/materials.ts`. That pool must lie low, at about 0.012: higher up it shines on the hem of the cloak.

## Change a piece

Keep each carved part within 0.009 of the game mesh (`REACH` in `carve.py`), or the rays miss it. A part that sticks out more needs a shape of its own at level `m`.
