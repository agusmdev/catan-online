"""What came up in a game, under names that expected.txt lists."""

from player import kind_of
from referee import CAMPAIGNS, POINTS_TO_WIN
from table import EDICTS, GOODS, KIND_OF


def before(referee, seat, move):
    """What only shows before the move is played."""
    names, part, kind = [], referee.part, kind_of(move)
    body = move["move"]["move"] if move["type"] == "expansion" else move
    raid, turn = part["raid"], part["turn"]
    if referee.turn() and referee.second_part():
        names.append(f"second part: {kind}")
    if kind in ("roll_dice", "end_turn"):
        names += [f"a hand with {'8 or more' if goods > 7 else '4 to 7'} goods" for goods in (sum(referee.hand(s).get(g, 0) for g in GOODS) for s in range(referee.seats)) if goods > 3]
        names += [f"no {good} left in the supply" for good in GOODS if not referee.state["supply"].get(good)]
    if kind == "make":
        names.append("make " + body["good"] + (" without wood" if "wood" not in referee.price_to_make(body["corner"], body["good"]) else ""))
        names += ["make: the last one of the supply"] * (referee.state["supply"][body["good"]] == 1)
        names += ["make under the robber"] * (referee.state["robber"] in referee.map.hexes_at[body["corner"]])
    elif kind == "open_quarter":
        names.append(f"quarter number {len(referee.quarters(body['corner'])) + 1}" + (" for nothing" if turn["masons"] else ""))
        names += ["quarter in a city with a landmark"] * referee.marked(body["corner"])
    elif kind == "repair":
        names.append(f"repair of a ruin with {len(referee.quarters(body['corner']))} quarters" + (" and a landmark" if referee.marked(body["corner"]) else ""))
    elif kind == "recruit":
        names.append(f"recruit with rank {referee.first_rank(seat, body['hex'])}")
        names += builds_on(referee, seat, body["hex"], "recruit")
    elif kind == "march":
        names.append("march for nothing" if turn["free_marches"] else "march for 1 wheat")
        names.append("march of one step" if body["to"] in referee.map.beside[body["origin"]] else "march of two steps")
        names += ["march beside a banner of somebody else"] * any(one["hex"] == body["to"] for one in part["banners"])
    elif kind == "proclaim":
        edict = body["edict"]
        names += edict_notes(referee, seat, edict)
    elif kind == "trade_supply":
        if turn["market_day"]:
            names.append("market_day trade with " + {1: "1 card", 2: "2 cards"}.get(referee.state["supply"][move["get"]], "more cards") + " in the stack")
        names.append(f"supply trade at {move['rate']}" + (" with a fair" if referee.able(seat, "fair") else ""))
        names += [f"supply trade {way} a good at {move['rate']}" for way in ("give", "get") if move[way] in GOODS]
    elif kind == "discard":
        names += ["discard of goods"] * any(move["cards"].get(good) for good in GOODS)
    elif kind == "build_road" and turn["road_crew"]:
        names.append("build_road with road_crew")
    elif kind == "play_year_of_plenty":
        names.append(f"year_of_plenty with {referee.invention()} cards")
    elif kind == "end_turn" and raid["target"] is not None:
        names += ["a target at the end of a turn"]
    return names


def builds_on(referee, seat, hex_, what):
    """R-BAN-2: by which building a banner may start where no city stands."""
    own = [c for c in referee.map.corners[hex_] if referee.owner(c) == seat]
    if any(referee.stands(seat, c) for c in own):
        return []
    ruin = any(c in referee.part["ruins"] for c in own)
    return [f"{what} beside " + ("a ruin" if ruin else "a settlement") + " alone"]


def edict_notes(referee, seat, edict):
    card, supply = edict["type"], referee.state["supply"]
    price = sum(referee.price_of_edict(seat, card).values())
    right = "with its quarter" if referee.able(seat, KIND_OF[card]) else "without its quarter" if referee.standing(seat) else "without a city"
    names = [f"edict {card}", f"an edict {right} for {price}"]
    if card == "scouts":
        day = referee.part["raid"]["day"]
        names.append(f"scouts {edict['way']} {edict['days']}")
        names += ["scouts that stop at the edge"] * (day - edict["days"] < 0 if edict["way"] == "back" else day + edict["days"] > 5)
        names += ["scouts without a target"] * (referee.part["raid"]["target"] is None)
    elif card == "levy":
        names.append(f"levy with rank {referee.first_rank(seat, edict['hex'])}")
        names += builds_on(referee, seat, edict["hex"], "levy")
    elif card == "town_feast":
        names += ["town_feast with an empty stack"] * any(not supply.get(good) for good in edict["cards"])
    elif card == "toll":
        names.append(f"toll from {len(referee.tolls(seat))}")
    elif card == "caravan":
        names += ["caravan with an empty stack"] * any(not supply[one] for one in referee.caravan(seat))
    elif card == "good_seam":
        due = referee.yields(seat, edict["hex"])
        names += ["good_seam with too few in the supply"] * any(supply[one] < n for one, n in due.items())
    return names


def after(referee, seat, move, was, raid):
    """`was` is the phase before the move, and `raid` what the raid was, with the ranks of each opponent beside its target."""
    part, kind, log = referee.part, kind_of(move), referee.log
    names = [f"move {kind}", f"phase {referee.phase()}"]
    events = [one["event"]["event"] if one["type"] == "expansion" else one for one in log]
    names += [f"event {one['type']}" for one in events]
    told = {one["type"]: one for one in events}
    names += raid_notes(referee, kind, events, told, raid)
    for one in events:
        if one["type"] == "edict_opened" and not any(part["proclaimed"][card] for card in EDICTS[KIND_OF[one["card"]]]):
            names.append(f"reshuffle of {KIND_OF[one['card']]}")
        elif one["type"] == "resources_produced":
            for short in one["shortages"]:
                names.append("shortage: " + ("nobody gets any" if short["receiver"] is None else "one player takes the rest" if short["supply"] else "one player, nothing left"))
        elif one["type"] == "theft_seen":
            names.append("theft of a good" if one["resource"] in GOODS else "theft of a resource")
        elif one["type"] == "supply_traded" and "count" in one:
            names.append("supply trade that gives 2")
        elif one["type"] == "award_changed":
            names.append(f"{one['award']} " + ("taken" if one["previous"] is None else "lost to nobody" if one["holder"] is None else "changes hands"))
    if kind == "proclaim" and move["move"]["move"]["edict"]["type"] == "town_feast":
        fed = {one["seat"] for one in events if one["type"] == "cards_taken"}
        names += ["town_feast: the ale runs out"] * any(referee.standing(s) and s not in fed for s in range(referee.seats) if s != seat)
        names += ["town_feast: only for the others"] * (seat not in fed)
    if kind == "play_road_building" and referee.phase() != "road_building":
        names.append("road_building without a road")
    if kind == "place_road" and was == "road_building" and referee.phase() == "road_building":
        names.append("a second free road")
    if "game_finished" in told:
        names.append(f"won in {was} by {kind}")
        names.append("won at " + (f"{POINTS_TO_WIN} or more" if referee.points(referee.active()) >= POINTS_TO_WIN else f"less than {POINTS_TO_WIN}, after the last campaign"))
        names += ["won with hidden points"] * (referee.public_points(referee.active()) < referee.points_to_win())
        names += ["won with a day, before the roll"] * (kind == "end_turn" and "raid_moved" in told)
    elif part["raid"]["campaign"] > CAMPAIGNS:
        names.append("a move after the last campaign")
    return names


def raid_before(referee):
    raid = referee.part["raid"]
    owner = None if raid["target"] is None else referee.owner(raid["target"])
    return raid | {"helpers": [] if owner is None else [n for s in range(referee.seats) if s != owner and (n := referee.ranks(s, raid["target"]))]}


def raid_notes(referee, kind, events, told, raid):
    names = []
    if "raid_moved" in told and kind != "proclaim":
        names.append(f"a day with a {'7' if kind == 'roll_dice' else 'round'}")
    days = [one["day"] for one in events if one["type"] == "raid_moved"]
    if kind == "end_turn" and days:
        names.append("a round of " + ("one day" if len(days) == 1 else "two days"))
        if days == [6]:
            names += ["the last campaign ends in the first of two steps"] * (raid["day"] == 5 and referee.seats > 4)
        elif len(days) == 2 and 6 in days:
            names.append(f"two days: {'the first' if days[0] == 6 else 'the second'} ends a campaign")
            names += ["two days: an attack, and day 1 of the next campaign"] * (days[0] == 6 and "raid_attacked" in told)
            names += ["two days: a win by the first, and the second comes all the same"] * (days[0] == 6 and "game_finished" in told)
    if 6 in days:
        names.append(f"campaign {raid['campaign']} ends" + ("" if raid["target"] is not None else " without a target"))
        names += ["day 6 on a 7"] * (kind == "roll_dice")
    if attack := told.get("raid_attacked"):
        names.append(f"attack with strength {attack['strength']}" + (" after an ambush" if raid["ambushed"] else ""))
        names += ["attack: defence equal to strength"] * (attack["defence"] == attack["strength"])
        ground = [one for one in events if one["type"] in ("banner_rose", "banner_lost")]
        helpers = {one["seat"] for one in ground} - {attack["seat"]}
        if attack["held"]:
            hero = told["laurel_won"]["seat"]
            if hero == attack["seat"]:
                names.append("held by the owner alone" + (", with helpers there" if helpers else ""))
            else:
                names.append("held by helpers")
                names += ["held by several helpers"] * (len(helpers) > 1 or len(raid["helpers"]) > 1)
                names += ["held by helpers of equal strength"] * (raid["helpers"].count(max(raid["helpers"])) > 1)
            ground = referee.map.hexes_at[attack["corner"]]
            rose = [(one["hex"], one["seat"]) for one in events if one["type"] == "banner_rose"]
            names += ["a banner of rank 3 stays so"] * any(one["hex"] in ground and (one["hex"], one["seat"]) not in rose for one in referee.part["banners"])
        else:
            names.append(f"fall of a city with {len(referee.quarters(attack['corner']))} quarters" + (" and a landmark" if referee.marked(attack["corner"]) else ""))
            names += ["fall with banners of others"] * bool(helpers)
    if start := told.get("campaign_started"):
        cities = [c for s in range(referee.seats) for c in referee.standing(s)]
        if start["target"] is None:
            names.append("target: no city stands")
        else:
            others = [c for c in cities if c != raid["target"]] or cities
            best = max(map(referee.splendour, others))
            alike = [c for c in others if referee.splendour(c) == best]
            points = [referee.public_points(referee.owner(c)) for c in alike]
            names.append("target: " + ("the most splendid" if len(alike) == 1 else "by the points of its owner" if points.count(max(points)) == 1 else "by the lowest corner"))
            names += ["target: the same again, no other stands"] * (start["target"] == raid["target"])
            if raid["target"] in cities and start["target"] != raid["target"]:
                names += ["target: another although the last one is more splendid"] * (referee.splendour(raid["target"]) > best)
    if ended := told.get("raid_ended"):
        names.append(f"the raid goes home with {POINTS_TO_WIN} points to win" if ended["points_to_win"] == POINTS_TO_WIN else "the raid goes home with fewer points to win")
    return names
