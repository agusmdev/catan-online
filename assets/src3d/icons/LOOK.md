# The look of the drawings

Code: this folder. The proof pages come from `PROOF=/tmp/p.html build.sh --pack`.
Use it: `from kit import *`, build with `box lathe tube slab ball Clay`, then `light()`, `camera()`, `render()`. `build.py` shows the order.

## Materials: `paint(colour, kind)` in kit.py
Every surface is painted by the same hand, in this order:
1. Flat pigment, from the list at the top of kit.py. Warm and saturated, never grey, never pure black (ink is #241a24).
2. Uneven pigment: broad noise (scale 3), to 42% dark plum #201030 and 30% cream #fff2c8.
3. The kind: `wood` fibres along the part, `fur` strokes that run away from the nose, `stone` grit, `cloth` weave, `metal` hammer marks (metallic 0.55 to 0.6 only, roughness 0.3: painted gold, not chrome).
4. Dark wash in the hollows: ambient occlusion, reach 0.30, to 80% #1a0b14.
5. Dry brush on the edges: 55% of a cream #fff6dc. This is what says "painted miniature". Do not leave it out.
Soft things (animals, cloth, foam) are `Clay`: forms that melt together, each with its own colour. Hard things have a real bevel.

## Light: `light()` in kit.py (Cycles, view "Standard")
| Light | From (x right, y up, z to the viewer) | Power | Colour |
|---|---|---|---|
| High window, key | -3.2, 4.2, 4.0, size 1.8 | 330 W | 1.0 0.93 0.80 |
| Hall, fill | 4.2, 0.6, 3.2, size 2.6 | 70 W | 1.0 0.72 0.46 |
| Cool edge from behind | 2.6, 3.0, -3.6, size 1.6 | 260 W | 0.80 0.90 1.0 |
| Warm edge from behind | -3.6, -0.4, -2.4, size 1.6 | 120 W | 1.0 0.80 0.55 |
World: dark brown below, warm grey at the horizon, pale blue above, strength 0.55. These numbers are for an object of 2 units.

## After the render: pack.py
- `grade`: contrast +0.30 to 0.35, colour x1.14 to 1.18, a little lighter (1.10).
- `brush`: Kuwahara over 8 sectors on a 512 px picture. Radius 6 for what is seen large, 3 for small.
- Cut-outs: ink contour #1d1014 (2 px on a 96 px cell), then a pale thread of 1 px at 50%. It keeps things clear of vellum and of dark oak.
- Ground of a picture: `ground()`, two tones, light up on the left, slanting strokes, the object's own soft shadow, a dark edge.

## Shape
Large simple silhouette, one small story (a clasp, a feather, coins at the foot), 3 to 5 colours, gold as the accent. Slightly chunky: thin parts vanish at 20 px. Look at real size on vellum and on oak before anything else.
16 samples with the denoiser are enough.
