"""Prints a position of Murallas or the numbers of its rules, as JSON, for e2e/support/murallas.ts.

    cd ../backend && uv run python ../frontend/e2e/support/murallas.py rules
    cd ../backend && uv run python ../frontend/e2e/support/murallas.py main

A position is a function of backend/tests/e2e/murallas.py, with an argument if it takes one.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[3] / "backend"))

from tests.e2e import engine, murallas  # noqa: E402
from tests.e2e.player import GOODS, RESOURCES, cards  # noqa: E402

KINDS = (*RESOURCES, *GOODS)
RICH = cards(**dict.fromkeys(KINDS, 6))
# In the position `main`: two cities of seat 0, and the raid has named the first one.
NAMED, PLAIN = 44, 45
QUARTERS = {"works": "tile", "fair": "ale", "watch": "steel"}


def position():
    """`main` with only plain cities, no banners and a full hand."""
    state = murallas.deal(murallas.main(), dict(RICH))
    part = state["expansion"]
    part["quarters"] = {kind: [] for kind in QUARTERS}
    part["landmarks"] = dict.fromkeys(QUARTERS)
    part |= {"walls": [], "ruins": [], "banners": [], "laurels": [0, 0, 0]}
    return state


def own(move):
    return {"type": "expansion", "move": {"type": "murallas", "move": move}}


def seen(state):
    return engine.view(state, 0)


def raid(state):
    return seen(state)["public"]["expansion"]["raid"]


def points(state):
    return seen(state)["own"]["points"]


def play(state, move):
    return engine.apply(state, 0, move, bytes(256))


def paid(state, move):
    before = state["players"][0]["resources"]
    after = play(state, own(move))["state"]["players"][0]["resources"]
    cost = {kind: before.get(kind, 0) - after.get(kind, 0) for kind in KINDS}
    return {kind: value for kind, value in cost.items() if value > 0}


def ways(state, kind):
    """The legal moves of this name, or of an edict."""
    moves = engine.legal(seen(state))["moves"]
    own_ = (one["move"]["move"] for one in moves if one["type"] == "expansion")
    return [m for m in own_ if kind in (m["type"], m.get("edict", {}).get("type"))]


def quarter_costs():
    state = position()
    costs = []
    for kind, good in QUARTERS.items():
        move = {"type": "open_quarter", "corner": PLAIN, "quarter": kind}
        cost = paid(state, move)
        assert list(cost) == [good]
        costs.append(cost[good])
        state["expansion"]["quarters"][kind] = [PLAIN]
    return costs


def with_landmark():
    state = position()
    state["expansion"]["quarters"]["works"] = [NAMED]
    state["expansion"]["landmarks"]["works"] = NAMED
    return state


def end_of(campaign):
    """The state and the events of the end of a campaign: the next player starts a round."""
    state = with_landmark()
    state["phase"]["turn"]["first"] = 1
    part = state["expansion"]["raid"]
    part |= {"campaign": campaign, "day": 5, "attacks": 0, "target": PLAIN}
    after = play(state, {"type": "end_turn"})
    return after["state"], murallas.events_of(after["deliveries"][0])


def named_with_landmark(corner, other, quarters):
    """Whether the raid names the city with a landmark and one quarter, and not the other one,
    which has this many quarters. Among equals it names the lowest corner."""
    state = position()
    part = state["expansion"]
    part["landmarks"]["works"] = corner
    part["quarters"]["works"] = [corner]
    for kind in [*QUARTERS][:quarters]:
        part["quarters"][kind] = sorted([*part["quarters"][kind], other])
    state["phase"]["turn"]["first"] = 1
    # It attacks a city of seat 1, so both of seat 0 may be next.
    part["raid"] |= {"campaign": 4, "day": 5, "target": 25}
    after = play(state, {"type": "end_turn"})["state"]
    return after["expansion"]["raid"]["target"] == corner


def landmark_splendour():
    if named_with_landmark(PLAIN, NAMED, 3):
        raise AssertionError(
            "a landmark is worth more than 2: no city here can equal it"
        )
    most = max(n for n in range(4) if named_with_landmark(NAMED, PLAIN, n))
    return most - 1


def steps_apart(one, other):
    hexes = murallas._BOARD["hexes"]
    seen_, edge, steps = {one}, {one}, 0
    while other not in seen_:
        edge = {n for h in edge for n in hexes[h]["neighbours"] if n is not None}
        seen_ |= edge
        steps += 1
    return steps


def rules():
    base = position()
    everything = murallas.deal(murallas.main(), dict(RICH))

    thriving = position()
    for kind in QUARTERS:
        thriving["expansion"]["quarters"][kind] = [PLAIN]
    crowned = position()
    crowned["expansion"]["laurels"][0] = 1

    def defence(change):
        state = position()
        change(state["expansion"])
        return raid(state)["defence"] - raid(base)["defence"]

    def strength(attacks, ambushed=False):
        state = position()
        state["expansion"]["raid"] |= {
            "campaign": 9,
            "attacks": attacks,
            "ambushed": ambushed,
        }
        return raid(state)["strength"]

    recruits = position()
    count = 0
    while options := ways(recruits, "recruit"):
        recruits = play(recruits, own(options[0]))["state"]
        count += 1

    marches = ways(everything, "march")
    bell = play(
        murallas.with_edict("alarm_bell"),
        own({"type": "proclaim", "edict": {"type": "alarm_bell"}}),
    )["state"]
    scouts = ways(murallas.with_edict("scouts"), "scouts")
    masons = own({"type": "proclaim", "edict": {"type": "masons"}})["move"]["move"]
    [edict_cost] = paid(murallas.with_edict("masons"), masons).values()

    landmark = position()
    landmark["expansion"]["quarters"]["works"] = [PLAIN]
    move = {"type": "build_landmark", "corner": PLAIN, "quarter": "works"}
    goods = paid(landmark, move)
    assert goods["ale"] == goods["steel"]

    ruined = position()
    ruined["expansion"]["ruins"] = [PLAIN]
    marching = position()
    marching["expansion"]["banners"] = [{"hex": 16, "seat": 0, "rank": 1}]

    campaign = next(
        n for n in range(1, 20) if any(e["type"] == "raid_ended" for e in end_of(n)[1])
    )
    attack_day = next(e["day"] for e in end_of(1)[1] if e["type"] == "raid_moved")
    schema = json.loads((murallas._CONTRACTS / "engine.schema.json").read_text("utf-8"))
    return {
        "pointsToWin": seen(base)["public"]["expansion"]["points_to_win"],
        "thrivingPoints": points(thriving) - points(base),
        "landmarkPoints": points(with_landmark()) - points(base),
        "laurelPoints": points(crowned) - points(base),
        "quarterCost": quarter_costs(),
        "landmarkCost": {"own": goods["tile"], "other": goods["ale"]},
        "landmarkSplendour": landmark_splendour(),
        "edictCost": edict_cost,
        "freeMarches": bell["expansion"]["turn"]["free_marches"],
        "ambush": strength(4) - strength(4, ambushed=True),
        "scoutDays": max(one["edict"]["days"] for one in scouts),
        "banners": count,
        "marchSteps": max(steps_apart(one["origin"], one["to"]) for one in marches),
        "topRank": schema["$defs"]["MurallasRank"]["maximum"],
        "campaigns": campaign,
        "attackDay": attack_day,
        "firstStrength": strength(0),
        "topStrength": strength(8),
        "wallDefence": defence(lambda part: part["walls"].append(NAMED)),
        "watchDefence": defence(lambda part: part["quarters"]["watch"].append(NAMED)),
        "costs": {
            "wall": paid(base, {"type": "build_wall", "corner": PLAIN}),
            "repair": paid(ruined, {"type": "repair", "corner": PLAIN}),
            "recruit": paid(base, ways(base, "recruit")[0]),
            "march": paid(marching, ways(marching, "march")[0]),
        },
    }


if __name__ == "__main__":
    what, *arguments = sys.argv[1:]
    print(
        json.dumps(rules() if what == "rules" else getattr(murallas, what)(*arguments))
    )
