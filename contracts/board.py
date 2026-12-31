"""Build board.json from section 3 of rules.md, and check that section against plain geometry."""

import re
from itertools import pairwise
from pathlib import Path

# A hex stands on a point. From its centre, clockwise from the top corner: x in half hex widths,
# y in half side lengths, downwards. Every point of the board is then a pair of integers.
CORNER_OFFSETS = [(0, -2), (1, -1), (1, 1), (0, 2), (-1, 1), (-1, -1)]
ROWS = [3, 4, 5, 4, 3]
LARGE_ROWS = [3, 4, 5, 6, 5, 4, 3]  # 5 and 6 players (R-BIG-1)
# Every frame that a board can have: hexes in each row, from the top. Rows next to each other differ by one.
# An expansion adds its own here. Numbers are bytes, so a frame has at most 254 corners and 254 edges, which
# is some 72 hexes. The number of hexes, corners or edges tells which frame a game has, so all of them differ.
FRAMES = {
    "small": ROWS,
    "large": LARGE_ROWS,
    "mareas_small": [5, 6, 7, 8, 7, 6, 5],
    "mareas_large": [7, 8, 9, 10, 9, 8, 7],
    "voyages_small": [6, 7, 8, 9, 8, 7, 6],
    "voyages_large": [8, 9, 10, 11, 10, 9, 8],
}
# Coast edges from each port of the large board to the next, clockwise from position 0 (R-BIG-4). The
# arrangement is ours: as even as 11 ports on 38 edges can be, and no two ports share a corner.
LARGE_PORT_STEPS = [3, 4, 3, 4, 3, 4, 3, 4, 3, 4, 3]
RESOURCES = ["wood", "brick", "wool", "wheat", "ore"]


def geometry(rows: list[int]) -> dict:
    """Hexes, corners, edges and coast of a board with these rows, numbered as section 3 of the rules says."""
    centres = [
        (max(rows) + 1 - count + 2 * column, 2 + 3 * row)
        for row, count in enumerate(rows)
        for column in range(count)
    ]
    points = sorted({(x + dx, y + dy) for x, y in centres for dx, dy in CORNER_OFFSETS}, key=lambda p: p[::-1])
    corner_at = {point: number for number, point in enumerate(points)}
    hexes = [[corner_at[x + dx, y + dy] for dx, dy in CORNER_OFFSETS] for x, y in centres]
    sides = [list(pairwise([*corners, corners[0]])) for corners in hexes]
    edges = sorted({tuple(sorted(side)) for hex_sides in sides for side in hex_sides})
    edge_at = {edge: number for number, edge in enumerate(edges)}
    hex_edges = [[edge_at[tuple(sorted(side))] for side in hex_sides] for hex_sides in sides]
    edge_hexes = [[h for h in range(len(hexes)) if e in hex_edges[h]] for e in range(len(edges))]

    # The coast runs clockwise, so follow each coast side in the direction of its only hex.
    following = dict(
        side for h in range(len(hexes)) for side, e in zip(sides[h], hex_edges[h], strict=True) if len(edge_hexes[e]) == 1
    )
    start = hexes[0][5]  # corner 3 on both boards of the base game
    coast = [start]
    while (corner := following[coast[-1]]) != start:
        coast.append(corner)

    corner_edges = [[e for e, edge in enumerate(edges) if c in edge] for c in range(len(points))]
    return {
        "hexes": [
            {
                "hex": h, "x": x, "y": y, "corners": hexes[h], "edges": hex_edges[h],
                "neighbours": [next((n for n in edge_hexes[e] if n != h), None) for e in hex_edges[h]],
            }
            for h, (x, y) in enumerate(centres)
        ],
        "corners": [
            {
                "corner": c, "x": x, "y": y, "hexes": [h for h in range(len(hexes)) if c in hexes[h]], "edges": corner_edges[c],
                "neighbours": sorted(end for e in corner_edges[c] for end in edges[e] if end != c),
            }
            for c, (x, y) in enumerate(points)
        ],
        "edges": [
            {
                "edge": e, "corners": [a, b], "hexes": edge_hexes[e],
                "neighbours": sorted({*corner_edges[a], *corner_edges[b]} - {e}), "coast": len(edge_hexes[e]) == 1,
            }
            for e, (a, b) in enumerate(edges)
        ],
        "coast_corners": coast,
        "coast_edges": [edge_at[tuple(sorted(side))] for side in pairwise([*coast, coast[0]])],
    }  # fmt: skip


def build(rules: str) -> dict:
    small, large = geometry(ROWS), geometry(LARGE_ROWS)
    section = rules.split("\n## 3.")[1].split("\n## 4.")[0]
    table = {
        int(number): [int(corner) for corner in corners.split()]
        for number, corners in re.findall(r"\| (\d+) \| (\d+(?: \d+){5}) (?=\|)", section)
    }
    assert table == {h["hex"]: h["corners"] for h in small["hexes"]}, "rules.md: the corners of each hex do not match the geometry"
    written = re.search(r"The coast, clockwise.*?`([\d ]+)`", section)
    assert written and [int(corner) for corner in written[1].split()] == small["coast_corners"], "rules.md: the coast does not match"
    assert sizes(small) == [19, 54, 72, 30] and sizes(large) == [30, 80, 109, 38], "wrong number of corners, edges or coast corners"
    pays = dict(re.findall(r"(\w+) (?:produces )?(wood|brick|wool|wheat|ore)\b", rules_line(rules, "R-COMP-3").lower()))
    costs = {
        item.split()[0]: {r: int(n[0]) if (n := re.findall(rf"(\d) {r}", cost)) else 0 for r in RESOURCES}
        for item, cost in re.findall(r"^\| (road|settlement|city|development card) \| (\d .*?) \|$", rules, re.M)
    }
    counts = [size for rows in FRAMES.values() for size in sizes(geometry(rows))[:3]]
    assert len(set(counts)) == len(counts) and max(counts) <= 254, f"frames cannot be told apart, or are too large: {counts}"
    assert all(abs(a - b) == 1 for rows in FRAMES.values() for a, b in pairwise(rows)), "rows of a frame that do not fit together"
    positions = [sum(LARGE_PORT_STEPS[:i]) for i in range(len(LARGE_PORT_STEPS))]
    assert sum(LARGE_PORT_STEPS) == len(large["coast_edges"]), "the ports do not go once around the coast"
    large["port_edges"] = [large["coast_edges"][position] for position in positions]
    return {
        **small,
        "terrain_resources": {terrain: pays[terrain] for terrain in ["forest", "hills", "pasture", "fields", "mountains"]},
        "costs": {item: costs[item] for item in ["road", "settlement", "city", "development"]},
        "pips": [0 if number in (0, 1, 7) else 6 - abs(7 - number) for number in range(13)],
        "pieces": dict(zip(["road", "settlement", "city"], constant(rules, "Roads, settlements, cities per player"), strict=True)),
        "points_to_win": constant(rules, "Points to win")[0],
        "large": large,
        "frames": FRAMES,
        "mareas": {"ship": cards(wood=1, wool=1), "strike": cards(wood=1, ore=1), "ships": 15, "points_to_win": mareas_targets()},
    }  # fmt: skip


def mareas_targets() -> dict:
    """The points that win each scenario, from the table of R-MAR-1."""
    text = (Path(__file__).parent / "mareas.md").read_text()
    return {name: int(points) for name, points in re.findall(r"^\| `(\w+)` \| (\d+) \|", text, re.M)}


def cards(**some: int) -> dict:
    return {r: some.get(r, 0) for r in RESOURCES}


def sizes(board: dict) -> list[int]:
    return [len(board[part]) for part in ["hexes", "corners", "edges", "coast_edges"]]


def constant(rules: str, name: str) -> list[int]:
    """A row of the table in section 15."""
    row = re.search(rf"^\| {name} \| ([\d, ]+) \|", rules, re.M)
    assert row, f"rules.md: no constant {name}"
    return [int(value) for value in row[1].split(",")]


def rules_line(rules: str, rule: str) -> str:
    return next(line for line in rules.splitlines() if line.startswith(f"- **{rule}**"))
