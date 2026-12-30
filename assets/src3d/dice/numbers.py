"""The numbers of the tokens with their dots, as one picture for all: art/numbers.webp.

    blender -b -t 2 --factory-startup -P assets/src3d/dice/numbers.py -- <out.webp>

Four columns and three rows, in the order of NUMBERS, from the top left. Each cell is the flat top
of a token, clear around the paint. frontend/src/features/board3d/dice/numbers.ts reads it.
6 and 8 are red, larger and in a ring. Fonts: Grenze Gotisch, the display face of DESIGN.md (assets/LICENSES.md).
"""

import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
FONT = HERE.parents[1] / "src/shared/fonts/GrenzeGotisch-Bold.ttf"
NUMBERS = (2, 3, 4, 5, 6, 8, 9, 10, 11, 12)
COLUMNS, ROWS, CELL, FINE = 4, 3, 256, 4  # FINE: samples along each side of a pixel
INK, RED = (0x24, 0x14, 0x1A), (0xB4, 0x16, 0x14)


def glyph(text):
    """Triangles of a number, one unit high, with its middle at the origin."""
    curve = bpy.data.curves.new("number", "FONT")
    curve.body, curve.resolution_u, curve.align_x = text, 12, "CENTER"
    curve.font = bpy.data.fonts.load(str(FONT), check_existing=True)
    o = bpy.data.objects.new("number", curve)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mesh.calc_loop_triangles()
    co = np.array([v.co[:2] for v in mesh.vertices])
    low, high = co.min(0), co.max(0)
    co = (co - (low + high) / 2) / (high[1] - low[1])
    return co[np.array([t.vertices[:] for t in mesh.loop_triangles])]


def fill(cover, triangles):
    """Paint triangles, in cells from -1 to 1 with y up, into the fine picture."""
    n = cover.shape[0]
    for t in triangles:
        px = np.stack([(t[:, 0] + 1) / 2 * n, (1 - t[:, 1]) / 2 * n], 1)
        x0, y0 = np.maximum(np.floor(px.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(px.max(0)).astype(int) + 1, n)
        y, x = np.mgrid[y0:y1, x0:x1] + 0.5
        side = [(b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) for a, b in zip(px, np.roll(px, -1, 0))]
        cover[y0:y1, x0:x1] |= np.all([s >= 0 for s in side], 0) | np.all([s <= 0 for s in side], 0)


def cell(number):
    hot = number in (6, 8)
    cover = np.zeros((CELL * FINE,) * 2, bool)
    shape = glyph(str(number))
    height = 1.34 if hot else 1.12
    width = np.ptp(shape[..., 0]) * height
    squeeze = min(1.0, 1.36 / width)
    fill(cover, shape * (height * squeeze, height) + (0, 0.17))
    dots = 6 - abs(7 - number)
    size, gap = (0.098, 0.235) if hot else (0.092, 0.24)
    y, x = np.mgrid[0 : CELL * FINE, 0 : CELL * FINE] / (CELL * FINE / 2) - 1 + 1 / (CELL * FINE)
    for i in range(dots):
        cover |= (x - (i - (dots - 1) / 2) * gap) ** 2 + (y - 0.70) ** 2 < size**2
    if hot:  # a ring too, for who does not tell red from black
        far = np.hypot(x, y)
        cover |= (far > 0.90) & (far < 0.985)
    alpha = cover.reshape(CELL, FINE, CELL, FINE).mean((1, 3))
    out = np.empty((CELL, CELL, 4))
    out[..., :3] = np.array(RED if hot else INK) / 255
    out[..., 3] = alpha
    return out


def main():
    sheet = np.zeros((ROWS * CELL, COLUMNS * CELL, 4))
    sheet[..., :3] = np.array(INK) / 255
    for i, number in enumerate(NUMBERS):
        row, column = divmod(i, COLUMNS)
        sheet[row * CELL : (row + 1) * CELL, column * CELL : (column + 1) * CELL] = cell(number)
    image = bpy.data.images.new("numbers", COLUMNS * CELL, ROWS * CELL, alpha=True)
    image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set(sheet[::-1].astype(np.float32).ravel())
    out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    image.filepath_raw, image.file_format = str(out), "WEBP"
    image.save(quality=92)
    print("numbers:", out, out.stat().st_size, "bytes")


main()
