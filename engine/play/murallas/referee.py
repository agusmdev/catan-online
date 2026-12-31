"""A second implementation of the rules of Murallas y Estandartes, on states in the JSON shape of the contract.

Written from contracts/murallas.md, rules.md and engine.md. It asks nothing of the engine: not a table, not a number.
After a rule change, change it from the contract, not from the engine. `check` says whether a move is legal and which
error it gets, `play` carries it out and leaves in `log` what happened, as somebody who sees everything is told.
"""

import collections
import functools

from table import ALL_EDICTS, CARDS, DEVELOPMENT, EDICTS, GOOD_OF, GOODS, KIND_OF, MADE_ON, PLAYABLE, QUARTERS, RESOURCES, YIELD, Bytes, Map, cards, deck_of, lay_board, none_of

ANSWERS = ("accept_trade", "decline_trade", "propose_trade", "withdraw_proposal")
TALKS = (*ANSWERS, "offer_trade", "cancel_offer", "confirm_trade")
SPENDS = (*TALKS, "build_road", "build_settlement", "build_city", "buy_development", "trade_supply")
DEVELOPMENT_MOVES = tuple("play_" + card for card in PLAYABLE)
EARLY = ("roll", "discard", "move_robber", "steal")
BASE_PHASE = {
    "roll_first": ["first_player"], "place_settlement": ["setup_settlement"], "place_road": ["setup_road", "road_building"], "roll_dice": ["roll"],
    "discard": ["discard"], "move_robber": ["move_robber"], "steal": ["steal"], "end_turn": ["main"],
} | dict.fromkeys(DEVELOPMENT_MOVES, ["roll", "main"]) | dict.fromkeys(SPENDS, ["main"])  # fmt: skip
OUR_MOVES = ("make", "open_quarter", "build_landmark", "build_wall", "repair", "recruit", "march", "proclaim")
# The numbers of Murallas, most of them set by games between bots (†). promises.py takes only REPAIR from here.
POINTS_TO_WIN = 13
LAUREL = 3  # points, R-MWIN-1
LANDMARK = 2
THRIVING = 1
CAMPAIGNS = 9
BANNERS = 3
COPIES = 3
DAYS_LARGE = 2  # with 5 or 6 players, at the start of a round (R-RAID-2)
STRENGTH, STRONGER, STRONGEST = 6, 2, 9  # R-RAID-4: the first attack, more for each one before, and the most
AMBUSH = 2
WALL, WATCH = 3, 1  # R-RAID-5
QUARTER_PRICES = (1, 1, 2)  # R-QUART-2
LANDMARK_PRICE = {"tile": 1, "ale": 1, "steel": 1}
REPAIR = {"brick": 1, "wheat": 1, "ore": 1}  # R-RUIN-3
FREE_EDICTS = ("full_kilns", "alarm_bell")  # R-EDICT-2: for who has the quarter

the_map = functools.cache(Map)


class No(Exception):
    """A move that is not legal: the code and the rule of contracts/engine.md."""


def need(holds, code, rule):
    if not holds:
        raise No(code, rule)


def new_turn_part():
    return {"worked": [], "proclaimed": False, "road_crew": False, "masons": False, "market_day": False, "free_marches": 0}


def new_campaign(number, attacks, target):
    return {"campaign": number, "day": 0, "attacks": attacks, "target": target, "ambushed": False, "scouted": False}


def closed():
    return {"offer": None, "proposals": []}


def tell(type_, **facts):
    return {"type": "expansion", "event": {"type": "murallas", "event": {"type": type_, **facts}}}


@functools.lru_cache(4096)
def longest_trail(seats, own, blocked):
    """R-LONG-1 to R-LONG-3: every road once, corners as often as wanted, and none of `blocked` in the middle."""
    map_ = the_map(seats)

    def on_from(corner, used):
        best = 0
        for edge in map_.edges_at[corner]:
            if edge in own and edge not in used:
                other = sum(map_.ends[edge]) - corner
                best = max(best, 1 + (0 if other in blocked else on_from(other, used | {edge})))
        return best

    return max((on_from(corner, frozenset()) for corner in {c for e in own for c in map_.ends[e]}), default=0)


class Referee:
    def __init__(self, state):
        self.state = state
        self.seats = len(state["players"])
        self.map = the_map(self.seats)
        self.stack = dict.fromkeys(RESOURCES, 19 if self.seats < 5 else 24) | dict.fromkeys(GOODS, 14 if self.seats < 5 else 20)
        self.log = []

    @classmethod
    def new(cls, config, entropy):
        """Section 2 and O-MRAND-1."""
        seats, chance = len(config["colours"]), Bytes(entropy)
        board = lay_board(the_map(seats), seats, chance)
        nobody = {"resources": cards(), "development": none_of(DEVELOPMENT), "played": none_of(PLAYABLE)}
        deck = chance.shuffled(deck_of(seats))
        one = cls({
            "rules_version": 1, "config": config, "board": board, "robber": board["hexes"].index({"type": "desert"}),
            "buildings": [None] * len(the_map(seats).hexes_at), "roads": [None] * len(the_map(seats).ends),
            "players": [{key: dict(one) for key, one in nobody.items()} for _ in range(seats)],
            "supply": cards(dict.fromkeys(RESOURCES, 19 if seats < 5 else 24) | dict.fromkeys(GOODS, 14 if seats < 5 else 20)),
            "deck": deck, "longest_road": None, "largest_army": None,
            "phase": {"type": "first_player", "round": [{"seat": s, "dice": None} for s in range(seats)]},
            "expansion": {
                "type": "murallas", "quarters": {kind: [] for kind in QUARTERS}, "landmarks": dict.fromkeys(QUARTERS), "walls": [], "ruins": [], "banners": [],
                "raid": new_campaign(1, 0, None), "laurels": [0] * seats, "board": dict.fromkeys(QUARTERS), "proclaimed": none_of(ALL_EDICTS), "turn": new_turn_part(),
            },
        })  # fmt: skip
        one.chance = chance
        for kind in QUARTERS:
            one.open_edict(kind)
        return one

    # ---- Looking at the state

    @property
    def part(self):
        return self.state["expansion"]

    def phase(self):
        return self.state["phase"]["type"]

    def turn(self):
        return self.state["phase"].get("turn")

    def active(self):
        return (self.turn() or {}).get("active")

    def second_part(self):
        return self.seats > 4 and self.turn()["number"] % 2 == 0

    def acts(self):
        """The seats that the game waits for, ascending."""
        phase, name = self.state["phase"], self.phase()
        if name == "first_player":
            return [one["seat"] for one in phase["round"] if one["dice"] is None]
        if name == "discard":
            return phase["pending"]
        if name == "finished":
            return []
        return [phase["active"] if "active" in phase else phase["turn"]["active"]]

    def clockwise(self, start):
        return [(start + i) % self.seats for i in range(self.seats)]

    def hand(self, seat):
        return self.state["players"][seat]["resources"]

    def count(self, seat):
        return sum(self.hand(seat).values())

    def pays(self, seat, price):
        return all(self.hand(seat).get(card, 0) >= n for card, n in price.items())

    def pieces(self, seat, piece):
        return [c for c, one in enumerate(self.state["buildings"]) if one and one["seat"] == seat and one["piece"] == piece]

    def owner(self, corner):
        return (self.state["buildings"][corner] or {}).get("seat")

    def standing(self, seat):
        return [c for c in self.pieces(seat, "city") if c not in self.part["ruins"]]

    def stands(self, seat, corner):
        return corner in self.standing(seat)

    def quarters(self, corner):
        """Those of a city, open or closed."""
        return [kind for kind in QUARTERS if corner in self.part["quarters"][kind]]

    def able(self, seat, kind):
        """R-RUIN-2: whether the player has an open quarter of this kind."""
        return any(c in self.part["quarters"][kind] for c in self.standing(seat))

    def marked(self, corner):
        return corner in self.part["landmarks"].values()

    def splendour(self, corner):
        """R-QUART-5."""
        return len(self.quarters(corner)) + 2 * self.marked(corner)

    def terrains(self, corner):
        return {self.state["board"]["hexes"][h].get("terrain") for h in self.map.hexes_at[corner]} - {None}

    def banners(self, seat):
        return [one for one in self.part["banners"] if one["seat"] == seat]

    def own_banner(self, seat, hex_):
        return next((one for one in self.banners(seat) if one["hex"] == hex_), None)

    def free_hex(self, seat, hex_):
        """R-BAN-1. Every hex of these boards is land, the desert too."""
        return hex_ != self.state["robber"] and not self.own_banner(seat, hex_)

    def builds_on(self, seat, hex_):
        """R-BAN-2: any building, a settlement or a ruin too."""
        return any(self.owner(c) == seat for c in self.map.corners[hex_])

    def first_rank(self, seat, hex_):
        """R-BAN-2 and R-CARD-13."""
        return 2 if any(c in self.part["quarters"]["watch"] and hex_ in self.map.hexes_at[c] for c in self.standing(seat)) else 1

    def hostile(self, seat, corner):
        """R-BLD-4: a corner that this player does not pass."""
        return self.owner(corner) not in (None, seat)

    def own_roads(self, seat, corner):
        return [e for e in self.map.edges_at[corner] if self.state["roads"][e] == seat]

    def joins(self, seat, edge):
        """R-BLD-4."""
        return any(self.owner(c) == seat or not self.hostile(seat, c) and self.own_roads(seat, c) for c in self.map.ends[edge])

    def road_sites(self, seat):
        """R-DEV-9: where the next road could go, if one is left."""
        if self.state["roads"].count(seat) == 15:
            return []
        return [e for e, one in enumerate(self.state["roads"]) if one is None and self.joins(seat, e)]

    def route(self, seat):
        own = frozenset(e for e, one in enumerate(self.state["roads"]) if one == seat)
        return longest_trail(self.seats, own, frozenset(c for e in own for c in self.map.ends[e] if self.hostile(seat, c)))

    def public_points(self, seat):
        """R-MWIN-1, without the hidden cards."""
        standing, state = self.standing(seat), self.state
        total = len(self.pieces(seat, "settlement")) + len(self.pieces(seat, "city")) + len(standing)
        total += sum(THRIVING for c in standing if len(self.quarters(c)) == 3) + sum(LANDMARK for c in standing if self.marked(c))
        return total + LAUREL * self.part["laurels"][seat] + 2 * (state["longest_road"] == seat) + 2 * (state["largest_army"] == seat)

    def bought(self, seat):
        """The cards that this player bought in this turn. They join the others when it ends."""
        return self.turn()["bought"] if seat == self.active() else none_of(DEVELOPMENT)

    def victory_cards(self, seat):
        return self.state["players"][seat]["development"]["victory_point"] + self.bought(seat)["victory_point"]

    def points(self, seat):
        return self.public_points(seat) + self.victory_cards(seat)

    def points_to_win(self):
        """R-MWIN-2 and R-MWIN-3."""
        if self.part["raid"]["campaign"] <= CAMPAIGNS:
            return POINTS_TO_WIN
        return min(POINTS_TO_WIN, max(self.public_points(s) for s in range(self.seats)))

    def rates(self, seat, card):
        """R-TRADE-8 to R-TRADE-11, R-SHOP-4 and R-QUART-3."""
        rates = {4}
        for port in self.state["board"]["ports"]:
            if seat in [self.owner(c) for c in self.map.ends[port["edge"]]]:
                if port["type"] == "any":
                    rates.add(3)
                elif port["resource"] == card:
                    rates.add(2)
        if self.able(seat, "fair"):
            rates |= {3, 2} if card in GOODS else {3}
        return sorted(rates)

    def strength(self):
        """R-RAID-4."""
        raid = self.part["raid"]
        strength = min(STRENGTH + STRONGER * raid["attacks"], STRONGEST)
        return strength - AMBUSH if raid["ambushed"] else strength

    def ranks(self, seat, corner):
        """What the banners of a player add to the defence of a city."""
        return sum(one["rank"] for one in self.banners(seat) if one["hex"] in self.map.hexes_at[corner])

    def alone(self, corner):
        """R-RAID-6: what the city and its owner have without help."""
        return WALL * (corner in self.part["walls"]) + WATCH * (corner in self.part["quarters"]["watch"]) + self.ranks(self.owner(corner), corner)

    def defence(self):
        """R-RAID-5, or None without a target."""
        target = self.part["raid"]["target"]
        if target is None:
            return None
        return self.alone(target) + sum(self.ranks(s, target) for s in range(self.seats) if s != self.owner(target))

    def price(self, seat, what):
        """R-BLD-1, and what the moves of Murallas cost where the city does not matter."""
        turn = self.part["turn"]
        return {
            "road": {"wood": 1} if turn["road_crew"] else {"wood": 1, "brick": 1},
            "settlement": {"wood": 1, "brick": 1, "wool": 1, "wheat": 1},
            "city": {"wheat": 2, "ore": 3},
            "development": {"wool": 1, "wheat": 1, "ore": 1},
            "wall": {"wood": 1, "brick": 1, "ore": 1},
            "landmark": LANDMARK_PRICE,
            "repair": REPAIR,
            "recruit": {"wool": 1, "wheat": 1},
            "march": {} if turn["free_marches"] else {"wheat": 1},
        }[what]

    def price_to_make(self, corner, good):
        """R-SHOP-1 and R-QUART-3."""
        return {YIELD[MADE_ON[good]]: 1} | ({} if corner in self.part["quarters"]["works"] else {"wood": 1})

    def price_of_quarter(self, corner, kind):
        """R-QUART-2 and R-CARD-2."""
        return {} if self.part["turn"]["masons"] else {GOOD_OF[kind]: QUARTER_PRICES[len(self.quarters(corner))]}

    def price_of_edict(self, seat, card):
        """R-EDICT-2."""
        kind = KIND_OF[card]
        return {GOOD_OF[kind]: (card not in FREE_EDICTS) + (not self.able(seat, kind))}

    def yields(self, seat, hex_):
        """R-PROD-3 and R-RUIN-1: what the buildings of a player get from a hex, wherever the robber is."""
        due = collections.Counter()
        if terrain := self.state["board"]["hexes"][hex_].get("terrain"):
            for corner in self.map.corners[hex_]:
                if self.owner(corner) == seat:
                    due[YIELD[terrain]] += 2 if self.stands(seat, corner) else 1
        return due

    def caravan(self, seat):
        """R-CARD-8."""
        found = {YIELD[terrain] for c in self.standing(seat) for terrain in self.terrains(c)}
        return {card: 1 for card in RESOURCES if card in found}

    def tolls(self, seat):
        """R-CARD-6: who pays, clockwise."""
        guarded = {self.owner(c) for one in self.banners(seat) for c in self.map.corners[one["hex"]]}
        return [s for s in self.clockwise(seat)[1:] if s in guarded and self.count(s)]

    def targets(self, thief, hex_):
        """R-ROB-3."""
        return sorted({self.owner(c) for c in self.map.corners[hex_]} - {thief, None})

    def invention(self):
        """R-DEV-10 and R-DEV-11: how many resources `year_of_plenty` takes."""
        return min(2, sum(self.state["supply"][card] for card in RESOURCES))

    def agreed(self, seat):
        """What this opponent has open, seen from the active player."""
        trade = self.state["phase"]["trade"]
        for one in trade["proposals"]:
            if one["seat"] == seat:
                return one["get"], one["give"]
        offer = trade["offer"]
        if offer and {"seat": seat, "accepted": True} in offer.get("answers", []):
            return offer["give"], offer["get"]
        return None

    # ---- Whether a move is legal

    def verdict(self, seat, move):
        """The code and the rule of the error, or None for a legal move."""
        try:
            self.check(seat, move)
        except No as no:
            return no.args
        return None

    def check(self, seat, move):
        """Raises No for the first check of O-MOVE-1 that fails."""
        phase = self.phase()
        need(phase != "finished", "game_finished", "O-MOVE-1")
        if move["type"] == "expansion":
            need(move["move"]["type"] == "murallas" and move["move"]["move"]["type"] in OUR_MOVES, "malformed_move", "O-MOVE-1")
            return self.check_ours(seat, move["move"]["move"], phase)
        need(move["type"] in BASE_PHASE, "malformed_move", "O-MOVE-1")
        return self.check_base(seat, move, phase)

    def place(self, value, places):
        need(value < len(places), "malformed_move", "O-MOVE-1")

    def check_base(self, seat, move, phase):
        kind = move["type"]
        early = phase in EARLY and kind in SPENDS
        need(phase in BASE_PHASE[kind], "wrong_phase", "R-TURN-3" if early else "O-MOVE-1")
        if phase == "first_player":
            need(seat in self.acts(), "seat_may_not_act", "R-FIRST-1")
        elif phase in ("setup_settlement", "setup_road"):
            need(seat in self.acts(), "seat_may_not_act", "R-SET-1")
        elif phase == "discard":
            need(seat in self.acts(), "seat_may_not_act", "R-SEVEN-1")
        else:
            need(not (kind in TALKS and self.second_part()), "seat_may_not_act", "R-BIG-10")
            if kind in ANSWERS:
                need(seat != self.active(), "seat_may_not_act", "O-TRADE-2" if kind in ANSWERS[:2] else "O-TRADE-3")
            else:
                need(seat == self.active(), "seat_may_not_act", "R-TURN-6")
        if kind in DEVELOPMENT_MOVES:
            named = {move["resource"]} if kind == "play_monopoly" else set(move.get("cards", ()))
            need(named <= set(RESOURCES), "malformed_move", "O-MOVE-1")
            self.check_card(seat, kind.removeprefix("play_"))
        if kind in TALKS:
            return self.check_talk(seat, move)
        check = getattr(self, "check_" + kind, None)
        return check(seat, move) if check else None

    def free(self, corner):
        """R-BLD-6."""
        return all(self.state["buildings"][c] is None for c in self.map.next_to[corner])

    def check_place_settlement(self, _seat, move):
        self.place(move["corner"], self.state["buildings"])
        need(self.state["buildings"][move["corner"]] is None, "illegal_target", "R-SET-3")
        need(self.free(move["corner"]), "illegal_target", "R-BLD-6")

    def check_place_road(self, seat, move):
        self.place(move["edge"], self.state["roads"])
        if self.phase() == "road_building":
            return self.check_road(seat, move["edge"])
        touches = self.state["phase"]["settlement"] in self.map.ends[move["edge"]]
        return need(self.state["roads"][move["edge"]] is None and touches, "illegal_target", "R-SET-4")

    def check_road(self, seat, edge):
        need(self.state["roads"][edge] is None, "illegal_target", "R-BLD-3")
        need(self.joins(seat, edge), "illegal_target", "R-BLD-4")

    def check_card(self, seat, card):
        """R-DEV-3 and R-DEV-4."""
        held = self.state["players"][seat]["development"][card]
        need(held or self.bought(seat)[card], "card_not_playable", "O-MOVE-1")
        need(held, "card_not_playable", "R-DEV-4")
        need(not self.turn()["development_played"], "card_not_playable", "R-DEV-3")

    def check_play_year_of_plenty(self, _seat, move):
        need(sum(move["cards"].values()) == self.invention(), "illegal_target", "R-DEV-10")
        need(all(n <= self.state["supply"][card] for card, n in move["cards"].items()), "supply_empty", "R-DEV-11")

    def check_buy_development(self, seat, _move):
        need(self.state["deck"], "nothing_left", "R-DEV-1")
        need(self.pays(seat, self.price(seat, "development")), "not_enough_cards", "R-BLD-1")

    def check_discard(self, seat, move):
        gives = move["cards"]
        need(sum(gives.values()), "malformed_move", "R-SEVEN-1")
        self.not_too_many(gives)
        need(sum(gives.values()) == self.count(seat) // 2, "illegal_target", "R-SEVEN-1")
        need(self.pays(seat, gives), "not_enough_cards", "R-SEVEN-1")

    def not_too_many(self, *sets):
        need(all(n <= self.stack[card] for one in sets for card, n in one.items()), "malformed_move", "O-MOVE-1")

    def check_move_robber(self, _seat, move):
        self.place(move["hex"], self.state["board"]["hexes"])
        need(move["hex"] != self.state["robber"], "illegal_target", "R-ROB-2")
        need(all(one["hex"] != move["hex"] for one in self.part["banners"]), "illegal_target", "R-BAN-4")

    def check_steal(self, seat, move):
        need(move["seat"] in self.targets(seat, self.state["robber"]), "illegal_target", "R-ROB-4")

    def check_build_road(self, seat, move):
        self.place(move["edge"], self.state["roads"])
        need(self.state["roads"].count(seat) < 15, "nothing_left", "R-BLD-2")
        self.check_road(seat, move["edge"])
        need(self.pays(seat, self.price(seat, "road")), "not_enough_cards", "R-BLD-1")

    def check_build_settlement(self, seat, move):
        corner = move["corner"]
        self.place(corner, self.state["buildings"])
        need(len(self.pieces(seat, "settlement")) < 5, "nothing_left", "R-BLD-2")
        need(self.owner(corner) is None and self.own_roads(seat, corner), "illegal_target", "R-BLD-5")
        need(self.free(corner), "illegal_target", "R-BLD-6")
        need(self.pays(seat, self.price(seat, "settlement")), "not_enough_cards", "R-BLD-1")

    def check_build_city(self, seat, move):
        self.place(move["corner"], self.state["buildings"])
        need(len(self.pieces(seat, "city")) < 4, "nothing_left", "R-BLD-2")
        need(self.state["buildings"][move["corner"]] == {"seat": seat, "piece": "settlement"}, "illegal_target", "R-BLD-7")
        need(self.pays(seat, self.price(seat, "city")), "not_enough_cards", "R-BLD-1")

    def check_trade_supply(self, seat, move):
        need(move["rate"] in (2, 3, 4) and move["give"] != move["get"], "malformed_move", "R-TRADE-8")
        need(move["rate"] in self.rates(seat, move["give"]), "illegal_target", "R-TRADE-9" if move["rate"] == 3 else "R-TRADE-10")
        need(self.hand(seat).get(move["give"], 0) >= move["rate"], "not_enough_cards", "R-TRADE-8")
        need(self.state["supply"].get(move["get"]), "supply_empty", "R-TRADE-12")

    def check_talk(self, seat, move):
        """Trades between players: section 13 of rules.md."""
        kind, trade = move["type"], self.state["phase"]["trade"]
        offer = trade["offer"]
        if "give" in move:
            give, get = move["give"], move["get"]
            if kind == "offer_trade":
                need(sum(give.values()) or sum(get.values()), "malformed_move", "O-TRADE-9")
            else:
                need(sum(give.values()) and sum(get.values()), "malformed_move", "R-TRADE-2")
            need(not any(n and get.get(card) for card, n in give.items()), "malformed_move", "R-TRADE-5")
            self.not_too_many(give, get)
        if kind in ("accept_trade", "decline_trade"):
            need(not (offer and offer["type"] == "request"), "illegal_target", "O-TRADE-9")
            same = offer and move["turn"] == self.turn()["number"] and move["give"] == offer["give"] and move["get"] == offer["get"]
            need(same, "illegal_target", "O-TRADE-2")
            need({"seat": seat, "accepted": kind == "accept_trade"} not in offer["answers"], "illegal_target", "O-MOVE-1")
            need(kind == "decline_trade" or self.pays(seat, move["get"]), "not_enough_cards", "O-TRADE-4")
        elif kind == "propose_trade":
            need(move["turn"] == self.turn()["number"], "illegal_target", "O-TRADE-3")
            need(self.pays(seat, move["give"]), "not_enough_cards", "O-TRADE-4")
        elif kind == "withdraw_proposal":
            need(any(one["seat"] == seat for one in trade["proposals"]), "illegal_target", "O-TRADE-3")
        elif kind == "cancel_offer":
            need(offer, "illegal_target", "O-TRADE-3")
        elif kind == "confirm_trade":
            need(self.agreed(move["seat"]) == (move["give"], move["get"]), "illegal_target", "O-TRADE-5")
            need(self.pays(seat, move["give"]), "not_enough_cards", "O-TRADE-6")

    def check_ours(self, seat, move, phase):
        """The two tables of engine.md for the moves of Murallas."""
        kind = move["type"]
        need(phase == "main", "wrong_phase", "R-TURN-3" if phase in EARLY else "O-MOVE-1")
        need(seat == self.active(), "seat_may_not_act", "R-TURN-6")
        what = move["edict"] if kind == "proclaim" else move
        if "corner" in what:
            self.place(what["corner"], self.state["buildings"])
        for key in ("hex", "origin", "to"):
            if key in what:
                self.place(what[key], self.state["board"]["hexes"])
        if what["type"] == "town_feast":
            need(GOODS.index(what["cards"][0]) <= GOODS.index(what["cards"][1]), "malformed_move", "O-MOVE-1")
        getattr(self, "check_" + kind)(seat, move)

    def check_make(self, seat, move):
        corner, good = move["corner"], move["good"]
        need(self.stands(seat, corner), "illegal_target", "R-SHOP-1")
        need(MADE_ON[good] in self.terrains(corner) and corner not in self.part["turn"]["worked"], "illegal_target", "R-SHOP-1")
        need(self.pays(seat, self.price_to_make(corner, good)), "not_enough_cards", "R-SHOP-1")
        need(self.state["supply"].get(good), "supply_empty", "R-SHOP-2")

    def check_open_quarter(self, seat, move):
        corner, kind = move["corner"], move["quarter"]
        need(self.stands(seat, corner) and kind not in self.quarters(corner), "illegal_target", "R-QUART-1")
        need(self.pays(seat, self.price_of_quarter(corner, kind)), "not_enough_cards", "R-QUART-2")

    def check_build_landmark(self, seat, move):
        corner, kind = move["corner"], move["quarter"]
        need(self.part["landmarks"][kind] is None, "nothing_left", "R-MARK-1")
        need(self.stands(seat, corner) and kind in self.quarters(corner) and not self.marked(corner), "illegal_target", "R-MARK-1")
        need(self.pays(seat, self.price(seat, "landmark")), "not_enough_cards", "R-MARK-1")

    def check_build_wall(self, seat, move):
        need(self.stands(seat, move["corner"]) and move["corner"] not in self.part["walls"], "illegal_target", "R-WALL-1")
        need(self.pays(seat, self.price(seat, "wall")), "not_enough_cards", "R-WALL-1")

    def check_repair(self, seat, move):
        need(self.owner(move["corner"]) == seat and move["corner"] in self.part["ruins"], "illegal_target", "R-RUIN-3")
        need(self.pays(seat, self.price(seat, "repair")), "not_enough_cards", "R-RUIN-3")

    def check_recruit(self, seat, move):
        need(len(self.banners(seat)) < BANNERS, "nothing_left", "R-MUR-4")
        need(self.builds_on(seat, move["hex"]), "illegal_target", "R-BAN-2")
        need(self.free_hex(seat, move["hex"]), "illegal_target", "R-BAN-1")
        need(self.pays(seat, self.price(seat, "recruit")), "not_enough_cards", "R-BAN-2")

    def check_march(self, seat, move):
        need(self.free_hex(seat, move["to"]), "illegal_target", "R-BAN-1")
        need(self.own_banner(seat, move["origin"]) and move["to"] in self.map.near[move["origin"]], "illegal_target", "R-BAN-3")
        need(self.pays(seat, self.price(seat, "march")), "not_enough_cards", "R-BAN-3")

    def check_proclaim(self, seat, move):
        edict = move["edict"]
        card = edict["type"]
        kind = KIND_OF[card]
        need(card != "levy" or len(self.banners(seat)) < BANNERS, "nothing_left", "R-MUR-4")
        need(self.part["board"][kind] == card, "card_not_playable", "R-EDICT-1")
        need(not self.part["turn"]["proclaimed"], "card_not_playable", "R-EDICT-2")
        getattr(self, "target_" + card)(seat, edict)
        need(self.pays(seat, self.price_of_edict(seat, card)), "not_enough_cards", "R-EDICT-2")

    def does(self, something):
        need(something, "illegal_target", "R-EDICT-5")

    def has(self, wanted):
        return any(self.state["supply"].get(card) for card in wanted)

    def target_road_crew(self, seat, _edict):
        self.does(not self.part["turn"]["road_crew"] and self.state["roads"].count(seat) < 15)

    def target_masons(self, seat, _edict):
        self.does(not self.part["turn"]["masons"] and any(len(self.quarters(c)) < 3 for c in self.standing(seat)))

    def target_good_seam(self, seat, edict):
        due = self.yields(seat, edict["hex"])
        need(due and edict["hex"] != self.state["robber"], "illegal_target", "R-CARD-3")
        self.does(self.has(due))

    def target_full_kilns(self, _seat, _edict):
        self.does(self.part["turn"]["worked"])

    def target_market_day(self, _seat, _edict):
        self.does(not self.part["turn"]["market_day"])

    def target_toll(self, seat, _edict):
        self.does(self.tolls(seat))

    def target_town_feast(self, seat, edict):
        helped = any(self.standing(other) for other in self.clockwise(seat)[1:])
        self.does("ale" in edict["cards"] or self.has(edict["cards"]) or helped)  # the ale that pays for it is there

    def target_caravan(self, seat, _edict):
        self.does(self.has(self.caravan(seat)))

    def target_alarm_bell(self, seat, _edict):
        self.does(self.banners(seat))

    def target_levy(self, seat, edict):
        need(self.builds_on(seat, edict["hex"]), "illegal_target", "R-CARD-10")
        need(self.free_hex(seat, edict["hex"]), "illegal_target", "R-BAN-1")

    def target_ambush(self, _seat, _edict):
        self.does(not self.part["raid"]["ambushed"] and self.part["raid"]["target"] is not None)

    def target_scouts(self, _seat, edict):
        raid = self.part["raid"]
        self.does(not raid["scouted"] and raid["campaign"] <= CAMPAIGNS and raid["day"] != (0 if edict["way"] == "back" else 5))

    # ---- What a move does

    def play(self, seat, move, entropy):
        """Plays a legal move."""
        self.log, self.chance = [], Bytes(entropy)
        body = move["move"]["move"] if move["type"] == "expansion" else move
        if self.phase() == "main" and body["type"] not in (*ANSWERS, "offer_trade", "cancel_offer"):
            self.state["phase"]["trade"] = closed()  # O-TRADE-7
        getattr(self, "do_" + body["type"])(seat, body)
        if self.turn() and self.won():
            self.state["phase"] = {"type": "finished", "turn": self.turn()}
            self.log.append({"type": "game_finished", "winner": self.active(), "results": self.results()})

    def results(self):
        """O-VIEW-7."""
        return [{"seat": s, "victory_point_cards": self.victory_cards(s), "points": self.points(s)} for s in range(self.seats)]

    def heard_by(self, who):
        """The log as a seat hears it, or a spectator (None): O-VIEW-5, O-VIEW-6 and O-MVIEW-2."""
        heard = []
        for event in self.log:
            if event["type"] == "theft_seen" and who not in (event["thief"], event["victim"]):
                event = {"type": "theft_hidden", "thief": event["thief"], "victim": event["victim"]}
            elif event["type"] == "development_bought_seen" and who != event["seat"]:
                event = {"type": "development_bought_hidden", "seat": event["seat"]}
            heard.append(event)
        return heard

    def won(self):
        """R-WIN-2 and R-MWIN-3."""
        return self.points(self.active()) >= self.points_to_win()

    def gain(self, seat, what, sign=1):
        """Cards from the supply, or back to it."""
        player, supply = self.state["players"][seat], self.state["supply"]
        player["resources"] = cards({c: player["resources"].get(c, 0) + sign * what.get(c, 0) for c in CARDS})
        self.state["supply"] = cards({c: supply.get(c, 0) - sign * what.get(c, 0) for c in CARDS})

    def pay(self, seat, price):
        self.gain(seat, price, -1)

    def hand_over(self, giver, taker, what):
        for seat, sign in ((giver, -1), (taker, 1)):
            hand = self.hand(seat)
            self.state["players"][seat]["resources"] = cards({c: hand.get(c, 0) + sign * what.get(c, 0) for c in CARDS})

    def take(self, seat, wanted):
        """R-EDICT-6: what there is of it."""
        got = {card: min(n, self.state["supply"].get(card, 0)) for card, n in wanted.items()}
        if sum(got.values()):
            self.gain(seat, got)
            self.log.append(tell("cards_taken", seat=seat, cards=cards(got)))

    def to_main(self, turn, dice):
        self.state["phase"] = {"type": "main", "turn": turn, "dice": dice, "trade": closed()}

    def back_to(self, turn, resume):
        """The return phase of rules.md section 14."""
        if resume["type"] == "main":
            self.to_main(turn, resume["dice"])
        else:
            self.state["phase"] = {"type": "roll", "turn": turn}

    def resume(self):
        phase = self.state["phase"]
        return {"type": "main", "dice": phase["dice"]} if phase["type"] == "main" else {"type": "roll"}

    def award(self):
        """R-LONG-5."""
        lengths = [self.route(s) for s in range(self.seats)]
        best, before = max(lengths), self.state["longest_road"]
        ahead = [s for s, n in enumerate(lengths) if n == best]
        if best < 5:
            holder = None
        elif before in ahead:
            holder = before
        else:
            holder = ahead[0] if len(ahead) == 1 else None
        self.give_award("longest_road", holder)

    def give_award(self, award, holder):
        before = self.state[award]
        if holder != before:
            self.state[award] = holder
            self.log.append({"type": "award_changed", "award": award, "previous": before, "holder": holder})

    # The setup

    def do_roll_first(self, seat, _move):
        dice = [self.chance.draw(6) + 1, self.chance.draw(6) + 1]
        rolls = self.state["phase"]["round"]
        next(one for one in rolls if one["seat"] == seat)["dice"] = dice
        self.log.append({"type": "first_player_rolled", "seat": seat, "dice": dice})
        if any(one["dice"] is None for one in rolls):
            return
        best = max(sum(one["dice"]) for one in rolls)
        ahead = [one["seat"] for one in rolls if sum(one["dice"]) == best]
        if len(ahead) > 1:
            self.log.append({"type": "first_player_tied", "seats": ahead})
            self.state["phase"] = {"type": "first_player", "round": [{"seat": s, "dice": None} for s in ahead]}
        else:
            self.log.append({"type": "first_player_chosen", "seat": ahead[0]})
            self.state["phase"] = {"type": "setup_settlement", "first": ahead[0], "round": 1, "active": ahead[0]}

    def do_place_settlement(self, seat, move):
        phase, corner = self.state["phase"], move["corner"]
        self.state["buildings"][corner] = {"seat": seat, "piece": "settlement"}
        self.log.append({"type": "settlement_built", "seat": seat, "corner": corner, "source": "setup"})
        if phase["round"] == 2:
            got = sum((self.yields_one(h) for h in self.map.hexes_at[corner]), collections.Counter())
            self.gain(seat, got)
            self.log.append({"type": "starting_resources", "seat": seat, "cards": cards(got)})
        self.state["phase"] = {"type": "setup_road", "first": phase["first"], "round": phase["round"], "active": seat, "settlement": corner}

    def yields_one(self, hex_):
        """R-SET-6."""
        terrain = self.state["board"]["hexes"][hex_].get("terrain")
        return collections.Counter([YIELD[terrain]] if terrain else [])

    def do_place_road(self, seat, move):
        phase = self.state["phase"]
        free = phase["type"] == "road_building"
        self.state["roads"][move["edge"]] = seat
        self.log.append({"type": "road_built", "seat": seat, "edge": move["edge"], "source": "road_building" if free else "setup"})
        self.award()
        if free:
            if phase["remaining"] == 2 and self.road_sites(seat):
                phase["remaining"] = 1
            else:
                self.back_to(phase["turn"], phase["resume"])
            return
        there = self.clockwise(phase["first"])
        order = [(1, s) for s in there] + [(2, s) for s in reversed(there)]
        at = order.index((phase["round"], seat)) + 1
        if at < len(order):
            self.state["phase"] = {"type": "setup_settlement", "first": phase["first"], "round": order[at][0], "active": order[at][1]}
        else:
            self.start_turn(1, phase["first"], phase["first"])

    # Turns

    def start_turn(self, number, first, active, dice=None):
        """R-MUR-6: what lasts for a turn ends here. With `dice` it is the second part of a paired turn (O-BIG-2)."""
        turn = {"number": number, "first": first, "active": active, "development_played": False, "bought": none_of(DEVELOPMENT)}
        self.part["turn"] = new_turn_part()
        if dice:
            self.to_main(turn, dice)
        else:
            self.state["phase"] = {"type": "roll", "turn": turn}
        self.log.append({"type": "turn_started", "seat": active, "number": number})
        if number > 1 and active == first and not dice:  # R-RAID-2: not when the first player is the partner of somebody
            for _ in range(1 if self.seats < 5 else DAYS_LARGE):
                self.day()  # the check of R-WIN-5 comes after both, in `play`

    def do_end_turn(self, _seat, _move):
        turn, number = self.turn(), self.turn()["number"] + 1
        for card, n in turn["bought"].items():
            self.state["players"][turn["active"]]["development"][card] += n
        if self.seats < 5:
            return self.start_turn(number, turn["first"], (turn["first"] + number - 1) % self.seats)
        k = (number - 1) // 2  # O-BIG-1
        if number % 2 == 0:
            return self.start_turn(number, turn["first"], (turn["first"] + k + 3) % self.seats, self.state["phase"]["dice"])
        return self.start_turn(number, turn["first"], (turn["first"] + k) % self.seats)

    # The raid

    def day(self):
        """One step of R-RAID-2, and R-RAID-3."""
        raid = self.part["raid"]
        if raid["campaign"] > CAMPAIGNS:
            return
        raid["day"] += 1
        self.log.append(tell("raid_moved", origin=raid["day"] - 1, day=raid["day"]))
        if raid["day"] == 6:
            if raid["target"] is not None:
                self.attack(raid["target"])
            self.next_campaign()

    def attack(self, city):
        """R-RAID-4 to R-RAID-7, and O-MMOVE-2."""
        owner, strength, defence = self.owner(city), self.strength(), self.defence()
        held = defence >= strength
        self.log.append(tell("raid_attacked", seat=owner, corner=city, strength=strength, defence=defence, held=held))
        self.part["raid"]["attacks"] += 1
        ground = [one for one in self.part["banners"] if one["hex"] in self.map.hexes_at[city]]
        if held:
            helpers = [s for s in self.clockwise(owner) if s != owner]
            hero = owner if self.alone(city) >= strength else max(helpers, key=lambda s: self.ranks(s, city))  # the first of equals
            self.part["laurels"][hero] += 1
            self.log.append(tell("laurel_won", seat=hero))
            for one in ground:
                if one["rank"] < 3:
                    one["rank"] += 1
                    self.log.append(tell("banner_rose", seat=one["seat"], hex=one["hex"], rank=one["rank"]))
            return
        self.part["ruins"] = sorted([*self.part["ruins"], city])
        self.part["walls"] = [c for c in self.part["walls"] if c != city]
        self.log.append(tell("city_ruined", seat=owner, corner=city))
        for one in ground:
            self.part["banners"].remove(one)
            self.log.append(tell("banner_lost", seat=one["seat"], hex=one["hex"]))

    def next_campaign(self):
        """R-RAID-8 and R-EDICT-4."""
        raid = self.part["raid"]
        for kind in QUARTERS:
            self.put_away(kind)
            self.open_edict(kind)
        number = raid["campaign"] + 1
        if number > CAMPAIGNS:
            self.part["raid"] = new_campaign(number, raid["attacks"], None)
            self.log.append(tell("raid_ended", points_to_win=self.points_to_win()))
        else:
            target = self.name_target(raid["target"])
            self.part["raid"] = new_campaign(number, raid["attacks"], target)
            self.log.append(tell("campaign_started", campaign=number, target=target))

    def name_target(self, before):
        """R-RAID-8: `before` is the city that it has just attacked, or None."""
        cities = [c for s in range(self.seats) for c in self.standing(s)]
        cities = [c for c in cities if c != before] or cities
        return min(cities, key=lambda c: (-self.splendour(c), -self.public_points(self.owner(c)), c), default=None)

    # The board of edicts

    def put_away(self, kind):
        self.part["proclaimed"][self.part["board"][kind]] += 1

    def open_edict(self, kind):
        """R-EDICT-3 and O-MRAND-3. The one that lay there is already among the proclaimed."""
        proclaimed = self.part["proclaimed"]
        if all(proclaimed[card] == COPIES for card in EDICTS[kind]):
            for card in EDICTS[kind]:
                proclaimed[card] = 0
        left = [card for card in EDICTS[kind] for _ in range(COPIES - proclaimed[card])]
        self.part["board"][kind] = left[self.chance.draw(len(left))]
        self.log.append(tell("edict_opened", card=self.part["board"][kind]))

    # The roll

    def do_roll_dice(self, seat, _move):
        turn, dice = self.turn(), [self.chance.draw(6) + 1, self.chance.draw(6) + 1]
        self.log.append({"type": "dice_rolled", "seat": seat, "dice": dice})
        if sum(dice) != 7:
            return self.produce(turn, dice)
        self.day()  # R-WIN-3: if that wins, `play` drops what the 7 asks for
        return self.after_discards(turn, dice, [s for s in range(self.seats) if self.count(s) > 7])

    def produce(self, turn, dice):
        """Section 8 of rules.md."""
        hexes = [h for h, one in enumerate(self.state["board"]["hexes"]) if one.get("number") == sum(dice) and h != self.state["robber"]]
        due = [sum((self.yields(seat, h) for h in hexes), collections.Counter()) for seat in range(self.seats)]
        shortages = []
        for card in RESOURCES:
            left, asking = self.state["supply"][card], [s for s in range(self.seats) if due[s][card]]
            if sum(due[s][card] for s in asking) > left:
                alone = len(asking) == 1
                shortages.append({"resource": card, "supply": left, "receiver": asking[0] if alone else None})
                for s in asking:
                    due[s][card] = left if alone else 0
        for seat in range(self.seats):
            self.gain(seat, due[seat])
        gains = [{"seat": s, "cards": cards(due[s])} for s in range(self.seats) if sum(due[s].values())]
        self.log.append({"type": "resources_produced", "hexes": hexes, "gains": gains, "shortages": shortages})
        self.to_main(turn, dice)

    def after_discards(self, turn, dice, pending):
        if pending:
            self.state["phase"] = {"type": "discard", "turn": turn, "dice": dice, "pending": pending}
        else:
            self.to_robber(turn, "seven", {"type": "main", "dice": dice})

    def to_robber(self, turn, cause, resume):
        self.state["phase"] = {"type": "move_robber", "turn": turn, "cause": cause, "resume": resume}

    def do_discard(self, seat, move):
        phase = self.state["phase"]
        self.pay(seat, move["cards"])
        self.log.append({"type": "cards_discarded", "seat": seat, "cards": move["cards"]})
        self.after_discards(phase["turn"], phase["dice"], [s for s in phase["pending"] if s != seat])

    def do_move_robber(self, seat, move):
        turn, resume = self.turn(), self.state["phase"]["resume"]
        self.log.append({"type": "robber_moved", "seat": seat, "origin": self.state["robber"], "hex": move["hex"]})
        self.state["robber"] = move["hex"]
        targets = self.targets(seat, move["hex"])
        if len(targets) > 1:
            self.state["phase"] = {"type": "steal", "turn": turn, "resume": resume}
            return
        for victim in targets:
            self.rob(seat, victim)
        self.back_to(turn, resume)

    def do_steal(self, seat, move):
        turn, resume = self.turn(), self.state["phase"]["resume"]
        self.rob(seat, move["seat"])
        self.back_to(turn, resume)

    def rob(self, thief, victim):
        """R-ROB-7 and O-MRAND-4."""
        hidden = [card for card in CARDS for _ in range(self.hand(victim).get(card, 0))]
        if not hidden:
            self.log.append({"type": "theft_empty", "thief": thief, "victim": victim})
            return
        card = hidden[self.chance.draw(len(hidden))]
        self.hand_over(victim, thief, {card: 1})
        self.log.append({"type": "theft_seen", "thief": thief, "victim": victim, "resource": card})

    # Development cards: section 12 of rules.md

    def spend_card(self, seat, card):
        player, turn = self.state["players"][seat], self.turn()
        player["development"][card] -= 1
        player["played"][card] += 1
        turn["development_played"] = True
        self.log.append({"type": "development_played", "seat": seat, "card": card})

    def do_buy_development(self, seat, _move):
        self.pay(seat, self.price(seat, "development"))
        card = self.state["deck"].pop(0)
        self.turn()["bought"][card] += 1
        self.log.append({"type": "development_bought_seen", "seat": seat, "card": card})

    def do_play_knight(self, seat, _move):
        """R-DEV-7 and R-ARMY-1 to R-ARMY-3."""
        self.spend_card(seat, "knight")
        knights = [player["played"]["knight"] for player in self.state["players"]]
        holder = self.state["largest_army"]
        if knights[seat] >= 3 and (holder is None or knights[seat] > knights[holder]):
            self.give_award("largest_army", seat)
        self.to_robber(self.turn(), "knight", self.resume())

    def do_play_road_building(self, seat, _move):
        """R-DEV-8 and R-DEV-9."""
        self.spend_card(seat, "road_building")
        if self.road_sites(seat):
            self.state["phase"] = {"type": "road_building", "turn": self.turn(), "remaining": 2, "resume": self.resume()}

    def do_play_year_of_plenty(self, seat, move):
        self.spend_card(seat, "year_of_plenty")
        self.gain(seat, move["cards"])
        self.log.append({"type": "year_of_plenty_taken", "seat": seat, "cards": move["cards"]})

    def do_play_monopoly(self, seat, move):
        """R-DEV-12."""
        self.spend_card(seat, "monopoly")
        card, losses = move["resource"], []
        for other in range(self.seats):
            if other != seat and (count := self.hand(other)[card]):
                self.hand_over(other, seat, {card: count})
                losses.append({"seat": other, "count": count})
        self.log.append({"type": "monopoly_taken", "seat": seat, "resource": card, "losses": losses})

    # Building and trades of the base game

    def do_build_road(self, seat, move):
        self.pay(seat, self.price(seat, "road"))
        self.state["roads"][move["edge"]] = seat
        self.log.append({"type": "road_built", "seat": seat, "edge": move["edge"], "source": "purchase"})
        self.award()

    def do_build_settlement(self, seat, move):
        self.pay(seat, self.price(seat, "settlement"))
        self.state["buildings"][move["corner"]] = {"seat": seat, "piece": "settlement"}
        self.log.append({"type": "settlement_built", "seat": seat, "corner": move["corner"], "source": "purchase"})
        self.award()

    def do_build_city(self, seat, move):
        self.pay(seat, self.price(seat, "city"))
        self.state["buildings"][move["corner"]] = {"seat": seat, "piece": "city"}
        self.log.append({"type": "city_built", "seat": seat, "corner": move["corner"]})

    def do_trade_supply(self, seat, move):
        """O-MOVE-6 and R-CARD-5."""
        self.pay(seat, {move["give"]: move["rate"]})
        count = min(2 if self.part["turn"]["market_day"] else 1, self.state["supply"][move["get"]])
        self.gain(seat, {move["get"]: count})
        self.part["turn"]["market_day"] = False
        event = {"type": "supply_traded", "seat": seat, "give": move["give"], "rate": move["rate"], "get": move["get"]}
        self.log.append(event | ({"count": 2} if count == 2 else {}))

    def do_offer_trade(self, seat, move):
        give, get = move["give"], move["get"]
        both = sum(give.values()) and sum(get.values())
        self.state["phase"]["trade"]["offer"] = {"type": "offer", "give": give, "get": get, "answers": []} if both else {"type": "request", "give": give, "get": get}
        self.log.append({"type": "offer_made", "seat": seat, "give": give, "get": get})

    def do_cancel_offer(self, seat, _move):
        self.state["phase"]["trade"]["offer"] = None
        self.log.append({"type": "offer_cancelled", "seat": seat})

    def answer(self, seat, accepted):
        offer = self.state["phase"]["trade"]["offer"]
        others = [one for one in offer["answers"] if one["seat"] != seat]
        offer["answers"] = sorted([*others, {"seat": seat, "accepted": accepted}], key=lambda one: one["seat"])
        self.log.append({"type": "offer_accepted" if accepted else "offer_declined", "seat": seat})

    def do_accept_trade(self, seat, _move):
        trade = self.state["phase"]["trade"]
        trade["proposals"] = [one for one in trade["proposals"] if one["seat"] != seat]
        self.answer(seat, True)

    def do_decline_trade(self, seat, _move):
        self.answer(seat, False)

    def do_propose_trade(self, seat, move):
        trade = self.state["phase"]["trade"]
        others = [one for one in trade["proposals"] if one["seat"] != seat]
        trade["proposals"] = sorted([*others, {"seat": seat, "give": move["give"], "get": move["get"]}], key=lambda one: one["seat"])
        if trade["offer"] and "answers" in trade["offer"]:
            trade["offer"]["answers"] = [one for one in trade["offer"]["answers"] if one != {"seat": seat, "accepted": True}]
        self.log.append({"type": "proposal_made", "seat": seat, "give": move["give"], "get": move["get"]})

    def do_withdraw_proposal(self, seat, _move):
        trade = self.state["phase"]["trade"]
        trade["proposals"] = [one for one in trade["proposals"] if one["seat"] != seat]
        self.log.append({"type": "proposal_withdrawn", "seat": seat})

    def do_confirm_trade(self, seat, move):
        self.hand_over(seat, move["seat"], move["give"])
        self.hand_over(move["seat"], seat, move["get"])
        self.log.append({"type": "trade_completed", "seat": seat, "partner": move["seat"], "give": move["give"], "get": move["get"]})

    # Cities

    def do_make(self, seat, move):
        """R-SHOP-1."""
        corner, good = move["corner"], move["good"]
        self.pay(seat, self.price_to_make(corner, good))
        self.gain(seat, {good: 1})
        self.part["turn"]["worked"] = sorted([*self.part["turn"]["worked"], corner])
        self.log.append(tell("good_made", seat=seat, corner=corner, good=good))

    def do_open_quarter(self, seat, move):
        """R-QUART-2 and R-CARD-2."""
        corner, kind = move["corner"], move["quarter"]
        self.pay(seat, self.price_of_quarter(corner, kind))
        self.part["turn"]["masons"] = False
        self.part["quarters"][kind] = sorted([*self.part["quarters"][kind], corner])
        self.log.append(tell("quarter_opened", seat=seat, corner=corner, quarter=kind))

    def do_build_landmark(self, seat, move):
        corner, kind = move["corner"], move["quarter"]
        self.pay(seat, self.price(seat, "landmark"))
        self.part["landmarks"][kind] = corner
        self.log.append(tell("landmark_built", seat=seat, corner=corner, quarter=kind))

    def do_build_wall(self, seat, move):
        self.pay(seat, self.price(seat, "wall"))
        self.part["walls"] = sorted([*self.part["walls"], move["corner"]])
        self.log.append(tell("wall_built", seat=seat, corner=move["corner"]))

    def do_repair(self, seat, move):
        self.pay(seat, self.price(seat, "repair"))
        self.part["ruins"].remove(move["corner"])
        self.log.append(tell("city_repaired", seat=seat, corner=move["corner"]))

    # Banners

    def put(self, hex_, seat, rank):
        self.part["banners"] = sorted([*self.part["banners"], {"hex": hex_, "seat": seat, "rank": rank}], key=lambda one: (one["hex"], one["seat"]))

    def enlist(self, seat, hex_):
        rank = self.first_rank(seat, hex_)
        self.put(hex_, seat, rank)
        self.log.append(tell("banner_recruited", seat=seat, hex=hex_, rank=rank))

    def do_recruit(self, seat, move):
        self.pay(seat, self.price(seat, "recruit"))
        self.enlist(seat, move["hex"])

    def do_march(self, seat, move):
        """R-BAN-3 and R-CARD-9."""
        self.pay(seat, self.price(seat, "march"))
        self.part["turn"]["free_marches"] = max(self.part["turn"]["free_marches"] - 1, 0)
        one = self.own_banner(seat, move["origin"])
        self.part["banners"].remove(one)
        self.put(move["to"], seat, one["rank"])
        self.log.append(tell("banner_marched", seat=seat, origin=move["origin"], to=move["to"]))

    # Edicts

    def do_proclaim(self, seat, move):
        """R-EDICT-2 and R-EDICT-3."""
        edict = move["edict"]
        kind = KIND_OF[edict["type"]]
        self.pay(seat, self.price_of_edict(seat, edict["type"]))
        self.part["turn"]["proclaimed"] = True
        self.log.append(tell("edict_proclaimed", seat=seat, edict=edict))
        getattr(self, "edict_" + edict["type"])(seat, edict)
        self.put_away(kind)
        self.open_edict(kind)

    def edict_road_crew(self, _seat, _edict):
        self.part["turn"]["road_crew"] = True

    def edict_masons(self, _seat, _edict):
        self.part["turn"]["masons"] = True

    def edict_good_seam(self, seat, edict):
        self.take(seat, self.yields(seat, edict["hex"]))

    def edict_full_kilns(self, _seat, _edict):
        self.part["turn"]["worked"] = []

    def edict_market_day(self, _seat, _edict):
        self.part["turn"]["market_day"] = True

    def edict_toll(self, seat, _edict):
        for victim in self.tolls(seat):
            self.rob(seat, victim)

    def edict_town_feast(self, seat, edict):
        self.take(seat, collections.Counter(edict["cards"]))
        for other in self.clockwise(seat)[1:]:
            if self.standing(other):
                self.take(other, {"ale": 1})

    def edict_caravan(self, seat, _edict):
        self.take(seat, self.caravan(seat))

    def edict_alarm_bell(self, _seat, _edict):
        self.part["turn"]["free_marches"] = 3

    def edict_levy(self, seat, edict):
        self.enlist(seat, edict["hex"])

    def edict_ambush(self, _seat, _edict):
        self.part["raid"]["ambushed"] = True

    def edict_scouts(self, _seat, edict):
        raid = self.part["raid"]
        origin = raid["day"]
        raid["day"] = max(origin - edict["days"], 0) if edict["way"] == "back" else min(origin + edict["days"], 5)
        raid["scouted"] = True
        self.log.append(tell("raid_moved", origin=origin, day=raid["day"]))
