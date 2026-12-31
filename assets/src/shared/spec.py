"""Numbers every asset shares. Plain Python: Blender, the packer and the composer all read it.

Unit: W, the width of one hexagon. Page space has x to the right and y up. Sprite boxes in the
manifest use y down, as the browser does.
"""
import math

# ---- pixels ----
PX = {"1x": 160, "2x": 320}  # width of one hexagon in each exported size
MIN_LINE = 0.0205  # 1.5 px when a hexagon is 74 px wide, as on a 390 px phone

# ---- geometry (W) ----
SQUASH = math.cos(math.radians(32))  # the board is seen 32 degrees from straight down
HALF_H = SQUASH / math.sqrt(3)  # centre to top corner: 0.4896
ROW = 1.5 * HALF_H  # distance between rows of tiles: 0.7344
CORNERS = [(0, HALF_H), (-0.5, HALF_H / 2), (-0.5, -HALF_H / 2), (0, -HALF_H), (0.5, -HALF_H / 2), (0.5, HALF_H / 2)]
CORNER_FREE = 0.15  # nothing important nearer than this to a corner

INK_LINE, VELLUM_LINE = 0.015, 0.020  # outline of every piece: ink, then vellum outside it
SHADOW_LENGTH, SHADOW_ALPHA = 0.07, 0.30
TILE_RISE = 0.03
SHALLOWS, SAND = 0.200, 0.078  # how far the shallow water and the beach of an island of Mareas reach

TOKEN = (0.0, 0.0)  # number shield, relative to the tile centre
ROBBER = (0.325, -0.175)  # foot of the robber, relative to the tile centre
_OUT = {"ne": (60, 0.50), "nw": (120, 0.50), "w": (180, 0.38), "sw": (240, 0.50), "se": (300, 0.50), "e": (0, 0.38)}
# Harbour ship, from the middle of its coast edge. Nearer on the two flat sides, to save width on phones.
PORT = {s: (d * math.cos(math.radians(a)), d * SQUASH * math.sin(math.radians(a))) for s, (a, d) in _OUT.items()}

# The corsair of Mareas stands in the middle of its sea hex, or here if a harbour ship, a lighthouse or the lair is there.
CORSAIR_BESIDE = (0.23, -0.21)

# ---- colours ----
INK, VELLUM = "#1d1420", "#f8eccb"
CREAM, WALL, WALL_SHADE = "#fdf5df", "#f3dfb0", "#d9bd86"
GOLD, GOLD_DARK, VERMILION = "#dba032", "#a8701c", "#d8391f"
SEA, SEA_LINE, COAST, OAK = "#1f3266", "#36508c", "#7cc0be", "#38220f"
PLAYERS = {
    #         body       lit roof   shaded roof  mark
    "blue": ("#1450e0", "#2f68f0", "#0e3ca8", "#fdf5df"),
    "orange": ("#ff8f00", "#ffa22b", "#db7400", "#1d1420"),
    "red": ("#c60b26", "#da2038", "#97081c", "#fdf5df"),
    "white": ("#ffffff", "#ffffff", "#d3cfd6", "#1d1420"),
    "green": ("#03a68b", "#03bc9d", "#027d68", "#1d1420"),
    "brown": ("#290c03", "#3a1609", "#1b0702", "#fdf5df"),
}
MARKS = {"blue": "bars", "orange": "chevron", "red": "line", "white": "dot", "green": "diamond", "brown": "cross"}
GROUND = {
    "forest": "#4f9a68", "pasture": "#b9cf76", "fields": "#ecd08a",
    "hills": "#e0936c", "mountains": "#b7c0da", "desert": "#efd595",
    "fair": "#dba6c0",  # Mareas
}

# ---- layers, bottom to top ----
SELECTED = "#ffd84d"  # halo of the selected piece
LAYERS = ["table", "board", "shallows", "shore", "tile", "blocked", "pier", "road", "ship", "token", "piece", "robber", "die", "card", "icon"]
BLOCKED = ("#1d1420", 0.42)  # wash over the blocked tile, drawn by the app as its own layer

# ---- limits in KB, at 1x and 2x ----
LIMIT_KB = {"shallows": (4, 9), "shore": (9, 22), "tile": (14, 34), "token": (6, 14), "piece": (6, 14), "road": (4, 9), "robber": (6, 14), "ship": (9, 22), "pier": (4, 9), "board": (190, 480), "table": (60, 150), "card": (30, 75), "icon": (6, 14), "die": (7, 16)}


def tile_xy(q, r):
    """Centre of a tile in page space, y up. r grows downwards."""
    return q + r / 2, -ROW * r


def corner_xy(q, r, i):
    x, y = tile_xy(q, r)
    return x + CORNERS[i][0], y + CORNERS[i][1]
