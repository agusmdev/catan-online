"""What a seat or a spectator sees, and what it may do: the views, the lists of legal moves, the limits and the defaults.

Written from the contracts, like referee.py. `twin` gives a state that a viewer may not tell apart from another.
"""

import itertools

from table import ACTIONS, BRANCHES, CARDS, DECKS, DEVELOPMENT, GOODS, cards, none_of


def level(count):
    return "none" if not count else "one" if count == 1 else "two_or_more"


def view(referee, who):
    """The view of a seat, or of a spectator (None)."""
    state, part, seats = referee.state, referee.part, range(referee.seats)
    turn = referee.turn()
    supply = state["supply"]
    public = {
        "rules_version": 1, "mode": state["config"]["mode"], "board": state["board"], "robber": state["robber"], "buildings": state["buildings"], "roads": state["roads"],
        "players": [
            {
                "seat": s, "colour": state["config"]["colours"][s], "resource_cards": referee.count(s), "development_cards": 0, "played": state["players"][s]["played"],
                "roads_left": 15 - state["roads"].count(s), "settlements_left": 5 - len(referee.pieces(s, "settlement")), "cities_left": 4 - len(referee.pieces(s, "city")),
                "route_length": referee.route(s), "public_points": referee.points(s), "rates": {card: referee.rates(s, card) for card in CARDS},
            }
            for s in seats
        ],
        "supply": {card: level(supply.get(card)) for card in CARDS if card not in GOODS or supply.get(card)},
        "deck_cards": 0, "longest_road": state["longest_road"], "largest_army": None, "phase": phase_seen(referee), "must_act": referee.acts(),
        "expansion": {
            "type": "murallas", "levels": part["levels"], "landmarks": part["landmarks"], "walls": part["walls"], "ruins": part["ruins"], "banners": part["banners"],
            "raid": {**part["raid"], "strength": referee.strength(), "shares": [referee.share(s) for s in seats]}, "laurels": part["laurels"],
            "deck_left": {branch: sum(part["deck"][card] for card in DECKS[branch]) for branch in BRANCHES}, "played": part["played"],
            "held": [{branch: referee.held(s, branch) for branch in BRANCHES} for s in seats], "safe": part["safe"], "turn": part["turn"],
        },
    }  # fmt: skip
    if who is None:
        return {"type": "spectator", "public": public}
    own = {
        "resources": referee.hand(who), "development": state["players"][who]["development"],
        "development_new": turn["bought"] if turn and turn["active"] == who else none_of(DEVELOPMENT),
        "points": referee.points(who), "expansion": {"type": "murallas", "actions": part["hands"][who]},
    }  # fmt: skip
    return {"type": "seat", "seat": who, "own": own, "public": public}


def phase_seen(referee):
    phase, name = referee.state["phase"], referee.phase()
    if "turn" not in phase:
        return phase
    seen = {**phase, "turn": {key: one for key, one in phase["turn"].items() if key != "bought"}}
    if name == "discard":
        del seen["pending"]
        seen["owed"] = [{"seat": s, "count": referee.count(s) // 2} for s in phase["pending"]]
    elif name == "steal":
        seen["targets"] = referee.targets(referee.active(), referee.state["robber"])
    elif name == "finished":
        seen["winner"] = referee.active()
        seen["results"] = [{"seat": s, "victory_point_cards": 0, "points": referee.points(s)} for s in range(referee.seats)]
    return seen


# ---- What a seat may do


def wrap(type_, **facts):
    return {"type": "expansion", "move": {"type": "murallas", "move": {"type": type_, **facts}}}


def act(type_, **facts):
    return wrap("play_action", action={"type": type_, **facts})


def candidates(referee, seat):
    """Every move that could be legal for the seat now, in the order of the contract, but those that have only limits.

    It skips what nobody could do without a look at the places: the filter behind it asks the rules for the rest."""
    state, part, phase = referee.state, referee.part, referee.phase()
    corners, edges, hexes = range(len(state["buildings"])), range(len(state["roads"])), range(len(state["board"]["hexes"]))
    if phase in ("first_player", "roll"):
        yield {"type": "roll_first" if phase == "first_player" else "roll_dice"}
    elif phase == "setup_settlement":
        yield from ({"type": "place_settlement", "corner": c} for c in corners)
    elif phase == "setup_road":
        yield from ({"type": "place_road", "edge": e} for e in edges)
    elif phase == "move_robber":
        yield from ({"type": "move_robber", "hex": h} for h in hexes)
    elif phase == "steal":
        yield from ({"type": "steal", "seat": s} for s in range(referee.seats))
    elif phase == "sack":
        yield from (wrap("yield_city", corner=c) for c in corners)
    elif phase == "retreat":
        yield from (wrap("retreat", corner=c) for c in corners)
    if phase != "main":
        return
    if seat != referee.active():
        offer = state["phase"]["trade"]["offer"]
        if offer and offer["type"] == "offer":
            terms = {"turn": referee.turn()["number"], "give": offer["give"], "get": offer["get"]}
            yield {"type": "accept_trade", **terms}
            yield {"type": "decline_trade", **terms}
        yield {"type": "withdraw_proposal"}
        return
    if referee.pays(seat, referee.price(seat, "road")):
        yield from ({"type": "build_road", "edge": e} for e in edges)
    beside = sorted({c for e in edges if state["roads"][e] == seat for c in referee.map.ends[e]})
    own = [c for c in corners if (state["buildings"][c] or {}).get("seat") == seat]
    if referee.pays(seat, referee.price(seat, "settlement")):
        yield from ({"type": "build_settlement", "corner": c} for c in beside)
    if referee.pays(seat, referee.price(seat, "city")):
        yield from ({"type": "build_city", "corner": c} for c in own)
    for give in CARDS:
        rates = [rate for rate in (2, 3, 4) if rate <= referee.hand(seat).get(give, 0)]
        yield from ({"type": "trade_supply", "give": give, "rate": rate, "get": get} for rate in rates for get in CARDS if get != give)
    yield {"type": "cancel_offer"}
    for other in range(referee.seats):
        if terms := referee.agreed(other):
            yield {"type": "confirm_trade", "seat": other, "give": terms[0], "get": terms[1]}
    yield {"type": "end_turn"}
    yield from (wrap("improve", branch=branch, site=site) for branch in BRANCHES for site in (None, *own))
    mine = [one["corner"] for one in referee.banners(seat)]
    for kind, places in (("build_wall", own), ("repair", own), ("recruit", beside)):
        yield from (wrap(kind, corner=c) for c in places)
    yield from (wrap(kind, corner=c) for kind in ("promote", "rally") for c in mine)
    yield from (wrap("march", origin=a, to=b) for a in mine for b in sorted(referee.reach(seat, a)))
    yield from (wrap("chase_robber", corner=c) for c in mine)
    holds = part["hands"][seat]
    if part["turn"]["actions_played"] < 2:
        yield from (move for card in ACTIONS if holds[card] for move in ways(referee, seat, card, corners, edges, hexes))
    yield from (wrap("sell_action", card=card) for card in ACTIONS if holds[card])


def ways(referee, seat, card, corners, edges, hexes):
    """Every way to play an action card."""
    if card in ("masons", "levy", "ambush"):
        return [act(card, corner=c) for c in corners]
    if card == "good_seam":
        return [act(card, hex=h) for h in hexes]
    if card == "new_route":
        return [act(card, origin=a, to=b) for a in edges if referee.loose(seat, a) for b in edges]
    if card == "forced_barter":
        return [act(card, seat=s, get=get, give=give) for s in range(referee.seats) for get in CARDS for give in CARDS if referee.hand(seat).get(give, 0) >= 2]
    if card == "town_feast":
        return [act(card, cards=list(pair)) for pair in itertools.combinations_with_replacement(GOODS, 2)]
    if card == "scouts":
        return [act(card, direction=way) for way in ("back", "forward")]
    return [act(card)]


def legal_moves(referee, seat):
    return [move for move in candidates(referee, seat) if referee.verdict(seat, move) is None]


def limit(referee, seat):
    """O-MOVE-3."""
    phase = referee.phase()
    most = {"max_each": 19 if referee.seats < 5 else 24, "max_each_good": 14 if referee.seats < 5 else 20}
    if phase == "discard" and seat in referee.acts():
        return {"type": "discard", "count": referee.count(seat) // 2, "cards": referee.hand(seat)}
    if phase != "main" or referee.second_part():
        return None
    if seat == referee.active():
        return {"type": "offer_trade", **most}
    return {"type": "propose_trade", "cards": referee.hand(seat), **most} if referee.count(seat) else None


def legal(referee, seat, moves=None):
    moves = legal_moves(referee, seat) if moves is None else moves
    return {"seat": seat, "moves": moves, "limit": limit(referee, seat), "default": default(referee, seat, moves)}


def pips(referee, corner):
    numbers = [referee.state["board"]["hexes"][h].get("number") for h in referee.map.hexes_at[corner]]
    return sum(6 - abs(7 - n) for n in numbers if n)


def default(referee, seat, moves):
    """O-TIME-2 and O-MTIME-1."""
    if seat not in referee.acts():
        return None
    state, phase = referee.state, referee.phase()
    if phase == "setup_settlement":
        return max(moves, key=lambda move: (pips(referee, move["corner"]), -move["corner"]))
    if phase == "sack":
        places = referee.standing(seat)
        places = [c for c in places if c in referee.part["walls"]] or places
        return wrap("yield_city", corner=min(places, key=lambda c: (pips(referee, c), c)))
    if phase == "discard":
        hand, gives = dict(referee.hand(seat)), dict.fromkeys(CARDS, 0)
        for _ in range(sum(hand.values()) // 2):
            most = max(CARDS, key=lambda card: hand.get(card, 0))  # the first of equals
            hand[most] -= 1
            gives[most] += 1
        return {"type": "discard", "cards": cards(gives)}
    if phase == "move_robber":
        places = [h for h in range(len(state["board"]["hexes"])) if h != state["robber"]]
        deserts = [h for h in places if state["board"]["hexes"][h]["type"] == "desert"]
        away = [h for h in places if not any((state["buildings"][c] or {}).get("seat") == seat for c in referee.map.corners[h])]
        return {"type": "move_robber", "hex": (deserts or away or places)[0]}
    if phase == "steal":
        targets = [s for s in referee.clockwise(seat) if s in referee.targets(seat, state["robber"])]
        return {"type": "steal", "seat": max(targets, key=referee.count)}
    return {"type": "end_turn"} if phase == "main" else moves[0]


# ---- What nobody may notice


def pledge(trade, seat):
    """O-TRADE-4: who accepted or proposed holds these cards, and everybody knows it."""
    if trade:
        for one in trade["proposals"]:
            if one["seat"] == seat:
                return one["give"]
        if trade["offer"] and {"seat": seat, "accepted": True} in trade["offer"].get("answers", []):
            return trade["offer"]["get"]
    return {}


def twin(state, who, luck):
    """INV-M7: another state with other goods, resources and action cards in the hands of the others, and in the decks."""
    part = {**state["expansion"], "deck": dict(state["expansion"]["deck"]), "hands": [dict(hand) for hand in state["expansion"]["hands"]]}
    state = {**state, "supply": dict(state["supply"]), "players": [dict(player) for player in state["players"]], "expansion": part}
    others = [s for s in range(len(state["players"])) if s != who]
    # Hands: the cards of the others go round among them.
    promised = {s: pledge(state["phase"].get("trade"), s) for s in others}
    pool = [card for s in others for card, n in state["players"][s]["resources"].items() for _ in range(n - promised[s].get(card, 0))]
    supply = [card for card, n in state["supply"].items() for _ in range(max(n - 2, 0))]
    luck.shuffle(pool)
    # And some change places with cards of a stack that shows two or more, before and after.
    for i in range(min(3, len(pool), len(supply))):
        if state["supply"].get(pool[i], 0) >= 2:
            j = luck.randrange(len(supply))
            state["supply"][supply[j]] -= 1
            state["supply"][pool[i]] += 1
            pool[i], supply[j] = supply[j], pool[i]
    for s in others:
        count = sum(state["players"][s]["resources"].values()) - sum(promised[s].values())
        mine, pool = pool[:count], pool[count:]
        state["players"][s]["resources"] = cards({card: mine.count(card) + promised[s].get(card, 0) for card in CARDS})
    # Action cards: each keeps the number of each branch, and the rest is the deck.
    for branch, deck in DECKS.items():
        hidden = [card for card in deck for _ in range(part["deck"][card] + sum(part["hands"][s][card] for s in others))]
        luck.shuffle(hidden)
        for s in others:
            count = sum(part["hands"][s][card] for card in deck)
            mine, hidden = hidden[:count], hidden[count:]
            part["hands"][s] |= {card: mine.count(card) for card in deck}
        part["deck"] |= {card: hidden.count(card) for card in deck}
    return state
