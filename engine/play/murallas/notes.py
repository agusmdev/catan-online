"""What came up in a game, under names that expected.txt lists."""

from player import kind_of
from table import BRANCH_OF, BRANCHES, GOODS


def before(referee, seat, move):
    """What only shows before the move is played."""
    names, part, kind = [], referee.part, kind_of(move)
    if kind == "roll_dice":
        for one in range(referee.seats):
            if referee.held(one) == 4:
                names.append("roll with 4 action cards in a hand")
        names += [f"roll with an empty deck and {'some' if any(part['played'][c] for c in BRANCH_OF if BRANCH_OF[c] == b) else 'no'} cards to form it" for b in BRANCHES if not deck_size(part, b)]
        names += ["roll with a player safe"] * bool(part["safe"])
    elif kind == "improve":
        body = move["move"]["move"]
        mark = part["landmarks"][body["branch"]]
        if body["site"] is None and mark and mark["seat"] != seat and part["levels"][seat][body["branch"]] + 1 == part["levels"][mark["seat"]][body["branch"]]:
            names.append("improve: equal levels leave the landmark")
        if mark and body["site"] is not None:
            names.append("landmark taken out of a " + ("ruin" if mark["corner"] in part["ruins"] else "standing city"))
    elif kind == "repair" and any(one and one["corner"] == move["move"]["move"]["corner"] for one in part["landmarks"].values()):
        names.append("repair of a ruin with a landmark")
    elif kind == "rally":
        names.append("rally at no cost" if not referee.price(seat, "rally") else "rally for 1 wheat")
        if referee.banner(move["move"]["move"]["corner"])["today"] == "acted":
            names.append("rally of a banner that has acted")
    elif kind in ("march", "chase_robber", "play_action", "build_city") and referee.second_part():
        names.append(f"second part: {kind}")
    elif kind == "march" and any(referee.own_banner(seat, c) for c in referee.reach(seat, move["move"]["move"]["origin"])):
        names.append("march with an own banner within reach")
    elif kind == "trade_supply":
        if part["turn"]["market_day"]:
            names.append("market_day trade with " + {1: "1 card", 2: "2 cards"}.get(referee.state["supply"][move["get"]], "more cards") + " in the stack")
        names.append(f"supply trade at {move['rate']}" + (" by the ability of fair" if referee.able(seat, "fair") else ""))
        names += [f"supply trade {way} a good" for way in ("give", "get") if move[way] in GOODS]
    elif kind == "discard":
        names += ["discard of goods"] * any(move["cards"].get(good) for good in GOODS)
    elif kind in ("build_road", "build_wall", "build_city", "repair") and referee.price(seat, kind.replace("build_", "")).get("ore", 9) == {"build_city": 2}.get(kind, 0):
        names.append(f"{kind} with Andamios")
    if kind == "build_road" and part["turn"]["road_crew"]:
        names.append("build_road with road_crew")
    return names


def deck_size(part, branch):
    return sum(n for card, n in part["deck"].items() if BRANCH_OF[card] == branch)


def after(referee, seat, move, was):
    """`was` is the phase before the move."""
    part, kind, log = referee.part, kind_of(move), referee.log
    names = [f"move {kind}", f"phase {referee.phase()}"]
    events = [one["event"]["event"] if one["type"].startswith("expansion") else one for one in log]
    names += [f"event {one['type']}" for one in events]
    told = {one["type"]: one for one in events}
    if kind == "play_action":
        names.append(f"card {move['move']['move']['action']['type']}" + (", the second of the turn" if part["turn"]["actions_played"] == 2 else ""))
    if "event_rolled" in told:
        face = told["event_rolled"]["face"]
        names.append(f"face {face}" + (" with a 7" if sum(told["dice_rolled"]["dice"]) == 7 else ""))
        if face in BRANCHES:
            names.append(f"{len([one for one in events if one['type'] == 'action_drawn'])} players draw")
    if "raid_attacked" in told:
        held, best = told["raid_attacked"]["held"], max(told["raid_attacked"]["shares"])
        if held:
            many = told["raid_attacked"]["shares"].count(best)
            capped = many == 1 and "laurel_won" not in told
            names.append("raid: a laurel" if "laurel_won" in told else "raid: held, but 3 laurels already" if capped else f"raid: held by {many} alike")
            names += ["raid: goods run out while they are taken"] * ("laurel_won" not in told and any(len(one["cards"]) < 8 for one in events if one["type"] == "cards_taken"))
        else:
            owes = len(referee.ours()["pending"]) if referee.phase() == "sack" else 0
            at_once = len([one for one in events if one["type"] in ("wall_lost", "city_ruined")])
            if owes or at_once:
                names.append(f"raid: sack, {'some' if owes else 'nobody'} with a choice, {'some' if at_once else 'nobody'} without")
            else:
                names.append("raid: sack of nobody, no city stands")
        names += ["raid: players without a standing city"] * any(not referee.standing(s) for s in range(referee.seats))
    for one in events:
        if one["type"] == "city_ruined" and any(mark and mark["corner"] == one["corner"] for mark in part["landmarks"].values()):
            names.append("ruin with a landmark")
        elif one["type"] == "resources_produced":
            for short in one["shortages"]:
                what = "a good" if short["resource"] in GOODS else "a resource"
                names.append(f"shortage of {what}: " + ("nobody gets any" if short["receiver"] is None else "one player takes the rest" if short["supply"] else "one player, nothing left"))
        elif one["type"] == "theft_seen":
            names.append("theft of a good" if one["resource"] in GOODS else "theft of a resource")
        elif one["type"] == "bartered":
            names.append(f"barter of {one['count']} cards")
        elif one["type"] == "wall_lost":
            names.append("wall lost by " + ("choice" if kind == "yield_city" else "an only city"))
        elif one["type"] == "supply_traded" and "count" in one:
            names.append("supply trade that gives 2")
        elif one["type"] == "award_changed":
            way = "taken" if one["previous"] is None else "lost to nobody" if one["holder"] is None else "changes hands"
            names.append(f"longest_road {way} by {kind}" + (f" {move['move']['move']['action']['type']}" if kind == "play_action" else ""))
        elif one["type"] == "landmark_taken":
            names.append("landmark " + ("taken" if one["previous"] is None else "taken from another"))
        elif one["type"] == "turn_started" and part["safe"]:
            names.append("safe while another turn starts")
    if "banner_displaced" in told:
        names.append("displaced: " + ("dismissed" if "banner_dismissed" in told else "one place" if "banner_retreated" in told else "a choice"))
    if kind == "roll_dice" and sum(told["dice_rolled"]["dice"]) == 7 and "turn" in referee.state["phase"]:
        for one in range(referee.seats):
            if referee.count(one) > 7:
                spared = "safe" if one in part["safe"] else "walls" if referee.count(one) <= referee.hand_limit(one) else None
                names += [f"spared from a discard: {spared}"] * (spared is not None)
    if kind in ("move_robber", "steal") and part["safe"]:
        there = {(referee.state["buildings"][c] or {}).get("seat") for c in referee.map.corners[referee.state["robber"]]}
        names += ["robber on a hex of somebody safe" + (", with a choice of others" if referee.phase() == "steal" else "")] * bool(there & set(part["safe"]))
    if "game_finished" in told:
        names.append("won by " + (kind if kind != "play_action" else f"play_action {move['move']['move']['action']['type']}") + f" in {was}")
    return names
