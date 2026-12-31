"""The board, the bytes of chance and the words of Murallas, written from contracts/rules.md and contracts/murallas.md.

Nothing here comes from the engine or from board.json: the same mistake in both would hide itself.
"""

RESOURCES = ["wood", "brick", "wool", "wheat", "ore"]
GOODS = ["tile", "ale", "steel"]
CARDS = RESOURCES + GOODS
QUARTERS = ["works", "fair", "watch"]
GOOD_OF = dict(zip(QUARTERS, GOODS, strict=True))
YIELD = {"forest": "wood", "hills": "brick", "pasture": "wool", "fields": "wheat", "mountains": "ore"}
MADE_ON = {"tile": "hills", "ale": "fields", "steel": "mountains"}  # R-SHOP-1
EDICTS = {  # section 8, in its order. There are 3 copies of each (R-MUR-5)
    "works": ["road_crew", "masons", "good_seam", "full_kilns"],
    "fair": ["market_day", "toll", "town_feast", "caravan"],
    "watch": ["alarm_bell", "levy", "ambush", "scouts"],
}
ALL_EDICTS = [card for kind in EDICTS.values() for card in kind]
KIND_OF = {card: quarter for quarter, kind in EDICTS.items() for card in kind}
DEVELOPMENT = ["knight", "victory_point", "road_building", "year_of_plenty", "monopoly"]
PLAYABLE = [card for card in DEVELOPMENT if card != "victory_point"]
COLOURS = ["blue", "red", "orange", "white", "green", "brown"]


class Bytes:
    """O-RAND-1 and O-RAND-2."""

    def __init__(self, text):
        self.bytes, self.at = bytes.fromhex(text), 0

    def draw(self, n):
        self.at += 4
        assert self.at <= len(self.bytes), "the rules need more bytes than the contract gives"
        return int.from_bytes(self.bytes[self.at - 4 : self.at], "big") % n

    def shuffled(self, items):
        items = list(items)
        for i in range(len(items) - 1, 0, -1):
            j = self.draw(i + 1)
            items[i], items[j] = items[j], items[i]
        return items


class Map:
    """Section 3 of rules.md. A corner is a point where hexes meet, numbered by height and then across."""

    def __init__(self, seats):
        rows = [3, 4, 5, 4, 3] if seats < 5 else [3, 4, 5, 6, 5, 4, 3]
        centres = [(max(rows) - n + 2 * i, 3 * r) for r, n in enumerate(rows) for i in range(n)]
        around = [[(x, y - 2), (x + 1, y - 1), (x + 1, y + 1), (x, y + 2), (x - 1, y + 1), (x - 1, y - 1)] for x, y in centres]
        points = sorted({p for one in around for p in one}, key=lambda p: (p[1], p[0]))
        number = {p: i for i, p in enumerate(points)}
        self.corners = [[number[p] for p in one] for one in around]  # of each hex, clockwise from the top
        sides = [tuple(sorted((c[i], c[(i + 1) % 6]))) for c in self.corners for i in range(6)]
        self.ends = sorted(set(sides))  # of each edge
        self.edges_at = [[e for e, ends in enumerate(self.ends) if c in ends] for c in range(len(points))]
        self.next_to = [[a + b - c for a, b in (self.ends[e] for e in self.edges_at[c])] for c in range(len(points))]
        self.hexes_at = [[h for h, corners in enumerate(self.corners) if c in corners] for c in range(len(points))]
        self.beside = [{other for other, theirs in enumerate(self.corners) if len(set(one) & set(theirs)) == 2} for one in self.corners]  # hexes that share an edge
        self.near = [sorted(set().union(one, *(self.beside[h] for h in one)) - {at}) for at, one in enumerate(self.beside)]  # R-BAN-3: 1 or 2 steps away
        shore = {side for side in self.ends if sides.count(side) == 1}
        coast = [3, 0]  # clockwise
        while len(coast) < len(shore):
            coast.append(next(c for c in self.next_to[coast[-1]] if tuple(sorted((c, coast[-1]))) in shore and c != coast[-2]))
        self.coast = [self.ends.index(tuple(sorted((c, coast[(i + 1) % len(coast)])))) for i, c in enumerate(coast)]


LETTERS = [5, 2, 6, 3, 8, 10, 9, 12, 11, 4, 8, 10, 9, 4, 5, 6, 3, 11]  # R-VAR-4
OUTER, INNER = [2, 1, 0, 3, 7, 12, 16, 17, 18, 15, 11, 6], [5, 4, 8, 13, 14, 10]  # R-VAR-5, from hex 2
FRAMES = [[(0, "any"), (3, "wool")], [(2, "any")], [(0, "any"), (3, "brick")], [(2, "wood")], [(0, "any"), (3, "wheat")], [(2, "ore")]]  # R-VAR-2


def lay_board(map_, seats, chance):
    """O-RAND-3 and O-BIG-3, up to the deck."""
    if seats < 5:
        frames = chance.shuffled(FRAMES)
        ports = [(5 * slot + offset, kind) for slot, frame in enumerate(frames) for offset, kind in frame]
        terrains = chance.shuffled(["forest"] * 4 + ["hills"] * 3 + ["pasture"] * 4 + ["fields"] * 4 + ["mountains"] * 3 + ["desert"])
        turn = chance.draw(6)  # the starts 2, 0, 7, 16, 18, 11 lie on the outer ring in this order, two steps apart
        order = OUTER[2 * turn :] + OUTER[: 2 * turn] + INNER[turn:] + INNER[:turn] + [9]
        letters = iter(LETTERS)
        numbers = {h: next(letters) for h in order if terrains[h] != "desert"}
    else:
        terrains = chance.shuffled(["forest"] * 6 + ["pasture"] * 6 + ["fields"] * 6 + ["hills"] * 5 + ["mountains"] * 5 + ["desert"] * 2)
        discs = iter(chance.shuffled([2, 2] + [n for n in range(3, 12) if n != 7 for _ in range(3)] + [12, 12]))
        numbers = {h: next(discs) for h in range(30) if terrains[h] != "desert"}
        kinds = chance.shuffled(["any"] * 5 + ["wood", "brick", "wool", "wool", "wheat", "ore"])
        ports = list(zip([0, 3, 7, 10, 14, 17, 21, 24, 28, 31, 35], kinds, strict=True))
    hexes = [{"type": "desert"} if t == "desert" else {"type": "land", "terrain": t, "number": numbers[h]} for h, t in enumerate(terrains)]
    lying = sorted((map_.coast[at], kind) for at, kind in ports)
    return {"hexes": hexes, "ports": [{"type": "any", "edge": e} if kind == "any" else {"type": "resource", "edge": e, "resource": kind} for e, kind in lying]}


def deck_of(seats):
    """O-RAND-4 and R-BIG-3, before the shuffle."""
    counts = [14, 5, 2, 2, 2] if seats < 5 else [20, 5, 3, 3, 3]
    return [card for card, n in zip(DEVELOPMENT, counts, strict=True) for _ in range(n)]


def cards(of=None, **more):
    """A set of cards as JSON has it: every resource, and a good only if there is one."""
    of = (of or {}) | more
    return {c: of.get(c, 0) for c in RESOURCES} | {g: of[g] for g in GOODS if of.get(g)}


def none_of(kinds):
    return dict.fromkeys(kinds, 0)
