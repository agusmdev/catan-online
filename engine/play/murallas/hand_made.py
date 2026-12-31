#!/usr/bin/env python3
"""States made by hand, and what the contract says must come of them. The expected results were worked out on paper.

The referee is checked before the engine is: a random game only says that two implementations agree. The board is the one
of R-FIX-2 and R-FIX-3, because rules.md prints it. Run it alone: it needs no engine.
"""

import sys

from referee import Referee, new_turn_part
from sight import act, default, legal_moves, view, wrap
from table import ACTIONS, BRANCHES, DECKS, DEVELOPMENT, FACES, cards, none_of

HEXES = """desert; fields 8; pasture 11; hills 6; pasture 3; forest 4; mountains 9; forest 10; fields 5; hills 12; forest 11;
pasture 5; fields 2; hills 9; mountains 4; forest 8; mountains 6; fields 3; pasture 10"""
PORTS = [((0, 3), None), ((1, 5), "wool"), ((10, 15), None), ((11, 16), "ore"), ((26, 32), None), ((33, 38), "wheat"), ((42, 46), "brick"), ((47, 51), None), ((49, 52), "wood")]
TESTS = []


def test(function):
    TESTS.append(function)
    return function


def edge(a, b):
    return Referee(blank()).map.ends.index((min(a, b), max(a, b)))


def blank(seats=3):
    config = {"mode": "variable", "colours": ["blue", "red", "orange", "white", "green", "brown"][:seats]}
    return Referee.new(config, "00" * 416).state


def table(seats=3, cities="", settlements="", roads="", hands=(), number=1, active=0, phase="main", **part):
    """`cities="0:8 0:23"` gives two cities to seat 0, `roads="0:8-13"` a road. The rest of `part` goes into the expansion."""
    state = blank(seats)
    one = Referee(state)
    if seats < 5:
        lands = [line.split() for line in HEXES.replace("\n", " ").split(";")]
        state["board"]["hexes"] = [{"type": "desert"} if len(x) == 1 else {"type": "land", "terrain": x[0], "number": int(x[1])} for x in lands]
        state["board"]["ports"] = [{"type": "any", "edge": one.map.ends.index(e)} if kind is None else {"type": "resource", "edge": one.map.ends.index(e), "resource": kind} for e, kind in PORTS]
        state["robber"] = 0
    for text, piece in ((cities, "city"), (settlements, "settlement")):
        for seat, corner in (x.split(":") for x in text.split()):
            state["buildings"][int(corner)] = {"seat": int(seat), "piece": piece}
    for seat, ends in (x.split(":") for x in roads.split()):
        state["roads"][one.map.ends.index(tuple(sorted(map(int, ends.split("-")))))] = int(seat)
    for seat, held in enumerate(hands):
        one.gain(seat, held)
    turn = {"number": number, "first": 0, "active": active, "development_played": False, "bought": none_of(DEVELOPMENT)}
    state["phase"] = {"type": "roll", "turn": turn} if phase == "roll" else {"type": "main", "turn": turn, "dice": [1, 1], "trade": {"offer": None, "proposals": []}}
    mine = state["expansion"]
    for seat, levels in enumerate(part.pop("levels", [])):
        mine["levels"][seat] = dict(zip(BRANCHES, levels, strict=True))
    for seat, held in enumerate(part.pop("actions", [])):
        for card in held:
            mine["hands"][seat][card] += 1
            mine["deck"][card] -= 1
    for corner, seat, rank, ready in part.pop("banners", []):
        mine["banners"].append({"corner": corner, "seat": seat, "rank": rank, "ready": ready, "today": "idle"})
    mine["banners"].sort(key=lambda x: x["corner"])
    mine["landmarks"] |= {branch: {"seat": s, "corner": c} for branch, (s, c) in part.pop("landmarks", {}).items()}
    mine |= part
    return Referee(state)


def luck(*numbers):
    return "".join(f"{n:08x}" for n in numbers).ljust(80, "0")


def roll(one, a, b, face, *draws):
    seat = one.active()
    assert one.verdict(seat, {"type": "roll_dice"}) is None
    one.play(seat, {"type": "roll_dice"}, luck(a - 1, b - 1, FACES.index(face), *draws))
    return told(one)


def do(one, move, seat=None, *draws):
    seat = one.active() if seat is None else seat
    no = one.verdict(seat, move)
    assert no is None, f"{move} is refused: {no}"
    one.play(seat, move, luck(*draws))
    return told(one)


def told(one):
    """The events in short: the type, then the values."""
    events = [e["event"]["event"] if e["type"].startswith("expansion") else e for e in one.log]
    return [(e["type"], *(v for k, v in e.items() if k != "type")) for e in events]


def error(one, move, *want, seat=None):
    got = one.verdict(one.active() if seat is None else seat, move)
    assert got == (want or None), f"{move}: {got}, not {want}"


def equal(got, want):
    assert got == want, f"\n   got {got}\n  want {want}"


def places(one, kind, key="corner", seat=None):
    moves = [m["move"]["move"] for m in legal_moves(one, one.active() if seat is None else seat) if m["type"] == "expansion"]
    return [m[key] for m in moves if m["type"] == kind]


@test
def a_city_yields_a_good():
    """R-GOOD-1, R-RUIN-1. Corner 8 touches the desert, hex 1 (fields 8) and hex 4 (pasture 3)."""
    one = table(cities="0:8 1:1", settlements="2:9", ruins=[1], phase="roll")
    events = roll(one, 3, 5, "muster")
    equal(events[1], ("event_rolled", 0, "muster"))
    equal(events[2], ("resources_produced", [1, 15], [{"seat": 0, "cards": cards(wheat=1, ale=1)}, {"seat": 1, "cards": cards(wheat=1)}, {"seat": 2, "cards": cards(wheat=1)}], []))
    one = table(cities="0:8", phase="roll")
    equal(roll(one, 1, 2, "muster")[2][2], [{"seat": 0, "cards": cards(wool=2)}])


@test
def a_good_runs_short():
    """R-GOOD-2: ale is short for two and nobody gets any, while wheat is paid. Then for one, who takes the rest."""
    one = table(cities="0:8 1:1", phase="roll")
    one.gain(2, {"ale": 13})
    equal(roll(one, 3, 5, "muster")[2][2:], ([{"seat": 0, "cards": cards(wheat=1)}, {"seat": 1, "cards": cards(wheat=1)}], [{"resource": "ale", "supply": 1, "receiver": None}]))
    one = table(cities="0:8 0:1", phase="roll")
    one.gain(2, {"ale": 13})
    equal(roll(one, 3, 5, "muster")[2][2:], ([{"seat": 0, "cards": cards(wheat=2, ale=1)}], [{"resource": "ale", "supply": 1, "receiver": 0}]))


@test
def a_branch_face_draws():
    """R-EVENT-4, R-DECK-2, O-MRAND-3. The lower die is 2. From seat 1: level 2 draws, level 1 does not, four cards do not."""
    one = table(levels=[(4, 0, 0), (2, 0, 0), (1, 0, 0)], actions=[["toll", "toll", "levy", "levy"]], number=2, active=1, phase="roll")
    equal(roll(one, 6, 2, "works", 5)[2], ("action_drawn", 1, "masons"))  # four road_crew, then masons are 4 to 7
    equal(one.part["hands"][1]["masons"], 1)
    equal(len(one.log), 4)
    hidden = [e["event"]["event"] for e in one.heard_by(0) if e["type"] == "expansion"][1]
    equal(hidden, {"type": "action_drawn_hidden", "seat": 1, "branch": "works"})
    # Two in one roll, clockwise, and the second draws from what is left: 15 cards, 3 of them road_crew.
    one = table(levels=[(1, 0, 0), (0, 4, 0), (1, 0, 0)], number=3, active=2, phase="roll")
    equal(roll(one, 1, 1, "works", 0, 3)[2:4], [("action_drawn", 2, "road_crew"), ("action_drawn", 0, "masons")])


@test
def a_deck_forms_again():
    """R-DECK-1: from the played ones of its branch, and nobody draws when there are none."""
    empty = {card: 0 if card in DECKS["watch"] else n for deck in DECKS.values() for card, n in deck.items()}
    played = none_of(ACTIONS) | {"scouts": 1, "levy": 2, "toll": 1}
    one = table(levels=[(0, 0, 4)], deck=dict(empty), played=dict(played), phase="roll")
    equal(roll(one, 2, 2, "watch", 2)[2], ("action_drawn", 0, "scouts"))
    equal((one.part["played"]["toll"], one.part["played"]["levy"], one.part["deck"]["levy"]), (1, 0, 2))
    one = table(levels=[(0, 0, 4)], deck=dict(empty), phase="roll")
    equal(roll(one, 2, 2, "watch")[2][0], "resources_produced")


@test
def a_muster():
    """R-EVENT-3: the highest rank, then the lowest corner. It can act at once."""
    one = table(cities="0:8", roads="0:8-13 0:13-9 0:13-18 0:5-9", banners=[(9, 0, 2, False), (18, 0, 2, False), (13, 0, 1, False), (40, 1, 3, True)], phase="roll")
    equal(roll(one, 1, 1, "muster")[2:3], [("banner_mustered", 0, 9)])
    assert one.banner(9)["ready"] and one.banner(9)["today"] == "idle" and 9 in places(one, "march", "origin")


@test
def a_raid_that_is_held():
    """R-RAID-1 to R-RAID-6. Three cities and one attack before: strength 4."""
    cities, banners = "0:8 1:23 2:44", [(9, 0, 3, True), (30, 1, 1, True)]
    one = table(cities=cities, banners=banners, raid={"day": 5, "attacks": 1}, phase="roll")
    equal(roll(one, 1, 1, "forced_march")[2:5], [("raid_moved", 5, 6), ("raid_attacked", 4, [3, 1, 0], True), ("laurel_won", 0)])
    equal((one.part["raid"], [b["ready"] for b in one.part["banners"]], one.points(0)), ({"day": 0, "attacks": 2}, [False, False], 3))
    # The best already has 3 laurels: a card of each good, and of ale there is none.
    one = table(cities=cities, banners=banners, raid={"day": 5, "attacks": 1}, laurels=[3, 0, 0], phase="roll")
    one.gain(2, {"ale": 14})
    equal(roll(one, 1, 1, "march")[4], ("cards_taken", 0, cards(tile=1, steel=1)))
    # Two alike, clockwise from the active player, and the last tile goes to the first of them.
    one = table(cities=cities, banners=[(9, 0, 2, True), (30, 1, 2, True)], raid={"day": 5, "attacks": 1}, number=2, active=1, phase="roll")
    one.gain(2, {"tile": 13})
    equal(roll(one, 1, 1, "march")[4:6], [("cards_taken", 1, cards(tile=1, ale=1, steel=1)), ("cards_taken", 0, cards(ale=1, steel=1))])
    # Strength: at most 3 for the attacks before.
    one = table(cities=cities, raid={"day": 4, "attacks": 9}, phase="roll")
    equal(roll(one, 1, 1, "forced_march")[3][1], 6)


@test
def a_raid_that_sacks():
    """R-RAID-7 to R-RAID-9. Seat 0 has two cities and share 0, seat 1 one city and share 0, seat 2 a wall."""
    one = table(cities="0:8 0:23 1:1 2:44", walls=[44], landmarks={"fair": (1, 1)}, levels=[(0, 0, 0), (0, 3, 0)], raid={"day": 5, "attacks": 0}, phase="roll")
    equal(one.points(1), 4)
    equal(roll(one, 3, 5, "march")[3:], [("raid_attacked", 4, [0, 0, 1], False), ("city_ruined", 1, 1)])
    equal((one.points(1), one.phase(), one.acts(), one.part["landmarks"]["fair"]), (1, "sack", [0], {"seat": 1, "corner": 1}))
    error(one, wrap("yield_city", corner=8), "seat_may_not_act", "R-RAID-8", seat=1)
    error(one, wrap("yield_city", corner=44), "illegal_target", "R-RAID-8")
    error(one, wrap("rally", corner=8), "wrong_phase", "R-TURN-3")
    # Corner 8 has 5 + 2 pips, corner 23 (hexes 4, 8 and 9: 3, 5 and 12) has 2 + 4 + 1. Equal, so the lower corner.
    equal(default(one, 0, []), wrap("yield_city", corner=8))
    equal(do(one, wrap("yield_city", corner=8)), [("city_ruined", 0, 8), ("resources_produced", [1, 15], [{"seat": 0, "cards": cards(wheat=1)}, {"seat": 1, "cards": cards(wheat=1)}], [])])
    # A wall goes in place of its city. Only who has a standing city counts for the smallest share.
    one = table(cities="0:8 1:1 2:44", walls=[8], ruins=[1], banners=[(20, 2, 1, True)], raid={"day": 5, "attacks": 3}, phase="roll")
    equal(roll(one, 1, 1, "march")[3:6], [("raid_attacked", 5, [1, 0, 1], False), ("wall_lost", 0, 8), ("city_ruined", 2, 44)])
    equal((one.part["walls"], one.part["ruins"]), ([], [1, 44]))


@test
def a_laurel_that_wins():
    """R-RAID-9: the game ends before the two dice are resolved."""
    one = table(cities="0:8 0:23 0:44 0:30", settlements="0:1 0:20 0:38", laurels=[2, 0, 0], banners=[(9, 0, 3, True), (14, 0, 3, True)], raid={"day": 5, "attacks": 0}, phase="roll")
    equal(one.points(0), 13)
    events = roll(one, 3, 5, "march")
    equal([e[0] for e in events], ["dice_rolled", "event_rolled", "raid_moved", "raid_attacked", "laurel_won", "game_finished"])
    equal((one.phase(), events[-1][1]), ("finished", 0))


@test
def a_seven():
    """R-WALL-3, R-CARD-15: 9 cards are allowed with a wall, 10 are not, and who is safe discards nothing."""
    hands = [{"wood": 5, "tile": 4}, {"wood": 6, "brick": 4}, {"wool": 12}]
    one = table(cities="0:8 1:23", walls=[8, 23], hands=hands, safe=[2], phase="roll")
    equal(len(roll(one, 3, 4, "muster")), 2)
    equal((one.phase(), one.acts()), ("discard", [1]))
    error(one, {"type": "discard", "cards": cards(wood=4)}, "illegal_target", "R-SEVEN-1", seat=1)
    error(one, {"type": "discard", "cards": cards(wool=5)}, "not_enough_cards", "R-SEVEN-1", seat=1)
    equal(default(one, 1, []), {"type": "discard", "cards": cards(wood=4, brick=1)})  # 6-4, 5-4, then 4-4 and 3-4, 3-3
    do(one, {"type": "discard", "cards": cards(wood=5)}, 1)
    equal(one.phase(), "move_robber")
    # Hex 8 has corner 23, of seat 1 alone. The theft takes the card at place 4 of wood, brick x4.
    equal(do(one, {"type": "move_robber", "hex": 8}, None, 4), [("robber_moved", 0, 0, 8), ("theft_seen", 0, 1, "brick")])


@test
def nobody_robs_who_is_safe():
    """R-CARD-16. Hex 4 has corners 8, 13, 18, 23, 17 and 12."""
    for safe, phase, events in (([], "steal", 2), ([1], "main", 3), ([1, 2], "main", 2)):
        one = table(cities="1:8 2:23", hands=[{}, {"ale": 1}, {"tile": 1}], banners=[(12, 0, 1, True)], roads="0:12-17", safe=safe)
        do(one, wrap("chase_robber", corner=12))
        equal(one.state["phase"]["cause"], "chase")
        equal((len(do(one, {"type": "move_robber", "hex": 4})) + 1, one.phase()), (events, phase))
    one = table(cities="1:8 2:23", hands=[{}, {"ale": 1}, {"tile": 3}], roads="0:12-17", banners=[(12, 0, 1, True)])
    do(one, wrap("chase_robber", corner=12))
    do(one, {"type": "move_robber", "hex": 4})
    equal(default(one, 0, []), {"type": "steal", "seat": 2})
    equal(one.banner(12) | {"corner": 0}, {"corner": 0, "seat": 0, "rank": 1, "ready": False, "today": "acted"})


@test
def a_landmark():
    """R-BRANCH-2, R-MARK-1 to R-MARK-4 and O-MMOVE-2."""
    one = table(cities="0:8 1:1 1:44", levels=[(2, 0, 0), (2, 0, 0)], hands=[{"tile": 14}])
    error(one, wrap("improve", branch="works", site=None), "illegal_target", "O-MMOVE-2")
    error(one, wrap("improve", branch="works", site=1), "illegal_target", "R-MARK-3")
    error(one, wrap("improve", branch="fair", site=8), "illegal_target", "O-MMOVE-2")
    error(one, wrap("improve", branch="fair", site=None), "not_enough_cards", "R-BRANCH-2")
    equal(do(one, wrap("improve", branch="works", site=8)), [("branch_raised", 0, "works", 3), ("landmark_taken", 0, "works", 8, None)])
    equal((one.points(0), one.count(0)), (4, 11))
    one.state["phase"]["turn"]["active"] = 1
    one.pay(0, {"tile": 11})
    one.gain(1, {"tile": 9})
    equal(do(one, wrap("improve", branch="works", site=None)), [("branch_raised", 1, "works", 3)])  # an equal level
    equal(places(one, "improve", "site"), [1, 44])
    equal(do(one, wrap("improve", branch="works", site=44))[1], ("landmark_taken", 1, "works", 44, 0))
    equal((one.points(0), one.count(1)), (2, 1))
    error(one, wrap("improve", branch="works", site=1), "nothing_left", "R-BRANCH-1")
    one = table(cities="0:8", levels=[(3, 2, 0)], landmarks={"works": (0, 8)}, hands=[{"ale": 9}])
    error(one, wrap("improve", branch="fair", site=8), "illegal_target", "R-MARK-4")
    one = table(cities="0:8", ruins=[8], hands=[{"ale": 9}])
    error(one, wrap("improve", branch="fair", site=None), "illegal_target", "R-BRANCH-2")


@test
def walls_and_ruins():
    """R-WALL-1, R-RUIN-3, R-BRANCH-3: with Andamios each costs 1 ore less, and a city 2."""
    one = table(cities="0:8 0:23", settlements="0:44", ruins=[23], hands=[{"wood": 1, "brick": 2, "wheat": 3, "ore": 2}], levels=[(2, 0, 0)])
    error(one, wrap("build_wall", corner=23), "illegal_target", "R-WALL-1")
    error(one, wrap("repair", corner=8), "illegal_target", "R-RUIN-3")
    equal(do(one, wrap("build_wall", corner=8)), [("wall_built", 0, 8)])
    equal(do(one, wrap("repair", corner=23)), [("city_repaired", 0, 23)])
    equal(do(one, {"type": "build_city", "corner": 44}), [("city_built", 0, 44)])
    equal(one.count(0), 0)
    one = table(cities="0:8", hands=[{"wood": 1, "brick": 1}])
    error(one, wrap("build_wall", corner=8), "not_enough_cards", "R-WALL-1")


@test
def a_banner_lives():
    """R-BAN-1 to R-BAN-4, R-BRANCH-3."""
    one = table(cities="0:8", roads="0:8-13 0:13-9", hands=[{"wood": 1, "wool": 3, "ore": 2, "wheat": 1}], levels=[(0, 0, 2)])
    equal(places(one, "recruit"), [9, 13])
    equal(do(one, wrap("recruit", corner=9)), [("banner_recruited", 0, 9)])
    error(one, {"type": "build_settlement", "corner": 9}, "illegal_target", "R-BLD-5")
    do(one, wrap("promote", corner=9))
    equal(do(one, wrap("promote", corner=9)), [("banner_promoted", 0, 9, 3)])
    error(one, wrap("promote", corner=9), "illegal_target", "R-BAN-2")
    do(one, wrap("rally", corner=9))
    equal((one.count(0), one.part["turn"]["free_rally_used"], one.share(0)), (1, True, 3))
    error(one, wrap("rally", corner=9), "illegal_target", "R-BAN-3")
    error(one, wrap("march", origin=9, to=13), "illegal_target", "R-BAN-4")
    for seat in (0, 1, 2):
        do(one, {"type": "end_turn"})
        roll(one, 1, 1, "muster") if seat < 2 else None
    roll(one, 1, 1, "muster")
    error(one, wrap("march", origin=9, to=8), "illegal_target", "R-BAN-5")
    equal(do(one, wrap("march", origin=9, to=13)), [("banner_marched", 0, 9, 13)])
    equal(do(one, wrap("rally", corner=13))[0][0], "banner_rallied")
    error(one, wrap("march", origin=13, to=9), "illegal_target", "R-BAN-4")  # it has acted


@test
def the_free_rally_comes_with_the_level():
    """R-BRANCH-3: a rally that was paid for before the level does not use it up. And R-BAN-3 pays for the third."""
    one = table(cities="0:8", levels=[(0, 0, 1)], hands=[{"wheat": 2, "steel": 2}], banners=[(c, 0, 1, False) for c in (20, 22, 24)])
    do(one, wrap("rally", corner=20))
    equal((one.hand(0), one.part["turn"]["free_rally_used"]), (cards(wheat=1, steel=2), False))
    do(one, wrap("improve", branch="watch", site=None))
    do(one, wrap("rally", corner=22))
    equal((one.hand(0), one.part["turn"]["free_rally_used"]), (cards(wheat=1), True))
    do(one, wrap("rally", corner=24))
    equal(one.count(0), 0)


@test
def a_laurel_without_a_city():
    """R-RAID-5: seat 0 has only a ruin. Strength 1 for the city of seat 1, share 2."""
    one = table(cities="0:8 1:44", ruins=[8], banners=[(20, 0, 2, True)], raid={"day": 5, "attacks": 0}, phase="roll")
    equal(roll(one, 1, 1, "march")[3:5], [("raid_attacked", 1, [2, 0, 0], True), ("laurel_won", 0)])


@test
def a_march_displaces():
    """R-BAN-5 to R-BAN-7. Seat 0 comes from 7 by 12 to 17, where seat 1 stands."""
    roads = "0:7-12 0:12-17"
    base = dict(cities="0:3 1:44", hands=[{}, {}])
    one = table(roads=roads, banners=[(7, 0, 2, True), (17, 1, 1, True)], **base)
    equal(do(one, wrap("march", origin=7, to=17)), [("banner_marched", 0, 7, 17), ("banner_displaced", 1, 17), ("banner_dismissed", 1, 17)])
    one = table(roads=roads + " 1:17-23", banners=[(7, 0, 2, True), (17, 1, 1, True)], **base)
    equal(do(one, wrap("march", origin=7, to=17))[2:], [("banner_retreated", 1, 17, 23)])
    one = table(roads=roads + " 1:17-23 1:18-23", banners=[(7, 0, 2, True), (17, 1, 1, True)], **base)
    equal(len(do(one, wrap("march", origin=7, to=17))), 2)
    equal((one.phase(), one.acts(), one.ours()), ("retreat", [1], {"type": "retreat", "dice": [1, 1], "seat": 1, "rank": 1, "origin": 17}))
    equal(places(one, "retreat", seat=1), [18, 23])
    equal(do(one, wrap("retreat", corner=18), 1), [("banner_retreated", 1, 17, 18)])
    equal((one.phase(), one.banner(18)["ready"]), ("main", False))
    one = table(roads=roads, banners=[(7, 0, 2, True), (17, 1, 2, True)], **base)
    error(one, wrap("march", origin=7, to=17), "illegal_target", "R-BAN-6")
    one = table(roads=roads, banners=[(7, 0, 3, True), (12, 1, 1, True)], **base)
    error(one, wrap("march", origin=7, to=17), "illegal_target", "R-BAN-5")  # nobody passes a banner of another


@test
def a_banner_cuts_a_route():
    """R-BAN-9, R-BAN-11 and R-LONG-5. Five roads of seat 1 from 0 to 17, and seat 0 goes to 7 or 12 from outside."""
    line = "1:0-3 1:3-7 1:7-12 1:12-17 1:17-23"
    one = table(cities="0:22 1:44", roads=line + " 0:17-22", banners=[])
    one.state["longest_road"] = 1
    equal(one.route(1), 5)
    one = table(cities="0:28", roads=line + " 0:17-22 0:22-28", banners=[(22, 0, 1, True)])
    one.state["longest_road"] = 1
    equal(do(one, wrap("march", origin=22, to=17)), [("banner_marched", 0, 22, 17), ("award_changed", "longest_road", 1, None)])
    error(one, {"type": "build_road", "edge": edge(17, 23)}, "illegal_target", "R-BLD-3")
    # A banner of seat 1 on 17 is displaced and may go to 0, 3, 7, 12 or 23: the award waits for it.
    one = table(cities="0:28", roads=line + " 0:17-22 0:22-28", banners=[(22, 0, 2, True), (17, 1, 1, False)])
    one.state["longest_road"] = 1
    equal([e[0] for e in do(one, wrap("march", origin=22, to=17))], ["banner_marched", "banner_displaced"])
    equal((one.state["longest_road"], places(one, "retreat", seat=1)), (1, [0, 3, 7, 12, 23]))
    equal(do(one, wrap("retreat", corner=23), 1)[1], ("award_changed", "longest_road", 1, None))


@test
def routes():
    """R-LONG-1 to R-LONG-3: a ring of six roads around hex 4 with a tail of two."""
    ring = " ".join(f"0:{a}-{b}" for a, b in zip([8, 13, 18, 23, 17, 12], [13, 18, 23, 17, 12, 8], strict=True))
    one = table(roads=ring + " 0:18-24 0:24-30")
    equal(one.route(0), 8)
    one.state["buildings"][18] = {"seat": 1, "piece": "settlement"}
    equal(one.route(0), 6)


@test
def trades():
    """R-BRANCH-3, R-BRANCH-4, R-GOOD-4 and R-CARD-6. Corner 3 has a 3:1 port, 11 the one for ore."""
    one = table(settlements="0:3 1:11", levels=[(0, 1, 0), (0, 2, 0), (0, 2, 0)], hands=[{"tile": 9}])
    equal((one.rates(0, "tile"), one.rates(1, "ore"), one.rates(1, "ale"), one.rates(2, "ale")), ([3, 4], [2, 3, 4], [3, 4], [3, 4]))
    one.part["levels"][0]["fair"] = 2
    equal(one.rates(0, "steel"), [2, 3, 4])
    one.part["turn"]["market_day"] = True
    equal(do(one, {"type": "trade_supply", "give": "tile", "rate": 2, "get": "ore"}), [("supply_traded", 0, "tile", 2, "ore", 2)])
    equal(do(one, {"type": "trade_supply", "give": "tile", "rate": 3, "get": "ore"}), [("supply_traded", 0, "tile", 3, "ore")])
    one.part["turn"]["market_day"] = True
    one.gain(2, {"steel": 13})
    equal(do(one, {"type": "trade_supply", "give": "tile", "rate": 2, "get": "steel"}), [("supply_traded", 0, "tile", 2, "steel")])
    assert not one.part["turn"]["market_day"]
    error(one, {"type": "trade_supply", "give": "tile", "rate": 2, "get": "steel"}, "supply_empty", "R-TRADE-12")
    error(one, {"type": "trade_supply", "give": "ale", "rate": 5, "get": "ale"}, "malformed_move", "R-TRADE-8")


def with_card(card, **more):
    return table(actions=[[card]], **more)


@test
def cards_of_works():
    one = with_card("road_crew", cities="0:8", hands=[{"wood": 1}])
    equal(do(one, act("road_crew")), [("action_played", 0, {"type": "road_crew"})])
    do(one, {"type": "build_road", "edge": edge(8, 13)})
    error(one, act("road_crew"), "card_not_playable", "O-MOVE-1")
    one = with_card("masons", cities="0:8 0:23 1:1", walls=[8], ruins=[23])
    equal(places(one, "play_action", "action"), [{"type": "masons", "corner": 23}])
    equal(do(one, act("masons", corner=23))[1], ("city_repaired", 0, 23))
    # Hex 1 (fields 8) with a city and a settlement: 2 wheat and 1 ale, of which there is none. Hex 0 is the desert.
    one = with_card("good_seam", cities="0:8", settlements="0:1")
    one.gain(1, {"ale": 14})
    equal([a["hex"] for a in places(one, "play_action", "action")], [1, 4])
    equal(do(one, act("good_seam", hex=1))[1], ("cards_taken", 0, cards(wheat=2)))
    one = with_card("full_kilns", cities="0:8 0:23", walls=[8, 23])
    equal(do(one, act("full_kilns"))[1], ("cards_taken", 0, cards(tile=3)))
    one = with_card("full_kilns")
    one.gain(1, {"tile": 14})
    error(one, act("full_kilns"), "illegal_target", "R-DECK-4")


@test
def a_new_route():
    """R-CARD-4. The way 8-13-18-24: only 18-24 has a loose end. Once it is gone, the free edges at 8, 13 and 18 are left."""
    one = with_card("new_route", cities="0:8", roads="0:8-13 0:13-18 0:18-24")
    moves = places(one, "play_action", "action")
    equal({m["origin"] for m in moves}, {edge(18, 24)})
    equal({m["to"] for m in moves}, {edge(4, 8), edge(8, 12), edge(9, 13), edge(18, 23)})
    error(one, act("new_route", origin=edge(18, 24), to=edge(24, 30)), "illegal_target", "R-BLD-4")
    error(one, act("new_route", origin=edge(18, 24), to=edge(8, 13)), "illegal_target", "R-BLD-3")
    error(one, act("new_route", origin=edge(18, 24), to=edge(18, 24)), "illegal_target", "R-CARD-4")
    equal(do(one, act("new_route", origin=edge(18, 24), to=edge(4, 8)))[1], ("road_moved", 0, edge(18, 24), edge(4, 8)))
    one = with_card("new_route", cities="0:8", roads="0:8-13", banners=[(13, 0, 1, False)])
    equal(places(one, "play_action", "action"), [])


@test
def cards_of_fair():
    one = with_card("market_day")
    do(one, act("market_day"))
    one.part["hands"][0]["market_day"] = 1
    error(one, act("market_day"), "illegal_target", "R-DECK-4")
    # Hands of 2, 3, 3 and 9 cards, and the last is safe. The draw is among wood, wood, steel, then ore x3.
    one = with_card("toll", seats=4, hands=[{"wool": 2}, {"wood": 2, "steel": 1}, {"ore": 3}, {"ore": 9}], safe=[3])
    equal(do(one, act("toll"), None, 2, 0)[1:], [("theft_seen", 0, 1, "steel"), ("theft_seen", 0, 2, "ore")])
    equal(one.heard_by(2)[1], {"type": "theft_hidden", "thief": 0, "victim": 1})
    one = with_card("forced_barter", hands=[{"wood": 2, "ale": 1}, {"tile": 1}, {}])
    error(one, act("forced_barter", seat=2, get="tile", give="wood"), "illegal_target", "R-CARD-8")
    error(one, act("forced_barter", seat=1, get="tile", give="ale"), "not_enough_cards", "R-CARD-8")
    error(one, act("forced_barter", seat=1, get="ale", give="ale"), "malformed_move", "O-MOVE-1")
    equal(do(one, act("forced_barter", seat=1, get="tile", give="wood"))[1], ("bartered", 0, 1, "tile", "wood", 1))
    equal((one.hand(0), one.hand(1)), (cards(wood=1, tile=1, ale=1), cards(wood=1)))
    one = with_card("town_feast")
    one.gain(1, {"tile": 13})
    error(one, act("town_feast", cards=["ale", "tile"]), "malformed_move", "O-MOVE-1")
    equal(do(one, act("town_feast", cards=["tile", "tile"]))[1], ("cards_taken", 0, cards(tile=1)))
    # Corners 8 and 23 touch the desert, fields, pasture; and pasture, fields, hills. The robber does not matter.
    one = with_card("caravan", cities="0:8 0:23 0:44", ruins=[44])
    one.state["robber"] = 1
    equal(do(one, act("caravan"))[1], ("cards_taken", 0, cards(brick=1, wool=1, wheat=1)))


@test
def cards_of_watch():
    one = with_card("alarm_bell", roads="0:8-13 0:13-18", banners=[(8, 0, 1, False), (13, 0, 1, True), (18, 0, 1, False)])
    one.banner(13)["today"], one.banner(18)["today"] = "rallied", "acted"
    do(one, act("alarm_bell"))
    equal([(b["ready"], b["today"]) for b in one.part["banners"]], [(True, "idle"), (True, "idle"), (False, "acted")])
    one = with_card("levy", roads="0:8-13", banners=[(8, 0, 2, True), (13, 1, 1, True)])
    equal(places(one, "play_action", "action"), [{"type": "levy", "corner": 8}])
    equal(do(one, act("levy", corner=8))[1], ("banner_promoted", 0, 8, 3))
    one = with_card("levy", roads="0:8-13", banners=[(c, 0, 1, True) for c in (8, 20, 22, 24)])
    error(one, act("levy", corner=13), "nothing_left", "R-MUR-4")
    one = with_card("ambush", banners=[(8, 1, 3, True), (13, 1, 1, False), (20, 0, 2, True)])
    equal(places(one, "play_action", "action"), [{"type": "ambush", "corner": 8}])
    error(one, act("ambush", corner=13), "illegal_target", "R-DECK-4")
    error(one, act("ambush", corner=20), "illegal_target", "R-CARD-13")
    equal(do(one, act("ambush", corner=8))[1], ("banner_ambushed", 1, 8, 2))
    for day, way, want in ((0, "back", None), (1, "back", 0), (4, "forward", 5), (2, "forward", 4), (5, "forward", None)):
        one = with_card("scouts", raid={"day": day, "attacks": 0})
        if want is None:
            error(one, act("scouts", direction=way), "illegal_target", "R-DECK-4")
        else:
            equal(do(one, act("scouts", direction=way))[1], ("raid_moved", day, want))
    one = with_card("safe_conduct")
    do(one, act("safe_conduct"))
    for number in (2, 3):
        do(one, {"type": "end_turn"})
        equal(one.part["safe"], [0])
        roll(one, 1, 1, "muster")
    do(one, {"type": "end_turn"})
    equal((one.active(), one.part["safe"]), (0, []))


@test
def two_cards_a_turn():
    """R-DECK-3, R-DECK-5: a sale does not count, gives a good, and the card goes back into its deck."""
    one = table(actions=[["scouts", "scouts", "safe_conduct", "toll"]], raid={"day": 2, "attacks": 0})
    do(one, act("scouts", direction="back"))
    do(one, act("scouts", direction="forward"))
    error(one, act("safe_conduct"), "card_not_playable", "R-DECK-3")
    equal(do(one, wrap("sell_action", card="toll")), [("action_sold", 0, "toll"), ("cards_taken", 0, cards(ale=1))])
    equal((one.part["deck"]["toll"], one.part["played"]["toll"]), (3, 0))
    one.gain(1, {"steel": 14})
    error(one, wrap("sell_action", card="safe_conduct"), "supply_empty", "R-DECK-5")
    do(one, {"type": "end_turn"})
    equal(one.part["turn"], new_turn_part())


@test
def paired_turns():
    """R-MUR-7, O-BIG-1, R-BIG-10: with five, turn 2 is of seat 3, and turn 3 of seat 1."""
    one = table(seats=5, safe=[3], hands=[{}, {}, {}, {"wood": 4}], phase="roll")
    roll(one, 1, 1, "muster")
    one.part["safe"] = [3, 4]
    equal(do(one, {"type": "end_turn"}), [("turn_started", 3, 2)])
    equal((one.phase(), one.state["phase"]["dice"], one.part["safe"]), ("main", [1, 1], [4]))
    error(one, {"type": "offer_trade", "give": cards(wood=1), "get": cards(ale=1)}, "seat_may_not_act", "R-BIG-10")
    equal(view(one, 3)["public"]["must_act"], [3])
    equal(do(one, {"type": "end_turn"}), [("turn_started", 1, 3)])
    equal(one.phase(), "roll")


@test
def fourteen_points_in_the_turn_of_another():
    """R-WIN-5: seat 1 has won when its own turn starts."""
    one = table(cities="1:8 1:23 1:44 1:30", settlements="1:1 1:20 1:38", laurels=[0, 3, 0])
    equal(one.points(1), 14)
    events = do(one, {"type": "end_turn"})
    equal([e[0] for e in events], ["turn_started", "game_finished"])
    error(one, {"type": "pass"}, "game_finished", "O-MOVE-1", seat=2)


@test
def the_order_of_the_checks():
    """O-MMOVE-1: phase, seat, shape, nothing left, card, target, cards, supply."""
    one = table(cities="0:8", roads="0:8-13", phase="roll")
    error(one, wrap("recruit", corner=200), "wrong_phase", "R-TURN-3", seat=1)
    error(one, {"type": "play_knight"}, "card_not_playable", "O-MOVE-1")
    one = table(cities="0:8", roads="0:8-13")
    error(one, wrap("recruit", corner=200), "seat_may_not_act", "R-TURN-6", seat=1)
    error(one, wrap("recruit", corner=54), "malformed_move", "O-MOVE-1")
    error(one, act("levy", corner=13), "card_not_playable", "O-MOVE-1")
    error(one, wrap("recruit", corner=13), "not_enough_cards", "R-BAN-1")
    error(one, wrap("retreat", corner=13), "wrong_phase", "O-MOVE-1")
    error(one, {"type": "buy_development"}, "nothing_left", "R-DEV-1")
    error(one, {"type": "offer_trade", "give": cards(tile=15), "get": cards()}, "malformed_move", "O-MOVE-1")


@test
def the_setup():
    """R-MUR-6: a city, then a settlement that gives resources and no goods."""
    one = table()
    one.state["phase"] = {"type": "setup_settlement", "first": 0, "round": 1, "active": 0}
    equal(do(one, {"type": "place_settlement", "corner": 8}, 0), [("city_built", 0, 8)])
    one.state["phase"] = {"type": "setup_settlement", "first": 0, "round": 2, "active": 0}
    equal(do(one, {"type": "place_settlement", "corner": 23}, 0)[1], ("starting_resources", 0, cards(wool=1, wheat=1, brick=1)))
    equal(sorted(one.part["levels"][0].values()), [0, 0, 0])


def main():
    bad = 0
    for one in TESTS:
        try:
            one()
        except AssertionError as error_:
            bad += 1
            print(f"hand_made: {one.__name__}: {error_}")
    if bad:
        sys.exit(1)
    print(f"hand_made: {len(TESTS)} situations, each as the contract says")


if __name__ == "__main__":
    main()
