# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==12.0.0", "numpy==2.3.5", "scipy==1.16.3"]
# [tool.uv]
# exclude-newer = "2026-12-01T00:00:00Z"
# ///
"""From the raw renders to the sheets of the app, and the list of names in frontend/src/lib/art3d.ts.

uv run --script pack.py RAW            write the sheets and the list. A sheet with no raw render stays as it is
uv run --script pack.py RAW --proof F  also a page with everything at real size, by day and by night
"""

import base64
import hashlib
import json
import re
import sys
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "frontend/public/assets3d/art"
MODULE = ROOT / "frontend/src/lib/art3d.ts"
PALE = np.array([0xF4, 0xE2, 0xB8]) / 255
INK = np.array([0x1D, 0x10, 0x14]) / 255
LIMIT = 350  # KB, everything that a base game may load, together
EXPANSION_LIMIT = {"mareas": 45, "murallas": 72}  # KB, the sheet of each expansion: 8 icons, and 22

# sheet -> (folder and names, cell in px, quality, columns). The cell is twice the size on screen.
SHEETS = {
    "icons": ("icons/*", 96, 58, 7),
    "icons-mareas": ("mareas/*", 96, 58, 4),
    "icons-murallas": ("murallas/*", 96, 58, 8),
    "shields": ("crests/shield-*", 192, 60, 6),
    "seals": ("crests/seal-*", 96, 72, 6),
    "avatars": ("avatars/*", 256, 56, 5),
    "avatars-small": ("avatars/*", 96, 64, 5),
}
EXPANSIONS = [s.removeprefix("icons-") for s in SHEETS if s.startswith("icons-")]  # a sheet that only its games load
SINGLE = {"app-icon": (512, 74), "loading": (512, 62)}
# In the order of the list; the first twelve are the ones the server knows today.
AVATARS = "lion eagle wolf stag boar bear griffin dragon horse tower ship oak fox owl hare cat badger frog goose ram".split()

# The painted ground behind each portrait: the light in the middle, the edge. Neighbours in the picker differ.
GROUND = {
    "lion": ("#3f7f86", "#173a46"),
    "eagle": ("#d98a3a", "#7a3318"),
    "wolf": ("#c9b27a", "#6d5a34"),
    "stag": ("#e8c874", "#9a6420"),
    "boar": ("#7fa0a8", "#33505c"),
    "bear": ("#9db76a", "#40602c"),
    "griffin": ("#7fb3a4", "#285448"),
    "dragon": ("#e39a4e", "#8f2f1c"),
    "horse": ("#8c4a58", "#421a2a"),
    "tower": ("#8cc0d8", "#3d6f9a"),
    "ship": ("#f3cf8a", "#cf7a46"),
    "oak": ("#efd98c", "#a8772c"),
    "fox": ("#5c86a8", "#213f5c"),
    "owl": ("#5a4a80", "#221a44"),
    "hare": ("#a9c67c", "#4a7038"),
    "cat": ("#e9b9a0", "#a8545a"),
    "badger": ("#d9a05c", "#7c4420"),
    "frog": ("#58448a", "#241a4c"),
    "goose": ("#6fa39a", "#264f50"),
    "ram": ("#a8454a", "#561a26"),
}


def rgb(h):
    return np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)]) / 255


def load(path):
    a = np.asarray(Image.open(path).convert("RGBA"), np.float64) / 255
    a = a.copy()
    a[..., :3] *= a[..., 3:]
    return a


def resize(a, w, h=None):
    """Premultiplied, so that no dark edge appears."""
    h = h or w
    return np.clip(np.stack([np.asarray(Image.fromarray(a[..., i].astype(np.float32)).resize((w, h), Image.LANCZOS)) for i in range(a.shape[2])], -1), 0, 1)


def over(top, under):
    return top + under * (1 - top[..., 3:])


def grade(a, contrast, colour, lift=1.0):
    """Stronger shapes and pigment: a small picture needs more than a large one."""
    al = np.maximum(a[..., 3:], 1e-4)
    c = np.clip(a[..., :3] / al, 0, 1) ** (1 / lift)
    c = c + contrast * (c * c * (3 - 2 * c) - c)
    grey = c @ np.array([0.3, 0.59, 0.11])
    c = np.clip(grey[..., None] + (c - grey[..., None]) * colour, 0, 1)
    return np.concatenate([c * al, a[..., 3:]], -1) * (a[..., 3:] > 0)


def brush(a, r):
    """Kuwahara: every point takes the calmest of the eight pieces of a disc around it. It leaves strokes and firm edges."""
    y, x = np.mgrid[-r : r + 1, -r : r + 1]
    ang, rad = np.arctan2(y, x), np.hypot(x, y)
    lum = a[..., :3].sum(-1)
    num, den = 0, 0
    for i in range(8):
        d = np.abs((ang - i * np.pi / 4 + np.pi) % (2 * np.pi) - np.pi)
        k = np.exp(-(rad**2) / (2 * (r * 0.55) ** 2)) * np.clip(1 - d / (np.pi / 4), 0, 1) * (rad <= r)
        k[r, r] = 0.5
        k /= k.sum()
        m = np.stack([nd.convolve(a[..., c], k, mode="nearest") for c in range(a.shape[2])], -1)
        l1, l2 = nd.convolve(lum, k, mode="nearest"), nd.convolve(lum * lum, k, mode="nearest")
        w = 1 / (1 + (255 * np.sqrt(np.maximum(l2 - l1 * l1, 0)) / 4) ** 4)
        num, den = num + m * w[..., None], den + w[..., None]
    return num / den


def sharpen(a, amount, s=0.7):
    c = a[..., :3] + amount * (a[..., :3] - nd.gaussian_filter(a[..., :3], (s, s, 0)))
    return np.concatenate([np.clip(c, 0, a[..., 3:]), a[..., 3:]], -1)


def cutout(a, px, line, margin=1.0, contrast=0.35, colour=1.18, lift=1.10):
    """An object on nothing: fitted to its cell, with a contour of ink that keeps it clear of any ground."""
    ys, xs = np.where(a[..., 3] > 0.03)
    a = a[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    k = 4
    room = (px - 2 * margin - 2 * line - 2.2) * k
    f = room / max(a.shape[:2])
    a = resize(grade(a, contrast, colour, lift), max(1, round(a.shape[1] * f)), max(1, round(a.shape[0] * f)))
    big = np.zeros((px * k, px * k, 4))
    y, x = (px * k - a.shape[0]) // 2, (px * k - a.shape[1]) // 2
    big[y : y + a.shape[0], x : x + a.shape[1]] = a
    dist = nd.distance_transform_edt(big[..., 3] < 0.5)
    edge = np.clip(line * k + 0.5 - dist, 0, 1) * 0.92
    # Outside the ink a thin pale thread: it does not show on vellum, and lifts dark things off dark oak.
    rim = np.clip((line + 1.1) * k + 0.5 - dist, 0, 1) * 0.50
    ink = np.concatenate([np.broadcast_to(INK, (*edge.shape, 3)) * edge[..., None], edge[..., None]], -1)
    pale = np.concatenate([np.broadcast_to(PALE, (*rim.shape, 3)) * rim[..., None], rim[..., None]], -1)
    return sharpen(resize(over(big, over(ink, pale)), px), 0.45)


def ground(name, n):
    """Broad strokes of two tones around a light, as behind a portrait on a panel."""
    rng = np.random.default_rng(int(hashlib.sha256(name.encode()).hexdigest()[:8], 16))
    y, x = np.mgrid[0:n, 0:n] / n
    light, dark = rgb(GROUND[name][0]), rgb(GROUND[name][1])
    t = np.clip(np.hypot(x - 0.40, y - 0.36) / 0.72, 0, 1)
    strokes = nd.rotate(nd.gaussian_filter(rng.standard_normal((2 * n, 2 * n)), (n / 90, n / 16)), 28, reshape=False)[n // 2 : n // 2 + n, n // 2 : n // 2 + n]
    t = np.clip(t + 0.11 * strokes / strokes.std(), 0, 1)[..., None]
    c = light * (1 - t) + dark * t
    return np.concatenate([np.clip(c, 0, 1), np.ones((n, n, 1))], -1)


def portrait(a, name, sizes):
    n = 512
    a = resize(grade(a, 0.30, 1.14, 1.12), n)
    g = ground(name, n)
    # Its own shadow on the panel, then a dark contour that is lost in the light.
    al = a[..., 3]
    shade = nd.gaussian_filter(nd.shift(al, (14, 16), order=1), 16) * 0.50
    g[..., :3] *= 1 - shade[..., None]
    contour = np.clip(3.4 - nd.distance_transform_edt(al < 0.5), 0, 1)[..., None] * 0.75
    g[..., :3] = g[..., :3] * (1 - contour) + INK * contour
    y, x = np.mgrid[0:n, 0:n] / n - 0.5
    edge = (1 - 0.55 * np.clip(np.hypot(x, y) - 0.44, 0, 1) / 0.27)[..., None]
    out = {}
    for px in sizes:
        # Bold strokes where they are seen, fine ones where they would eat the face.
        pic = brush(over(a, g), 3 if px < 128 else 6)
        pic[..., :3] *= edge
        out[px] = sharpen(resize(np.clip(pic, 0, 1), px), 0.55 if px < 128 else 0.35)
    return out


def image(a):
    al = np.maximum(a[..., 3:], 1e-4)
    return Image.fromarray((np.concatenate([np.clip(a[..., :3] / al, 0, 1), a[..., 3:]], -1) * 255 + 0.5).astype(np.uint8), "RGBA")


def encode(im, quality):
    f = BytesIO()
    if im.getextrema()[3][0] == 255:
        im = im.convert("RGB")
    im.save(f, "WEBP", quality=quality, method=6, alpha_quality=80)
    return f.getvalue()


def packed(sheet):
    """What the app has already: the file, its cell, columns and rows, and its names."""
    module = MODULE.read_text()
    url, *shape = re.search(rf"^  '?{sheet}'?: {{ url: '([^']+)', cell: (\d+), columns: (\d+), rows: (\d+)", module, re.M).groups()
    if sheet.startswith("icons-"):
        found = re.search(rf"^  {sheet.removeprefix('icons-')}: \[(.*?)\]", module, re.M)
        return (ROOT / "frontend/public" / url.lstrip("/")).read_bytes(), [int(n) for n in shape], re.findall(r"'([^']+)'", found[1])
    names = {"icons": "ICONS", "avatars": "AVATARS", "avatars-small": "AVATARS", "shields": "CRESTS", "seals": "CRESTS"}.get(sheet)
    found = re.search(rf"PAINTED_{names} = \[(.*?)\]", module)
    return (ROOT / "frontend/public" / url.lstrip("/")).read_bytes(), [int(n) for n in shape], re.findall(r"'([^']+)'", found[1]) if found else []


def main():
    raw = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    files, sheets, lists = {}, {}, {}
    small = {}
    for sheet, (pattern, px, quality, columns) in SHEETS.items():
        folder, wild = pattern.split("/")
        names = sorted(p.stem for p in raw.glob(pattern + ".png"))
        if folder == "avatars":
            names = [n for n in AVATARS if n in names]
        if not names:
            files[sheet], sheets[sheet], lists[sheet] = packed(sheet)
            continue
        rows = -(-len(names) // columns)
        im = Image.new("RGBA", (columns * px, rows * px))
        for i, n in enumerate(names):
            if folder == "avatars":
                if n not in small:
                    small[n] = portrait(load(raw / folder / f"{n}.png"), n, (256, 96))
                cell = small[n][px]
            else:
                cell = cutout(load(raw / folder / f"{n}.png"), px, {"shields": 2.6, "seals": 1.8}.get(sheet, 2.0), 0.5)
            im.paste(image(cell), (i % columns * px, i // columns * px))
        if folder == "avatars" and len(names) % columns:
            im = im.convert("RGB").convert("RGBA")
        files[sheet] = encode(im, quality)
        lists[sheet] = [n.split("-", 1)[1] if folder == "crests" else n for n in names]
        sheets[sheet] = [px, columns, rows]
    for n, (px, quality) in SINGLE.items():
        f = raw / f"emblem/{n}.png"
        if not f.exists():
            files[n], sheets[n], _ = packed(n)
            continue
        a = load(f)
        if n == "app-icon":
            g = np.ones((px, px, 4))
            y, x = np.mgrid[0:px, 0:px] / px - 0.5
            t = np.clip(np.hypot(x + 0.08, y + 0.12) / 0.72, 0, 1)[..., None]
            g[..., :3] = rgb("#b8392a") * (1 - t) + rgb("#4a1019") * t
            obj = cutout(a, round(px * 0.90), 4, 0)
            pad = np.zeros((px, px, 4))
            o = (px - obj.shape[0]) // 2
            pad[o : o + obj.shape[0], o : o + obj.shape[1]] = obj
            g[..., :3] *= 1 - 0.6 * nd.gaussian_filter(nd.shift(pad[..., 3], (14, 6), order=1), 12)[..., None]
            pic = over(pad, g)
        else:
            pic = cutout(a, px, 2.5, 0)
        files[n] = encode(image(pic), quality)
        sheets[n] = [px, 1, 1]

    for old in OUT.glob("*.webp"):  # only our own names: other families keep theirs in the same folder
        if re.fullmatch(r"(" + "|".join([*SHEETS, *SINGLE]) + r")-[0-9a-f]{8}\.webp", old.name):
            old.unlink()
    url = {}
    for n, data in files.items():
        name = f"{n}-{hashlib.sha256(data).hexdigest()[:8]}.webp"
        (OUT / name).write_bytes(data)
        url[n] = f"/assets3d/art/{name}"
        print(f"{n:14} {len(data) / 1024:6.1f} KB")
    extra = {f"icons-{name}": len(files[f"icons-{name}"]) / 1024 for name in EXPANSIONS}
    total = sum(map(len, files.values())) / 1024 - sum(extra.values())
    print(f"{'total':14} {total:6.1f} KB of {LIMIT}, without the expansions")
    write_module(url, sheets, lists)
    if "--proof" in sys.argv:
        proof(Path(sys.argv[sys.argv.index("--proof") + 1]), files, sheets, lists)
    if total > LIMIT:
        sys.exit(f"icons/pack.py: the set is too heavy: {total:.0f} KB of {LIMIT}")
    for n, size in extra.items():
        if size > EXPANSION_LIMIT[n.removeprefix("icons-")]:
            sys.exit(f"icons/pack.py: {n} is too heavy: {size:.0f} KB of {EXPANSION_LIMIT[n.removeprefix('icons-')]}")


def write_module(url, sheets, lists):
    """Our part of art3d.ts. Other families write their own part between their own marks."""
    q = lambda names: ", ".join(f"'{n}'" for n in names)  # noqa: E731
    begin, end = "// <icons> Written by assets/src3d/icons/build.sh. Do not edit by hand.", "// </icons>"
    rows = "\n".join(f"  {json.dumps(n) if '-' in n else n}: {{ url: '{url[n]}', cell: {sheets[n][0]}, columns: {sheets[n][1]}, rows: {sheets[n][2]} }}," for n in url).replace('"', "'")
    expansions = "\n".join(f"  {name}: [{q(lists[f'icons-{name}'])}]," for name in EXPANSIONS)
    part = f"""{begin}
// prettier-ignore
const SHEETS_3D = {{
{rows}
}} as const

/** The small painted objects. assets/src3d/icons/README.md says what each one means. For 20 to 48 px. */
// prettier-ignore
export const PAINTED_ICONS = [{q(lists.get("icons", []))}] as const

/** The same for an expansion, each in a sheet of its own that only its games load. The name has the expansion first: 'mareas/ship'. */
// prettier-ignore
export const PAINTED_EXPANSION_ICONS = {{
{expansions}
}} as const
type PaintedExpansion = keyof typeof PAINTED_EXPANSION_ICONS
type ExpansionIcon = {{
  [Name in PaintedExpansion]: `${{Name}}/${{(typeof PAINTED_EXPANSION_ICONS)[Name][number]}}`
}}[PaintedExpansion]
export type PaintedIcon = (typeof PAINTED_ICONS)[number] | ExpansionIcon

/** The portraits. The first twelve are the keys the server knows today; the rest wait for it. For 40 to 256 px. */
// prettier-ignore
export const PAINTED_AVATARS = [{q(lists.get("avatars", []))}] as const
export type PaintedAvatar = (typeof PAINTED_AVATARS)[number]

/** The six players, by the colour codes of the rules contract. */
// prettier-ignore
export const PAINTED_CRESTS = [{q(lists.get("shields", []))}] as const
export type PaintedCrest = (typeof PAINTED_CRESTS)[number]

export interface PaintedPicture {{
  url: string
  /** Width and height of the picture in the file, in px. On a sharp screen show it at half of this or less. */
  size: number
  /** Shows the picture as the background of a square element of any size. */
  style: {{ backgroundImage: string; backgroundSize: string; backgroundPosition: string }}
}}

function cell(sheet: keyof typeof SHEETS_3D, index: number): PaintedPicture {{
  const {{ url, cell: size, columns, rows }} = SHEETS_3D[sheet]
  const place = (at: number, count: number) => (count > 1 ? `${{(at / (count - 1)) * 100}}%` : '0%')
  return {{
    url,
    size,
    style: {{
      backgroundImage: `url(${{url}})`,
      backgroundSize: `${{columns * 100}}% ${{rows * 100}}%`,
      backgroundPosition: `${{place(index % columns, columns)}} ${{place(Math.floor(index / columns), rows)}}`,
    }},
  }}
}}

export function paintedIcon(name: PaintedIcon): PaintedPicture {{
  const [first, second] = name.split('/')
  const at = (names: readonly string[], icon: string) => names.indexOf(icon)
  if (!second) return cell('icons', at(PAINTED_ICONS, first))
  const expansion = first as PaintedExpansion
  return cell(`icons-${{expansion}}`, at(PAINTED_EXPANSION_ICONS[expansion], second))
}}

/** `small` is the light sheet, for up to 48 px: seats, plates, lists. The large one is for the picker and the profile. */
export const paintedAvatar = (name: PaintedAvatar, small = false) =>
  cell(small ? 'avatars-small' : 'avatars', PAINTED_AVATARS.indexOf(name))

/** The shield, for 32 to 96 px. The round `seal` has a larger mark: use it from 16 to 32 px. */
export const paintedCrest = (name: PaintedCrest, seal = false) =>
  cell(seal ? 'seals' : 'shields', PAINTED_CRESTS.indexOf(name))

/** 512 px. The app icon fills its square and keeps what matters inside the round mask of a phone. */
export const APP_ICON_3D = SHEETS_3D['app-icon'].url
/** 512 px on nothing, for the time while the table loads. */
export const LOADING_3D = SHEETS_3D.loading.url
{end}
"""
    old = MODULE.read_text() if MODULE.exists() else "/** The painted pictures of the 3D table. Each family writes its own part: docs/ART3D.md. */\n\n"
    if begin in old:
        old = old[: old.index(begin)] + part + old[old.index(end) + len(end) + 1 :]
    else:
        old = old.rstrip("\n") + "\n\n" + part
    MODULE.write_text(old)


def proof(path, files, sheets, lists):
    """Everything as the app shows it: small sizes at real size, on vellum and oak, by day and by night."""
    data = {n: "data:image/webp;base64," + base64.b64encode(f).decode() for n, f in files.items()}

    def pic(sheet, i, px):
        _, columns, rows = sheets[sheet]
        x, y = i % columns, i // columns
        at = f"{x / max(1, columns - 1) * 100}% {y / max(1, rows - 1) * 100}%"
        return f'<i class="{sheet}" style="width:{px}px;height:{px}px;background-size:{columns * 100}% {rows * 100}%;background-position:{at}"></i>'

    def block(css, dim, sheet_sizes):
        rows = "".join("<p>" + "".join(pic(s, i, px) for i in range(len(lists[s]))) + "</p>" for s, px in sheet_sizes if s in lists)
        return f'<div style="{css};--dim:{dim}">{rows}</div>'

    grounds = (("background:#f7edd2", 1), ("background:#2a1c15", 1), ("background:#291e25", 0.8), ("background:#120c0a", 0.8))
    css = "body{margin:0;display:grid;grid-template-columns:1fr 1fr;font:0/0 a}div{padding:8px}p{margin:0 0 8px}i{display:inline-block;margin:3px;filter:brightness(var(--dim))}i.avatars,i.avatars-small{border-radius:5px}"
    css += "".join(f"i.{n}{{background-image:url({d})}}" for n, d in data.items())
    small = [(s, px) for s in ("icons", *(f"icons-{e}" for e in EXPANSIONS)) for px in (20, 28, 48)] + [("seals", 18), ("seals", 28), ("shields", 24), ("shields", 40), ("avatars-small", 40), ("avatars-small", 48)]
    html = "<!doctype html><style>" + css + "</style>" + "".join(block(c, d, small) for c, d in grounds)
    path.write_text(html)
    large = [("icons", 96), *((f"icons-{e}", 96) for e in EXPANSIONS), ("shields", 160), ("seals", 96), ("avatars", 232)]
    (path.with_name(path.stem + "-large.html")).write_text("<!doctype html><style>" + css + "body{display:block}</style>" + block(*grounds[0], large) + "".join(f'<img src="{data[n]}" width=512>' for n in SINGLE if n in data))


main()
