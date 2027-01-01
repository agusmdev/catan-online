"""What a seat or a spectator sees, and what it may do: the views, the lists of legal moves, the limits and the defaults.

Written from the contracts, like referee.py. `twin` gives a state that a viewer may not tell apart from another.
"""

import itertools

from table import ALL_EDICTS, CARDS, DEVELOPMENT, GOODS, PLAYABLE, QUARTERS, RESOURCES, cards, none_of


def level(count):
    return "none" if not count else "one" if count == 1 else "two_or_more"


def view(referee, who):
    """The view of a seat, or of a spectator (None)."""
    state, part, seats = referee.state, referee.part, range(referee.seats)
    supply = state["supply"]
    public = {
        "rules_version": 1, "mode": state["config"]["mode"], "board": state["board"], "robber": state["robber"], "buildings": state["buildings"], "roads": state["roads"],
        "players": [
            {
                "seat": s, "colour": state["config"]["colours"][s], "resource_cards": referee.count(s),
                "development_cards": sum(state["players"][s]["development"].values()) + sum(referee.bought(s).values()), "played": state["players"][s]["played"],
                "roads_left": 15 - state["roads"].count(s), "settlements_left": 5 - len(referee.pieces(s, "settlement")), "cities_left": 4 - len(referee.pieces(s, "city")),
                "route_length": referee.route(s), "public_points": referee.public_points(s), "rates": {card: referee.rates(s, card) for card in CARDS},
            }
            for s in seats
        ],
        "supply": {card: level(supply.get(card)) for card in CARDS if card not in GOODS or supply.get(card)},
        "deck_cards": len(state["deck"]), "longest_road": state["longest_road"], "largest_army": state["largest_army"],
        "phase": phase_seen(referee), "must_act": referee.acts(),
        "expansion": {
            "type": "murallas", "quarters": part["quarters"], "landmarks": part["landmarks"], "walls": part["walls"], "ruins": part["ruins"], "banners": part["banners"],
            "raid": {**part["raid"], "strength": referee.strength(), "defence": referee.defence()}, "laurels": part["laurels"],
            "board": part["board"], "proclaimed": part["proclaimed"], "turn": part["turn"], "points_to_win": referee.points_to_win(),
        },
    }  # fmt: skip
    if who is None:
        return {"type": "spectator", "public": public}
    own = {
        "resources": referee.hand(who), "development": state["players"][who]["development"],
        "development_new": referee.bought(who), "points": referee.points(who),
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
        seen["results"] = referee.results()
    return seen


# ---- What a seat may do


def wrap(type_, **facts):
    return {"type": "expansion", "move": {"type": "murallas", "move": {"type": type_, **facts}}}


def proclaim(type_, **facts):
    return wrap("proclaim", edict={"type": type_, **facts})


def candidates(referee, seat):
    """Every move that could be legal for the seat now, in the order of the contract, but those that have only limits.

    It skips what nobody could do without a look at the places: the filter behind it asks the rules for the rest."""
    state, phase = referee.state, referee.phase()
    corners, edges, hexes = range(len(state["buildings"])), range(len(state["roads"])), range(len(state["board"]["hexes"]))
    if phase in ("first_player", "roll"):
        yield {"type": "roll_first" if phase == "first_player" else "roll_dice"}
    elif phase == "setup_settlement":
        yield from ({"type": "place_settlement", "corner": c} for c in corners)
    elif phase in ("setup_road", "road_building"):
        yield from ({"type": "place_road", "edge": e} for e in edges)
    elif phase == "move_robber":
        yield from ({"type": "move_robber", "hex": h} for h in hexes)
    elif phase == "steal":
        yield from ({"type": "steal", "seat": s} for s in range(referee.seats))
    if phase not in ("main", "roll"):
        return
    if seat != referee.active():
        if phase == "main":
            yield from answers(referee)
        return
    yield from development(referee, seat)
    if phase == "roll":
        return
    if referee.pays(seat, referee.price(seat, "road")):
        yield from ({"type": "build_road", "edge": e} for e in edges)
    beside = sorted({c for e in edges if state["roads"][e] == seat for c in referee.map.ends[e]})
    own = [c for c in corners if referee.owner(c) == seat]
    if referee.pays(seat, referee.price(seat, "settlement")):
        yield from ({"type": "build_settlement", "corner": c} for c in beside)
    if referee.pays(seat, referee.price(seat, "city")):
        yield from ({"type": "build_city", "corner": c} for c in own)
    yield {"type": "buy_development"}
    for give in CARDS:
        rates = [rate for rate in (2, 3, 4) if rate <= referee.hand(seat).get(give, 0)]
        yield from ({"type": "trade_supply", "give": give, "rate": rate, "get": get} for rate in rates for get in CARDS if get != give)
    yield {"type": "cancel_offer"}
    for other in range(referee.seats):
        if terms := referee.agreed(other):
            yield {"type": "confirm_trade", "seat": other, "give": terms[0], "get": terms[1]}
    yield {"type": "end_turn"}
    yield from (wrap("make", corner=c, good=good) for c in own for good in GOODS)
    yield from (wrap(kind, corner=c, quarter=quarter) for kind in ("open_quarter", "build_landmark") for c in own for quarter in QUARTERS)
    yield from (wrap(kind, corner=c) for kind in ("build_wall", "repair") for c in own)
    yield from (wrap("recruit", hex=h) for h in hexes)
    mine = [one["hex"] for one in referee.banners(seat)]
    yield from (wrap("march", origin=a, to=b) for a in mine for b in referee.map.near[a])
    yield from (move for card in ALL_EDICTS if card in referee.part["board"].values() for move in ways(card, hexes))


def answers(referee):
    """What an opponent may do in `main`, but proposing."""
    offer = referee.state["phase"]["trade"]["offer"]
    if offer and offer["type"] == "offer":
        terms = {"turn": referee.turn()["number"], "give": offer["give"], "get": offer["get"]}
        yield {"type": "accept_trade", **terms}
        yield {"type": "decline_trade", **terms}
    yield {"type": "withdraw_proposal"}


def development(referee, seat):
    for card in PLAYABLE:
        if not referee.state["players"][seat]["development"][card]:
            continue
        if card == "year_of_plenty":
            count = referee.invention()
            sets = [one for one in itertools.product(range(count + 1), repeat=5) if sum(one) == count]
            yield from ({"type": "play_year_of_plenty", "cards": dict(zip(RESOURCES, one, strict=True))} for one in sets)
        elif card == "monopoly":
            yield from ({"type": "play_monopoly", "resource": resource} for resource in RESOURCES)
        else:
            yield {"type": "play_" + card}


def ways(card, hexes):
    """Every way to proclaim an edict."""
    if card in ("good_seam", "levy"):
        return [proclaim(card, hex=h) for h in hexes]
    if card == "town_feast":
        return [proclaim(card, cards=list(pair)) for pair in itertools.combinations_with_replacement(GOODS, 2)]
    if card == "scouts":
        return [proclaim(card, way=way, days=days) for way in ("back", "forward") for days in (1, 2)]
    return [proclaim(card)]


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
    if phase == "discard":
        hand, gives = dict(referee.hand(seat)), dict.fromkeys(CARDS, 0)
        for _ in range(sum(hand.values()) // 2):
            most = max(CARDS, key=lambda card: hand.get(card, 0))  # the first of equals
            hand[most] -= 1
            gives[most] += 1
        return {"type": "discard", "cards": cards(gives)}
    if phase == "move_robber":
        places = [move["hex"] for move in moves]
        deserts = [h for h in places if state["board"]["hexes"][h]["type"] == "desert"]
        away = [h for h in places if seat not in [referee.owner(c) for c in referee.map.corners[h]]]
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


def twin(state, who, luck, goods_only=False):
    """INV-5 and INV-M6: another state with other cards in the hands of the others, and in the stacks and the deck.

    With `goods_only` nothing but the goods of the others changes places."""
    kinds = GOODS if goods_only else CARDS
    state = {**state, "supply": dict(state["supply"]), "deck": list(state["deck"]), "players": [dict(player) for player in state["players"]]}
    others = [s for s in range(len(state["players"])) if s != who]
    # Hands: the cards of the others go round among them.
    promised = {s: pledge(state["phase"].get("trade"), s) for s in others}
    kept = {s: {card: n if card not in kinds else min(promised[s].get(card, 0), n) for card, n in state["players"][s]["resources"].items()} for s in others}
    pool = [card for s in others for card, n in state["players"][s]["resources"].items() for _ in range(n - kept[s][card])]
    supply = [card for card, n in state["supply"].items() if card in kinds for _ in range(max(n - 2, 0))]
    luck.shuffle(pool)
    # And some change places with cards of a stack that shows two or more, before and after.
    for i in range(min(3, len(pool), len(supply))):
        if state["supply"].get(pool[i], 0) >= 2:
            j = luck.randrange(len(supply))
            state["supply"][supply[j]] -= 1
            state["supply"][pool[i]] += 1
            pool[i], supply[j] = supply[j], pool[i]
    for s in others:
        count = sum(state["players"][s]["resources"].values()) - sum(kept[s].values())
        mine, pool = pool[:count], pool[count:]
        state["players"][s]["resources"] = cards({card: mine.count(card) + kept[s].get(card, 0) for card in CARDS})
    if goods_only:
        return state
    # Development cards: each keeps the number of them, and at the end what everybody sees.
    turn, bought = state["phase"].get("turn"), []
    if turn and turn["active"] != who and state["phase"]["type"] != "finished":
        bought = [card for card, n in turn["bought"].items() for _ in range(n)]
    fixed = {s: none_of(DEVELOPMENT) for s in others}
    shown = []  # O-VIEW-7: at the end everybody sees who has victory points, so none come out of the deck
    if state["phase"]["type"] == "finished":
        shown = [card for card in state["deck"] if card == "victory_point"]
        state["deck"] = [card for card in state["deck"] if card != "victory_point"]
        for s in others:
            fixed[s]["victory_point"] = state["players"][s]["development"]["victory_point"]
    hidden = [card for s in others for card, n in state["players"][s]["development"].items() for _ in range(n - fixed[s][card])] + bought + state["deck"]
    luck.shuffle(hidden)
    for s in others:
        count = sum(state["players"][s]["development"].values()) - sum(fixed[s].values())
        mine, hidden = hidden[:count], hidden[count:]
        state["players"][s]["development"] = {card: mine.count(card) + fixed[s][card] for card in DEVELOPMENT}
    if bought:
        mine, hidden = hidden[: len(bought)], hidden[len(bought) :]
        state["phase"] = {**state["phase"], "turn": {**turn, "bought": {card: mine.count(card) for card in DEVELOPMENT}}}
    state["deck"] = hidden + shown
    return state
