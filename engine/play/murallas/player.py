"""Who plays the random games: moves that lead somewhere, wild moves that mostly are illegal, and boards in the middle
of a game, so that rare cases come up in a few hundred moves."""

import collections
import copy

from referee import OUR_MOVES, Referee
from sight import act, candidates, default, pips, wrap
from table import ACTIONS, BRANCHES, CARDS, DECKS, GOODS, RESOURCES, cards

WEIGHTS = {
    "end_turn": 2, "build_road": 3, "build_settlement": 40, "build_city": 40, "trade_supply": 8, "confirm_trade": 8, "cancel_offer": 0.3,
    "improve": 12, "build_wall": 3, "repair": 30, "recruit": 4, "promote": 4, "rally": 4, "march": 2, "chase_robber": 3, "play_action": 6, "sell_action": 0.5,
}  # fmt: skip
THEMES = {  # what a whole table is keen on
    "builders": {},
    "careless": {"build_wall": 0, "recruit": 0.2, "rally": 0, "improve": 6},
    "soldiers": {"recruit": 25, "promote": 25, "rally": 25, "build_wall": 10, "march": 6, "build_settlement": 8, "build_city": 8},
    "marchers": {"recruit": 25, "promote": 12, "rally": 20, "march": 30, "build_road": 10, "chase_robber": 10},
    "scholars": {"improve": 40, "play_action": 25},
    "hoarders": {"improve": 40, "play_action": 0, "sell_action": 0},
    "misers": {"improve": 1, "build_wall": 0, "play_action": 12, "sell_action": 3, "build_settlement": 5, "build_city": 5, "trade_supply": 1},
}
BROKEN = [  # of a wrong shape or an unknown type: malformed in every phase
    {"type": "pass"},
    {"type": "expansion", "move": {"type": "mareas", "move": {"type": "build_ship", "edge": 3}}},
    wrap("besiege", corner=3), wrap("improve", branch="works"), wrap("improve", branch="walls", site=None), wrap("build_wall", corner=None),
    wrap("rally", corner=3, rank=2), act("fireworks"), act("scouts", direction="up"), act("town_feast", cards=["tile"]), act("levy"), wrap("sell_action", card="knight"),
]  # fmt: skip


def kind_of(move):
    return move["move"]["move"]["type"] if move["type"] == "expansion" else move["type"]


class Player:
    def __init__(self, luck, seats):
        self.luck = luck
        self.theme = luck.choice(list(THEMES))
        branch = luck.choice([None, *BRANCHES])
        self.branch = branch if self.theme in ("hoarders", "scholars") else None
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
        if referee.phase() == "move_robber" and luck.random() < 0.5:  # where most opponents are
            return seat, max(moves, key=lambda move: (len(self.opponents(referee, seat, move["hex"])), luck.random()))
        return seat, self.choose(seat, moves, referee) if referee.phase() == "main" else luck.choice(moves)

    @staticmethod
    def opponents(referee, seat, hex_):
        return {(referee.state["buildings"][c] or {"seat": seat})["seat"] for c in referee.map.corners[hex_]} - {seat}

    def goal(self, seat, referee):
        """Something to save for."""
        wants = [{"wood": 1, "brick": 1}, {"wood": 1, "wool": 1}, {"wheat": 1}, {self.luck.choice(GOODS): 2}]
        wants += [referee.price(seat, "settlement")] * 3 + [referee.price(seat, "city")] * 3 * bool(referee.pieces(seat, "settlement"))
        if len(referee.standing(seat)) < len(referee.pieces(seat, "city")):
            wants += [referee.price(seat, "repair")] * 6
        return self.luck.choice(wants)

    def choose(self, seat, moves, referee):
        """First a kind of move by its weight, then one of them."""
        kinds, luck = collections.defaultdict(list), self.luck
        for move in moves:
            if self.branch and kind_of(move) == "improve" and move["move"]["move"]["branch"] != self.branch:
                continue
            kinds[kind_of(move)].append(move)
        weights = [self.weights[seat][kind] for kind in kinds]
        kind = luck.choices(list(kinds), weights)[0]
        if kind == "trade_supply" and referee.part["turn"]["market_day"]:  # R-CARD-6 is about the last cards of a stack
            return luck.choice([m for m in kinds[kind] if referee.state["supply"][m["get"]] < 3] or kinds[kind])
        if kind == "trade_supply" and luck.random() < 0.9:
            goal, hand = self.goal(seat, referee), referee.hand(seat)
            good = [m for m in kinds[kind] if hand.get(m["get"], 0) < goal.get(m["get"], 0) and hand[m["give"]] - m["rate"] >= goal.get(m["give"], 0)]
            best = [m for m in good if m["rate"] == min(one["rate"] for one in good)]
            return luck.choice(best) if best else {"type": "end_turn"}
        if kind == "play_action":
            card = luck.choice(sorted({move["move"]["move"]["action"]["type"] for move in kinds[kind]}))
            return luck.choice([move for move in kinds[kind] if move["move"]["move"]["action"]["type"] == card])
        return luck.choice(kinds[kind])


def wild(referee, luck):
    """A seat and any move with any data. Many come near a legal one, so that every check is the one that fails."""
    state, seats = referee.state, referee.seats
    seat, active, phase = luck.randrange(seats), referee.active(), referee.phase()
    if luck.random() < 0.6:
        seat = active if phase == "main" else luck.choice(referee.acts())
    way = luck.random()
    if way < 0.04:
        return seat, luck.choice(BROKEN)
    if way < 0.3 and phase != "first_player":
        near = [move for move in candidates(referee, seat) if luck.random() < 0.05][:40]
        if near:
            return seat, luck.choice(near)
    off = 200 if luck.random() < 0.03 else 0
    corner, other = (min(luck.randrange(len(state["buildings"])) + off, 253) for _ in range(2))  # over 253 is a wrong shape
    edge, to = (min(luck.randrange(len(state["roads"])) + off, 253) for _ in range(2))
    hex_ = luck.randrange(len(state["board"]["hexes"])) + off // 3
    standing = [one["corner"] for one in referee.part["banners"]]
    if standing and luck.random() < 0.6:
        corner = luck.choice(standing)
    elif luck.random() < 0.3:
        corner = luck.choice([c for c, one in enumerate(state["buildings"]) if one] or [corner])
    if luck.random() < 0.3:
        edge = luck.choice([e for e, one in enumerate(state["roads"]) if one is not None] or [edge])
    if luck.random() < 0.3:
        hex_ = state["robber"]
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
    held = [card for card, n in referee.part["hands"][seat].items() if n]
    card = luck.choice(held if held and luck.random() < 0.7 else ACTIONS)
    data = {
        "masons": {"corner": corner}, "levy": {"corner": corner}, "ambush": {"corner": corner}, "good_seam": {"hex": hex_}, "new_route": {"origin": edge, "to": to},
        "forced_barter": {"seat": victim, "get": a, "give": b}, "town_feast": {"cards": luck.choices(GOODS, k=2)}, "scouts": {"direction": luck.choice(["back", "forward"])},
    }  # fmt: skip
    kind = luck.choice([*OUR_MOVES, "play_action", "play_action"]) if luck.random() < 0.6 else None
    if kind == "improve":
        return seat, wrap(kind, branch=luck.choice(BRANCHES), site=luck.choice([None, corner, *referee.standing(seat)]))
    if kind == "march":
        return seat, wrap(kind, origin=corner, to=luck.choice([other, *standing, *referee.reach(seat, min(corner, len(state["buildings"]) - 1))]))
    if kind == "play_action":
        return seat, act(card, **data.get(card, {}))
    if kind:
        return seat, wrap(kind, card=card) if kind == "sell_action" else wrap(kind, corner=corner)
    return seat, luck.choice([
        {"type": "roll_first"}, {"type": "place_settlement", "corner": corner}, {"type": "place_road", "edge": edge}, {"type": "roll_dice"}, {"type": "end_turn"},
        {"type": "play_knight"}, {"type": "play_road_building"}, {"type": "play_monopoly", "resource": luck.choice(RESOURCES)}, {"type": "buy_development"},
        {"type": "discard", "cards": give}, {"type": "move_robber", "hex": hex_}, {"type": "steal", "seat": victim}, {"type": "build_road", "edge": edge},
        {"type": "build_road", "edge": to}, {"type": "build_settlement", "corner": corner}, {"type": "build_settlement", "corner": other}, {"type": "build_city", "corner": corner},
        *({"type": "trade_supply", "give": a, "rate": rate, "get": b} for rate in (2, 3, 4, 5)),
        {"type": "offer_trade", "give": give, "get": get}, {"type": "cancel_offer"}, {"type": "withdraw_proposal"},
        {"type": "confirm_trade", "seat": victim, "give": give, "get": get}, *({"type": kind, "turn": turn, "give": give, "get": get} for kind in ("accept_trade", "decline_trade", "propose_trade")),
    ])  # fmt: skip


def middle(state, luck):
    """The same game some hundred moves later: pieces, levels, banners, cards and a raid that could be there by the rules.

    `state` has its setup behind it and waits for the first roll."""
    state = copy.deepcopy(state)
    referee, part, seats = Referee(state), state["expansion"], range(len(state["players"]))
    active = referee.active()
    weak = luck.random() < 0.5  # a table that the raid will sack soon
    for _ in range(luck.choice([10, 40, 90])):
        seat = luck.choice(seats)
        edges = [e for e, one in enumerate(state["roads"]) if one is None and referee.joins(seat, e)]
        homes = [c for c, one in enumerate(state["buildings"]) if one is None and referee.free(c) and referee.own_roads(seat, c)]
        villages = referee.pieces(seat, "settlement")
        if homes and len(villages) < 5 and luck.random() < 0.5:
            state["buildings"][luck.choice(homes)] = {"seat": seat, "piece": "settlement"}
        elif villages and len(referee.pieces(seat, "city")) < 4 and luck.random() < 0.3:
            state["buildings"][luck.choice(villages)] = {"seat": seat, "piece": "city"}
        elif edges and state["roads"].count(seat) < 15:
            state["roads"][luck.choice(edges)] = seat
    for seat in seats:
        for corner in referee.pieces(seat, "city"):
            if (way := luck.random()) < 0.5:
                key = "walls" if way < 0.25 else "ruins"
                part[key] = sorted([*part[key], corner])
        for _ in range(luck.randrange(5)):
            places = [c for c in range(len(state["buildings"])) if not referee.takes_corner(c) and referee.own_roads(seat, c)]
            if places:
                one = {"corner": luck.choice(places), "seat": seat, "rank": luck.randint(1, 3), "ready": luck.random() < (0.1 if weak else 0.6), "today": "idle"}
                part["banners"] = sorted([*part["banners"], one], key=lambda one: one["corner"])
        part["laurels"][seat] = luck.choice([0, 0, 1, 2, 3])
    for branch in BRANCHES:
        top = luck.choice(seats)
        homes = [c for c in referee.pieces(top, "city") if c not in [one["corner"] for one in part["landmarks"].values() if one]]
        highest = luck.randint(3, 4) if homes and luck.random() < 0.6 else 2
        for seat in seats:
            part["levels"][seat][branch] = highest if seat == top else luck.randint(0, highest)
        if highest > 2:
            part["landmarks"][branch] = {"seat": top, "corner": luck.choice(homes)}
        hidden = [card for card, n in DECKS[branch].items() for _ in range(n)]
        luck.shuffle(hidden)
        for card in hidden:
            seat = luck.choice(seats)
            if (way := luck.random()) < 0.35 and referee.held(seat) < 4:
                part["hands"][seat][card] += 1
                part["deck"][card] -= 1
            elif way < 0.7:
                part["played"][card] += 1
                part["deck"][card] -= 1
    rich = luck.choice([4, 8, 14])
    for seat in seats:
        for _ in range(luck.randrange(rich)):
            left = [card for card in CARDS if state["supply"].get(card)]
            referee.gain(seat, {luck.choice(left): 1})
    if luck.random() < 0.5:  # stacks that are nearly empty
        for card in luck.sample(CARDS, 3):
            referee.gain(luck.choice(seats), {card: max(state["supply"].get(card, 0) - luck.choice([0, 1, 2, 2]), 0)})
    part["raid"] = {"day": luck.choice([4, 5]) if weak else luck.randrange(6), "attacks": luck.randrange(5)}
    referee.award()
    if luck.random() < 0.15:  # the active player needs one point, and the raid is at the gates
        for one in part["banners"]:
            one["ready"], one["rank"] = (True, 3) if one["seat"] == active else (False, one["rank"])
        part["raid"], part["laurels"][active] = {"day": 5, "attacks": 0}, 0
        part["laurels"][active] = min(max(13 - referee.points(active), 0), 2)
    part["safe"] = [s for s in seats if s != active and luck.random() < 0.3]
    state["robber"] = luck.randrange(len(state["board"]["hexes"]))
    return state if referee.points(active) < 14 else None
