"""A second implementation of the rules of Murallas y Estandartes, on states in the JSON shape of the contract.

Written from contracts/murallas.md, rules.md and engine.md. It asks nothing of the engine: not a table, not a number.
After a rule change, change it from the contract, not from the engine. `check` says whether a move is legal and which
error it gets, `play` carries it out and leaves in `log` what happened, as somebody who sees everything is told.
"""

import collections
import functools

from table import ACTIONS, BRANCH_OF, BRANCHES, CARDS, DECKS, DEVELOPMENT, FACES, GOOD_OF, GOODS, RESOURCES, SECOND, YIELD, Bytes, Map, cards, lay_board, none_of

ANSWERS = ("accept_trade", "decline_trade", "propose_trade", "withdraw_proposal")
TALKS = (*ANSWERS, "offer_trade", "cancel_offer", "confirm_trade")
SPENDS = (*TALKS, "build_road", "build_settlement", "build_city", "buy_development", "trade_supply")
DEVELOPMENT_MOVES = ("play_knight", "play_road_building", "play_year_of_plenty", "play_monopoly")
EARLY = ("roll", "discard", "move_robber", "steal", "sack", "retreat")  # engine.md says it of the last two only for the moves of Murallas
BASE_PHASE = {
    "roll_first": ["first_player"], "place_settlement": ["setup_settlement"], "place_road": ["setup_road"], "roll_dice": ["roll"],
    "discard": ["discard"], "move_robber": ["move_robber"], "steal": ["steal"], "end_turn": ["main"],
} | dict.fromkeys(DEVELOPMENT_MOVES, ["roll", "main"]) | dict.fromkeys(SPENDS, ["main"])  # fmt: skip
OUR_MOVES = ("improve", "build_wall", "repair", "recruit", "promote", "rally", "march", "chase_robber", "yield_city", "retreat", "play_action", "sell_action")
POINTS_TO_WIN = 14
HAND_OF_ACTIONS = 4
LEVEL_COST = {1: 1, 2: 2, 3: 3, 4: 5}

the_map = functools.cache(Map)


class No(Exception):
    """A move that is not legal: the code and the rule of contracts/engine.md."""


def need(holds, code, rule):
    if not holds:
        raise No(code, rule)


def new_turn_part():
    return {"actions_played": 0, "free_rally_used": False, "road_crew": False, "market_day": False}


def closed():
    return {"offer": None, "proposals": []}


def tell(type_, **facts):
    return {"type": "expansion", "event": {"type": "murallas", "event": {"type": type_, **facts}}}


def whisper(type_, **facts):
    return {"type": "expansion_secret", "event": {"type": "murallas", "event": {"type": type_, **facts}}}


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
        seats = len(config["colours"])
        board = lay_board(the_map(seats), seats, Bytes(entropy))
        good_cards = 14 if seats < 5 else 20
        nobody = {"resources": cards(), "development": none_of(DEVELOPMENT), "played": none_of(k for k in DEVELOPMENT if k != "victory_point")}
        return cls({
            "rules_version": 1, "config": config, "board": board, "robber": board["hexes"].index({"type": "desert"}),
            "buildings": [None] * len(the_map(seats).hexes_at), "roads": [None] * len(the_map(seats).ends),
            "players": [{key: dict(one) for key, one in nobody.items()} for _ in range(seats)],
            "supply": cards(dict.fromkeys(RESOURCES, 19 if seats < 5 else 24) | dict.fromkeys(GOODS, good_cards)),
            "deck": [], "longest_road": None, "largest_army": None,
            "phase": {"type": "first_player", "round": [{"seat": s, "dice": None} for s in range(seats)]},
            "expansion": {
                "type": "murallas",
                "levels": [none_of(BRANCHES) for _ in range(seats)], "landmarks": dict.fromkeys(BRANCHES), "walls": [], "ruins": [], "banners": [],
                "raid": {"day": 0, "attacks": 0}, "laurels": [0] * seats,
                "deck": {card: n for deck in DECKS.values() for card, n in deck.items()}, "played": none_of(ACTIONS),
                "hands": [none_of(ACTIONS) for _ in range(seats)], "safe": [], "turn": new_turn_part(),
            },
        })  # fmt: skip

    # ---- Looking at the state

    @property
    def part(self):
        return self.state["expansion"]

    def phase(self):
        """The name of the phase, with those of the expansion by their own."""
        phase = self.state["phase"]
        return phase["phase"]["phase"]["type"] if phase["type"] == "expansion" else phase["type"]

    def turn(self):
        return self.state["phase"].get("turn")

    def active(self):
        return (self.turn() or {}).get("active")

    def ours(self):
        """What the phase `sack` or `retreat` holds."""
        return self.state["phase"]["phase"]["phase"]

    def second_part(self):
        return self.seats > 4 and self.turn()["number"] % 2 == 0

    def acts(self):
        """The seats that the game waits for, ascending."""
        phase, name = self.state["phase"], self.phase()
        if name == "first_player":
            return [one["seat"] for one in phase["round"] if one["dice"] is None]
        if name == "discard":
            return phase["pending"]
        if name == "sack":
            return self.ours()["pending"]
        if name == "retreat":
            return [self.ours()["seat"]]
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

    def standing(self, seat):
        return [c for c in self.pieces(seat, "city") if c not in self.part["ruins"]]

    def walls(self, seat):
        return [c for c in self.standing(seat) if c in self.part["walls"]]

    def banners(self, seat):
        return [one for one in self.part["banners"] if one["seat"] == seat]

    def banner(self, corner):
        return next((one for one in self.part["banners"] if one["corner"] == corner), None)

    def own_banner(self, seat, corner):
        return next((one for one in self.banners(seat) if one["corner"] == corner), None)

    def able(self, seat, branch):
        """R-BRANCH-3."""
        return self.part["levels"][seat][branch] >= 2

    def takes_corner(self, corner):
        """Whether a building or a banner is on it."""
        return self.state["buildings"][corner] is not None or self.banner(corner) is not None

    def hostile(self, seat, corner):
        """R-BLD-4 and R-BAN-9: a corner that this player does not pass."""
        there = self.state["buildings"][corner] or self.banner(corner)
        return there is not None and there["seat"] != seat

    def own_roads(self, seat, corner, gone=None):
        return [e for e in self.map.edges_at[corner] if self.state["roads"][e] == seat and e != gone]

    def joins(self, seat, edge, gone=None):
        """R-BLD-4, with one road already taken away."""
        for corner in self.map.ends[edge]:
            building = self.state["buildings"][corner]
            if building and building["seat"] == seat or not self.hostile(seat, corner) and self.own_roads(seat, corner, gone):
                return True
        return False

    def reach(self, seat, start):
        """R-BAN-5: the corners at the end of a way along own roads, whatever stands on them."""
        found, waiting = {start}, [start]
        while waiting:
            corner = waiting.pop()
            for edge in self.own_roads(seat, corner):
                other = sum(self.map.ends[edge]) - corner
                if other not in found:
                    found.add(other)
                    if not self.hostile(seat, other):
                        waiting.append(other)
        return found - {start}

    def retreats(self, seat, origin):
        """R-BAN-7."""
        return sorted(c for c in self.reach(seat, origin) if not self.takes_corner(c))

    def route(self, seat):
        own = frozenset(e for e, one in enumerate(self.state["roads"]) if one == seat)
        return longest_trail(self.seats, own, frozenset(c for e in own for c in self.map.ends[e] if self.hostile(seat, c)))

    def points(self, seat):
        """R-MWIN-1."""
        total = len(self.pieces(seat, "settlement")) + 2 * len(self.standing(seat)) + len([c for c in self.pieces(seat, "city") if c in self.part["ruins"]])
        total += sum(2 for one in self.part["landmarks"].values() if one and one["seat"] == seat and one["corner"] not in self.part["ruins"])
        return total + self.part["laurels"][seat] + 2 * (self.state["longest_road"] == seat)

    def rates(self, seat, card):
        """R-TRADE-8 to R-TRADE-11, R-GOOD-4, R-BRANCH-3 and R-BRANCH-4."""
        rates = {4}
        for port in self.state["board"]["ports"]:
            a, b = (self.state["buildings"][c] for c in self.map.ends[port["edge"]])
            if a and a["seat"] == seat or b and b["seat"] == seat:
                if port["type"] == "any":
                    rates.add(3)
                elif port["resource"] == card:
                    rates.add(2)
        if self.able(seat, "fair"):
            rates |= {max(rate - 1, 2) for rate in rates}
        return sorted(rates)

    def strength(self):
        """R-RAID-2."""
        return sum(len(self.standing(s)) for s in range(self.seats)) + min(self.part["raid"]["attacks"], 3)

    def share(self, seat):
        """R-RAID-3."""
        return sum(one["rank"] for one in self.banners(seat) if one["ready"]) + len(self.walls(seat))

    def hand_limit(self, seat):
        """R-WALL-3."""
        return 7 + 2 * len(self.walls(seat))

    def price(self, seat, what):
        """R-BLD-1 and sections 6 to 8, with Andamios and `road_crew`."""
        less = 1 if self.able(seat, "works") else 0
        return {
            "road": {"wood": 1} if self.part["turn"]["road_crew"] else {"wood": 1, "brick": 1},
            "settlement": {"wood": 1, "brick": 1, "wool": 1, "wheat": 1},
            "city": {"wheat": 2, "ore": 3 - less},
            "wall": {"wood": 1, "brick": 1, "ore": 1 - less},
            "repair": {"brick": 1, "wheat": 1, "ore": 1 - less},
            "recruit": {"wood": 1, "wool": 1},
            "promote": {"wool": 1, "ore": 1},
            "rally": {} if self.able(seat, "watch") and not self.part["turn"]["free_rally_used"] else {"wheat": 1},
        }[what]

    def takes_landmark(self, seat, branch):
        """R-MARK-1 and R-MARK-2, for the next level."""
        level, held = self.part["levels"][seat][branch] + 1, self.part["landmarks"][branch]
        if held is None:
            return level >= 3
        return held["seat"] != seat and level > self.part["levels"][held["seat"]][branch]

    def sites(self, seat):
        """R-MARK-3."""
        marked = [one["corner"] for one in self.part["landmarks"].values() if one]
        return [c for c in self.standing(seat) if c not in marked]

    def held(self, seat, branch=None):
        return sum(n for card, n in self.part["hands"][seat].items() if branch in (None, BRANCH_OF[card]))

    def yields_at(self, corner, hex_):
        """R-PROD-3, R-GOOD-1 and R-RUIN-1: what a building on this corner gets from the hex."""
        terrain = self.state["board"]["hexes"][hex_]["terrain"]
        if self.state["buildings"][corner]["piece"] == "settlement" or corner in self.part["ruins"]:
            return collections.Counter({YIELD[terrain]: 1})
        if terrain in SECOND:
            return collections.Counter({YIELD[terrain]: 1, SECOND[terrain]: 1})
        return collections.Counter({YIELD[terrain]: 2})

    def seam(self, seat, hex_):
        """R-CARD-3: what the buildings of a player there yield."""
        due = collections.Counter()
        for corner in self.map.corners[hex_]:
            if (self.state["buildings"][corner] or {}).get("seat") == seat:
                due += self.yields_at(corner, hex_)
        return due

    def caravan(self, seat):
        """R-CARD-10."""
        hexes = {h for c in self.standing(seat) for h in self.map.hexes_at[c]}
        return {YIELD[one["terrain"]]: 1 for one in (self.state["board"]["hexes"][h] for h in hexes) if one["type"] == "land"}

    def tolls(self, seat):
        """R-CARD-7: who pays, clockwise."""
        return [s for s in self.clockwise(seat)[1:] if self.count(s) > self.count(seat) and s not in self.part["safe"]]

    def targets(self, thief, hex_):
        """R-ROB-3 and R-CARD-16."""
        there = {one["seat"] for one in (self.state["buildings"][c] for c in self.map.corners[hex_]) if one}
        return sorted(there - {thief} - set(self.part["safe"]))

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
            body = move["move"]["move"]
            if body["type"] == "play_action" and body["action"]["type"] == "forced_barter":  # the schema gives it no such shape, so it comes before the phase
                need(body["action"]["get"] != body["action"]["give"], "malformed_move", "O-MOVE-1")
            return self.check_ours(seat, body, phase)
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
            raise No("card_not_playable", "O-MOVE-1")  # R-MUR-2: nobody has any
        if kind == "buy_development":
            raise No("nothing_left", "R-DEV-1")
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

    def check_place_road(self, _seat, move):
        self.place(move["edge"], self.state["roads"])
        touches = self.state["phase"]["settlement"] in self.map.ends[move["edge"]]
        need(self.state["roads"][move["edge"]] is None and touches, "illegal_target", "R-SET-4")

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

    def check_steal(self, seat, move):
        need(move["seat"] in self.targets(seat, self.state["robber"]), "illegal_target", "R-ROB-4")

    def check_build_road(self, seat, move):
        self.place(move["edge"], self.state["roads"])
        need(self.state["roads"].count(seat) < 15, "nothing_left", "R-BLD-2")
        need(self.state["roads"][move["edge"]] is None, "illegal_target", "R-BLD-3")
        need(self.joins(seat, move["edge"]), "illegal_target", "R-BLD-4")
        need(self.pays(seat, self.price(seat, "road")), "not_enough_cards", "R-BLD-1")

    def check_build_settlement(self, seat, move):
        corner = move["corner"]
        self.place(corner, self.state["buildings"])
        need(len(self.pieces(seat, "settlement")) < 5, "nothing_left", "R-BLD-2")
        need(not self.takes_corner(corner) and self.own_roads(seat, corner), "illegal_target", "R-BLD-5")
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
        """The table of engine.md for the moves of Murallas."""
        kind = move["type"]
        if kind == "yield_city":
            need(phase == "sack", "wrong_phase", "O-MOVE-1")
            need(seat in self.acts(), "seat_may_not_act", "R-RAID-8")
        elif kind == "retreat":
            need(phase == "retreat", "wrong_phase", "O-MOVE-1")
            need(seat in self.acts(), "seat_may_not_act", "R-BAN-7")
        else:
            need(phase == "main", "wrong_phase", "R-TURN-3" if phase in EARLY else "O-MOVE-1")
            need(seat == self.active(), "seat_may_not_act", "R-TURN-6")
        self.places_exist(move["action"] if kind == "play_action" else move)
        getattr(self, "check_" + kind)(seat, move)

    def places_exist(self, what):
        roads = what["type"] == "new_route"
        for key in ("corner", "site", "origin", "to"):
            if what.get(key) is not None:
                self.place(what[key], self.state["roads"] if roads else self.state["buildings"])
        if "hex" in what:
            self.place(what["hex"], self.state["board"]["hexes"])
        if what["type"] == "town_feast":
            need(GOODS.index(what["cards"][0]) <= GOODS.index(what["cards"][1]), "malformed_move", "O-MOVE-1")

    def check_improve(self, seat, move):
        branch, site = move["branch"], move["site"]
        level = self.part["levels"][seat][branch]
        need(level < 4, "nothing_left", "R-BRANCH-1")
        need(self.standing(seat), "illegal_target", "R-BRANCH-2")
        takes = self.takes_landmark(seat, branch)
        need(not takes or self.sites(seat), "illegal_target", "R-MARK-4")
        need(takes == (site is not None), "illegal_target", "O-MMOVE-2")
        need(site is None or site in self.sites(seat), "illegal_target", "R-MARK-3")
        need(self.pays(seat, {GOOD_OF[branch]: LEVEL_COST[level + 1]}), "not_enough_cards", "R-BRANCH-2")

    def check_build_wall(self, seat, move):
        need(move["corner"] in self.standing(seat) and move["corner"] not in self.part["walls"], "illegal_target", "R-WALL-1")
        need(self.pays(seat, self.price(seat, "wall")), "not_enough_cards", "R-WALL-1")

    def check_repair(self, seat, move):
        need(move["corner"] in self.pieces(seat, "city") and move["corner"] in self.part["ruins"], "illegal_target", "R-RUIN-3")
        need(self.pays(seat, self.price(seat, "repair")), "not_enough_cards", "R-RUIN-3")

    def can_recruit(self, seat, corner):
        need(not self.takes_corner(corner) and self.own_roads(seat, corner), "illegal_target", "R-BAN-1")

    def can_promote(self, seat, corner):
        need((self.own_banner(seat, corner) or {"rank": 3})["rank"] < 3, "illegal_target", "R-BAN-2")

    def check_recruit(self, seat, move):
        need(len(self.banners(seat)) < 4, "nothing_left", "R-MUR-4")
        self.can_recruit(seat, move["corner"])
        need(self.pays(seat, self.price(seat, "recruit")), "not_enough_cards", "R-BAN-1")

    def check_promote(self, seat, move):
        self.can_promote(seat, move["corner"])
        need(self.pays(seat, self.price(seat, "promote")), "not_enough_cards", "R-BAN-2")

    def check_rally(self, seat, move):
        need(not (self.own_banner(seat, move["corner"]) or {"ready": True})["ready"], "illegal_target", "R-BAN-3")
        need(self.pays(seat, self.price(seat, "rally")), "not_enough_cards", "R-BAN-3")

    def may_act(self, seat, corner):
        """R-BAN-4."""
        one = self.own_banner(seat, corner)
        need(one and one["ready"] and one["today"] == "idle", "illegal_target", "R-BAN-4")
        return one

    def check_march(self, seat, move):
        one, to = self.may_act(seat, move["origin"]), move["to"]
        need(self.state["buildings"][to] is None and to in self.reach(seat, move["origin"]), "illegal_target", "R-BAN-5")
        there = self.banner(to)
        need(there is None or there["seat"] != seat and there["rank"] < one["rank"], "illegal_target", "R-BAN-6")

    def check_chase_robber(self, seat, move):
        self.may_act(seat, move["corner"])
        need(move["corner"] in self.map.corners[self.state["robber"]], "illegal_target", "R-BAN-8")

    def check_yield_city(self, seat, move):
        need(move["corner"] in self.standing(seat), "illegal_target", "R-RAID-8")

    def check_retreat(self, seat, move):
        need(move["corner"] in self.retreats(seat, self.ours()["origin"]), "illegal_target", "R-BAN-7")

    def check_sell_action(self, seat, move):
        need(self.part["hands"][seat][move["card"]], "card_not_playable", "O-MOVE-1")
        need(self.state["supply"].get(GOOD_OF[BRANCH_OF[move["card"]]]), "supply_empty", "R-DECK-5")

    def check_play_action(self, seat, move):
        action = move["action"]
        card = action["type"]
        if card == "levy" and not self.own_banner(seat, action["corner"]):
            need(len(self.banners(seat)) < 4, "nothing_left", "R-MUR-4")
        need(self.part["hands"][seat][card], "card_not_playable", "O-MOVE-1")
        need(self.part["turn"]["actions_played"] < 2, "card_not_playable", "R-DECK-3")
        getattr(self, "target_" + card)(seat, action)

    def does(self, something):
        need(something, "illegal_target", "R-DECK-4")

    def has(self, wanted):
        return any(self.state["supply"].get(card) for card in wanted)

    def target_road_crew(self, seat, _action):
        self.does(not self.part["turn"]["road_crew"] and self.state["roads"].count(seat) < 15)

    def target_masons(self, seat, action):
        need(action["corner"] in self.pieces(seat, "city") and action["corner"] not in self.part["walls"], "illegal_target", "R-CARD-2")

    def target_good_seam(self, seat, action):
        hex_ = action["hex"]
        fits = self.state["board"]["hexes"][hex_]["type"] == "land" and hex_ != self.state["robber"]
        need(fits and self.seam(seat, hex_), "illegal_target", "R-CARD-3")
        self.does(self.has(self.seam(seat, hex_)))

    def loose(self, seat, edge):
        """R-CARD-4."""
        return self.state["roads"][edge] == seat and any(
            not self.own_roads(seat, c, gone=edge) and seat not in [(one or {}).get("seat") for one in (self.state["buildings"][c], self.banner(c))]
            for c in self.map.ends[edge]
        )

    def target_new_route(self, seat, action):
        origin, to = action["origin"], action["to"]
        need(self.loose(seat, origin) and to != origin, "illegal_target", "R-CARD-4")
        need(self.state["roads"][to] is None, "illegal_target", "R-BLD-3")
        need(self.joins(seat, to, gone=origin), "illegal_target", "R-BLD-4")

    def target_full_kilns(self, _seat, _action):
        self.does(self.has(["tile"]))

    def target_market_day(self, _seat, _action):
        self.does(not self.part["turn"]["market_day"])

    def target_toll(self, seat, _action):
        self.does(self.tolls(seat))

    def target_forced_barter(self, seat, action):
        other = action["seat"]
        need(other != seat and other < self.seats and self.count(other), "illegal_target", "R-CARD-8")
        need(other not in self.part["safe"], "illegal_target", "R-CARD-15")
        need(self.pays(seat, {action["give"]: 2}), "not_enough_cards", "R-CARD-8")

    def target_town_feast(self, _seat, action):
        self.does(self.has(action["cards"]))

    def target_caravan(self, seat, _action):
        self.does(self.has(self.caravan(seat)))

    def target_alarm_bell(self, seat, _action):
        self.does(any(one["today"] != "acted" and (not one["ready"] or one["today"] == "rallied") for one in self.banners(seat)))

    def target_levy(self, seat, action):
        (self.can_promote if self.own_banner(seat, action["corner"]) else self.can_recruit)(seat, action["corner"])

    def target_ambush(self, seat, action):
        there = self.banner(action["corner"])
        need(there and there["seat"] != seat, "illegal_target", "R-CARD-13")
        self.does(there["ready"] or there["rank"] > 1)

    def target_scouts(self, _seat, action):
        self.does(self.part["raid"]["day"] != (0 if action["direction"] == "back" else 5))

    def target_safe_conduct(self, seat, _action):
        self.does(seat not in self.part["safe"])

    # ---- What a move does

    def play(self, seat, move, entropy):
        """Plays a legal move."""
        self.log, self.chance = [], Bytes(entropy)
        ours = move["type"] == "expansion"
        body = move["move"]["move"] if ours else move
        if self.phase() == "main" and body["type"] not in (*ANSWERS, "offer_trade", "cancel_offer"):
            self.state["phase"]["trade"] = closed()  # O-TRADE-7
        getattr(self, "do_" + body["type"])(seat, body)
        if self.turn() and self.phase() != "retreat" and self.won():
            self.state["phase"] = {"type": "finished", "turn": self.turn()}
            results = [{"seat": s, "victory_point_cards": 0, "points": self.points(s)} for s in range(self.seats)]
            self.log.append({"type": "game_finished", "winner": self.active(), "results": results})

    def heard_by(self, who):
        """The log as a seat hears it, or a spectator (None): O-VIEW-5 and O-MVIEW-4."""
        heard = []
        for event in self.log:
            if event["type"] == "theft_seen" and who not in (event["thief"], event["victim"]):
                event = {"type": "theft_hidden", "thief": event["thief"], "victim": event["victim"]}
            elif event["type"] == "expansion_secret" and who != event["event"]["event"]["seat"]:
                secret = event["event"]["event"]
                event = tell(secret["type"] + "_hidden", seat=secret["seat"], branch=BRANCH_OF[secret["card"]])
            heard.append(event)
        return heard

    def won(self):
        """R-WIN-2."""
        return self.points(self.active()) >= POINTS_TO_WIN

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
        """R-DECK-6 and R-RAID-6: what there is of it."""
        got = {card: min(n, self.state["supply"].get(card, 0)) for card, n in wanted.items()}
        if sum(got.values()):
            self.gain(seat, got)
            self.log.append(tell("cards_taken", seat=seat, cards=cards(got)))

    def to_main(self, turn, dice):
        self.state["phase"] = {"type": "main", "turn": turn, "dice": dice, "trade": closed()}

    def to_ours(self, turn, **phase):
        self.state["phase"] = {"type": "expansion", "turn": turn, "phase": {"type": "murallas", "phase": phase}}

    def award(self):
        """R-LONG-5 and R-BAN-11."""
        lengths = [self.route(s) for s in range(self.seats)]
        best, before = max(lengths), self.state["longest_road"]
        ahead = [s for s, n in enumerate(lengths) if n == best]
        if best < 5:
            holder = None
        elif before in ahead:
            holder = before
        else:
            holder = ahead[0] if len(ahead) == 1 else None
        if holder != before:
            self.state["longest_road"] = holder
            self.log.append({"type": "award_changed", "award": "longest_road", "previous": before, "holder": holder})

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
        """R-MUR-6."""
        phase, corner = self.state["phase"], move["corner"]
        if phase["round"] == 1:
            self.state["buildings"][corner] = {"seat": seat, "piece": "city"}
            self.log.append({"type": "city_built", "seat": seat, "corner": corner})
        else:
            self.state["buildings"][corner] = {"seat": seat, "piece": "settlement"}
            self.log.append({"type": "settlement_built", "seat": seat, "corner": corner, "source": "setup"})
            around = [self.state["board"]["hexes"][h] for h in self.map.hexes_at[corner]]
            got = collections.Counter(YIELD[one["terrain"]] for one in around if one["type"] == "land")
            self.gain(seat, got)
            self.log.append({"type": "starting_resources", "seat": seat, "cards": cards(got)})
        self.state["phase"] = {"type": "setup_road", "first": phase["first"], "round": phase["round"], "active": seat, "settlement": corner}

    def do_place_road(self, seat, move):
        self.state["roads"][move["edge"]] = seat
        self.log.append({"type": "road_built", "seat": seat, "edge": move["edge"], "source": "setup"})
        self.award()
        phase = self.state["phase"]
        there = self.clockwise(phase["first"])
        order = [(1, s) for s in there] + [(2, s) for s in reversed(there)]
        at = order.index((phase["round"], seat)) + 1
        if at < len(order):
            self.state["phase"] = {"type": "setup_settlement", "first": phase["first"], "round": order[at][0], "active": order[at][1]}
        else:
            self.start_turn(1, phase["first"], phase["first"])

    # Turns

    def start_turn(self, number, first, active, dice=None):
        """R-MUR-7: what lasts for a turn ends here. With `dice` it is the second part of a paired turn (O-BIG-2)."""
        turn = {"number": number, "first": first, "active": active, "development_played": False, "bought": none_of(DEVELOPMENT)}
        self.part["turn"] = new_turn_part()
        self.part["safe"] = [s for s in self.part["safe"] if s != active]
        for one in self.part["banners"]:
            one["today"] = "idle"
        if dice:
            self.to_main(turn, dice)
        else:
            self.state["phase"] = {"type": "roll", "turn": turn}
        self.log.append({"type": "turn_started", "seat": active, "number": number})

    def do_end_turn(self, _seat, _move):
        turn, number = self.turn(), self.turn()["number"] + 1
        if self.seats < 5:
            return self.start_turn(number, turn["first"], (turn["first"] + number - 1) % self.seats)
        k = (number - 1) // 2  # O-BIG-1
        if number % 2 == 0:
            return self.start_turn(number, turn["first"], (turn["first"] + k + 3) % self.seats, self.state["phase"]["dice"])
        return self.start_turn(number, turn["first"], (turn["first"] + k) % self.seats)

    # The roll

    def do_roll_dice(self, seat, _move):
        """R-EVENT-1, R-EVENT-2 and O-MRAND-2."""
        turn, dice = self.turn(), [self.chance.draw(6) + 1, self.chance.draw(6) + 1]
        face = FACES[self.chance.draw(6)]
        self.log += [{"type": "dice_rolled", "seat": seat, "dice": dice}, tell("event_rolled", seat=seat, face=face)]
        pending = []
        if face in BRANCHES:
            for one in self.clockwise(seat):
                if self.part["levels"][one][face] >= min(dice):
                    self.draw(one, face)
        elif face == "muster":
            self.muster(seat)
        else:
            pending = self.advance(seat, 1 if face == "march" else 2)
        if pending:
            self.to_ours(turn, type="sack", dice=dice, pending=pending)
        elif not self.won():
            self.resolve(turn, dice)

    def draw(self, seat, branch):
        """R-DECK-1, R-DECK-2 and O-MRAND-3."""
        if self.held(seat) >= HAND_OF_ACTIONS:
            return
        deck, played = self.part["deck"], self.part["played"]
        if not any(deck[card] for card in DECKS[branch]):
            for card in DECKS[branch]:
                deck[card], played[card] = played[card], 0
        left = [card for card in DECKS[branch] for _ in range(deck[card])]
        if left:
            card = left[self.chance.draw(len(left))]
            deck[card] -= 1
            self.part["hands"][seat][card] += 1
            self.log.append(whisper("action_drawn", seat=seat, card=card))

    def muster(self, active):
        """R-EVENT-3."""
        for seat in self.clockwise(active):
            if resting := [one for one in self.banners(seat) if not one["ready"]]:
                best = min(resting, key=lambda one: (-one["rank"], one["corner"]))
                best["ready"] = True
                self.log.append(tell("banner_mustered", seat=seat, corner=best["corner"]))

    def advance(self, active, days):
        """R-RAID-1. Returns who has to choose a city."""
        raid = self.part["raid"]
        origin, raid["day"] = raid["day"], min(raid["day"] + days, 6)
        self.log.append(tell("raid_moved", origin=origin, day=raid["day"]))
        return self.attack(active) if raid["day"] == 6 else []

    def attack(self, active):
        """R-RAID-2 to R-RAID-9."""
        strength, shares = self.strength(), [self.share(s) for s in range(self.seats)]
        held = sum(shares) >= strength
        choices = [len(self.standing(s)) for s in range(self.seats)]
        self.log.append(tell("raid_attacked", strength=strength, shares=shares, held=held))
        self.part["raid"] = {"day": 0, "attacks": self.part["raid"]["attacks"] + 1}
        for one in self.part["banners"]:
            one["ready"] = False
        if held:
            best = [s for s in self.clockwise(active) if shares[s] == max(shares)]
            if len(best) == 1 and self.part["laurels"][best[0]] < 3:
                self.part["laurels"][best[0]] += 1
                self.log.append(tell("laurel_won", seat=best[0]))
            elif max(shares):
                for seat in best:
                    self.take(seat, dict.fromkeys(GOODS, 1))
            return []
        smallest = min((shares[s] for s in range(self.seats) if choices[s]), default=None)
        sacked = [s for s in self.clockwise(active) if choices[s] and shares[s] == smallest]
        for seat in sacked:
            if choices[seat] == 1:
                self.sack(seat, self.standing(seat)[0])
        return sorted(s for s in sacked if choices[s] > 1)

    def sack(self, seat, corner):
        """R-RAID-8."""
        if corner in self.part["walls"]:
            self.part["walls"].remove(corner)
            self.log.append(tell("wall_lost", seat=seat, corner=corner))
        else:
            self.part["ruins"] = sorted([*self.part["ruins"], corner])
            self.log.append(tell("city_ruined", seat=seat, corner=corner))

    def do_yield_city(self, seat, move):
        turn, phase = self.turn(), self.ours()
        self.sack(seat, move["corner"])
        phase["pending"].remove(seat)
        if not phase["pending"]:
            self.resolve(turn, phase["dice"])

    def resolve(self, turn, dice):
        """What the two dice give: sections 8 and 9 of rules.md."""
        if sum(dice) == 7:
            owes = [s for s in range(self.seats) if self.count(s) > self.hand_limit(s) and s not in self.part["safe"]]
            return self.after_discards(turn, dice, owes)
        hexes = [h for h, one in enumerate(self.state["board"]["hexes"]) if one.get("number") == sum(dice) and h != self.state["robber"]]
        due = [collections.Counter() for _ in range(self.seats)]
        for h in hexes:
            for seat in range(self.seats):
                due[seat] += self.seam(seat, h)
        shortages = []
        for card in CARDS:
            left, asking = self.state["supply"].get(card, 0), [s for s in range(self.seats) if due[s][card]]
            if sum(due[s][card] for s in asking) > left:
                alone = len(asking) == 1
                shortages.append({"resource": card, "supply": left, "receiver": asking[0] if alone else None})
                for s in asking:
                    due[s][card] = left if alone else 0
        for seat in range(self.seats):
            self.gain(seat, due[seat])
        gains = [{"seat": s, "cards": cards(due[s])} for s in range(self.seats) if sum(due[s].values())]
        self.log.append({"type": "resources_produced", "hexes": hexes, "gains": gains, "shortages": shortages})
        return self.to_main(turn, dice)

    def after_discards(self, turn, dice, pending):
        if pending:
            self.state["phase"] = {"type": "discard", "turn": turn, "dice": dice, "pending": pending}
        else:
            self.to_robber(turn, dice, "seven")

    def to_robber(self, turn, dice, cause):
        self.state["phase"] = {"type": "move_robber", "turn": turn, "cause": cause, "resume": {"type": "main", "dice": dice}}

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
        self.to_main(turn, resume["dice"])

    def do_steal(self, seat, move):
        turn, resume = self.turn(), self.state["phase"]["resume"]
        self.rob(seat, move["seat"])
        self.to_main(turn, resume["dice"])

    def rob(self, thief, victim):
        """R-ROB-7 and O-MRAND-4."""
        hidden = [card for card in CARDS for _ in range(self.hand(victim).get(card, 0))]
        if not hidden:
            self.log.append({"type": "theft_empty", "thief": thief, "victim": victim})
            return
        card = hidden[self.chance.draw(len(hidden))]
        self.hand_over(victim, thief, {card: 1})
        self.log.append({"type": "theft_seen", "thief": thief, "victim": victim, "resource": card})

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
        """O-MOVE-6 and R-CARD-6."""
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

    def do_improve(self, seat, move):
        """R-BRANCH-2 and R-MARK-3."""
        branch, takes = move["branch"], self.takes_landmark(seat, move["branch"])
        level = self.part["levels"][seat][branch] + 1
        self.pay(seat, {GOOD_OF[branch]: LEVEL_COST[level]})
        self.part["levels"][seat][branch] = level
        self.log.append(tell("branch_raised", seat=seat, branch=branch, level=level))
        if takes:
            before = self.part["landmarks"][branch]
            self.part["landmarks"][branch] = {"seat": seat, "corner": move["site"]}
            self.log.append(tell("landmark_taken", seat=seat, branch=branch, corner=move["site"], previous=before and before["seat"]))

    def raise_wall(self, seat, corner):
        self.part["walls"] = sorted([*self.part["walls"], corner])
        self.log.append(tell("wall_built", seat=seat, corner=corner))

    def mend(self, seat, corner):
        self.part["ruins"].remove(corner)
        self.log.append(tell("city_repaired", seat=seat, corner=corner))

    def do_build_wall(self, seat, move):
        self.pay(seat, self.price(seat, "wall"))
        self.raise_wall(seat, move["corner"])

    def do_repair(self, seat, move):
        self.pay(seat, self.price(seat, "repair"))
        self.mend(seat, move["corner"])

    # Banners

    def put(self, corner, seat, rank, today):
        """A banner that comes to a corner rests."""
        one = {"corner": corner, "seat": seat, "rank": rank, "ready": False, "today": today}
        self.part["banners"] = sorted([*self.part["banners"], one], key=lambda one: one["corner"])

    def lift(self, corner):
        """Takes the banner from this corner."""
        one = self.banner(corner)
        self.part["banners"].remove(one)
        return one

    def enlist(self, seat, corner):
        self.put(corner, seat, 1, "idle")
        self.log.append(tell("banner_recruited", seat=seat, corner=corner))
        self.award()

    def raise_rank(self, seat, corner):
        one = self.banner(corner)
        one["rank"] += 1
        self.log.append(tell("banner_promoted", seat=seat, corner=corner, rank=one["rank"]))

    def do_recruit(self, seat, move):
        self.pay(seat, self.price(seat, "recruit"))
        self.enlist(seat, move["corner"])

    def do_promote(self, seat, move):
        self.pay(seat, self.price(seat, "promote"))
        self.raise_rank(seat, move["corner"])

    def do_rally(self, seat, move):
        """R-BAN-3. One that has acted stays so: it acts once in a turn (R-BAN-4)."""
        price = self.price(seat, "rally")
        self.pay(seat, price)
        if not price:
            self.part["turn"]["free_rally_used"] = True
        one = self.banner(move["corner"])
        one["ready"] = True
        if one["today"] == "idle":
            one["today"] = "rallied"
        self.log.append(tell("banner_rallied", seat=seat, corner=move["corner"]))

    def do_march(self, seat, move):
        """R-BAN-5 to R-BAN-7 and R-BAN-11."""
        origin, to = move["origin"], move["to"]
        one = self.lift(origin)
        out = self.lift(to) if self.banner(to) else None
        self.put(to, seat, one["rank"], "acted")
        self.log.append(tell("banner_marched", seat=seat, origin=origin, to=to))
        if out:
            self.log.append(tell("banner_displaced", seat=out["seat"], corner=to))
            places = self.retreats(out["seat"], to)
            if len(places) > 1:
                return self.to_ours(self.turn(), type="retreat", dice=self.state["phase"]["dice"], seat=out["seat"], rank=out["rank"], origin=to)
            if places:
                self.withdraw(out["seat"], out["rank"], to, places[0])
            else:
                self.log.append(tell("banner_dismissed", seat=out["seat"], corner=to))
        return self.award()

    def withdraw(self, seat, rank, origin, to):
        self.put(to, seat, rank, "idle")
        self.log.append(tell("banner_retreated", seat=seat, origin=origin, to=to))

    def do_retreat(self, seat, move):
        turn, phase = self.turn(), self.ours()
        self.withdraw(seat, phase["rank"], phase["origin"], move["corner"])
        self.to_main(turn, phase["dice"])
        self.award()

    def do_chase_robber(self, seat, move):
        """R-BAN-8."""
        one = self.banner(move["corner"])
        one["ready"], one["today"] = False, "acted"
        self.log.append(tell("robber_chased", seat=seat, corner=move["corner"]))
        self.to_robber(self.turn(), self.state["phase"]["dice"], "chase")

    # Action cards

    def do_sell_action(self, seat, move):
        """R-DECK-5."""
        card = move["card"]
        self.part["hands"][seat][card] -= 1
        self.part["deck"][card] += 1
        self.log.append(whisper("action_sold", seat=seat, card=card))
        self.take(seat, {GOOD_OF[BRANCH_OF[card]]: 1})

    def do_play_action(self, seat, move):
        action = move["action"]
        self.part["hands"][seat][action["type"]] -= 1
        self.part["played"][action["type"]] += 1
        self.part["turn"]["actions_played"] += 1
        self.log.append(tell("action_played", seat=seat, action=action))
        getattr(self, "card_" + action["type"])(seat, action)

    def card_road_crew(self, _seat, _action):
        self.part["turn"]["road_crew"] = True

    def card_masons(self, seat, action):
        (self.mend if action["corner"] in self.part["ruins"] else self.raise_wall)(seat, action["corner"])

    def card_good_seam(self, seat, action):
        self.take(seat, self.seam(seat, action["hex"]))

    def card_new_route(self, seat, action):
        self.state["roads"][action["origin"]] = None
        self.state["roads"][action["to"]] = seat
        self.log.append(tell("road_moved", seat=seat, origin=action["origin"], to=action["to"]))
        self.award()

    def card_full_kilns(self, seat, _action):
        self.take(seat, {"tile": 1 + len(self.walls(seat))})

    def card_market_day(self, _seat, _action):
        self.part["turn"]["market_day"] = True

    def card_toll(self, seat, _action):
        for victim in self.tolls(seat):
            self.rob(seat, victim)

    def card_forced_barter(self, seat, action):
        other, get, give = action["seat"], action["get"], action["give"]
        count = min(2, self.hand(other).get(get, 0))
        self.hand_over(other, seat, {get: count})
        self.hand_over(seat, other, {give: count})
        self.log.append(tell("bartered", seat=seat, victim=other, get=get, give=give, count=count))

    def card_town_feast(self, seat, action):
        self.take(seat, collections.Counter(action["cards"]))

    def card_caravan(self, seat, _action):
        self.take(seat, self.caravan(seat))

    def card_alarm_bell(self, seat, _action):
        for one in self.banners(seat):
            if one["today"] != "acted":
                one["ready"], one["today"] = True, "idle"

    def card_levy(self, seat, action):
        (self.raise_rank if self.own_banner(seat, action["corner"]) else self.enlist)(seat, action["corner"])

    def card_ambush(self, _seat, action):
        one = self.banner(action["corner"])
        one["ready"], one["rank"] = False, max(one["rank"] - 1, 1)
        self.log.append(tell("banner_ambushed", seat=one["seat"], corner=action["corner"], rank=one["rank"]))

    def card_scouts(self, _seat, action):
        raid = self.part["raid"]
        origin = raid["day"]
        raid["day"] = max(origin - 2, 0) if action["direction"] == "back" else min(origin + 2, 5)
        self.log.append(tell("raid_moved", origin=origin, day=raid["day"]))

    def card_safe_conduct(self, seat, _action):
        self.part["safe"] = sorted([*self.part["safe"], seat])
