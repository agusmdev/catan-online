"""One picture of the hall: blender -b -t 2 --python build.py -- SHOT day|night OUT [WIDTH SAMPLES]

SHOTS says where the viewer stands on each page. make.sh renders them all and packs them as WebP.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import set as hall
from island import island

FLOOR = hall.FLOOR


def _room(night, chandelier=True):
    hall.shell(night)
    hall.hearth(20, night)
    if chandelier:
        hall.chandelier(0, 44, 40, lit=night, power=26000 if night else 0)
    (hall.nightlight if night else hall.daylight)()


def _hero(name):
    """The camera of the landing page. It is in a file, so that a live table could look through the same one."""
    file = Path(__file__).resolve().parents[3] / "frontend/src/features/home/hero-camera.json"
    lens = json.loads(file.read_text())[name]
    (px, py, pz), (tx, ty, tz) = lens["position"], lens["target"]
    hall.camera((px, -pz, py), (tx, -tz, ty), lens["angle"], (-lens["shift"], 0))


def _seats():
    for x, colour in ((-7, "blue"), (9, "red")):
        hall.chair(x, 18.5, 0, colour)


def _sunbeams():
    """A bright morning: broad light on the back wall, the boards and the table."""
    hall.light("SPOT", (-70, -40, 62), "#ffe3b4", 1100000, 4, (6, 40, 6), 0.95)
    hall.light("AREA", (0, -20, 64), "#ffe9c8", 120000, 80, (0, 30, 0))


def table_wide(night):
    """The landing page on a wide screen: the island on the right, calm wood and shade on the left."""
    _room(night)
    hall.table()
    island()
    _seats()
    _hero("wide")


def table_tall(night):
    """The landing page on a phone: the island fills the width, the windows stand behind it."""
    _room(night)
    hall.table()
    island()
    _seats()
    _hero("tall")


def door(night):
    """Home: in the open door, the table laid for four and the windows behind it."""
    _room(night)
    hall.table()
    island()
    _seats()
    for x, colour in ((-23, "orange"), (23, "white")):
        hall.chair(x, 0, 90 if x < 0 else -90, colour)
    if not night:
        _sunbeams()
    for side in (-1, 1):
        hall.door_leaf(side, 84)
    # Seen from outside: only the light of the hall falls on the door.
    hall.put(hall.box(200, 1, 90, hall.plain("#120a06", 1.0), 0), 0, -112, FLOOR)
    hall.put(hall.box(200, 60, 1, hall.plain("#120a06", 1.0), 0), 0, -100, 60)
    hall.camera((0, -106, 13), (0, 0, 9.5), 48, (-0.12, 0))


def gate(night):
    """Signing in, invitations and what went wrong: before the closed door, a lantern on each side."""
    stone = hall.surface("medieval_blocks_05", "#9a8468", 0.2, 0.7)
    y = -hall.WALL_Y
    hole = hall.arch(hall.DOOR["width"], hall.DOOR["height"], hall.DOOR["spring"], z=FLOOR + 0.01)
    hall.put(hall.wall_with([hole], 260, stone), 0, y - 2.5)
    trim = hall.surface("white_plaster_rough_01", "#a8947a", 0.55, 0.75)
    outer = hall.arch(hall.DOOR["width"] + 9, hall.DOOR["height"] + 5.5, hall.DOOR["spring"])
    inner = hall.arch(hall.DOOR["width"], hall.DOOR["height"], hall.DOOR["spring"])
    hall.put(hall.sheet(outer, 4, trim, 0.4, "trim", [inner]), 0, y - 6, FLOOR)
    for side in (-1, 1):
        hall.door_leaf(side)
        hall.put(hall.box(1, 9, 1, hall.iron(), 0.1), side * 32, y - 9, 25)
        hall.lantern(side * 32, y - 13, 14, True, 26000 if night else 0)
    for i in range(3):
        hall.put(hall.box(74 + i * 14, 10 + i * 8, 2, trim, 0.3), 0, y - 8 - i * 4, FLOOR - 2 - i * 2)
    hall.put(hall.box(400, 200, 1, hall.surface("medieval_blocks_05", "#4a3d30", 0.4, 0.6, 1.2), 0), 0, y - 100, FLOOR - 7)
    hall.world(("#a9c4e6", 0.9) if not night else ("#1a2a52", 0.45))
    if night:
        hall.light("SUN", (60, y - 90, 90), "#7f9be0", 0.5, 0.05, (0, y, 0))
    else:
        hall.light("SUN", (-70, y - 80, 80), "#ffe0b0", 4.2, 0.03, (0, y, 10))
    hall.camera((0, y - 92, 12), (0, y, 12), 62)


def hearth(night):
    """Waiting for rivals: the fire, and a chair in front of it."""
    _room(night)
    hall.chair(66, 2, -62, "blue")
    hall.chair(64, 38, -112, "red")
    hall.light("AREA", (20, 0, 50), "#ffdcb0", 26000 if not night else 3000, 40, (80, 20, 0))
    if not night:
        hall.light("POINT", (78, 20, FLOOR + 9), "#ff8a3c", 9000, 4)
    hall.camera((-6, -4, 6), (92, 23, -1), 60, (-0.16, 0))


def ledger(night):
    """The ranking: the book of the house, open under the window."""
    _room(night, chandelier=False)
    y = 34
    for i in range(6):
        hall.put(hall.box(78, 4.9, 1.4, hall.oak(0.85 + 0.05 * (i % 2)), 0.12), 0, y - 12 + i * 5, hall.TOP - 1.4)
    hall.book(10, y - 1, hall.TOP, -4)
    hall.quill(28, y + 6, hall.TOP)
    hall.shelf(36, hall.WALL_Y - 6, 12, 40, 3)
    hall.shelf(36, hall.WALL_Y - 6, 27, 40, 8)
    hall.put(hall.box(44, 1.6, 44, hall.oak(0.5, 90), 0.2), 36, hall.WALL_Y - 1.4, 6)
    for dx, high, r in ((0, 6, 0.95), (2.6, 4.2, 0.9), (-1.2, 3, 0.85)):
        hall.candle(-9 + dx, y + 7 - abs(dx), hall.TOP, high, r, True, 2600 if night and not dx else 0)
    if night:
        hall.light("SPOT", (-14, y + 4, 26), "#ffb468", 60000, 3, (10, y, 0), 0.8)
    else:
        hall.light("SPOT", (-40, y + 20, 44), "#ffe6bd", 200000, 2.5, (8, y, 0), 0.6)
    hall.camera((4, y - 34, 19), (4, y + 6, 3.5), 56, (-0.14, 0))


def board(night):
    """Friends: letters on the notice board."""
    _room(night, chandelier=False)
    hall.notice_board(20)
    for x, colour in ((-42, "blue"), (42, "red")):
        hall.shield(x, 19, 24, colour, 6)
        hall.put(hall.box(9, 3, 90, hall.oak(0.5, 90), 0.5), x, 22, FLOOR)
    hall.put(hall.box(120, 1.5, 24, hall.oak(0.45), 0.2), 0, 22, FLOOR)
    if night:
        for x in (-36, 36):
            hall.light("SPOT", (x, -20, 34), "#ffab5a", 90000, 3, (x * 0.3, 20, 18), 0.9)
    else:
        hall.light("SPOT", (-50, -34, 46), "#ffe6bd", 240000, 3, (0, 20, 18), 0.8)
    hall.camera((0, -50, 23), (0, 20, 23.5), 62, (-0.2, 0))


def shields(night):
    """The profile: the shields of those who play here, on the wall."""
    _room(night, chandelier=False)
    y = 30
    hall.boards(140, 70, y, seed=5)
    hall.put(hall.box(130, 3, 2.4, hall.oak(0.7), 0.4), 0, y - 1.4, 7)
    for x, z, colour, size in ((-9, 24, "blue", 7), (10, 25, "red", 7.4), (28, 23.5, "orange", 7), (45, 25, "white", 7.2)):
        hall.shield(x, y - 1.2, z, colour, size)
    if night:
        hall.light("SPOT", (4, -18, 32), "#ffbe7c", 130000, 4, (18, y, 20), 0.9)
        hall.light("AREA", (-14, -10, 34), "#ffd9b0", 9000, 12, (-6, y, 22))
    else:
        hall.light("SPOT", (-46, -14, 52), "#ffe6bd", 260000, 3, (14, y, 20), 0.8)
    hall.camera((4, -34, 23), (4, y, 23), 62, (-0.1, 0))


def wall(night):
    """The room: the back wall of the hall, a little out of focus, behind the chairs of the page."""
    _room(night, chandelier=False)
    # Candles on the wall between the windows: at night the hall glows behind the chairs.
    for x in (-72, -36, 0, 36, 72):
        hall.sconce(x, hall.WALL_Y - 3, 9, 15000 if night else 1500)
    if night:
        hall.light("AREA", (0, 6, 60), "#ff9a4a", 60000, 70, (0, hall.WALL_Y, 14))
    else:
        _sunbeams()
    hall.camera((0, -36, 13), (0, 40, 15), 66, blur=(34, 0.2))


def _dice(spots, scale=1.9):
    """The dice of the game, larger than on the board. (x, y, turn, tilt): the tilt chooses the number."""
    for x, y, turn, tilt, name in spots:
        found = hall.load("dice", (name,))
        hall.put(found[0], x, y, hall.TOP + 0.15 * scale, turn, tilt, scale)


def close_roll(night):
    """The first step of a turn: the dice on the wood, before the island."""
    _room(night)
    hall.table()
    island()
    _dice(((2.6, -7.5, 24, (0, 0), "die"), (3.7, -6.9, -18, (90, 0), "die_red")))
    hall.camera((1.2, -13.2, 3.6), (2.9, -5.6, 0.1), 34, blur=(6.6, 0.16))


def close_trade(night):
    """The second: cards of two players change hands over the coins."""
    _room(night)
    hall.table()
    island()
    art = Path(__file__).resolve().parents[3] / "frontend/public/assets3d/art/cards"
    for name, x, y, turn, lift in (("wool", 4.6, -8.4, 14, 0), ("wheat", 6.0, -8.9, -6, 0.03), ("brick", 3.1, -7.2, 38, 0.06)):
        hall.playing_card(art, name, x, y, hall.TOP + 0.2 + lift, turn)
    hall.camera((4.6, -14.6, 5.6), (4.8, -7.2, 0), 33, blur=(8.2, 0.2))


def close_build(night):
    """The third: a road and the settlement it leads to, from as close as a hand comes."""
    _room(night)
    island()
    hall.table()
    hall.camera((-0.9, -7.7, 2.5), (-1.75, -3.2, 0.12), 34, blur=(4.9, 0.3))


def _chair(colour):
    def scene(night):
        hall.chair(0, 0, 0, colour, 0)
        hall.world(("#cdd6e6", 0.55))
        hall.light("AREA", (-26, -30, 46), "#ffe9c8", 17000, 14, (0, 0, 20))
        hall.light("AREA", (30, -20, 22), "#ffb67a", 6000, 16, (0, 0, 18))
        hall.light("AREA", (0, 30, 50), "#dfe8ff", 7000, 14, (0, 0, 22))
        hall.camera((0, -62, 23), (0, 0, 23.0), 15.8)

    return scene


SHOTS = {
    # name: scene, width, height, exposure by day and by night
    "table-wide": (table_wide, 1920, 1200, 0.0, 0.35),
    "table-tall": (table_tall, 1080, 1080, 0.0, 0.35),
    "door": (door, 1920, 800, 0.2, 0.5),
    "gate": (gate, 1920, 1080, 0.0, 0.0),
    "hearth": (hearth, 1920, 800, 0.0, 0.0),
    "ledger": (ledger, 1920, 800, 0.0, 0.0),
    "board": (board, 1920, 800, 0.0, 0.0),
    "shields": (shields, 1920, 800, 0.0, 0.0),
    "close-roll": (close_roll, 1200, 900, 0.0, 0.3),
    "close-trade": (close_trade, 1200, 900, 0.0, 0.3),
    "close-build": (close_build, 1200, 900, 0.0, 0.3),
    "wall": (wall, 1600, 800, 0.0, 0.0),
    **{f"chair-{c or 'free'}": (_chair(c), 480, 520, 0.0, 0.0) for c in (None, *hall.PLAYERS)},
}

if __name__ == "__main__":
    name, mode, out, *rest = sys.argv[sys.argv.index("--") + 1 :]
    scene, width, height, day, night = SHOTS[name]
    size = int(rest[0]) if rest else width
    hall.fresh()
    scene(mode == "night")
    clear = name.startswith("chair")
    hall.shoot(out, size, round(height * size / width), int(rest[1]) if len(rest) > 1 else 64, night if mode == "night" else day, clear)
