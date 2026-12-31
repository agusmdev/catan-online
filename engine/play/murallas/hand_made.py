#!/usr/bin/env python3
"""States made by hand, and what the contract says must come of them. The expected results were worked out on paper.

The referee is checked before the engine is: a random game only says that two implementations agree. The board is the one
of R-FIX-2 and R-FIX-3, because rules.md prints it. Run it alone: it needs no engine. With `--engine` the library that
main.py plays against must answer each move and each error of these situations with the same bytes.
"""

import sys

import referee as rules
import sight
from table import ALL_EDICTS, DEVELOPMENT, cards, none_of

HEXES = """desert; fields 8; pasture 11; hills 6; pasture 3; forest 4; mountains 9; forest 10; fields 5; hills 12; forest 11;
pasture 5; fields 2; hills 9; mountains 4; forest 8; mountains 6; fields 3; pasture 10"""
PORTS = [((0, 3), None), ((1, 5), "wool"), ((10, 15), None), ((11, 16), "ore"), ((26, 32), None), ((33, 38), "wheat"), ((42, 46), "brick"), ((47, 51), None), ((49, 52), "wood")]
TESTS = []
ENGINE = None  # a main.Library, with --engine


def test(function):
    TESTS.append(function)
    return function


def edge(a, b):
    return rules.Referee(blank()).map.ends.index((min(a, b), max(a, b)))


def blank(seats=3):
    config = {"mode": "variable", "colours": ["blue", "red", "orange", "white", "green", "brown"][:seats]}
    return rules.Referee.new(config, "00" * 416).state


def table(seats=3, cities="", settlements="", roads="", hands=(), number=1, active=0, phase="main", robber=0, development=(), **part):
    """`cities="0:8 0:23"` gives two cities to seat 0, `roads="0:8-13"` a road. The rest of `part` goes into the expansion.

    Of each kind the first edict lies open, unless `board` says otherwise."""
    state = blank(seats)
    one = rules.Referee(state)
    if seats < 5:
        lands = [line.split() for line in HEXES.replace("\n", " ").split(";")]
        state["board"]["hexes"] = [{"type": "desert"} if len(x) == 1 else {"type": "land", "terrain": x[0], "number": int(x[1])} for x in lands]
        state["board"]["ports"] = [{"type": "any", "edge": one.map.ends.index(e)} if kind is None else {"type": "resource", "edge": one.map.ends.index(e), "resource": kind} for e, kind in PORTS]
        state["robber"] = robber
    for text, piece in ((cities, "city"), (settlements, "settlement")):
        for seat, corner in (x.split(":") for x in text.split()):
            state["buildings"][int(corner)] = {"seat": int(seat), "piece": piece}
    for seat, ends in (x.split(":") for x in roads.split()):
        state["roads"][one.map.ends.index(tuple(sorted(map(int, ends.split("-")))))] = int(seat)
    for seat, held in enumerate(hands):
        one.gain(seat, held)
    for seat, held in enumerate(development):
        for card in held:
            state["deck"].remove(card)
            state["players"][seat]["development"][card] += 1
    turn = {"number": number, "first": 0, "active": active, "development_played": False, "bought": none_of(DEVELOPMENT)}
    state["phase"] = {"type": "roll", "turn": turn} if phase == "roll" else {"type": "main", "turn": turn, "dice": [1, 1], "trade": {"offer": None, "proposals": []}}
    mine = state["expansion"]
    mine["banners"] = [{"hex": hex_, "seat": seat, "rank": rank} for hex_, seat, rank in sorted(part.pop("banners", []))]
    for key in ("quarters", "landmarks", "raid", "board", "proclaimed", "turn"):
        mine[key] |= part.pop(key, {})
    mine |= part
    return rules.Referee(state)


def luck(*numbers):
    return "".join(f"{n:08x}" for n in numbers).ljust(80, "0")


def ask(one, seat, move, entropy, no=None):
    """Plays the move, or expects the error `no`, and wants the same from the engine if there is one."""
    if ENGINE is None:
        return None if no else one.play(seat, move, entropy)
    import main

    data = b'{"state":%b,"seat":%d,"move":%b,"entropy":"%b"}' % (main.compact(one.state), seat, main.compact(move), entropy.encode())
    got, want = ENGINE.call("engine_apply", data), main.answer_to(one, seat, move, entropy)
    return main.compare(got, want, f"the engine, {main.name_of(move)}")


def roll(one, a, b, *draws):
    seat = one.active()
    assert one.verdict(seat, {"type": "roll_dice"}) is None
    ask(one, seat, {"type": "roll_dice"}, luck(a - 1, b - 1, *draws))
    return told(one)


def do(one, move, *draws, seat=None):
    seat = one.active() if seat is None else seat
    no = one.verdict(seat, move)
    assert no is None, f"{move} is refused: {no}"
    ask(one, seat, move, luck(*draws))
    return told(one)


def told(one):
    """The events in short: the type, then the values."""
    events = [e["event"]["event"] if e["type"] == "expansion" else e for e in one.log]
    return [(e["type"], *(v for k, v in e.items() if k != "type")) for e in events]


def error(one, move, *want, seat=None):
    seat = one.active() if seat is None else seat
    got = one.verdict(seat, move)
    assert got == want, f"{move}: {got}, not {want}"
    ask(one, seat, move, luck(), no=want)


def equal(got, want):
    assert got == want, f"\n   got {got}\n  want {want}"


def listed(one, kind, seat=None):
    """The moves of Murallas of one kind that the seat may make, without their type. For an edict, what it needs."""
    moves = [m["move"]["move"] for m in sight.legal_moves(one, one.active() if seat is None else seat) if m["type"] == "expansion"]
    if kind in ALL_EDICTS:
        moves = [m["edict"] for m in moves if m["type"] == "proclaim"]
    return [tuple(v for k, v in m.items() if k != "type") for m in moves if m["type"] == kind]


wrap, proclaim = sight.wrap, sight.proclaim
END = {"type": "end_turn"}
WEALTH = {"wood": 5, "brick": 5, "wool": 5, "wheat": 5, "ore": 5, "tile": 5, "ale": 5, "steel": 5}

# Corners used below, with their hexes: 8 (0 desert, 1 fields, 4 pasture), 23 (4 pasture, 8 fields, 9 hills),
# 44 (13 hills, 16 mountains, 17 fields), 20 (6 mountains, 11 pasture), 36 (10 forest, 14 mountains, 15 forest),
# 1 (1 fields, a wool port), 0 (0 desert, a 3:1 port), 50 (18 pasture). None is one edge away from another.


@test
def a_workshop():
    """R-SHOP-1 and R-SHOP-2: 1 wood and 1 card of the terrain, once in each city and turn. The robber does not matter."""
    one = table(cities="0:44 0:23", hands=[{"wood": 3, "brick": 1, "ore": 1, "wheat": 1}], robber=13)
    equal(listed(one, "make"), [(23, "tile"), (23, "ale"), (44, "tile"), (44, "ale"), (44, "steel")])
    equal(do(one, wrap("make", corner=44, good="steel")), [("good_made", 0, 44, "steel")])
    equal((one.hand(0), one.state["supply"]["steel"], one.part["turn"]["worked"]), (cards(wood=2, brick=1, wheat=1, steel=1), 13, [44]))
    error(one, wrap("make", corner=44, good="tile"), "illegal_target", "R-SHOP-1")
    do(one, wrap("make", corner=23, good="ale"))
    equal((one.hand(0), one.part["turn"]["worked"]), (cards(wood=1, brick=1, ale=1, steel=1), [23, 44]))


@test
def no_workshop():
    """R-SHOP-1, R-SHOP-2 and R-RUIN-2: not in a settlement, a ruin, the city of another, or without the terrain."""
    one = table(cities="0:44 1:8 0:50", settlements="0:23", ruins=[44], hands=[WEALTH])
    for corner in (44, 8, 50, 23, 30):
        error(one, wrap("make", corner=corner, good="ale"), "illegal_target", "R-SHOP-1")
    one = table(cities="0:44", hands=[{"wood": 1}])
    one.gain(1, {"tile": 14})
    error(one, wrap("make", corner=44, good="tile"), "not_enough_cards", "R-SHOP-1")  # before the supply is looked at
    one.gain(0, {"brick": 1})
    error(one, wrap("make", corner=44, good="tile"), "supply_empty", "R-SHOP-2")
    error(one, wrap("make", corner=54, good="tile"), "malformed_move", "O-MOVE-1")


@test
def works_save_the_wood():
    """R-QUART-3: only in their own city, and not in a ruin."""
    one = table(cities="0:44 0:23", quarters={"works": [44]}, hands=[{"brick": 2}])
    equal(listed(one, "make"), [(44, "tile")])
    do(one, wrap("make", corner=44, good="tile"))
    equal(one.hand(0), cards(brick=1, tile=1))
    error(one, wrap("make", corner=23, good="tile"), "not_enough_cards", "R-SHOP-1")


@test
def three_quarters():
    """R-QUART-1, R-QUART-2 and R-QUART-4: 1, 1 and 2 goods in any order, and a point for the third."""
    one = table(cities="0:44 0:23", hands=[{"steel": 1, "tile": 1, "ale": 2}])
    equal(do(one, wrap("open_quarter", corner=44, quarter="watch")), [("quarter_opened", 0, 44, "watch")])
    error(one, wrap("open_quarter", corner=44, quarter="watch"), "illegal_target", "R-QUART-1")
    do(one, wrap("open_quarter", corner=44, quarter="works"))
    equal((one.hand(0), one.public_points(0), one.splendour(44)), (cards(ale=2), 4, 2))
    do(one, wrap("open_quarter", corner=44, quarter="fair"))
    equal((one.count(0), one.public_points(0), one.splendour(44)), (0, 5, 3))
    one.gain(0, {"steel": 1})
    do(one, wrap("open_quarter", corner=23, quarter="watch"))  # the first of that city
    equal(one.count(0), 0)
    one = table(cities="0:44 1:23", settlements="0:8", quarters={"works": [44], "watch": [44]}, hands=[{"ale": 1, "tile": 1}])
    error(one, wrap("open_quarter", corner=44, quarter="fair"), "not_enough_cards", "R-QUART-2")
    for corner in (8, 23):
        error(one, wrap("open_quarter", corner=corner, quarter="works"), "illegal_target", "R-QUART-1")


@test
def a_landmark():
    """R-MARK-1 and R-MARK-2: 1 good of each kind, 2 points, once in the game."""
    one = table(cities="0:44 0:23 0:8", quarters={"works": [23, 44], "fair": [44]}, hands=[{"tile": 3, "ale": 3, "steel": 2}])
    equal(listed(one, "build_landmark"), [(23, "works"), (44, "works"), (44, "fair")])
    error(one, wrap("build_landmark", corner=8, quarter="works"), "illegal_target", "R-MARK-1")
    equal(do(one, wrap("build_landmark", corner=44, quarter="works")), [("landmark_built", 0, 44, "works")])
    equal((one.hand(0), one.public_points(0), one.splendour(44)), (cards(tile=2, ale=2, steel=1), 8, 4))
    error(one, wrap("build_landmark", corner=44, quarter="fair"), "illegal_target", "R-MARK-1")  # it has one already
    error(one, wrap("build_landmark", corner=23, quarter="works"), "nothing_left", "R-MARK-1")
    one = table(cities="0:44 1:23", quarters={"watch": [23, 44]}, landmarks={"watch": 23}, ruins=[23], hands=[WEALTH])
    error(one, wrap("build_landmark", corner=44, quarter="watch"), "nothing_left", "R-MARK-1")  # it stands in a ruin
    equal(one.public_points(1), 1)
    one = table(cities="0:44", quarters={"watch": [44]}, hands=[{"tile": 1, "ale": 2}])
    error(one, wrap("build_landmark", corner=44, quarter="watch"), "not_enough_cards", "R-MARK-1")


@test
def a_wall():
    """R-WALL-1."""
    one = table(cities="0:44 0:23", ruins=[23], hands=[{"wood": 2, "brick": 2, "ore": 1}])
    error(one, wrap("build_wall", corner=23), "illegal_target", "R-WALL-1")
    equal(do(one, wrap("build_wall", corner=44)), [("wall_built", 0, 44)])
    equal((one.hand(0), one.part["walls"]), (cards(wood=1, brick=1), [44]))
    error(one, wrap("build_wall", corner=44), "illegal_target", "R-WALL-1")
    error(table(cities="0:44"), wrap("build_wall", corner=44), "not_enough_cards", "R-WALL-1")


@test
def a_ruin_and_its_repair():
    """R-RUIN-1 to R-RUIN-3: 1 point, everything in it closed, and all of it open again after the repair."""
    one = table(cities="0:44", quarters={"works": [44], "fair": [44], "watch": [44]}, landmarks={"fair": 44}, ruins=[44], hands=[{"brick": 1, "wheat": 1, "ore": 1, "tile": 4}])
    equal((one.public_points(0), one.rates(0, "tile"), sight.view(one, None)["public"]["players"][0]["cities_left"]), (1, [4], 3))
    equal((listed(one, "make"), listed(one, "recruit"), listed(one, "road_crew")), ([], [], [()]))  # the board is open to all, for 2 tiles
    equal(do(one, wrap("repair", corner=44)), [("city_repaired", 0, 44)])
    equal((one.public_points(0), one.rates(0, "tile"), one.count(0)), (5, [2, 3, 4], 4))
    error(one, wrap("repair", corner=44), "illegal_target", "R-RUIN-3")
    one = table(cities="0:44 1:23", ruins=[23, 44])
    error(one, wrap("repair", corner=23), "illegal_target", "R-RUIN-3")
    error(one, wrap("repair", corner=44), "not_enough_cards", "R-RUIN-3")


@test
def a_ruin_yields_one():
    """R-RUIN-1 and R-BAN-4: a city 2, a settlement and a ruin 1, and a banner changes nothing. An 8 is hexes 1 and 15."""
    one = table(cities="0:8 1:1", settlements="2:9", ruins=[1], banners=[(1, 2, 3)], phase="roll")
    equal(roll(one, 3, 5)[1:], [("resources_produced", [1, 15], [{"seat": 0, "cards": cards(wheat=2)}, {"seat": 1, "cards": cards(wheat=1)}, {"seat": 2, "cards": cards(wheat=1)}], [])])


@test
def a_fair_trades():
    """R-QUART-3 and R-SHOP-4: any card at 3:1 and goods at 2:1. A 3:1 port serves goods, a 2:1 port only its resource."""
    one = table(cities="0:44", quarters={"fair": [44]})
    equal((one.rates(0, "wool"), one.rates(0, "ale")), ([3, 4], [2, 3, 4]))
    one = table(cities="0:0 1:1")  # a 3:1 port, and one of wool
    equal((one.rates(0, "wool"), one.rates(0, "ale"), one.rates(1, "wool"), one.rates(1, "ale")), ([3, 4], [3, 4], [2, 4], [4]))
    one = table(cities="0:44", quarters={"fair": [44]}, hands=[{"ale": 2, "wool": 3}])
    error(one, {"type": "trade_supply", "give": "wool", "rate": 2, "get": "ore"}, "illegal_target", "R-TRADE-10")
    equal(do(one, {"type": "trade_supply", "give": "ale", "rate": 2, "get": "steel"}), [("supply_traded", 0, "ale", 2, "steel")])
    equal(one.hand(0), cards(wool=3, steel=1))


@test
def a_recruit():
    """R-BAN-1, R-BAN-2 and R-MUR-4: on a hex with any own building, off the robber, and only one of each player on a hex."""
    one = table(cities="0:44 0:23 0:8 1:36", settlements="0:20", ruins=[8], quarters={"watch": [44]}, banners=[(4, 0, 1), (17, 1, 3)], hands=[{"wool": 2, "wheat": 2}], robber=9)
    equal(listed(one, "recruit"), [(0,), (1,), (6,), (8,), (11,), (13,), (16,), (17,)])
    for hex_ in (2, 14):  # nothing there, and only the city of somebody else
        error(one, wrap("recruit", hex=hex_), "illegal_target", "R-BAN-2")
    for hex_ in (4, 9):
        error(one, wrap("recruit", hex=hex_), "illegal_target", "R-BAN-1")
    equal(do(one, wrap("recruit", hex=17)), [("banner_recruited", 0, 17, 2)])
    equal(do(one, wrap("recruit", hex=8)), [("banner_recruited", 0, 8, 1)])
    equal([tuple(x.values()) for x in one.part["banners"]], [(4, 0, 1), (8, 0, 1), (17, 0, 2), (17, 1, 3)])
    error(one, wrap("recruit", hex=13), "nothing_left", "R-MUR-4")
    error(table(cities="0:44"), wrap("recruit", hex=13), "not_enough_cards", "R-BAN-2")


@test
def a_recruit_beside_a_ruin():
    """R-BAN-2 and R-RUIN-2: a ruin and a settlement are buildings too, but the `watch` of a ruin trains nobody. Hex 4 has a standing city as well."""
    parts = {"cities": "0:8 0:23", "settlements": "0:20", "ruins": [8], "hands": [{"wool": 1, "wheat": 1}]}
    for watch, hex_, rank in (([8], 1, 1), ([8], 4, 1), ([8, 23], 4, 2), ([8, 23], 1, 1), ([23], 11, 1)):
        one = table(robber=9, quarters={"watch": watch}, **parts)
        equal(do(one, wrap("recruit", hex=hex_)), [("banner_recruited", 0, hex_, rank)])


@test
def a_march():
    """R-BAN-3: 1 or 2 steps, whatever stands between, as often as there is wheat. From hex 4 to 12 it is 2, to 13 too."""
    one = table(cities="0:44", banners=[(4, 0, 2), (9, 0, 1), (8, 1, 3)], hands=[{"wheat": 2}], robber=5)
    equal([to for origin, to in listed(one, "march") if origin == 4], [0, 1, 2, 3, 6, 7, 8, 10, 12, 13, 14])
    equal(do(one, wrap("march", origin=4, to=13)), [("banner_marched", 0, 4, 13)])
    do(one, wrap("march", origin=13, to=17))
    equal((one.count(0), one.own_banner(0, 17)), (0, {"hex": 17, "seat": 0, "rank": 2}))
    error(one, wrap("march", origin=17, to=16), "not_enough_cards", "R-BAN-3")
    error(one, wrap("march", origin=17, to=17), "illegal_target", "R-BAN-1")  # its own hex is not free, and that row comes first
    error(one, wrap("march", origin=17, to=5), "illegal_target", "R-BAN-1")
    error(one, wrap("march", origin=17, to=4), "illegal_target", "R-BAN-3")
    error(one, wrap("march", origin=8, to=4), "illegal_target", "R-BAN-3")  # that of somebody else
    error(one, wrap("march", origin=17, to=19), "malformed_move", "O-MOVE-1")


@test
def the_robber_keeps_out():
    """R-BAN-4 and O-MTIME-1: he goes to no hex with a banner, and the default looks only at the others."""
    one = table(cities="0:44", settlements="0:0", banners=[(0, 1, 1), (1, 0, 1)], hands=[{}, {}], robber=2, development=[["knight"]])
    do(one, {"type": "play_knight"})
    error(one, {"type": "move_robber", "hex": 0}, "illegal_target", "R-BAN-4")
    error(one, {"type": "move_robber", "hex": 2}, "illegal_target", "R-ROB-2")
    moves = sight.legal_moves(one, 0)
    equal((len(moves), sight.default(one, 0, moves)), (16, {"type": "move_robber", "hex": 3}))
    one = table(cities="0:44", settlements="0:0", banners=[(1, 0, 1)], robber=2, development=[["knight"]])
    do(one, {"type": "play_knight"})
    equal(sight.default(one, 0, sight.legal_moves(one, 0)), {"type": "move_robber", "hex": 0})  # the desert, own building or not


@test
def the_strength():
    """R-RAID-4: 6 and 2 more for each attack before, at most 9. After an ambush 2 less."""
    for attacks, plain, ambushed in ((0, 6, 4), (1, 8, 6), (2, 9, 7), (3, 9, 7), (8, 9, 7)):
        one = table(raid={"campaign": 9, "attacks": attacks})
        equal(one.strength(), plain)
        one.part["raid"]["ambushed"] = True
        equal(one.strength(), ambushed)


@test
def held_by_the_owner():
    """R-RAID-5, R-RAID-6 and R-BAN-6: 3 + 1 + 2 against 6. The help was not needed. Everybody there rises, but nobody over 3."""
    banners = [(13, 0, 2), (13, 1, 3), (17, 2, 2), (9, 0, 1)]
    one = table(cities="0:44 1:8", walls=[44], quarters={"watch": [44]}, banners=banners, raid={"campaign": 3, "day": 5, "target": 44}, phase="roll")
    equal((one.strength(), one.defence()), (6, 11))
    want = [("raid_moved", 5, 6), ("raid_attacked", 0, 44, 6, 11, True), ("laurel_won", 0), ("banner_rose", 0, 13, 3), ("banner_rose", 2, 17, 3)]
    want += [("edict_opened", "road_crew"), ("edict_opened", "market_day"), ("edict_opened", "alarm_bell"), ("campaign_started", 4, 8)]
    equal(roll(one, 3, 4)[1:], want)
    equal((one.part["laurels"], one.phase(), one.public_points(0)), ([1, 0, 0], "move_robber", 5))
    equal(one.part["raid"], {"campaign": 4, "day": 0, "attacks": 1, "target": 8, "ambushed": False, "scouted": False})
    equal([x["rank"] for x in one.part["banners"]], [1, 3, 3, 3])  # hex 9 is not on the ground of 44


@test
def saved_by_others():
    """R-RAID-6: the wall and 1 rank of the owner are 4 of 8. Then the opponent with the most ranks, clockwise from the owner."""
    raid = {"campaign": 5, "day": 5, "attacks": 1, "target": 44}
    first = raid | {"attacks": 0}  # of strength 6
    one = table(seats=4, cities="2:44", walls=[44], banners=[(13, 2, 1), (13, 1, 2), (16, 0, 1), (17, 0, 1)], raid=raid, phase="roll")
    equal([e for e in roll(one, 1, 6) if e[0] in ("raid_attacked", "laurel_won")], [("raid_attacked", 2, 44, 8, 8, True), ("laurel_won", 0)])
    # Seats 0 and 1 are worth 2 each. From seat 2 on it goes 3, 0, 1.
    one = table(seats=4, cities="2:44", walls=[44], banners=[(13, 1, 3), (16, 0, 1), (17, 0, 1)], raid=raid, phase="roll")
    equal(roll(one, 1, 6)[3], ("laurel_won", 1))
    one = table(cities="0:44", banners=[(13, 1, 3), (13, 2, 3)], raid=first, phase="roll")
    equal(roll(one, 1, 6)[3], ("laurel_won", 1))
    one = table(seats=4, cities="1:44", banners=[(13, 0, 3), (17, 3, 3)], raid=first, phase="roll")
    equal(roll(one, 1, 6)[3], ("laurel_won", 3))  # clockwise from seat 1: 2, 3, 0
    one = table(cities="0:44", banners=[(13, 0, 3), (16, 1, 1), (17, 2, 2)], raid=first, phase="roll")
    equal(roll(one, 1, 6)[3], ("laurel_won", 2))  # the owner has more ranks, but not the 6 it takes


@test
def a_city_falls():
    """R-RAID-7, R-RUIN-1 and R-BAN-6: defence 6 against 8. The wall is lost, and all banners there go home."""
    parts = {"walls": [23, 44], "quarters": {"works": [44]}, "landmarks": {"works": 44}}
    one = table(cities="0:44 0:23", banners=[(13, 0, 1), (13, 2, 2), (4, 1, 3)], raid={"campaign": 4, "day": 5, "attacks": 1, "target": 44}, phase="roll", **parts)
    equal(one.public_points(0), 6)
    want = [("raid_attacked", 0, 44, 8, 6, False), ("city_ruined", 0, 44), ("banner_lost", 0, 13), ("banner_lost", 2, 13)]
    equal(roll(one, 2, 5)[2:6], want)
    equal((one.part["walls"], one.part["ruins"], one.part["banners"]), ([23], [44], [{"hex": 4, "seat": 1, "rank": 3}]))
    equal((one.public_points(0), one.part["landmarks"]["works"], one.part["quarters"]["works"], one.part["laurels"]), (3, 44, [44], [0, 0, 0]))
    equal((one.part["raid"]["target"], one.part["raid"]["attacks"]), (23, 2))


@test
def the_target():
    """R-RAID-8: the most splendour, then the most public points, then the lowest corner, and not the last one again."""
    raid = {"campaign": 2, "day": 5}
    one = table(cities="0:44 1:23 2:8", quarters={"works": [44], "fair": [44], "watch": [23]}, landmarks={"watch": 23}, raid=dict(raid), phase="roll")
    equal(roll(one, 1, 6)[-1], ("campaign_started", 3, 23))  # 2 for 44, 1 + 2 for 23
    one = table(cities="0:8 1:23 1:44", raid=dict(raid), phase="roll")
    equal(roll(one, 1, 6)[-1], ("campaign_started", 3, 23))  # nobody shines, and seat 1 has 4 points
    one = table(cities="0:44 1:23 2:8", raid=dict(raid), phase="roll")
    equal(roll(one, 1, 6)[-1], ("campaign_started", 3, 8))
    one = table(cities="0:44 1:23 1:8", quarters={"works": [44]}, raid=dict(raid), phase="roll")
    equal(roll(one, 1, 6)[-1], ("campaign_started", 3, 44))  # splendour goes before points
    one = table(cities="0:44 1:23", development=[["victory_point"]], raid=dict(raid), phase="roll")
    equal(roll(one, 1, 6)[-1], ("campaign_started", 3, 23))  # hidden points do not count
    held = {"walls": [44], "quarters": {"works": [44]}, "banners": [(13, 0, 3)]}
    one = table(cities="0:44 1:23", raid=raid | {"target": 44}, phase="roll", **held)
    equal(roll(one, 1, 6)[-1], ("campaign_started", 3, 23))
    one = table(cities="0:44 1:23", ruins=[23], raid=raid | {"target": 44}, phase="roll", **held)
    equal(roll(one, 1, 6)[-1], ("campaign_started", 3, 44))  # no other city stands
    one = table(cities="0:44", raid=raid | {"target": 44}, phase="roll")
    equal(roll(one, 1, 6)[-1], ("campaign_started", 3, None))


@test
def laurels_count_for_the_target():
    """R-RAID-8: the points are those after the attack. Seats 1 and 2 had 4 each, and the laurel makes seat 2 the first."""
    one = table(cities="0:44 1:20 2:23", settlements="1:8 1:50 2:0 2:36", banners=[(13, 2, 3), (16, 2, 3)], raid={"campaign": 1, "day": 5, "target": 44}, phase="roll")
    equal(roll(one, 1, 6)[-1], ("campaign_started", 2, 23))


@test
def nobody_to_attack():
    """R-RAID-3, R-RAID-4 and R-EDICT-4: the raid passes by, which is no attack, and the edicts change all the same."""
    one = table(settlements="0:44", raid={"campaign": 1, "day": 5}, phase="roll")
    equal(roll(one, 1, 6, 2, 11, 5)[1:], [("raid_moved", 5, 6), ("edict_opened", "masons"), ("edict_opened", "market_day"), ("edict_opened", "ambush"), ("campaign_started", 2, None)])
    # After road_crew went there are 2, 3, 3 and 3: item 2 is masons, 11 modulo 11 the first market_day, and 5 the first ambush.
    equal((one.part["raid"]["attacks"], one.part["proclaimed"]["road_crew"], one.strength()), (0, 1, 6))


@test
def the_days():
    """R-RAID-2: a day, or two in a large game, at the start of each round but the first, and one on a 7."""
    one = table(cities="0:44", number=2, active=1)
    equal(do(one, END), [("turn_started", 2, 3)])
    roll(one, 1, 1)
    equal(do(one, END), [("turn_started", 0, 4), ("raid_moved", 0, 1)])
    equal(roll(one, 1, 6), [("dice_rolled", 0, [1, 6]), ("raid_moved", 1, 2)])
    # With 5 players seat 0 has the second part of turn 6, which starts no round. That is turn 11.
    one = table(seats=5, number=5, active=2)
    equal(do(one, END), [("turn_started", 0, 6)])
    one = table(seats=5, number=10, active=2)
    equal(do(one, END), [("turn_started", 0, 11), ("raid_moved", 0, 1), ("raid_moved", 1, 2)])
    equal(roll(one, 1, 6), [("dice_rolled", 0, [1, 6]), ("raid_moved", 2, 3)])


EDICTS_OPEN = [("edict_opened", "road_crew"), ("edict_opened", "market_day"), ("edict_opened", "alarm_bell")]
RICH = {"quarters": {"works": [44], "fair": [44], "watch": [44]}, "landmarks": {"works": 44}}  # with four cities 8 + 1 + 2 = 11 points


@test
def two_steps():
    """R-RAID-2 and R-RAID-3: the first step attacks city 20, and the second is day 1 of the campaign against 44. With the days the other way round it ends on day 0."""
    parts = {"seats": 5, "cities": "1:20 3:44", "number": 10, "active": 2}
    raid = {"campaign": 2, "target": 20}
    one = table(raid=raid | {"day": 5}, **parts)
    fell = [("raid_attacked", 1, 20, 6, 0, False), ("city_ruined", 1, 20), *EDICTS_OPEN, ("campaign_started", 3, 44)]
    equal(do(one, END), [("turn_started", 0, 11), ("raid_moved", 5, 6), *fell, ("raid_moved", 0, 1)])
    equal(one.part["raid"], {"campaign": 3, "day": 1, "attacks": 1, "target": 44, "ambushed": False, "scouted": False})
    one = table(raid=raid | {"day": 4}, **parts)
    equal(do(one, END), [("turn_started", 0, 11), ("raid_moved", 4, 5), ("raid_moved", 5, 6), *fell])
    equal((one.part["raid"]["day"], one.phase()), (0, "roll"))
    # The ambush was for the campaign that is over, and without a target the second step is a day too.
    one = table(raid=raid | {"day": 5, "ambushed": True, "scouted": True}, **parts | {"cities": "1:20"})
    equal(do(one, END)[2:], [("raid_attacked", 1, 20, 4, 0, False), *fell[1:-1], ("campaign_started", 3, None), ("raid_moved", 0, 1)])
    equal((one.part["raid"]["ambushed"], one.part["raid"]["scouted"], one.strength()), (False, False, 8))


@test
def a_win_between_two_steps():
    """R-RAID-2 and R-WIN-5: the laurel of the first step gives seat 0 its 13 points, but the check waits for both steps."""
    parts = {"seats": 5, "cities": "0:44 0:23 0:8 0:36", "number": 10, "active": 2, "walls": [8], **RICH}
    home = rules.the_map(5).hexes_at[8][0]
    one = table(banners=[(home, 0, 3)], raid={"campaign": 2, "day": 5, "target": 8}, **parts)
    one.state["robber"] = 29
    equal(one.points(0), 11)
    want = [("turn_started", 0, 11), ("raid_moved", 5, 6), ("raid_attacked", 0, 8, 6, 6, True), ("laurel_won", 0)]
    want += [*EDICTS_OPEN, ("campaign_started", 3, 44), ("raid_moved", 0, 1)]
    got = do(one, END)
    equal((got[:-1], got[-1][:2], one.phase()), (want, ("game_finished", 0), "finished"))


@test
def the_last_step_of_all():
    """R-RAID-8 and R-MWIN-3: the raid goes home in the first step, so there is no second one. From day 4 it is the second."""
    for day, moved in ((5, [("raid_moved", 5, 6)]), (4, [("raid_moved", 4, 5), ("raid_moved", 5, 6)])):
        one = table(seats=5, cities="1:20 1:44 0:8", number=10, active=2, raid={"campaign": 9, "day": day, "attacks": 7})
        equal(do(one, END), [("turn_started", 0, 11), *moved, *EDICTS_OPEN, ("raid_ended", 4)])
        equal((one.part["raid"]["campaign"], one.part["raid"]["day"], one.phase()), (10, 0, "roll"))


@test
def a_sack_before_the_check():
    """R-RAID-2 and R-WIN-5: seat 0 has 13 points when its turn starts, and the day comes first. The ruin leaves it 12."""
    one = table(cities="0:44 0:23 0:8", settlements="0:36", number=3, active=2, laurels=[1, 0, 0], raid={"campaign": 2, "day": 5, "attacks": 1, "target": 8}, **RICH)
    equal(one.points(0), 13)
    equal([e[0] for e in do(one, END)][:4], ["turn_started", "raid_moved", "raid_attacked", "city_ruined"])
    equal((one.points(0), one.phase()), (12, "roll"))


@test
def a_part_is_a_turn():
    """R-MUR-6: the second part of a paired turn starts afresh, and all moves of Murallas are possible in it."""
    worked = {"worked": [44], "proclaimed": True, "road_crew": True, "masons": True, "market_day": True, "free_marches": 2}
    one = table(seats=5, cities="0:44 3:20", number=1, turn=worked)
    equal(do(one, END), [("turn_started", 3, 2)])
    equal((one.part["turn"], one.phase()), (rules.new_turn_part(), "main"))
    one.gain(3, {"wool": 1, "wheat": 1})
    equal(do(one, wrap("recruit", hex=one.map.hexes_at[20][0]))[0][0], "banner_recruited")


@test
def the_last_campaign():
    """R-RAID-8, R-MWIN-3 and engine.md: the edicts change once more, and then the most public points win."""
    raid = {"campaign": 9, "day": 5, "attacks": 7}
    one = table(cities="0:44 1:23 1:8", number=1, raid=raid, phase="roll")
    events = roll(one, 1, 6)
    equal([e[0] for e in events], ["dice_rolled", "raid_moved", "edict_opened", "edict_opened", "edict_opened", "raid_ended"])
    equal((events[-1], one.phase()), (("raid_ended", 4), "move_robber"))
    equal(one.part["raid"], {"campaign": 10, "day": 0, "attacks": 7, "target": None, "ambushed": False, "scouted": False})
    equal((one.strength(), one.defence()), (9, None))
    do(one, {"type": "move_robber", "hex": 18})
    equal([e[0] for e in do(one, END)], ["turn_started", "game_finished"])
    equal((one.active(), one.log[-1]["winner"]), (1, 1))
    # The active player leads, together with seat 1. That is enough, and what the 7 asked for is dropped.
    one = table(cities="0:44 0:50 1:23 1:8", raid=raid, hands=[{"wood": 9}], phase="roll")
    equal((roll(one, 1, 6)[-1][:2], one.phase()), (("game_finished", 0), "finished"))


@test
def after_the_raid():
    """R-MWIN-3 and R-RAID-8: no day comes any more, and who catches up in their own turn wins at once."""
    one = table(cities="1:23", settlements="0:44 0:50", hands=[{"wheat": 2, "ore": 3}], raid={"campaign": 10, "attacks": 3}, phase="roll")
    equal((one.points_to_win(), one.won()), (2, True))
    one = table(cities="1:23 1:8", settlements="0:44", hands=[{"wheat": 4, "ore": 6, "wood": 1}], raid={"campaign": 10, "attacks": 3}, phase="roll")
    equal(roll(one, 1, 6), [("dice_rolled", 0, [1, 6])])
    equal(one.phase(), "discard")
    one = table(cities="1:23", settlements="0:44", hands=[{"wheat": 2, "ore": 3}], raid={"campaign": 10, "attacks": 3})
    equal([e[0] for e in do(one, {"type": "build_city", "corner": 44})], ["city_built", "game_finished"])


@test
def a_laurel_that_wins():
    """R-RAID-6 and R-WIN-3: the 3 points of a laurel on a 7, and nobody discards. The wall and rank 3 are the 6 it takes."""
    raid = {"campaign": 2, "day": 5, "target": 8}
    one = table(cities="0:44 0:23 0:8 0:36", hands=[{"wood": 9}], walls=[8], banners=[(1, 0, 3)], raid=raid, phase="roll", **RICH)
    equal(one.points(0), 11)
    equal(([e[0] for e in roll(one, 1, 6)][-2:], one.phase()), (["campaign_started", "game_finished"], "finished"))


@test
def a_win_in_the_turn_of_another():
    """R-WIN-5: the laurel gives seat 1 its 13 points in the turn of seat 0. It wins when its own turn starts."""
    raid = {"campaign": 2, "day": 5, "target": 8}
    one = table(cities="1:44 1:23 1:8 1:36", walls=[8], banners=[(1, 1, 3)], raid=raid, phase="roll", **RICH)
    roll(one, 1, 6)
    equal((one.points(1), one.phase()), (14, "move_robber"))
    do(one, {"type": "move_robber", "hex": 18})
    equal([e[0] for e in do(one, END)], ["turn_started", "game_finished"])


@test
def an_edict_is_proclaimed():
    """R-EDICT-2, R-EDICT-3 and O-MRAND-3: 1 good, once in a turn, and the next one out of the 11 that are left."""
    one = table(cities="0:44", quarters={"works": [44], "fair": [44]}, hands=[{"tile": 1, "ale": 1}])
    equal(do(one, proclaim("road_crew"), 8), [("edict_proclaimed", 0, {"type": "road_crew"}), ("edict_opened", "full_kilns")])
    equal((one.hand(0), one.part["proclaimed"]["road_crew"], one.part["board"]["works"]), (cards(ale=1), 1, "full_kilns"))
    error(one, proclaim("road_crew"), "card_not_playable", "R-EDICT-1")
    error(one, proclaim("market_day"), "card_not_playable", "R-EDICT-2")
    # The same edict may come again: of road_crew two more are left.
    one = table(cities="0:44", quarters={"works": [44]}, hands=[{"tile": 1}])
    equal(do(one, proclaim("road_crew"), 1)[-1], ("edict_opened", "road_crew"))


@test
def the_proclaimed_go_back():
    """R-EDICT-3: the last copy of a kind lies open. When it goes, all 12 go back, itself too, and the other kinds stay."""
    gone = dict.fromkeys(["road_crew", "masons", "good_seam"], 3) | {"full_kilns": 2, "toll": 1}
    one = table(cities="0:44", quarters={"works": [44]}, hands=[{"tile": 1}], board={"works": "full_kilns"}, proclaimed=gone, turn={"worked": [44]})
    equal(do(one, proclaim("full_kilns"), 11)[-1], ("edict_opened", "full_kilns"))
    equal(one.part["proclaimed"], none_of(ALL_EDICTS) | {"toll": 1})
    one = table(cities="0:44", quarters={"works": [44]}, hands=[{"tile": 1}], proclaimed=gone | {"road_crew": 2, "full_kilns": 2})
    equal(do(one, proclaim("road_crew"), 7)[-1], ("edict_opened", "full_kilns"))  # one was left
    equal(one.part["proclaimed"]["road_crew"], 3)


@test
def who_may_proclaim():
    """The rows of engine.md in their order: the reserve, open, one in a turn, the target, the good."""
    one = table(cities="0:44 0:23", quarters={"works": [23], "fair": [44]}, ruins=[23], hands=[{"tile": 1, "steel": 1}])
    error(one, proclaim("road_crew"), "not_enough_cards", "R-EDICT-2")  # the quarter is only in a ruin, so it costs 2
    error(one, proclaim("alarm_bell"), "illegal_target", "R-EDICT-5")
    error(one, proclaim("market_day"), "not_enough_cards", "R-EDICT-2")
    error(one, proclaim("town_feast", cards=["ale", "tile"]), "malformed_move", "O-MOVE-1")
    error(one, proclaim("town_feast", cards=["tile", "ale"]), "card_not_playable", "R-EDICT-1")
    error(one, proclaim("market_day"), "seat_may_not_act", "R-TURN-6", seat=1)
    one = table(cities="0:44", banners=[(13, 0, 1), (16, 0, 1), (17, 0, 1)])
    error(one, proclaim("levy", hex=13), "nothing_left", "R-MUR-4")  # before anybody looks at the board
    error(table(phase="roll"), proclaim("market_day"), "wrong_phase", "R-TURN-3")


@test
def what_an_edict_costs():
    """R-EDICT-2: 1, or nothing for full_kilns and alarm_bell, and 1 more without an open quarter of its kind. The quarter of another player does not help."""
    hand, everywhere = [{"tile": 2, "ale": 2, "steel": 2}], {"works": [44], "fair": [44], "watch": [44]}
    for quarters, ruins, more in ((everywhere, [], 0), ({}, [], 1), (everywhere, [44], 1), ({"works": [23], "fair": [23], "watch": [23]}, [], 1)):
        parts = {"cities": "0:44 1:23", "ruins": ruins, "quarters": quarters, "hands": hand}
        one = table(**parts)
        do(one, proclaim("market_day"))
        equal(one.hand(0), cards(tile=2, ale=1 - more, steel=2))
        one = table(banners=[(13, 0, 1)], **parts)
        do(one, proclaim("alarm_bell"))
        equal(one.hand(0), cards(tile=2, ale=2, steel=2 - more))
        if not ruins:  # a ruin has no workshop
            one = table(board={"works": "full_kilns"}, turn={"worked": [44]}, **parts)
            do(one, proclaim("full_kilns"))
            equal(one.hand(0), cards(tile=2 - more, ale=2, steel=2))
    one = table(cities="0:44", banners=[(13, 0, 1)])
    error(one, proclaim("alarm_bell"), "not_enough_cards", "R-EDICT-2")


@test
def an_edict_without_a_city():
    """R-EDICT-2 and R-CARD-7: a settlement is enough, for 2 goods, and the 2 ale that pay for a feast are in the supply before it."""
    one = table(cities="1:23", settlements="0:44", hands=[{"ale": 2}, {"ale": 12}], board={"fair": "town_feast"})
    equal(do(one, proclaim("town_feast", cards=["ale", "ale"]))[1:3], [("cards_taken", 0, cards(ale=2)), ("edict_opened", "market_day")])
    one = table(settlements="0:44", hands=[{"steel": 2, "tile": 2}], board={"watch": "levy"})
    equal(do(one, proclaim("levy", hex=13))[1], ("banner_recruited", 0, 13, 1))
    equal(one.hand(0), cards(tile=2))
    one = table(settlements="0:44", hands=[{"tile": 2, "ale": 2}], board={"works": "masons", "fair": "caravan"})
    for card in ("masons", "caravan"):  # both are about standing cities
        error(one, proclaim(card), "illegal_target", "R-EDICT-5")


@test
def road_crew():
    """R-CARD-1: 1 wood for each road of this turn. Without a road left it would do nothing."""
    one = table(cities="0:44", quarters={"works": [44]}, hands=[{"tile": 1, "wood": 2}])
    do(one, proclaim("road_crew"))
    for a, b in ((44, 48), (44, 40)):
        do(one, {"type": "build_road", "edge": edge(a, b)})
    equal(one.count(0), 0)
    do(one, END)
    equal(one.part["turn"]["road_crew"], False)
    one = table(cities="0:44", quarters={"works": [44]}, hands=[{"tile": 1}])
    for e in range(15):
        one.state["roads"][e] = 0
    error(one, proclaim("road_crew"), "illegal_target", "R-EDICT-5")


@test
def masons():
    """R-CARD-2: the next quarter only."""
    one = table(cities="0:44 0:23", quarters={"works": [44], "fair": [44]}, board={"works": "masons"}, hands=[{"tile": 2}])
    do(one, proclaim("masons"))
    equal((one.part["turn"]["masons"], do(one, wrap("open_quarter", corner=44, quarter="watch"))), (True, [("quarter_opened", 0, 44, "watch")]))
    equal((one.hand(0), one.part["turn"]["masons"]), (cards(tile=1), False))
    error(one, wrap("open_quarter", corner=23, quarter="fair"), "not_enough_cards", "R-QUART-2")
    full = {"works": [44], "fair": [44], "watch": [44]}
    one = table(cities="0:44 0:23", ruins=[23], quarters=full, board={"works": "masons"}, hands=[{"tile": 1}])
    error(one, proclaim("masons"), "illegal_target", "R-EDICT-5")


@test
def good_seam():
    """R-CARD-3 and R-EDICT-6: on hex 8 a city 2, a ruin 1 and a settlement 1, of which there are 3."""
    parts = {"quarters": {"works": [44]}, "board": {"works": "good_seam"}, "hands": [{"tile": 1}, {"wheat": 16}]}
    one = table(cities="0:44 0:23 0:17", settlements="0:34", ruins=[17], **parts)
    equal(listed(one, "good_seam"), [(h,) for h in (3, 4, 8, 9, 12, 13, 16, 17)])
    equal(do(one, proclaim("good_seam", hex=8))[1], ("cards_taken", 0, cards(wheat=3)))
    one = table(cities="0:44 0:8", robber=13, **parts)
    for hex_ in (0, 13, 10):  # no number, the robber, no building
        error(one, proclaim("good_seam", hex=hex_), "illegal_target", "R-CARD-3")
    one.gain(1, {"wheat": 3})
    error(one, proclaim("good_seam", hex=17), "illegal_target", "R-EDICT-5")
    error(one, proclaim("good_seam", hex=19), "malformed_move", "O-MOVE-1")


@test
def full_kilns():
    """R-CARD-4 and R-EDICT-2: who worked can work again, for nothing."""
    one = table(cities="0:44", quarters={"works": [44]}, board={"works": "full_kilns"}, hands=[{"brick": 2}])
    error(one, proclaim("full_kilns"), "illegal_target", "R-EDICT-5")
    do(one, wrap("make", corner=44, good="tile"))
    do(one, proclaim("full_kilns"))
    do(one, wrap("make", corner=44, good="tile"))
    equal((one.hand(0), one.part["turn"]["worked"]), (cards(tile=2), [44]))


@test
def market_day():
    """R-CARD-5: 2 cards for the next trade, or the last one."""
    for left, count in ((5, 2), (2, 2), (1, 1)):
        one = table(cities="0:44", quarters={"fair": [44]}, hands=[{"ale": 1, "wool": 6}, {"ore": 19 - left}])
        do(one, proclaim("market_day"))
        trade = {"type": "trade_supply", "give": "wool", "rate": 3, "get": "ore"}
        equal(do(one, trade), [("supply_traded", 0, "wool", 3, "ore", *([2] if count == 2 else []))])
        equal((one.hand(0)["ore"], one.part["turn"]["market_day"]), (count, False))
    equal(do(one, trade | {"get": "wheat"}), [("supply_traded", 0, "wool", 3, "wheat")])


@test
def a_toll():
    """R-CARD-6 and O-MRAND-4: clockwise, from who has a building beside an own banner and a card. Seat 3 has none."""
    parts = {"quarters": {"fair": [44]}, "board": {"fair": "toll"}, "banners": [(4, 1, 1), (11, 1, 1)]}
    hands = [{"wood": 1, "steel": 2}, {"ale": 1}, {"brick": 1, "ore": 1}, {}]
    one = table(seats=4, cities="1:44 0:20 3:8", settlements="2:23", hands=hands, active=1, number=2, **parts)
    equal(one.tolls(1), [2, 0])
    equal(do(one, proclaim("toll"), 1, 2, 0)[1:], [("theft_seen", 1, 2, "ore"), ("theft_seen", 1, 0, "steel"), ("edict_opened", "market_day")])
    equal(one.hand(1), cards(ore=1, steel=1))
    equal([e["type"] for e in one.heard_by(0)][1:3], ["theft_hidden", "theft_seen"])
    one = table(cities="0:44 1:36", quarters={"fair": [44]}, board={"fair": "toll"}, banners=[(4, 0, 1)], hands=[{"ale": 1}, {"ore": 1}])
    error(one, proclaim("toll"), "illegal_target", "R-EDICT-5")


@test
def a_town_feast():
    """R-CARD-7 and R-EDICT-6: the ale that pays for it is the only one. Then nothing is left for seat 1, and tile runs out."""
    parts = {"quarters": {"fair": [44]}, "board": {"fair": "town_feast"}}
    one = table(cities="0:44 1:23 2:8", ruins=[23], hands=[{"ale": 1}], **parts)
    equal(do(one, proclaim("town_feast", cards=["tile", "steel"]))[1:3], [("cards_taken", 0, cards(tile=1, steel=1)), ("cards_taken", 2, cards(ale=1))])
    one = table(cities="0:44 1:23 2:8", hands=[{"ale": 14}, {"tile": 14}], **parts)
    equal(len(listed(one, "town_feast")), 6)
    equal(do(one, proclaim("town_feast", cards=["ale", "ale"]))[1:], [("cards_taken", 0, cards(ale=1)), ("edict_opened", "market_day")])
    one = table(cities="0:44 1:23 2:8", hands=[{"ale": 14}, {"tile": 14}], **parts)
    equal(do(one, proclaim("town_feast", cards=["tile", "tile"]))[1:], [("cards_taken", 1, cards(ale=1)), ("edict_opened", "market_day")])
    one = table(cities="0:44 1:23 2:8", ruins=[8, 23], hands=[{"ale": 14}, {"tile": 14}], **parts)
    equal(listed(one, "town_feast"), [(["tile", "ale"],), (["tile", "steel"],), (["ale", "ale"],), (["ale", "steel"],), (["steel", "steel"],)])
    error(one, proclaim("town_feast", cards=["tile", "tile"]), "illegal_target", "R-EDICT-5")
    one = table(cities="0:44 1:23 2:8", hands=[{"ale": 14}], **parts)
    equal(do(one, proclaim("town_feast", cards=["tile", "tile"]))[1:3], [("cards_taken", 0, cards(tile=2)), ("cards_taken", 1, cards(ale=1))])


@test
def a_caravan():
    """R-CARD-8: one of each terrain, however many hexes, also under the robber. Not from a ruin or the desert."""
    parts = {"quarters": {"fair": [36]}, "board": {"fair": "caravan"}}
    one = table(cities="0:36 0:20 0:44", ruins=[44], hands=[{"ale": 1}], robber=10, **parts)
    equal(do(one, proclaim("caravan"))[1], ("cards_taken", 0, cards(wood=1, wool=1, ore=1)))
    one = table(cities="0:36", hands=[{"ale": 1}, {"wood": 19}], **parts)
    equal(do(one, proclaim("caravan"))[1], ("cards_taken", 0, cards(ore=1)))
    one = table(cities="0:36", hands=[{"ale": 1}, {"wood": 19, "ore": 19}], **parts)
    error(one, proclaim("caravan"), "illegal_target", "R-EDICT-5")
    one = table(cities="0:0", hands=[{"ale": 1}], quarters={"fair": [0]}, board={"fair": "caravan"})
    error(one, proclaim("caravan"), "illegal_target", "R-EDICT-5")


@test
def an_alarm_bell():
    """R-CARD-9 and R-EDICT-2: 3 marches for nothing, and the fourth costs wheat. The bell is free with a `watch`."""
    one = table(cities="0:44", quarters={"watch": [44]}, banners=[(13, 0, 1)])
    do(one, proclaim("alarm_bell"))
    for origin, to in ((13, 9), (9, 4), (4, 8)):
        do(one, wrap("march", origin=origin, to=to))
    equal(one.part["turn"]["free_marches"], 0)
    error(one, wrap("march", origin=8, to=4), "not_enough_cards", "R-BAN-3")
    one = table(cities="0:44", quarters={"watch": [44]}, hands=[{"steel": 1}])
    error(one, proclaim("alarm_bell"), "illegal_target", "R-EDICT-5")


@test
def a_levy():
    """R-CARD-10 and R-CARD-13: beside any own building, with rank 2 only on the ground of a standing city with `watch`."""
    parts = {"quarters": {"watch": [23, 44]}, "board": {"watch": "levy"}, "hands": [{"steel": 1}]}
    built = {"cities": "0:44 0:23", "settlements": "0:20 1:50", "ruins": [23]}
    for hex_, rank in ((13, 2), (9, 1), (11, 1)):
        one = table(**built, **parts)
        equal(do(one, proclaim("levy", hex=hex_))[1], ("banner_recruited", 0, hex_, rank))
        equal(one.count(0), 0)
    one = table(banners=[(13, 0, 1)], robber=16, **built, **parts)
    error(one, proclaim("levy", hex=18), "illegal_target", "R-CARD-10")
    for hex_ in (13, 16):
        error(one, proclaim("levy", hex=hex_), "illegal_target", "R-BAN-1")


@test
def an_ambush():
    """R-CARD-11: 8 less 2 is 6, and it goes when the campaign ends. Wall, `watch` and 2 ranks are 6."""
    parts = {"quarters": {"watch": [44]}, "board": {"watch": "ambush"}, "hands": [{"steel": 2}]}
    one = table(cities="0:44", walls=[44], banners=[(13, 0, 2)], raid={"campaign": 2, "day": 5, "attacks": 1, "target": 44}, **parts)
    do(one, proclaim("ambush"))
    equal((one.strength(), one.part["raid"]["ambushed"]), (6, True))
    one.part["board"]["watch"], one.part["turn"]["proclaimed"] = "ambush", False
    error(one, proclaim("ambush"), "illegal_target", "R-EDICT-5")
    one.state["phase"] = {"type": "roll", "turn": one.turn()}
    equal(roll(one, 1, 6)[2:4], [("raid_attacked", 0, 44, 6, 6, True), ("laurel_won", 0)])
    equal((one.strength(), one.part["raid"]["ambushed"]), (9, False))
    for raid in ({"campaign": 2}, {"campaign": 10, "attacks": 4}):
        error(table(cities="0:44", raid=raid, **parts), proclaim("ambush"), "illegal_target", "R-EDICT-5")


@test
def the_scouts():
    """R-CARD-12: 1 or 2 days, never under 0 or over 5, once in a campaign, also without a target."""
    parts = {"cities": "0:44", "quarters": {"watch": [44]}, "board": {"watch": "scouts"}, "hands": [{"steel": 1}]}
    for day, way, days, now in ((3, "back", 2, 1), (1, "back", 2, 0), (3, "forward", 1, 4), (4, "forward", 2, 5)):
        one = table(raid={"campaign": 2, "day": day}, **parts)
        equal(do(one, proclaim("scouts", way=way, days=days))[1], ("raid_moved", day, now))
        equal(one.part["raid"]["scouted"], True)
    equal(listed(table(raid={"day": 3}, **parts), "scouts"), [("back", 1), ("back", 2), ("forward", 1), ("forward", 2)])
    equal(listed(table(raid={"day": 5}, **parts), "scouts"), [("back", 1), ("back", 2)])
    equal(listed(table(raid={"day": 0}, **parts), "scouts"), [("forward", 1), ("forward", 2)])
    for raid in ({"day": 3, "scouted": True}, {"campaign": 10}):
        error(table(raid=raid, **parts), proclaim("scouts", way="forward", days=1), "illegal_target", "R-EDICT-5")


@test
def hands_with_goods():
    """R-SHOP-3, O-MRAND-4 and O-MTIME-1: goods count for the 7, go after ore in the default, and can be stolen."""
    one = table(cities="1:8", hands=[{"ore": 2, "tile": 3, "ale": 3}, {"wood": 1, "steel": 1}], phase="roll")
    roll(one, 1, 6)
    equal((one.phase(), one.acts()), ("discard", [0]))
    equal(sight.default(one, 0, []), {"type": "discard", "cards": cards(ore=1, tile=2, ale=1)})  # 3-3, 3-2, 2-2-2, then ore
    do(one, {"type": "discard", "cards": cards(tile=3, ale=1)})
    equal(do(one, {"type": "move_robber", "hex": 1}, 1), [("robber_moved", 0, 0, 1), ("theft_seen", 0, 1, "steel")])


@test
def development_cards_name_resources():
    """R-SHOP-4: only 1 resource is left, so year_of_plenty takes 1, however many goods there are."""
    one = table(development=[["year_of_plenty"]], hands=[{}, dict.fromkeys(["wood", "brick", "wool", "wheat"], 19) | {"ore": 18}])
    moves = [m["cards"] for m in sight.legal_moves(one, 0) if m["type"] == "play_year_of_plenty"]
    equal(moves, [cards(ore=1)])
    error(one, {"type": "play_year_of_plenty", "cards": cards(ore=2)}, "illegal_target", "R-DEV-10")
    error(one, {"type": "play_year_of_plenty", "cards": cards(wood=1)}, "supply_empty", "R-DEV-11")
    one = table(hands=[{"wool": 1, "wheat": 1, "ore": 1}])
    one.state["deck"].remove("knight")
    one.state["deck"].insert(0, "knight")
    do(one, {"type": "buy_development"})
    error(one, {"type": "play_knight"}, "card_not_playable", "R-DEV-4")
    one = table(development=[["monopoly"]], hands=[{}, {"ore": 2, "steel": 2}, {"ore": 1}])
    equal(do(one, {"type": "play_monopoly", "resource": "ore"})[1], ("monopoly_taken", 0, "ore", [{"seat": 1, "count": 2}, {"seat": 2, "count": 1}]))


@test
def a_hidden_point():
    """R-MWIN-3 and R-WIN-2: hidden points win, but the lead that counts is that of the public ones."""
    raid = {"campaign": 10, "attacks": 3}
    one = table(cities="1:23", settlements="0:44", hands=[{"wool": 1, "wheat": 1, "ore": 1}], raid=raid)
    one.state["deck"].remove("victory_point")
    one.state["deck"].insert(0, "victory_point")
    equal([e[0] for e in do(one, {"type": "buy_development"})], ["development_bought_seen", "game_finished"])
    equal(one.log[-1]["results"], [{"seat": 0, "victory_point_cards": 1, "points": 2}, {"seat": 1, "victory_point_cards": 0, "points": 2}, {"seat": 2, "victory_point_cards": 0, "points": 0}])
    equal(one.heard_by(1)[0], {"type": "development_bought_hidden", "seat": 0})
    one = table(settlements="0:44 1:23", development=[[], ["victory_point"] * 3], raid=raid)
    equal(one.points_to_win(), 1)


@test
def what_everybody_sees():
    """O-MVIEW-1 and O-VIEW-3."""
    one = table(cities="0:44 1:23", walls=[44], quarters={"watch": [44]}, banners=[(13, 1, 2), (4, 0, 3)], raid={"campaign": 4, "day": 2, "attacks": 2, "target": 44}, hands=[{"tile": 13, "ale": 14}])
    public = sight.view(one, 1)["public"]
    want = {"campaign": 4, "day": 2, "attacks": 2, "target": 44, "ambushed": False, "scouted": False, "strength": 9, "defence": 6}
    equal((public["expansion"]["raid"], public["expansion"]["points_to_win"]), (want, 13))
    equal(public["supply"], dict.fromkeys(["wood", "brick", "wool", "wheat", "ore"], "two_or_more") | {"tile": "one", "steel": "two_or_more"})
    one.part["raid"]["ambushed"] = True
    equal(sight.view(one, None)["public"]["expansion"]["raid"]["strength"], 7)
    equal((public["players"][0]["resource_cards"], sight.view(one, 1)["own"]["resources"]), (27, cards()))


@test
def a_new_game():
    """R-MUR-3, R-RAID-1 and O-MRAND-1: three draws after the deck. With 3 players they are the bytes 192 to 203."""
    config = {"mode": "variable", "colours": ["blue", "red", "orange"]}
    one = rules.Referee.new(config, "00" * 192 + luck(4, 11, 12)[:24])
    equal(one.part["board"], {"works": "masons", "fair": "caravan", "watch": "alarm_bell"})
    equal((one.state["supply"], one.part["proclaimed"]), (cards(dict.fromkeys(["wood", "brick", "wool", "wheat", "ore"], 19), tile=14, ale=14, steel=14), none_of(ALL_EDICTS)))
    equal(one.part["raid"], {"campaign": 1, "day": 0, "attacks": 0, "target": None, "ambushed": False, "scouted": False})
    equal(blank(5)["supply"], cards(dict.fromkeys(["wood", "brick", "wool", "wheat", "ore"], 24), tile=20, ale=20, steel=20))


@test
def moves_close_offers():
    """O-TRADE-7 holds for the moves of Murallas, and wrong phases have two rules."""
    one = table(cities="0:44", hands=[{"wood": 1, "brick": 1, "wool": 1}])
    do(one, {"type": "offer_trade", "give": cards(wool=1), "get": cards(steel=2)})
    do(one, wrap("make", corner=44, good="tile"))
    equal(one.state["phase"]["trade"], {"offer": None, "proposals": []})
    one = table(cities="0:44", development=[["road_building"]])
    do(one, {"type": "play_road_building"})
    error(one, wrap("build_wall", corner=44), "wrong_phase", "O-MOVE-1")
    error(one, {"type": "build_road", "edge": 0}, "wrong_phase", "O-MOVE-1")
    do(one, {"type": "place_road", "edge": edge(44, 48)})
    equal((one.phase(), one.state["phase"]["remaining"]), ("road_building", 1))
    do(one, {"type": "place_road", "edge": edge(48, 51)})
    equal((one.phase(), one.state["roads"].count(0)), ("main", 2))


def main():
    global ENGINE
    bad, wrong = 0, (AssertionError,)
    if "--engine" in sys.argv[1:]:
        import main as games

        ENGINE, wrong = games.Library(), (AssertionError, games.Difference)
    for one in TESTS:
        try:
            one()
        except wrong as error_:
            bad += 1
            print(f"hand_made: {one.__name__}: {error_}")
    if bad:
        sys.exit(1)
    print(f"hand_made: {len(TESTS)} situations, each as the contract says" + (", and the engine too" if ENGINE else ""))


if __name__ == "__main__":
    main()
