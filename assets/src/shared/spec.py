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
# The two corners of an edge, by how it runs on screen: v |, up /, down \.
RUNS = {"v": (CORNERS[4], CORNERS[5]), "up": (CORNERS[1], CORNERS[0]), "down": (CORNERS[0], CORNERS[5])}
CORNER_FREE = 0.15  # nothing important nearer than this to a corner

INK_LINE, VELLUM_LINE = 0.015, 0.020  # outline of every piece: ink, then vellum outside it
ROAD_WIDTH = 0.108
SHADOW_LENGTH, SHADOW_ALPHA = 0.07, 0.30
TILE_RISE = 0.03
SHALLOWS, SAND = 0.200, 0.078  # how far the shallow water and the beach of an island of Mareas reach

TOKEN = (0.0, 0.0)  # number shield, relative to the tile centre
ROBBER = (0.325, -0.175)  # foot of the robber, relative to the tile centre
_OUT = {"ne": (60, 0.50), "nw": (120, 0.50), "w": (180, 0.38), "sw": (240, 0.50), "se": (300, 0.50), "e": (0, 0.38)}
# Harbour ship, from the middle of its coast edge. Nearer on the two flat sides, to save width on phones.
PORT = {s: (d * math.cos(math.radians(a)), d * SQUASH * math.sin(math.radians(a))) for s, (a, d) in _OUT.items()}
# Caravanas y Fronteras: from a corner, or from the middle of an edge, to the foot of what stands there.
# "above" and "below" say where the upright edge of that corner is: the shields around it leave other room free.
CARAVAN = {"free": (0.0, -0.09), "above": (0.210, -0.225), "below": (0.215, -0.036)}  # free: nothing else on the corner
MILL = {"above": (0.215, -0.215), "below": (0.215, -0.015)}
WAGONS = {  # in the order they are filled
    "above": [(0.225, -0.215), (-0.225, -0.215), (0.0, 0.250), (0.400, -0.270), (-0.400, -0.270), (0.0, -0.215)],
    "below": [(0.225, -0.010), (-0.225, -0.010), (0.0, -0.370), (0.400, 0.110), (-0.400, 0.110), (0.0, -0.170)],
}
ON_TILE = {"beacon": -0.15, "raiders": -0.20, "fair": -0.28}  # their feet, from the centre of the tile: who is painted first
RIDER = {"v": (-0.130, -0.060), "up": (0.050, -0.030), "down": (-0.050, -0.030)}

# The corsair of Mareas stands in the middle of its sea hex, or here if a lighthouse or the lair is there.
CORSAIR_BESIDE = (0.23, -0.21)
# Beside a harbour ship it goes farther: what the harbour takes stands low on its sail, and has to be read.
CORSAIR_AT_HARBOUR = (0.35, -0.29)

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
LAYERS = ["table", "board", "shallows", "shore", "tile", "blocked", "bank", "river", "pier", "road", "ship", "token", "piece", "robber", "die", "card", "icon"]
BLOCKED = ("#1d1420", 0.42)  # wash over the blocked tile, drawn by the app as its own layer

# ---- limits in KB, at 1x and 2x ----
LIMIT_KB = {"shallows": (4, 9), "shore": (9, 22), "tile": (14, 34), "token": (6, 14), "piece": (6, 14), "road": (4, 9), "robber": (6, 14), "ship": (9, 22), "pier": (4, 9), "bank": (4, 9), "river": (4, 9), "board": (190, 480), "table": (60, 150), "card": (30, 75), "icon": (6, 14), "die": (7, 16)}


def tile_xy(q, r):
    """Centre of a tile in page space, y up. r grows downwards."""
    return q + r / 2, -ROW * r


def corner_xy(q, r, i):
    x, y = tile_xy(q, r)
    return x + CORNERS[i][0], y + CORNERS[i][1]

# ---- the voyages: where the things of a hex stand, from its centre, y up; (x, y, scale) ----
_rows = lambda n, y, k: [((i - (n - 1) / 2) * 0.31, y, k) for i in range(n)]
VOYAGES = {
    # Ships of different players share a hex: a place for each, by how many there are.
    "ships": {1: [(0, -0.05, 1)], 2: [(-0.21, -0.05, 0.95), (0.21, -0.05, 0.95)], 3: [(0, 0.15, 0.8), (-0.19, -0.18, 0.8), (0.19, -0.18, 0.8)], 4: [(x * 1.1, y, 0.8) for y in (0.14, -0.19) for x in (-0.17, 0.17)], 5: _rows(2, 0.14, 0.72) + _rows(3, -0.17, 0.72), 6: _rows(3, 0.14, 0.72) + _rows(3, -0.17, 0.72)},
    # The same with a raider on the hex, which then stands over them.
    "raider": (0, 0, 1),
    "raiderAmongShips": (0, 0.19, 0.8),
    "shipsUnderRaider": {1: [(0, -0.20, 0.8)], 2: _rows(2, -0.19, 0.72), 3: _rows(3, -0.18, 0.72), **{n: [(x * 0.78, -0.08, 0.6) for x, _, _ in _rows(3, 0, 1)] + [(x * 0.78, -0.29, 0.6) for x, _, _ in _rows(n - 3, 0, 1)] for n in (4, 5, 6)}},
    # A den: its disc, and the feet of its crews, one place for each point of its strength.
    "denToken": (0, 0.11, 0.85),
    "crews": {n: [((i - (n - 1) / 2) * 0.195, -0.335 + 0.06 * (abs(i - (n - 1) / 2) > 1), 0.95) for i in range(n)] for n in (2, 3, 4)},
    # The plaque of a village, for the sign of its resource, and of a grove, for the blooms that are left.
    "plaque": (0, -0.282, 0.19),
}
