# The hall: table, props, room and light

| Command | Writes to `frontend/public/assets3d/` |
|---|---|
| `assets/pack3d hall` | `hall.glb`, `hall.low.glb`, `hall_light.json` |
| `tools/slot --light blender -b -t 2 -P assets/src3d/hall/build.py -- --only-room day` (and `night`) | `hall_day.webp`, `hall_env_day.hdr` (and `night`) |

`paint.py` paints the atlas, `models.py` has the meshes, `room.py` the room, `light.json` the light. The family does not use the shared bake: a table is mostly flat wood, and its strips of wood repeat along the full width of the atlas.

## For the code of the game

**Nodes.** All have one material, `hall`, and stand in their place; the origin is the middle of the board.

| Node | What it is | Shown |
|---|---|---|
| `table` | Oak planks, carved ends and edge, legs, and the runner of cloth | Always |
| `candle`, `tankard`, `map`, `dicecup`, `coins`, `nuts` | Props. `props` in `hall_light.json` has the place, radius and height of each | When there is room. Every one can be left out. `hall.low.glb` has none of them |
| `chairs` | Three oak chairs on the floor: one across the table and two before the wall. Seen in the opening shot, and when the player looks along the table | With the props |
| `flame` | Flames of the candles | Only when `flames` is true. `MeshBasicMaterial`, `#ffd890`, no shadow |
| `hall` | Low shell of the room | Not on the low level: `background` is enough there |

**The room** has its own picture, not the atlas. Its UVs fit `hall_day.webp` and `hall_night.webp` (`room` in the JSON). The pictures are already as the screen shows them:

```ts
map.colorSpace = SRGBColorSpace
map.flipY = false // as every picture of a glTF file. TextureLoader says true, and then the room is upside down
new MeshBasicMaterial({ map, toneMapped: false }) // no shadow
```

The picture is taken from (0, 7, 14) and is right from there up to about 10 units around it. It covers 100 degrees to each side of -Z, so do not let the camera turn further than 60 degrees.

**The light.** `hall_light.json` has `day` and `night`. Each entry of `lights` is a three.js light:

- `spot`, `directional`, `point`: `color`, `intensity`, `position`, `target`; spots also `angle`, `penumbra`, `decay`, `distance`. A spot with `decay` 0 is as strong as a directional light, but has a soft edge: that is what keeps the sides of the table dark under the text panels.
- `hemisphere`: `color` is the sky and `ground` the ground.
- `shadow`: values for `light.shadow` and its camera. Only lights with this part throw shadows.
- `level: "high"`: leave it out on the other levels. The light of the flame has six shadow pictures, so it is only for the high level.
- `flicker`: how much the strength changes and how far the light sways, and how many times each second. Not with reduced motion.
- `environment`: an equirectangular `.hdr` for `scene.environment`, with `environmentIntensity`. Use it on all levels: metal is black without it.
- `dust`: specks that drift in a box, only by day, only on the high level, not with reduced motion.
