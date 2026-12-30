# Resource cards and resource objects

Five resource cards, their back, and each resource as an object without a frame. Blender models and lights a still life, then a script paints it.

- **Cards** are paintings of an old master: one warm lamp on the upper left, a cool rim from behind, dark depth. The brush shows on walls and ground, and the hero stays crisp. The development cards (`assets/src3d/devcards/`) share the painter, the light and the frame.
- **Icons** are carved and painted miniatures from the same models, with the light and the ink line of `assets/src3d/icons/`.
- **The frame** is carved relief from formulas, gilded over green enamel. The stones in its corners have the colour of the resource.

```bash
eval "$(tools/setup-machine --env)"
uv run --script assets/src3d/cards/build.py                      # everything, final. Takes its own turns of tools/slot
uv run --script assets/src3d/cards/build.py --draft --only wood   # a quick look, into /tmp/art3d/cards/draft
uv run --script assets/src3d/cards/proof.py frontend/public/assets3d/art /tmp/art3d/cards   # sheets to look at
```

| File in `frontend/public/assets3d/art/` | Size in px | For |
|---|---|---|
| `cards/<wood, brick, wool, wheat, ore, back-resource>@2x.webp` | 420 x 630 | The card, 2:3, with its own round corners |
| the same `@1x.webp` | 210 x 315 | Cards under 105 px wide on a sharp screen, or 210 px on an old one |
| `resources/<wood, brick, wool, wheat, ore>@2x.webp` | 256 x 256 | The object, transparent, for panels |
| the same `@1x.webp` | 128 x 128 | The icon at 24, 32 and 48 px |

- **No words in a picture.** The interface writes the name.
- **The count** goes to the lower right corner, as today: nothing that tells the resource lies there.
- **In a hand** the left third is enough.

## Files

| File | What it does |
|---|---|
| `sources.json`, `fetch.py` | The CC0 raw material (Poly Haven), by address and hash. Not in Git |
| `kit.py` | Meshes from arrays, materials, lights and camera, inside Blender |
| `scenes/<name>.py` | One scene each. `build(icon)` makes the still life, or the object alone |
| `render.py` | Renders scenes: light, normals, depth and which object is where |
| `paint.py` | The painter. `HANDS`: `master` for cards, `miniature` for icons, `fine` and `oil` for the same brush everywhere. `tempera` and `gouache` were compared and not chosen |
| `card.py` | Frame, enamel, shadow, cut-out, WebP and its limits |

## To paint something else in this style

1. Write a scene with `build(icon)`. Give each object its own `pass_index`: strokes stop where it changes. From 10 up it is the hero and stays crisp, 5 to 9 is close, under 5 is the distance, where the brush shows. `"brush": {index: share}` in the settings changes one object.
2. Light a card with `kit.chamber()`, an icon with `kit.hall()`. End each material with `Mat.finish()`: a dark wash in the hollows, light on the edges, uneven pigment.
3. Put the hero in the left two thirds, and nothing that matters in the lower right corner.
4. For an icon: three to five large forms, light against dark inside the object, no thin parts. Then `card.cutout`, `card.contour` and `card.shrink`.
5. `render.py ... --dry` builds the scenes without rendering and finds mistakes in seconds.
