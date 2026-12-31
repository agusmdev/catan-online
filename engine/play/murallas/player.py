"""Who plays the random games: moves that lead somewhere, wild moves that mostly are illegal, and boards in the middle
of a game, so that rare cases come up in a few hundred moves."""

import collections
import copy

from referee import CAMPAIGNS, LAUREL, OUR_MOVES, POINTS_TO_WIN, Referee, new_campaign
from sight import candidates, default, pips, proclaim, wrap
from table import ALL_EDICTS, CARDS, EDICTS, GOODS, PLAYABLE, QUARTERS, RESOURCES, cards

WEIGHTS = {
    "end_turn": 3, "build_road": 3, "build_settlement": 40, "build_city": 60, "buy_development": 3, "trade_supply": 6, "confirm_trade": 8, "cancel_offer": 0.3,
    "play_knight": 5, "play_road_building": 5, "play_year_of_plenty": 5, "play_monopoly": 5,
    "make": 15, "open_quarter": 25, "build_landmark": 60, "build_wall": 5, "repair": 25, "recruit": 5, "march": 2, "proclaim": 12,
}  # fmt: skip
THEMES = {  # what a whole table is keen on
    "builders": {},
    "careless": {"build_wall": 0, "recruit": 0.3, "march": 0.2, "repair": 5},
    "soldiers": {"recruit": 40, "march": 8, "build_wall": 15, "build_settlement": 15},
    "helpers": {"recruit": 40, "march": 20, "build_wall": 0.5, "open_quarter": 8},
    "criers": {"proclaim": 60, "make": 30, "open_quarter": 30},
    "hoarders": {"make": 60, "open_quarter": 2, "proclaim": 1, "build_landmark": 5, "trade_supply": 2},
    "misers": {"build_settlement": 3, "build_city": 6, "open_quarter": 3, "build_landmark": 2, "buy_development": 0.2, "build_road": 0.5, "end_turn": 8},
    "gamblers": {"buy_development": 40, "play_knight": 30, "make": 4},
}
BROKEN = [  # of a wrong shape or an unknown type: malformed in every phase
    {"type": "pass"}, {"type": "play_victory_point"},
    {"type": "expansion", "move": {"type": "mareas", "move": {"type": "build_ship", "edge": 3}}},
    wrap("besiege", corner=3), wrap("make", corner=3), wrap("make", corner=3, good="wood"), wrap("open_quarter", corner=3, quarter="walls"), wrap("build_wall", corner=None),
    wrap("recruit", hex=3, rank=2), wrap("march", origin=3), proclaim("fireworks"), proclaim("scouts", way="up", days=1), proclaim("scouts", way="back", days=3),
    proclaim("scouts", way="back"), proclaim("town_feast", cards=["tile"]), proclaim("levy"), proclaim("ambush", hex=3),
]  # fmt: skip


STRANGE = [  # a good where only a resource can be: malformed after phase and seat (R-SHOP-4)
    {"type": "play_monopoly", "resource": "ale"},
    {"type": "play_year_of_plenty", "cards": {"wood": 1, "brick": 0, "wool": 0, "wheat": 0, "ore": 0, "tile": 1}},
]


def kind_of(move):
    return move["move"]["move"]["type"] if move["type"] == "expansion" else move["type"]


class Player:
    def __init__(self, luck, seats):
        self.luck = luck
        self.theme = luck.choice(list(THEMES))
        self.weights = [WEIGHTS | (THEMES[self.theme] if luck.random() < 0.8 else {}) for _ in range(seats)]

    def some(self, seat, referee, most=3):
        """A few cards out of a hand, of one or two kinds."""
        held = [card for card, n in referee.hand(seat).items() for _ in range(n)]
        kinds = self.luck.sample(CARDS, 2)
        picked = [card for card in held if card in kinds][:most] or held[:1]
        return cards(collections.Counter(picked))

    def terms(self, seat, referee):
        """Cards that this seat could give, and others that it asks for."""
        give = self.some(seat, referee)
        others = [card for card in CARDS if not give.get(card)]
        return give, cards(collections.Counter(self.luck.choices(others[:-1] if self.luck.random() < 0.7 else others, k=self.luck.choice([1, 1, 2]))))

    def step(self, referee, legal):
        """Who moves, and what. `legal` gives the moves that the rules allow a seat."""
        luck, active = self.luck, referee.active()
        if referee.phase() == "main" and not referee.second_part():
            offer = referee.state["phase"]["trade"]["offer"]
            if luck.random() < (0.6 if offer else 0.04):
                seat = luck.choice([s for s in range(referee.seats) if s != active])
                moves = legal(seat)
                if moves and luck.random() < 0.8:
                    return seat, luck.choice(moves)
                if referee.count(seat):
                    give, get = self.terms(seat, referee)
                    return seat, {"type": "propose_trade", "turn": referee.turn()["number"], "give": give, "get": get}
            if luck.random() < 0.05:
                give, get = self.terms(active, referee)
                if (way := luck.random()) < 0.2 and sum(give.values()):
                    get = cards()
                elif way < 0.4 or not sum(give.values()):
                    give = cards()
                return active, {"type": "offer_trade", "give": give, "get": get}
        seat = luck.choice(referee.acts())
        moves = legal(seat)
        if referee.phase() == "discard":
            if luck.random() < 0.3:
                return seat, default(referee, seat, moves)
            held = [card for card, n in referee.hand(seat).items() for _ in range(n)]
            return seat, {"type": "discard", "cards": cards(collections.Counter(luck.sample(held, len(held) // 2)))}
        if referee.phase() == "setup_settlement":  # a bad start makes a long and empty game
            return seat, max(luck.sample(moves, min(6, len(moves))), key=lambda move: pips(referee, move["corner"]))
        if referee.phase() == "roll" and luck.random() < 0.7:  # else a card before the roll
            return seat, moves[0]
        if referee.phase() == "move_robber" and luck.random() < 0.5:  # where most opponents are
            return seat, max(moves, key=lambda move: (len(self.opponents(referee, seat, move["hex"])), luck.random()))
        return seat, self.choose(seat, moves, referee) if referee.phase() == "main" else luck.choice(moves)

    @staticmethod
    def opponents(referee, seat, hex_):
        return {referee.owner(c) for c in referee.map.corners[hex_]} - {seat, None}

    def goal(self, seat, referee):
        """Something to save for."""
        wants = [{"wood": 1, "brick": 1}, {"wool": 1, "wheat": 1}, {"wheat": 1}, {"wood": 1, self.luck.choice(["brick", "wheat", "ore"]): 1}, {"tile": 1, "ale": 1, "steel": 1}]
        wants += [referee.price(seat, "settlement")] * 3 + [referee.price(seat, "city")] * 4 * bool(referee.pieces(seat, "settlement"))
        wants += [{self.luck.choice(GOODS): self.luck.choice([1, 2])}] * 2 * bool(referee.standing(seat))
        if len(referee.standing(seat)) < len(referee.pieces(seat, "city")):
            wants += [referee.price(seat, "repair")] * 4
        return self.luck.choice(wants)

    def choose(self, seat, moves, referee):
        """First a kind of move by its weight, then one of them."""
        kinds, luck, target = collections.defaultdict(list), self.luck, referee.part["raid"]["target"]
        for move in moves:
            kinds[kind_of(move)].append(move)
        low = [card for card in CARDS if referee.state["supply"].get(card, 0) < 3]
        kind = luck.choices(list(kinds), [self.weights[seat][kind] for kind in kinds])[0]
        if referee.part["turn"]["market_day"] and kinds["trade_supply"] and (kind == "trade_supply" or luck.random() < 0.5):
            return luck.choice([m for m in kinds["trade_supply"] if m["get"] in low] or kinds["trade_supply"])  # R-CARD-5 is about the last cards of a stack
        if kind == "trade_supply" and luck.random() < 0.9:
            goal, hand = self.goal(seat, referee), referee.hand(seat)
            good = [m for m in kinds[kind] if hand.get(m["get"], 0) < goal.get(m["get"], 0) and hand[m["give"]] - m["rate"] >= goal.get(m["give"], 0)]
            best = [m for m in good if m["rate"] == min(one["rate"] for one in good)]
            return luck.choice(best) if best else {"type": "end_turn"}
        if kind in ("recruit", "march") and target is not None and luck.random() < 0.6:  # to the siege
            key, ground = "hex" if kind == "recruit" else "to", referee.map.hexes_at[target]
            return luck.choice([m for m in kinds[kind] if m["move"]["move"][key] in ground] or kinds[kind])
        if kind == "proclaim":
            open_ = sorted({move["move"]["move"]["edict"]["type"] for move in kinds[kind]})
            takes = [card for card in open_ if low and luck.random() < 0.7 and card in ("market_day", "caravan", "town_feast", "good_seam")]  # R-EDICT-6
            card = luck.choice(takes or open_)
            ways = [move for move in kinds[kind] if move["move"]["move"]["edict"]["type"] == card]
            if card == "good_seam":  # where the stack has less than the buildings yield
                supply = referee.state["supply"]
                ways = [m for m in ways if any(supply[c] < n for c, n in referee.yields(seat, m["move"]["move"]["edict"]["hex"]).items())] or ways
            gone = [card for card in low if not referee.state["supply"].get(card)]  # a feast only for the others
            pairs = [m for m in ways if card == "town_feast" and set(m["move"]["move"]["edict"]["cards"]) <= set(gone)]
            return luck.choice(pairs or [m for m in ways if set(low) & set(m["move"]["move"]["edict"].get("cards", []))] or ways)
        return luck.choice(kinds[kind])


def wild(referee, luck):
    """A seat and any move with any data. Many come near a legal one, so that every check is the one that fails."""
    state, seats, part = referee.state, referee.seats, referee.part
    seat, active, phase = luck.randrange(seats), referee.active(), referee.phase()
    if luck.random() < 0.6:
        seat = active if phase == "main" else luck.choice(referee.acts())
    way = luck.random()
    if way < 0.04:
        return seat, luck.choice(BROKEN + STRANGE)
    if way < 0.3 and phase != "first_player":
        near = [move for move in candidates(referee, seat) if luck.random() < 0.05][:40]
        if near:
            return seat, luck.choice(near)
    short = [good for good in GOODS if not state["supply"].get(good)]
    if short and phase == "main" and way < 0.5:  # what only fails at the supply
        near = [wrap("make", corner=c, good=good) for c in referee.standing(active) for good in short]
        near += [proclaim("town_feast", cards=[good, good]) for good in short] * 8
        near += [{"type": "trade_supply", "give": give, "rate": rate, "get": good} for give in CARDS for rate in referee.rates(active, give) for good in short if give != good]
        near = [move for move in near if (referee.verdict(active, move) or ("",))[0] in ("supply_empty", "illegal_target", "not_enough_cards")]
        if near:
            return active, luck.choice(near)
    off = 200 if luck.random() < 0.03 else 0
    corner, other = (min(luck.randrange(len(state["buildings"])) + off, 253) for _ in range(2))  # over 253 is a wrong shape
    edge, to = (min(luck.randrange(len(state["roads"])) + off, 253) for _ in range(2))
    hexes = range(len(state["board"]["hexes"]))
    hex_, goal = (min(luck.choice(hexes) + off // 3, 99) for _ in range(2))
    if luck.random() < 0.6:  # mostly somewhere with something of the seat
        corner = luck.choice([c for c, one in enumerate(state["buildings"]) if one and one["seat"] == seat] or [corner])
        if off == 0 and referee.map.hexes_at[corner] and luck.random() < 0.7:
            hex_ = luck.choice(referee.map.hexes_at[corner])
    elif luck.random() < 0.4:
        corner = luck.choice([c for c, one in enumerate(state["buildings"]) if one] or [corner])
    if luck.random() < 0.3:
        edge = luck.choice([e for e, one in enumerate(state["roads"]) if one is not None] or [edge])
    if luck.random() < 0.2:
        hex_ = state["robber"]
    elif part["banners"] and luck.random() < 0.3:
        hex_ = luck.choice(part["banners"])["hex"]
    victim, (a, b) = luck.randrange(6), luck.choices(CARDS, k=2)
    # The hand of the seat, some of it, or anything.
    give, get = (cards(collections.Counter(luck.choices(CARDS, k=luck.randrange(3)))) for _ in range(2))
    if luck.random() < 0.02:
        give = cards({luck.choice(RESOURCES): 23} if luck.random() < 0.5 else {luck.choice(GOODS): 18})  # more would be a wrong shape
    if phase == "discard" and a in RESOURCES:
        give = cards({a: min(referee.count(seat) // 2, 19)})  # the right number, but seldom of what the hand holds
    offer = state["phase"].get("trade", {}).get("offer")
    if offer and luck.random() < 0.4:
        give, get = offer["give"], offer["get"]
    turn = luck.choice([(referee.turn() or {"number": 1})["number"]] * 5 + [99])
    if luck.random() < 0.6:
        quarter, good = luck.choice(QUARTERS), luck.choice(GOODS)
        origin = luck.choice([one["hex"] for one in referee.banners(seat)] or [hex_]) if luck.random() < 0.8 else hex_
        near = referee.map.near[origin] if origin in hexes else []
        card = luck.choice(list(part["board"].values())) if luck.random() < 0.8 else luck.choice(ALL_EDICTS)
        data = {"good_seam": {"hex": hex_}, "levy": {"hex": hex_}, "town_feast": {"cards": luck.choices(GOODS, k=2)}, "scouts": {"way": luck.choice(["back", "forward"]), "days": luck.randint(1, 2)}}
        return seat, luck.choice([
            wrap("make", corner=corner, good=good), wrap("open_quarter", corner=corner, quarter=quarter), wrap("build_landmark", corner=corner, quarter=quarter),
            wrap("build_wall", corner=corner), wrap("repair", corner=corner), wrap("recruit", hex=hex_), wrap("march", origin=origin, to=luck.choice([goal, hex_, *near])),
            *[proclaim(card, **data.get(card, {}))] * 3,
        ])  # fmt: skip
    invention = dict.fromkeys(RESOURCES, 0) | {luck.choice(RESOURCES): 1}
    invention |= {(one := luck.choice(RESOURCES)): min(invention[one] + luck.choice([0, 1, 1, 1]), 2)}
    held = [card for card in PLAYABLE if state["players"][seat]["development"][card]]
    played = {
        "knight": {}, "road_building": {}, "monopoly": {"resource": luck.choice(RESOURCES)}, "year_of_plenty": {"cards": invention},
    }  # fmt: skip
    card = luck.choice(held if held and luck.random() < 0.6 else PLAYABLE)
    return seat, luck.choice([
        {"type": "roll_first"}, {"type": "place_settlement", "corner": corner}, {"type": "place_road", "edge": edge}, {"type": "roll_dice"}, {"type": "end_turn"},
        *[{"type": "play_" + card, **played[card]}] * 4, {"type": "buy_development"},
        {"type": "discard", "cards": give}, {"type": "move_robber", "hex": hex_}, {"type": "steal", "seat": victim}, {"type": "build_road", "edge": edge},
        {"type": "build_road", "edge": to}, {"type": "build_settlement", "corner": corner}, {"type": "build_settlement", "corner": other}, {"type": "build_city", "corner": corner},
        *({"type": "trade_supply", "give": a, "rate": rate, "get": b} for rate in (2, 3, 4, 5)),
        {"type": "offer_trade", "give": give, "get": get}, {"type": "cancel_offer"}, {"type": "withdraw_proposal"},
        {"type": "confirm_trade", "seat": victim, "give": give, "get": get}, *({"type": kind, "turn": turn, "give": give, "get": get} for kind in ("accept_trade", "decline_trade", "propose_trade")),
    ])  # fmt: skip


assert set(OUR_MOVES) <= set(WEIGHTS)


def middle(state, luck):
    """The same game some hundred moves later, or None if every try has a winner already.

    `state` has its setup behind it and waits for the first roll."""
    return next((later for _ in range(8) if (later := try_middle(state, luck))), None)


def try_middle(state, luck):
    """Pieces, quarters, banners, cards and a raid that could be there by the rules."""
    state = copy.deepcopy(state)
    referee, part, seats = Referee(state), state["expansion"], range(len(state["players"]))
    late = luck.random() < 0.35  # the last campaign, or none any more
    for _ in range(luck.choice([10, 40, 90, 160])):
        seat = luck.choice(seats)
        edges = [e for e, one in enumerate(state["roads"]) if one is None and referee.joins(seat, e)]
        homes = [c for c, one in enumerate(state["buildings"]) if one is None and referee.free(c) and referee.own_roads(seat, c)]
        villages = referee.pieces(seat, "settlement")
        if homes and len(villages) < 5 and luck.random() < 0.5:
            state["buildings"][luck.choice(homes)] = {"seat": seat, "piece": "settlement"}
        elif villages and len(referee.pieces(seat, "city")) < 4 and luck.random() < 0.4:
            state["buildings"][luck.choice(villages)] = {"seat": seat, "piece": "city"}
        elif edges and state["roads"].count(seat) < 15:
            state["roads"][luck.choice(edges)] = seat
    state["robber"] = luck.randrange(len(state["board"]["hexes"]))
    build_cities(referee, luck)
    for seat in seats:
        hexes = [h for h in range(len(state["board"]["hexes"])) if h != state["robber"]]
        crowded = sorted(hexes, key=lambda h: -len(Player.opponents(referee, seat, h)))[:6]  # noqa: B023. For `toll`
        for hex_ in luck.sample(crowded if luck.random() < 0.3 else hexes, luck.choice([0, 1, 2, 3, 3])):
            referee.put(hex_, seat, luck.randint(1, 3))
    if luck.random() < 0.3:
        everywhere(referee, luck.choice(seats))
    share_cards(referee, luck)
    for kind in EDICTS.values():
        for card in kind:
            open_ = card in part["board"].values()
            part["proclaimed"][card] = luck.choice([0, 1, 2, 3 - open_]) if luck.random() < 0.6 else 3 - open_
    campaign = luck.choice([CAMPAIGNS, CAMPAIGNS, CAMPAIGNS + 1]) if late else luck.randint(1, CAMPAIGNS)
    attacks = luck.randrange(campaign)
    cities = [c for s in seats for c in referee.standing(s)]
    target = luck.choice(cities) if cities and campaign <= CAMPAIGNS and luck.random() < 0.9 else None
    part["raid"] = new_campaign(campaign, attacks, target)
    if campaign <= CAMPAIGNS:
        part["raid"] |= {"day": luck.choice([3, 4, 5, 5]), "ambushed": target is not None and luck.random() < 0.2, "scouted": luck.random() < 0.2}
    if luck.random() < 0.5:  # the round is nearly over: the first player is the next to start a turn
        turn = state["phase"]["turn"]
        turn |= {"number": 2 * len(seats) - 1 if len(seats) > 4 else len(seats), "active": (turn["first"] - 1) % len(seats)}
    leader = state["phase"]["turn"]["first"] if luck.random() < 0.5 else luck.choice(seats)
    for _ in range(luck.randint(0, min(attacks, 5))):  # often somebody lacks one laurel to win
        near = referee.points(leader) + LAUREL < POINTS_TO_WIN
        part["laurels"][leader if near and luck.random() < 0.7 else luck.choice(seats)] += 1
    if target is not None and luck.random() < 0.6:  # banners that came for the siege, so that others may save the city
        ground = [h for h in referee.map.hexes_at[target] if h != state["robber"]]
        for seat in seats:
            for one in referee.banners(seat):
                free = [h for h in ground if not referee.own_banner(seat, h)]
                if free and luck.random() < 0.6:
                    one["hex"] = luck.choice(free)
        if luck.random() < 0.4:  # helpers that are worth the same
            for one in part["banners"]:
                one["rank"] = 3 if one["seat"] != referee.owner(target) else 1
        part["banners"].sort(key=lambda one: (one["hex"], one["seat"]))
    referee.award()
    last_step(referee, luck)
    return state if not referee.won() else None


def everywhere(referee, seat):
    """A `toll` lies open, and the banners of one player reach as many opponents as they can."""
    part, reached = referee.part, set()
    part["board"]["fair"] = "toll"
    part["banners"] = [one for one in part["banners"] if one["seat"] != seat]
    for _ in range(3):
        free = [h for h in range(len(referee.state["board"]["hexes"])) if referee.free_hex(seat, h)]
        best = max(free, key=lambda h: len(Player.opponents(referee, seat, h) - reached))  # noqa: B023
        reached |= Player.opponents(referee, seat, best)
        referee.put(best, seat, 1)


def last_step(referee, luck):
    """Who is about to play and nearly there gets a card that can win: a third knight, or a point on top of the deck."""
    state, seat = referee.state, referee.active()
    player, deck, lacks = state["players"][seat], state["deck"], POINTS_TO_WIN - referee.points(seat)
    knights = [one["played"]["knight"] for one in state["players"]]
    more = max(2, *knights) - knights[seat]
    if lacks in (1, 2) and state["largest_army"] != seat and deck.count("knight") > more and luck.random() < 0.6:
        for _ in range(more + 1):
            deck.remove("knight")
        player["played"]["knight"] += more
        player["development"]["knight"] += 1
    elif lacks == 1 and "victory_point" in deck:
        deck.remove("victory_point")
        deck.insert(0, "victory_point")


def build_cities(referee, luck):
    """Quarters, landmarks, walls and ruins."""
    part = referee.part
    for corner in [c for s in range(referee.seats) for c in referee.pieces(s, "city")]:
        for kind in QUARTERS:
            if luck.random() < 0.45:
                part["quarters"][kind] = sorted([*part["quarters"][kind], corner])
        if (way := luck.random()) < 0.5:
            key = "walls" if way < 0.25 else "ruins"
            part[key] = sorted([*part[key], corner])
    for kind in QUARTERS:
        homes = [c for c in part["quarters"][kind] if not referee.marked(c)]
        if homes and luck.random() < 0.7:
            part["landmarks"][kind] = luck.choice(homes)


def share_cards(referee, luck):
    """Development cards and hands. Sometimes a stack is nearly empty."""
    state, seats = referee.state, range(referee.seats)
    for _ in range(luck.choice([0, 6, 12, len(state["deck"])])):
        seat, card = luck.choice(seats), state["deck"].pop()
        spent = card != "victory_point" and luck.random() < 0.6
        state["players"][seat]["played" if spent else "development"][card] += 1
    knights = [player["played"]["knight"] for player in state["players"]]
    if max(knights) >= 3:
        state["largest_army"] = luck.choice([s for s in seats if knights[s] == max(knights)])
    rich = luck.choice([4, 8, 14])
    for seat in seats:
        for _ in range(luck.randrange(rich)):
            referee.gain(seat, {luck.choice([card for card in CARDS if state["supply"].get(card)]): 1})
    if luck.random() < 0.1 and "year_of_plenty" in state["deck"]:  # R-DEV-11: it takes less than 2 resources
        state["deck"].remove("year_of_plenty")
        state["players"][referee.active()]["development"]["year_of_plenty"] += 1
        for card in RESOURCES:
            referee.gain(luck.choice(seats), {card: state["supply"][card] - (card == "ore" and luck.random() < 0.9)})
    elif luck.random() < 0.75:
        for card in luck.choice([luck.sample(CARDS, 3), GOODS]):
            referee.gain(luck.choice(seats), {card: max(state["supply"].get(card, 0) - luck.choice([0, 0, 1, 2]), 0)})
    if state["robber"] % 10 == 7:  # R-EDICT-5: a feast that does nothing, or something only for the others
        part = referee.part
        part["board"]["fair"] = "town_feast"
        for good in ("tile", "steel"):
            referee.gain(luck.choice(seats), {good: state["supply"].get(good, 0)})
        if state["robber"] == 7:
            part["ruins"] = sorted(c for s in seats for c in referee.pieces(s, "city"))
            part["walls"] = []
    elif not all(state["supply"][card] for card in RESOURCES) and referee.part["board"]["fair"] != "toll" and luck.random() < 0.5:
        referee.part["board"]["fair"] = "caravan"  # R-EDICT-6
