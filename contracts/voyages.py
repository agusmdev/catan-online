"""The numbers and the scenarios of Voyages, read from voyages.md, and the proof that every map can be played.

tools/contracts calls it: it writes rules.json for the browser and tables.blood for the engine.

    python3 contracts/voyages.py    print every map
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

import board

ROOT = Path(__file__).resolve().parent.parent
RULES = ROOT / "contracts" / "voyages.md"
FRAMES = {size: board.FRAMES[f"voyages_{size}"] for size in ["small", "large"]}
MOST_PLAYERS = {"small": 4, "large": 6}
SIGNS = {"h": "home", ".": "sea", "S": "infirmary", "n": "near", "f": "far"}
KINDS = ["sea", "land", "den", "village", "grove"]
MISSIONS = ["charts", "dens", "blooms", "trust"]
PEOPLES = 4
IN_BASE = {"road", "settlement", "roads", "settlements", "wharves"}  # the engine has them from the base game


@dataclass
class Map:
    hexes: list[str]  # the values of SIGNS
    pools: dict[str, dict[str, int]]  # region -> kind -> how many hexes


@dataclass
class Scenario:
    code: str
    name: str
    missions: list[str]
    raiders: bool
    points: int
    maps: dict[str, Map]


def scenarios(rules: str) -> list[Scenario]:
    section = rules.split("\n## 9.")[1].split("\n## 10.")[0]
    return [scenario(part) for part in section.split("\n### ")[1:]]


def scenario(text: str) -> Scenario:
    head = re.match(r"`(\w+)`: (.+)", text)
    facts = re.search(r"^Missions: ([\w, ]+)\. Raiders: (yes|no)\. Points to win: (\d+)\.$", text, re.M)
    assert head and facts, f"voyages.md: scenario without a head or its facts: {text[:40]!r}"
    maps = {}
    for size, rows in re.findall(r"```(small|large)\n(.*?)\n```", text, re.S):
        lines = [row.split() for row in rows.splitlines()]
        assert [len(row) for row in lines] == FRAMES[size], f"{head[1]} {size}: rows of {[len(row) for row in lines]}"
        pools = {
            region: dict(zip(KINDS, map(int, counts.split("|")), strict=True))
            for region, counts in re.findall(rf"^\| {size} \| (near|far) \| ([\d| ]+) \|$", text, re.M)
        }
        maps[size] = Map([SIGNS[sign] for row in lines for sign in row], pools)
    return Scenario(head[1], head[2], facts[1].split(", "), facts[2] == "yes", int(facts[3]), maps)


def problems(one: Scenario, size: str) -> list[str]:
    """What stops this map from being played as the rules promise."""
    here, geometry = one.maps[size], board.geometry(FRAMES[size])
    around = [[n for n in h["neighbours"] if n is not None] for h in geometry["hexes"]]
    where = {kind: [h for h, k in enumerate(here.hexes) if k == kind] for kind in SIGNS.values()}
    found = []

    # R-VOY-81: one known sea, and every uncharted hex on it. The home island must touch it too.
    reached, edge = {where["sea"][0]}, [where["sea"][0]]
    while edge:
        for n in around[edge.pop()]:
            if here.hexes[n] == "sea" and n not in reached:
                reached.add(n)
                edge.append(n)
    if len(reached) != len(where["sea"]):
        found.append(f"known sea in pieces: {sorted(set(where['sea']) - reached)}")
    for h in [*where["near"], *where["far"], *where["infirmary"]]:
        if not reached.intersection(around[h]):
            found.append(f"hex {h} touches no known sea")

    # The pools fill the regions, and hold what the missions need and nothing else.
    total = dict.fromkeys(KINDS, 0)
    for region in ["near", "far"]:
        pool = here.pools.get(region, dict.fromkeys(KINDS, 0))
        if sum(pool.values()) != len(where[region]):
            found.append(f"{region}: a pool of {sum(pool.values())} for {len(where[region])} hexes")
        for kind in KINDS:
            total[kind] += pool[kind]
    for kind, mission in [("den", "dens"), ("village", "trust"), ("grove", "blooms")]:
        if (total[kind] > 0) != (mission in one.missions):
            found.append(f"{total[kind]} hexes of {kind} with missions {one.missions}")
    if total["village"] not in (0, PEOPLES):
        found.append(f"{total['village']} villages for {PEOPLES} peoples")
    if len(where["infirmary"]) != ("blooms" in one.missions):
        found.append("the infirmary and the mission blooms go together")
    if "dens" in one.missions and not one.raiders:
        found.append("dens without raiders")
    if not set(one.missions) <= set(MISSIONS):
        found.append(f"unknown mission in {one.missions}")

    # Whatever the others did, the last player still has a corner in both rounds of setup. A building takes its own
    # corner and those next to it (R-BLD-6), so count the most that one can take from the corners in question.
    players = MOST_PLAYERS[size]
    corners = {c["corner"]: {c["corner"], *c["neighbours"]} for c in geometry["corners"] if set(c["hexes"]) & set(where["home"])}
    coast = {c for c in corners if set(geometry["corners"][c]["hexes"]) & set(where["sea"])}
    for name, open_corners, placed in [("coast", coast, players - 1), ("home", set(corners), 2 * players - 1)]:
        taken = max(len(corners[c] & open_corners) for c in open_corners)
        if len(open_corners) <= taken * placed:
            found.append(f"{len(open_corners)} {name} corners are too few when each of {placed} buildings takes {taken}")
    return found


def draw(one: Scenario, size: str) -> str:
    signs = {kind: sign for sign, kind in SIGNS.items()}
    rows, at = [], 0
    for count in FRAMES[size]:
        rows.append(" " * (max(FRAMES[size]) - count) + " ".join(signs[k] for k in one.maps[size].hexes[at : at + count]))
        at += count
    return "\n".join(rows)


# ---- Numbers


def rows_of(rules: str, rule: str) -> dict[str, str]:
    """The table under a rule, as first column -> the rest."""
    table = rules.split(f"- **{rule}**")[1].split("\n\n", 2)[1]
    rows = [[cell.strip() for cell in line.strip("|").split("|")] for line in table.splitlines()[2:]]
    return {row[0].strip("`"): " | ".join(row[1:]) for row in rows}


def costs(rules: str) -> dict[str, dict[str, int]]:
    return {
        item: {r: int(n[1]) if (n := re.search(rf"(\d) {r}", cost)) else 0 for r in board.RESOURCES}
        for item, cost in rows_of(rules, "R-VOY-2").items()
    }


# Name of the constant -> row of R-VOY-3, and which of its values.
NUMBERS = {
    "roads": ("Roads, settlements, wharves, ships per player", 0),
    "settlements": ("Roads, settlements, wharves, ships per player", 1),
    "wharves": ("Roads, settlements, wharves, ships per player", 2),
    "ships": ("Roads, settlements, wharves, ships per player", 3),
    "holds": ("Holds of a ship", 0),
    "holds_settlers": ("Holds that settlers, crew, a crate and a bloom take", 0),
    "holds_other": ("Holds that settlers, crew, a crate and a bloom take", 1),
    "crate_cards": ("Cards in a crate", 0),
    "movement": ("Movement of a ship in a voyage", 0),
    "wind_movement": ("Movement from a fair wind, and its price in silver", 0),
    "wind_price": ("Movement from a fair wind, and its price in silver", 1),
    "silver_start": ("Silver at the start", 0),
    "silver_nothing": ("Silver for a roll that gives nothing", 0),
    "silver_most": ("Most silver a player can hold", 0),
    "card_price": ("Price of a card in silver, and most cards bought in a turn", 0),
    "cards_most": ("Price of a card in silver, and most cards bought in a turn", 1),
    "toll": ("Toll in silver", 0),
    "rate": ("Rate of the supply", 0),
    "chase_total": ("Total that drives off a raider, and its reward in silver", 0),
    "chase_silver": ("Total that drives off a raider, and its reward in silver", 1),
    "chart_silver": ("Silver for each land hex charted", 0),
    "bloom_silver": ("Silver for each bloom delivered", 0),
    "crates_most": ("Crates that one player can give to one village", 0),
    "raiders_small": ("Raiders with 3 or 4 players, and with 5 or 6", 0),
    "raiders_large": ("Raiders with 3 or 4 players, and with 5 or 6", 1),
}


def numbers(rules: str) -> dict[str, int]:
    rows = rows_of(rules, "R-VOY-3")
    assert set(rows) == {row for row, _ in NUMBERS.values()}, "voyages.md: a row of R-VOY-3 that nobody reads, or none"
    values = {name: int(rows[row].split(",")[at]) for name, (row, at) in NUMBERS.items()}
    base = json.loads((ROOT / "contracts" / "board.json").read_text())
    same = {"road": values["roads"], "settlement": values["settlements"], "city": values["wharves"]}
    assert base["pieces"] == same, "voyages.md: roads, settlements and wharves are those of the base game, with a wharf for a city"
    assert all(costs(rules)[item] == base["costs"][item] for item in ["road", "settlement"]), "voyages.md: cost of a road or a settlement"
    return values


def milestones(rules: str) -> dict[str, list[int]]:
    rows = {mission: [int(n) for n in steps.split("|")] for mission, steps in rows_of(rules, "R-VOY-50").items()}
    assert list(rows) == MISSIONS and all(steps == sorted(set(steps)) for steps in rows.values()), "voyages.md: R-VOY-50"
    return rows


# ---- Files


def as_json(rules: str) -> dict:
    """For the browser: what a player reads about a scenario, and the numbers of the rules."""
    return {
        "costs": costs(rules),
        "numbers": numbers(rules),
        "milestones": milestones(rules),
        "scenarios": {
            one.code: {
                "missions": one.missions,
                "raiders": one.raiders,
                "points": one.points,
                "maps": {
                    size: {"rows": draw(one, size).replace(" ", "").split("\n"), "pools": here.pools}
                    for size, here in one.maps.items()
                },
            }
            for one in scenarios(rules)
        },
    }  # fmt: skip


def camel(name: str) -> str:
    return "".join(part.capitalize() for part in name.split("_"))


def as_blood(rules: str) -> str:
    out = [
        "// Generated by tools/contracts from contracts/voyages.md. Do not edit.",
        "namespace engine",
        "",
        "/// Numbers of R-VOY-3.",
        *(f"pub const VOYAGES_{name.upper()}: u8 = {value}" for name, value in numbers(rules).items() if name not in IN_BASE),
        "",
        "/// Costs of R-VOY-2.",
        *(f"pub const VOYAGES_COST_{item.upper()}: ResourceCounts = ResourceCounts {{ by: {[*cost.values(), 0, 0, 0]} }}" for item, cost in costs(rules).items() if item not in IN_BASE),
        "",
        "/// Steps that give the first, second and third point (R-VOY-50). Indexed by `VoyagesMission.index()`.",
        f"pub const VOYAGES_MILESTONES: [[u8; 3]; 4] = {list(milestones(rules).values())}",
        "",
        "/// How many hexes of each kind a region has (R-VOY-80).",
        "@derive(Copy)",
        "pub struct VoyagesPool { pub sea: u8, pub land: u8, pub den: u8, pub village: u8, pub grove: u8 }",
        "",
        "/// One sign for each hex, as in section 9 of the rules, without spaces.",
        "pub struct VoyagesMap { pub hexes: str, pub near: VoyagesPool, pub far: VoyagesPool }",
        "",
    ]  # fmt: skip
    everything = scenarios(rules)

    def table(head: str, value) -> None:
        out.extend([head, "    match scenario {", *(f"        .{camel(one.code)} => {value(one)}" for one in everything), "    }", "}", ""])

    def one_map(one: Scenario, size: str) -> str:
        pools = [f"VoyagesPool {{ {', '.join(f'{k}: {one.maps[size].pools.get(region, {}).get(k, 0)}' for k in KINDS)} }}" for region in ["near", "far"]]
        return f'VoyagesMap {{ hexes: "{re.sub(r"\s", "", draw(one, size))}", near: {pools[0]}, far: {pools[1]} }}'

    table("pub fn voyages_points_to_win(scenario: VoyagesScenario) -> u32 {", lambda one: one.points)
    table("pub fn voyages_has_raiders(scenario: VoyagesScenario) -> bool {", lambda one: str(one.raiders).lower())
    table("/// Whether the scenario has each mission. Indexed by `VoyagesMission.index()`.\npub fn voyages_missions(scenario: VoyagesScenario) -> [bool; 4] {", lambda one: str([m in one.missions for m in MISSIONS]).lower())
    for size in FRAMES:
        table(f"pub fn voyages_map_{size}(scenario: VoyagesScenario) -> VoyagesMap {{", lambda one, size=size: one_map(one, size))
        around = [[n for n in h["neighbours"] if n is not None] for h in board.geometry(FRAMES[size])["hexes"]]
        out.append(f"/// The hexes next to each hex of the {size} map.")
        out.append(f"pub const VOYAGES_{size.upper()}_AROUND: [Ids; {len(around)}] = [")
        out.extend(f"    Ids {{ at: 0, end: {len(row)}, ids: {row + [0] * (6 - len(row))} }}," for row in around)
        out.extend(["]", ""])
    return "\n".join(out)


def check(rules: str) -> None:
    everything = scenarios(rules)
    codes = [one.code for one in everything]
    assert len(set(codes)) == len(codes), "voyages.md: a scenario twice"
    for one in everything:
        assert set(one.maps) == set(FRAMES), f"{one.code}: maps for {sorted(one.maps)}"
    wrong = [f"{one.code} {size}: {problem}" for one in everything for size in FRAMES for problem in problems(one, size)]
    assert not wrong, "voyages.md: " + "; ".join(wrong)


if __name__ == "__main__":
    text = RULES.read_text()
    for one in scenarios(text):
        for size in FRAMES:
            print(f"{one.code} {size}\n{draw(one, size)}\n")
    check(text)
