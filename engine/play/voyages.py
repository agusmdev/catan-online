#!/usr/bin/env python3
"""Whole games of Voyages through the real exports, against a second implementation of the rules.

    voyages.py FIRST GAMES [CASES_FILE]

Bots and chance play each seed: another scenario and number of players each time. After every move

- the state and every event are what `Referee` gives, which is written from contracts/voyages.md and rules.md and asks
  nothing of the engine: not a table, not a number;
- some seats look: the view, the list of legal moves in its order, the limit and the default are those of the referee,
  and the view stays the same when the hidden hexes change;
- wild moves get the error that the referee gives;
- the promises of section 11 hold.

At the end the log gives the same bytes again (INV-7). With CASES_FILE the calls are saved for parity/wasm.mjs, which
must give the same bytes (INV-6). A failure prints the seed, the move and the difference. It needs dist/libengine.so.
SHOW=1 lists what came up, and what the contract has and did not: moves, events and rows of errors.
"""

import collections
import copy
import ctypes
import json
import os
import pathlib
import random
import re
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
RULES = (HERE.parents[1] / "contracts" / "voyages.md").read_text()
ROOM = 1 << 17
buffer = ctypes.create_string_buffer(ROOM)
engine = ctypes.CDLL(os.environ.get("ENGINE", str(HERE.parent / "dist" / "libengine.so")))
for name in ("engine_new", "engine_apply", "engine_view", "engine_legal", "engine_bot"):
    getattr(engine, name).restype = ctypes.c_uint64
    getattr(engine, name).argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]
CASES = None

CARDS = ["wood", "brick", "wool", "wheat", "ore"]
PEOPLES = ["nerevi", "oskani", "veluma", "tirrun"]
DEVELOPMENT = ["knight", "victory_point", "road_building", "year_of_plenty", "monopoly"]
TERRAINS = ["mountains", "forest", "pasture", "hills", "fields"]
GIVES = {"forest": "wood", "hills": "brick", "pasture": "wool", "fields": "wheat", "mountains": "ore"}
SCENARIOS = ["first_light", "watchfires", "moon_gardens", "four_hearths", "whole_horizon"]
LEVELS = ["easy", "medium", "hard"]
COLOURS = ["blue", "red", "orange", "white", "green", "brown"]
PRICE = {
    "road": {"wood": 1, "brick": 1},
    "settlement": {"wood": 1, "brick": 1, "wool": 1, "wheat": 1},
    "wharf": {"brick": 1, "ore": 1},
    "ship": {"wood": 2, "wool": 1},
    "settlers": {"brick": 1, "wool": 1, "wheat": 2},
    "crew": {"wheat": 1, "ore": 1},
}
CHARTS_AT, CURES_AT = [2, 4, 7], [2, 4, 6, 9]
RANGE, CHARTING, HOLDS, GARRISON, BLOOMS = 6, 4, 3, 2, 3
READY, EARNED = 1, 2  # a favour that can be used, and one of this part of the turn (R-VOY-159)
COUNTED = 99  # the most steps and crates that are counted
HOARD_FULL = 8  # so many cards are buried (R-VOY-127)
SETTLERS, CREW, BLOOM = {"type": "settlers"}, {"type": "crew"}, {"type": "bloom"}
RARE = {"build_ship", "storm", "land_crew", "chase", "ask_tirrun", "cancel_offer"}  # chance plays them more often
CRATES = [{"type": "crate", "resource": card} for card in CARDS]
CARGO = [SETTLERS, CREW, *CRATES, BLOOM]
# In the order of `VoyagesMove`: engine_legal lists them so.
OURS = [
    *("place_ship", "build_wharf", "build_ship", "load", "throw_away", "sail", "chart", "found", "storm", "land_crew", "give_crate"),
    *("pick_bloom", "cure", "chase", "ask_nerevi", "ask_oskani", "ask_veluma", "ask_tirrun", "move_raider", "bring_fever", "raid"),
]
BASE = [
    *("roll_first", "place_settlement", "place_road", "roll_dice", "discard", "build_road", "build_settlement", "trade_supply"),
    *("offer_trade", "cancel_offer", "confirm_trade", "end_turn", "accept_trade", "decline_trade", "propose_trade", "withdraw_proposal"),
]


def call(name, value):
    data = json.dumps(value, separators=(",", ":")).encode()
    size = getattr(engine, name)(data, len(data), buffer, ROOM)
    assert engine.blood_last_trap_code() == 0, f"trap in {name}: {data.decode()}"
    answer = ctypes.string_at(buffer, size)
    if CASES:
        CASES.write(struct.pack("<BIIII", len(name), len(data), ROOM, size, size) + name.encode() + data + answer)
    return json.loads(answer)


# ---- The map, from the drawing in the rules


class Map:
    """Places are points: a hex has its centre, and a corner is where hexes meet. Numbers go by height, then across."""

    def __init__(self, scenario, seats):
        part = RULES.split(f"### `{scenario}`")[1].split("\n### ")[0]
        size = "small" if seats < 5 else "large"
        rows = [line.split() for line in part.split(f"```{size}\n")[1].split("\n```")[0].splitlines()]
        self.signs = [sign for row in rows for sign in row]
        self.points = int(re.search(r"Points to win: (\d+)", part)[1])
        self.missions = re.search(r"Missions: ([\w, ]+)\.", part)[1].split(", ")
        self.raiders = 0 if "Raiders: no" in part else 1 if seats < 5 else 2
        self.most_fevers = 0 if "cures" not in self.missions else 4 if seats < 5 else 6
        self.pools = {region: [int(n) for n in counts.split("|")] for region, counts in re.findall(rf"\| {size} \| (near|far) \| ([\d| ]+) \|\n", part + "\n")}
        widest = max(map(len, rows))
        centres = [(widest - len(row) + 2 * i, 3 * r) for r, row in enumerate(rows) for i in range(len(row))]
        around = [[(x, y - 2), (x + 1, y - 1), (x + 1, y + 1), (x, y + 2), (x - 1, y + 1), (x - 1, y - 1)] for x, y in centres]
        points = sorted({p for hex_ in around for p in hex_}, key=lambda p: (p[1], p[0]))
        self.corners = [[points.index(p) for p in hex_] for hex_ in around]
        self.edges = sorted({tuple(sorted((c[i], c[(i + 1) % 6]))) for c in self.corners for i in range(6)})
        self.hexes_at = [[h for h, c in enumerate(self.corners) if p in c] for p in range(len(points))]
        self.edges_at = [[e for e, ends in enumerate(self.edges) if p in ends] for p in range(len(points))]
        self.next_to = [{a if b == p else b for a, b in (self.edges[e] for e in self.edges_at[p])} for p in range(len(points))]
        self.beside = [sorted(o for o in range(len(centres)) if o != h and len(set(self.corners[o]) & set(self.corners[h])) == 2) for h in range(len(centres))]


class Bytes:
    def __init__(self, text):
        self.bytes, self.at = bytes.fromhex(text), 0

    def draw(self, n):
        self.at += 4
        return int.from_bytes(self.bytes[self.at - 4 : self.at], "big") % n

    def shuffled(self, items):
        items = list(items)
        for i in range(len(items) - 1, 0, -1):
            j = self.draw(i + 1)
            items[i], items[j] = items[j], items[i]
        return items


def first(items, count):
    return [items[i % len(items)] for i in range(count)]


def hand(**cards):
    return {card: cards.get(card, 0) for card in CARDS}


# ---- The rules


class No(Exception):
    """A move that is not legal: the code and the rule of contracts/engine.md, and which case of that row."""


def need(holds, code, rule, case=""):
    if not holds:
        raise No(code, rule, case)


class Referee:
    def __init__(self, config, scenario, entropy):
        self.map = Map(scenario, len(config["colours"]))
        self.scenario = scenario
        self.seats = len(config["colours"])
        self.stack = 19 if self.seats < 5 else 24
        self.state = self.new(config, Bytes(entropy))
        self.log = []

    def new(self, config, chance):
        """Section 4 and O-VOY-103."""
        m = self.map
        homes = [h for h, sign in enumerate(m.signs) if sign == "h"]
        discs = [6, 8, 5, 9, 4, 10, 3, 11, 6, 8, 5, 9, 4, 10, 3, 11, 2, 12, 5, 9, 4, 10, 6, 8]
        terrains, discs = chance.shuffled(first(TERRAINS, len(homes))), chance.shuffled(discs[: len(homes)])
        home = [{"type": "land", "terrain": terrain, "number": number} for terrain, number in zip(terrains, discs, strict=True)]
        regions = {}
        for region in ("near", "far"):
            sea, land, den, village, grove = m.pools.get(region, [0] * 5)
            kinds = chance.shuffled(["sea"] * sea + ["land"] * land + ["den"] * den + ["village"] * village + ["grove"] * grove)
            terrains = chance.shuffled(first(TERRAINS, land + den))
            discs = chance.shuffled(first([8, 5, 10, 3, 9, 6, 4, 11, 2, 12], land + den))
            garrisons = chance.shuffled(first([1, 2], den))
            contents = []
            for kind in kinds:
                one = {"type": kind}
                if kind in ("land", "den"):
                    one |= {"terrain": terrains.pop(0), "number": discs.pop(0)}
                if kind == "den":
                    one |= {"holder": None, "crews": garrisons.pop(0)}
                if kind == "grove":
                    one["blooms"] = 2
                contents.append(one)
            regions[region[0]] = contents
        peoples, wishes = chance.shuffled(PEOPLES), chance.shuffled(CARDS)
        for one in regions["n"] + regions["f"]:
            if one["type"] == "village":
                one |= {"people": peoples.pop(0), "wants": wishes.pop(0)}
        fevers = []
        if m.most_fevers:
            shores = [h for h in homes if any(m.signs[n] == "." for n in m.beside[h])]
            fevers = chance.shuffled(shores)[: 3 if self.seats < 5 else 5]
        hexes, hidden = [], []
        for sign in m.signs:
            hexes.append(home.pop(0) if sign == "h" else {"type": "sea" if sign == "." else "uncharted"})
            hidden.append(regions[sign].pop(0) if sign in regions else None)
        nobody = dict.fromkeys(DEVELOPMENT, 0)
        played = {kind: 0 for kind in DEVELOPMENT if kind != "victory_point"}
        sailor = {"ships": [], "charts": 0, "cures": 0, "crates": dict.fromkeys(PEOPLES, 0), "favours": dict.fromkeys(PEOPLES, 0)}
        return {
            "rules_version": 1,
            "config": config,
            "board": {"hexes": hexes, "ports": []},
            "robber": m.signs.index("."),
            "buildings": [None] * len(m.hexes_at),
            "roads": [None] * len(m.edges),
            "players": [{"resources": hand(), "development": dict(nobody), "played": dict(played)} for _ in range(self.seats)],
            "supply": dict.fromkeys(CARDS, self.stack),
            "deck": [],
            "longest_road": None,
            "largest_army": None,
            "phase": {"type": "first_player", "round": [{"seat": s, "dice": None} for s in range(self.seats)]},
            "expansion": {
                "type": "voyages",
                "game": {
                    "scenario": self.scenario,
                    "players": [copy.deepcopy(sailor) for _ in range(self.seats)],
                    "raiders": [{"hex": None, "hoard": hand()} for _ in range(m.raiders)],
                    "fevers": fevers,
                },
                "hidden": hidden,
            },
        }

    # ---- Looking at the state

    @property
    def game(self):
        return self.state["expansion"]["game"]

    @property
    def hexes(self):
        return self.state["board"]["hexes"]

    def kind(self, hex_):
        return self.hexes[hex_]["type"]

    def phase(self):
        """The name of the phase, with those of the expansion by their own."""
        phase = self.state["phase"]
        return phase["phase"]["phase"]["type"] if phase["type"] == "expansion" else phase["type"]

    def turn(self):
        return self.state["phase"].get("turn")

    def acts(self):
        """The seats the game waits for."""
        phase = self.state["phase"]
        if phase["type"] == "first_player":
            return [one["seat"] for one in phase["round"] if one["dice"] is None]
        if phase["type"] == "discard":
            return phase["pending"]
        if phase["type"] == "finished":
            return []
        return [phase["active"] if "active" in phase else phase["turn"]["active"]]

    def paired(self):
        """R-BIG-8: the second part of a turn."""
        return self.seats > 4 and self.turn()["number"] % 2 == 0

    def on_land(self, corner):
        return any(self.kind(h) == "land" for h in self.map.hexes_at[corner])

    def at_sea(self, corner):
        return any(self.kind(h) == "sea" for h in self.map.hexes_at[corner])

    def free(self, corner):
        """R-BLD-6 without the corner itself."""
        return all(self.state["buildings"][c] is None for c in self.map.next_to[corner])

    def own_road(self, seat, corner):
        return any(self.state["roads"][e] == seat for e in self.map.edges_at[corner])

    def count(self, seat, piece):
        return self.state["buildings"].count({"seat": seat, "piece": piece})

    def owners(self, hex_):
        """Who has a building on a corner of the hex."""
        return {b["seat"] for b in (self.state["buildings"][c] for c in self.map.corners[hex_]) if b}

    def wharf_at(self, seat, hex_):
        return any(self.state["buildings"][c] == {"seat": seat, "piece": "wharf"} for c in self.map.corners[hex_])

    def ships(self, seat):
        return self.game["players"][seat]["ships"]

    def raider_on(self, hex_):
        return any(raider["hex"] == hex_ for raider in self.game["raiders"])

    def cards_of(self, seat):
        return sum(self.state["players"][seat]["resources"].values())

    def pays(self, seat, price):
        return all(self.state["players"][seat]["resources"][card] >= n for card, n in price.items())

    def rate(self, seat):
        """R-VOY-137."""
        return max(2, 4 - max(0, self.count(seat, "wharf") - 1))

    def points(self, seat):
        """R-VOY-162 and R-VOY-150."""
        mine, missions = self.game["players"][seat], self.map.missions
        total = self.count(seat, "settlement") + self.count(seat, "wharf") + 2 * (self.state["longest_road"] == seat)
        total += sum(mine["charts"] >= step for step in CHARTS_AT) if "charts" in missions else 0
        total += sum(mine["cures"] >= step for step in CURES_AT) if "cures" in missions else 0
        total += sum(n > 0 for n in mine["crates"].values()) if "trust" in missions else 0
        total += sum(one["type"] == "den" and one["holder"] == seat for one in self.hexes) if "dens" in missions else 0
        return total

    def route(self, seat):
        """R-LONG-1 to R-LONG-3."""
        roads, buildings, best = self.state["roads"], self.state["buildings"], 0

        def walk(corner, used):
            nonlocal best
            best = max(best, len(used))
            if used and buildings[corner] and buildings[corner]["seat"] != seat:
                return
            for e in self.map.edges_at[corner]:
                if roads[e] == seat and e not in used:
                    a, b = self.map.edges[e]
                    walk(a if corner == b else b, used | {e})

        for start in {c for e, owner in enumerate(roads) if owner == seat for c in self.map.edges[e]}:
            walk(start, frozenset())
        return best

    @staticmethod
    def load_of(cargo):
        return sum(2 if one == SETTLERS else 1 for one in cargo)

    def left(self, ship):
        """R-VOY-140: the range that a ship still has."""
        return max(0, RANGE - self.load_of(ship["cargo"]) - ship["sailed"])

    def distances(self, start):
        """R-VOY-141: how far each hex is that a way can pass."""
        far, edge = {start: 0}, [start]
        while edge:
            following = []
            for h in edge:
                for n in self.map.beside[h]:
                    if n not in far and self.kind(n) == "sea" and not self.raider_on(n):
                        far[n] = far[h] + 1
                        following.append(n)
            edge = following
        return far

    def at_own_ship(self, seat, hex_):
        """R-VOY-125: nobody brings trouble to their own ships."""
        return any(ship["hex"] == hex_ or hex_ in self.map.beside[ship["hex"]] for ship in self.ships(seat))

    def raider_places(self, seat):
        """R-VOY-126. They are the same for every raider."""
        if not self.game["raiders"]:
            return []
        return [h for h in range(len(self.hexes)) if self.kind(h) == "sea" and not self.raider_on(h) and not self.at_own_ship(seat, h)]

    def shore(self, hex_):
        """R-VOY-128: where a fever can come."""
        return self.kind(hex_) == "land" and any(self.kind(n) == "sea" for n in self.map.beside[hex_])

    def fever_places(self, seat):
        if not self.map.most_fevers:
            return []
        return [h for h in range(len(self.hexes)) if self.shore(h) and h not in self.game["fevers"] and not self.at_own_ship(seat, h)]

    # ---- Whether a move is legal

    def check(self, seat, move):
        """Raises No for the first check of O-MOVE-1 that fails. The rows of one code go from the top."""
        phase = self.phase()
        need(phase != "finished", "game_finished", "O-MOVE-1")
        turn = self.turn()
        mine = turn is not None and turn["active"] == seat
        early = phase in ("roll", "discard", "trouble", "raid")
        if move["type"] != "expansion":
            return self.check_base(seat, move, phase, mine, early)
        body = move["move"]["move"]
        kind = body["type"]
        # O-EXP-3: a move of another expansion or of a wrong shape is malformed in every phase.
        limits = {"ship": 4, "raider": 2, "seat": 6, "hex": 100}
        shaped = move["move"]["type"] == "voyages" and kind in OURS and all(body.get(key, 0) < most for key, most in limits.items())
        need(shaped and not (kind == "load" and body["cargo"] == BLOOM), "malformed_move", "O-MOVE-1", "shape")
        if kind == "place_ship":
            need(phase == "setup_road" and self.state["phase"]["round"] == 2, "wrong_phase", "O-MOVE-1")
            need(self.state["phase"]["active"] == seat, "seat_may_not_act", "R-SET-1")
        elif kind in ("move_raider", "bring_fever", "raid"):
            need(phase == ("raid" if kind == "raid" else "trouble"), "wrong_phase", "O-MOVE-1")
            need(mine, "seat_may_not_act", "R-TURN-6")
        else:
            need(phase == "main", "wrong_phase", "R-TURN-3" if early else "O-MOVE-1")
            need(mine, "seat_may_not_act", "R-TURN-6")
        # Section 12 calls a raider that the game does not have malformed, and no target of `move_raider` too (R-VOY-126).
        # Both rows can only come up if a number that no game has is malformed, and one that this game lacks is no target.
        need(body.get("hex", 0) < len(self.hexes), "malformed_move", "O-MOVE-1", "hex")
        need(body.get("corner", 0) < len(self.state["buildings"]), "malformed_move", "O-MOVE-1", "corner")
        return getattr(self, "check_" + kind)(seat, body)

    def check_base(self, seat, move, phase, mine, early):
        state, kind = self.state, move["type"]
        where = {"roll_first": ["first_player"], "place_settlement": ["setup_settlement"], "place_road": ["setup_road"]}
        where |= {"roll_dice": ["roll"], "discard": ["discard"], "move_robber": [], "steal": []}
        answer = kind in ("accept_trade", "decline_trade", "propose_trade", "withdraw_proposal")
        between = answer or kind in ("offer_trade", "cancel_offer", "confirm_trade")
        pays = between or kind in ("build_road", "build_settlement", "build_city", "buy_development", "trade_supply")
        phases = ["roll", "main"] if kind.startswith("play_") else where.get(kind, ["main"])
        need(phase in phases, "wrong_phase", "R-TURN-3" if early and pays else "O-MOVE-1")
        if phase == "main" and between:
            need(not self.paired(), "seat_may_not_act", "R-BIG-10")
        if phase == "first_player":
            need(seat in self.acts(), "seat_may_not_act", "R-FIRST-1")
        elif phase in ("setup_settlement", "setup_road"):
            need(seat in self.acts(), "seat_may_not_act", "R-SET-1")
        elif phase == "discard":
            need(seat in self.acts(), "seat_may_not_act", "R-SEVEN-1")
        elif answer:
            need(not mine, "seat_may_not_act", "O-TRADE-2" if kind in ("accept_trade", "decline_trade") else "O-TRADE-3")
        else:
            need(mine, "seat_may_not_act", "R-TURN-6")
        if kind == "trade_supply":
            need(move["rate"] in (2, 3, 4) and move["give"] != move["get"], "malformed_move", "R-TRADE-8")
        need(move.get("corner", 0) < len(state["buildings"]), "malformed_move", "O-MOVE-1", "corner")
        need(move.get("edge", 0) < len(state["roads"]), "malformed_move", "O-MOVE-1", "edge")
        cards = state["players"][seat]["resources"]
        if kind == "place_settlement":
            corner = move["corner"]
            need(state["buildings"][corner] is None and self.on_land(corner), "illegal_target", "R-SET-3")
            need(self.free(corner), "illegal_target", "R-BLD-6")
            need(state["phase"]["round"] == 2 or self.at_sea(corner), "illegal_target", "R-VOY-113")
        elif kind == "place_road":
            need(state["phase"]["round"] == 1, "illegal_target", "R-VOY-114")
            need(self.open_edge(move["edge"]) and state["phase"]["settlement"] in self.map.edges[move["edge"]], "illegal_target", "R-SET-4")
        elif kind == "build_road":
            ends = self.map.edges[move["edge"]]
            need(state["roads"].count(seat) < 15, "nothing_left", "R-BLD-2")
            need(self.open_edge(move["edge"]), "illegal_target", "R-BLD-3")
            joins = [state["buildings"][c]["seat"] == seat if state["buildings"][c] else self.own_road(seat, c) for c in ends]
            need(any(joins), "illegal_target", "R-BLD-4")
            need(self.pays(seat, PRICE["road"]), "not_enough_cards", "R-BLD-1")
        elif kind == "build_settlement":
            corner = move["corner"]
            need(self.count(seat, "settlement") < 5, "nothing_left", "R-BLD-2")
            open_ = state["buildings"][corner] is None and self.on_land(corner)
            need(open_ and self.own_road(seat, corner), "illegal_target", "R-BLD-5")
            need(self.free(corner), "illegal_target", "R-BLD-6")
            need(self.pays(seat, PRICE["settlement"]), "not_enough_cards", "R-BLD-1")
        elif kind == "build_city":
            raise No("nothing_left", "R-VOY-101", "")
        elif kind == "buy_development":
            raise No("nothing_left", "R-DEV-1", "")
        elif kind.startswith("play_"):
            raise No("card_not_playable", "O-MOVE-1", "")
        elif kind == "discard":
            need(sum(move["cards"].values()) == sum(cards.values()) // 2, "illegal_target", "R-SEVEN-1")
            need(self.pays(seat, move["cards"]), "not_enough_cards", "R-SEVEN-1")
        elif kind == "trade_supply":
            # No row says what a 4 gives to whom has a better rate (R-VOY-137): the rule here is that of the engine.
            need(move["rate"] == self.rate(seat), "illegal_target", "R-TRADE-9" if move["rate"] == 3 else "R-TRADE-10")
            need(cards[move["give"]] >= move["rate"], "not_enough_cards", "R-TRADE-8")
            need(state["supply"][move["get"]] > 0, "supply_empty", "R-TRADE-12")
        elif between:
            self.check_trade(seat, move)

    def open_edge(self, edge):
        a, b = self.map.edges[edge]
        return self.state["roads"][edge] is None and any(self.kind(h) == "land" for h in set(self.map.hexes_at[a]) & set(self.map.hexes_at[b]))

    def check_trade(self, seat, move):
        """Section 13 of rules.md. The terms are always well formed here."""
        trade, kind = self.state["phase"]["trade"], move["type"]
        offer = trade["offer"]
        if kind in ("accept_trade", "decline_trade"):
            need(not (offer and offer["type"] == "request"), "illegal_target", "O-TRADE-9")
            same = offer and move["turn"] == self.turn()["number"] and move["give"] == offer["give"] and move["get"] == offer["get"]
            need(same, "illegal_target", "O-TRADE-2")
            need({"seat": seat, "accepted": kind == "accept_trade"} not in offer["answers"], "illegal_target", "O-MOVE-1")
            need(kind == "decline_trade" or self.pays(seat, move["get"]), "not_enough_cards", "O-TRADE-4")
        elif kind == "propose_trade":
            need(move["turn"] == self.turn()["number"], "illegal_target", "O-TRADE-3")
            need({"seat": seat, "give": move["give"], "get": move["get"]} not in trade["proposals"], "illegal_target", "O-MOVE-1")
            need(self.pays(seat, move["give"]), "not_enough_cards", "O-TRADE-4")
        elif kind == "withdraw_proposal":
            need(any(one["seat"] == seat for one in trade["proposals"]), "illegal_target", "O-TRADE-3")
        elif kind == "cancel_offer":
            need(offer, "illegal_target", "O-TRADE-3")
        elif kind == "confirm_trade":
            need(self.agreed(move["seat"]) == (move["give"], move["get"]), "illegal_target", "O-TRADE-5")
            need(self.pays(seat, move["give"]), "not_enough_cards", "O-TRADE-6")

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

    def ship(self, seat, move, rule):
        need(move["ship"] < len(self.ships(seat)), "illegal_target", rule, "no such ship")
        return self.ships(seat)[move["ship"]]

    def check_place_ship(self, seat, move):
        need(self.kind(move["hex"]) == "sea", "illegal_target", "R-VOY-114")

    def check_build_wharf(self, seat, move):
        own = self.state["buildings"][move["corner"]] == {"seat": seat, "piece": "settlement"}
        need(self.count(seat, "wharf") < 4, "nothing_left", "R-BLD-2")
        need(own, "illegal_target", "R-VOY-132", "no own settlement")
        need(self.at_sea(move["corner"]), "illegal_target", "R-VOY-132", "no sea")
        need(self.pays(seat, PRICE["wharf"]), "not_enough_cards", "R-VOY-102")

    def check_build_ship(self, seat, move):
        ships, hex_ = self.ships(seat), move["hex"]
        need(len(ships) < 4, "nothing_left", "R-BLD-2")
        need(len(ships) < self.count(seat, "wharf"), "illegal_target", "R-VOY-133", "as many ships as wharves")
        need(self.kind(hex_) == "sea" and self.wharf_at(seat, hex_), "illegal_target", "R-VOY-133", "no sea at an own wharf")
        need(not self.raider_on(hex_), "illegal_target", "R-VOY-133", "a raider")
        need(all(ship["hex"] != hex_ for ship in ships), "illegal_target", "R-VOY-134")
        need(self.pays(seat, PRICE["ship"]), "not_enough_cards", "R-VOY-102")

    @staticmethod
    def price_of(cargo):
        return {cargo["resource"]: 2} if cargo["type"] == "crate" else PRICE[cargo["type"]]

    def check_load(self, seat, move):
        goods = move["cargo"]["type"]
        need(goods != "crate" or "trust" in self.map.missions, "illegal_target", "R-VOY-135", "a crate that nobody wants")
        ship = self.ship(seat, move, "R-VOY-135")
        need(seat in self.owners(ship["hex"]), "illegal_target", "R-VOY-135", "no own building")
        need(self.load_of([*ship["cargo"], move["cargo"]]) <= HOLDS, "illegal_target", "R-VOY-135", "no room")
        need(not self.raider_on(ship["hex"]), "illegal_target", "R-VOY-135", "a raider")
        fights = "dens" in self.map.missions or self.game["raiders"]
        need(move["cargo"] != CREW or fights, "illegal_target", "R-VOY-135", "no use for a crew")
        need(self.pays(seat, self.price_of(move["cargo"])), "not_enough_cards", "R-VOY-102")

    def check_throw_away(self, seat, move):
        need(move["cargo"] in self.ship(seat, move, "R-VOY-136")["cargo"], "illegal_target", "R-VOY-136", "no such cargo")

    def check_sail(self, seat, move):
        ship, hex_ = self.ship(seat, move, "R-VOY-140"), move["hex"]
        need(self.kind(hex_) == "sea", "illegal_target", "R-VOY-141", "not charted sea")
        need(hex_ != ship["hex"], "illegal_target", "R-VOY-141", "the hex it is on")
        need(not self.raider_on(hex_), "illegal_target", "R-VOY-141", "a raider")
        need(self.distances(ship["hex"]).get(hex_, 99) <= self.left(ship), "illegal_target", "R-VOY-141", "too far")
        need(all(one["hex"] != hex_ for one in self.ships(seat)), "illegal_target", "R-VOY-142")

    def check_chart(self, seat, move):
        ship = self.ship(seat, move, "R-VOY-143")
        beside = self.kind(move["hex"]) == "uncharted" and move["hex"] in self.map.beside[ship["hex"]]
        need(beside, "illegal_target", "R-VOY-143", "no uncharted hex beside it")
        need(self.left(ship) >= CHARTING, "illegal_target", "R-VOY-143", "not enough range")

    def check_found(self, seat, move):
        corner = move["corner"]
        need(self.count(seat, "settlement") < 5, "nothing_left", "R-BLD-2")
        ship = self.ship(seat, move, "R-VOY-144")
        need(SETTLERS in ship["cargo"], "illegal_target", "R-VOY-144", "no settlers")
        open_ = self.state["buildings"][corner] is None and self.on_land(corner)
        need(open_ and corner in self.map.corners[ship["hex"]], "illegal_target", "R-VOY-144", "no free corner on land beside it")
        need(self.free(corner), "illegal_target", "R-BLD-6")

    def crews_at(self, seat, hex_):
        """R-VOY-153: the crews on all own ships next to the hex."""
        return sum(ship["cargo"].count(CREW) for ship in self.ships(seat) if ship["hex"] in self.map.beside[hex_])

    def check_storm(self, seat, move):
        den = self.hexes[move["hex"]]
        need(den["type"] == "den", "illegal_target", "R-VOY-153", "no den")
        need(den["holder"] != seat, "illegal_target", "R-VOY-153", "an own den")
        need(self.crews_at(seat, move["hex"]) > den["crews"], "illegal_target", "R-VOY-153", "not enough crews")

    def site(self, seat, move, kind, rule):
        """The site, if the ship is beside it."""
        ship = self.ship(seat, move, rule)
        need(self.kind(move["hex"]) == kind and move["hex"] in self.map.beside[ship["hex"]], "illegal_target", rule, f"no {kind} beside the ship")
        return self.hexes[move["hex"]], ship

    def check_land_crew(self, seat, move):
        den, ship = self.site(seat, move, "den", "R-VOY-154")
        need(den["holder"] == seat, "illegal_target", "R-VOY-154", "not an own den")
        need(den["crews"] < GARRISON, "illegal_target", "R-VOY-154", "it is full")
        need(CREW in ship["cargo"], "illegal_target", "R-VOY-154", "no crew")

    def check_give_crate(self, seat, move):
        village, ship = self.site(seat, move, "village", "R-VOY-158")
        need({"type": "crate", "resource": village["wants"]} in ship["cargo"], "illegal_target", "R-VOY-158", "not the crate it wishes for")
        need(not self.game["players"][seat]["favours"][village["people"]], "illegal_target", "R-VOY-158", "a favour is not used")

    def check_pick_bloom(self, seat, move):
        grove, ship = self.site(seat, move, "grove", "R-VOY-160")
        need(grove["blooms"], "illegal_target", "R-VOY-160", "no blooms")
        need(self.load_of(ship["cargo"]) < HOLDS, "illegal_target", "R-VOY-160", "no room")

    def check_cure(self, seat, move):
        ship = self.ship(seat, move, "R-VOY-161")
        need(BLOOM in ship["cargo"], "illegal_target", "R-VOY-161", "no bloom")
        need(move["hex"] in self.game["fevers"] and move["hex"] in self.map.beside[ship["hex"]], "illegal_target", "R-VOY-161", "no fever beside the ship")

    def check_chase(self, seat, move):
        ship = self.ship(seat, move, "R-VOY-145")
        need(CREW in ship["cargo"], "illegal_target", "R-VOY-145", "no crew")
        there = [raider["hex"] for raider in self.game["raiders"]][move["raider"] :][:1]
        need(ship["hex"] in there or set(self.map.beside[ship["hex"]]) & set(there), "illegal_target", "R-VOY-145", "no raider beside the ship")

    def favour(self, seat, people):
        need(self.game["players"][seat]["favours"][people] == READY, "illegal_target", "R-VOY-159", "no favour")

    def check_ask_nerevi(self, seat, move):
        self.favour(seat, "nerevi")
        need(self.ship(seat, move, "R-VOY-159")["sailed"], "illegal_target", "R-VOY-159", "it has not sailed")

    def check_ask_oskani(self, seat, move):
        self.favour(seat, "oskani")
        need(self.load_of(self.ship(seat, move, "R-VOY-159")["cargo"]) < HOLDS, "illegal_target", "R-VOY-159", "no room")

    def check_ask_veluma(self, seat, move):
        self.favour(seat, "veluma")
        need(self.state["supply"][move["resource"]], "supply_empty", "R-VOY-159")

    def check_ask_tirrun(self, seat, move):
        self.favour(seat, "tirrun")
        need(self.kind(move["hex"]) == "uncharted", "illegal_target", "R-VOY-159", "the hex is charted")

    def check_move_raider(self, seat, move):
        need(move["raider"] < len(self.game["raiders"]), "illegal_target", "R-VOY-126", "no such raider")
        need(self.kind(move["hex"]) == "sea", "illegal_target", "R-VOY-126", "not charted sea")
        need(not self.raider_on(move["hex"]), "illegal_target", "R-VOY-126", "a raider")
        need(not self.at_own_ship(seat, move["hex"]), "illegal_target", "R-VOY-125")

    def check_bring_fever(self, seat, move):
        need(not self.at_own_ship(seat, move["hex"]), "illegal_target", "R-VOY-125")
        need(self.map.most_fevers, "illegal_target", "R-VOY-128", "a scenario without fever")
        need(self.shore(move["hex"]), "illegal_target", "R-VOY-128", "no land at charted sea")
        need(move["hex"] not in self.game["fevers"], "illegal_target", "R-VOY-128", "it has one")

    def check_raid(self, _seat, move):
        need(move["seat"] in self.state["phase"]["phase"]["phase"]["targets"], "illegal_target", "R-VOY-127")

    # ---- What a move does

    def play(self, seat, move, entropy):
        """Plays a legal move. The events end up in `log`: everybody sees all of them (O-VOY-102)."""
        self.log, chance = [], Bytes(entropy)
        body = move["move"]["move"] if move["type"] == "expansion" else move
        keeps = ("offer_trade", "cancel_offer", "accept_trade", "decline_trade", "propose_trade", "withdraw_proposal")
        if body["type"] not in keeps and self.phase() == "main":
            self.state["phase"]["trade"] = {"offer": None, "proposals": []}
        getattr(self, "do_" + body["type"])(seat, body, chance)
        turn = self.turn()
        if turn and self.points(turn["active"]) >= self.map.points:
            self.state["phase"] = {"type": "finished", "turn": turn}
            self.log.append({"type": "game_finished", "winner": turn["active"], "results": self.results()})

    def results(self):
        return [{"seat": s, "victory_point_cards": 0, "points": self.points(s)} for s in range(self.seats)]

    def tell(self, type_, **facts):
        self.log.append({"type": "expansion", "event": {"type": "voyages", "event": {"type": type_, **facts}}})

    def move_cards(self, seat, cards, sign):
        """From the supply, or with sign -1 to it."""
        for card, n in cards.items():
            self.state["players"][seat]["resources"][card] += sign * n
            self.state["supply"][card] -= sign * n

    def award(self):
        """R-LONG-5, after a road or a settlement."""
        lengths, holder = [self.route(s) for s in range(self.seats)], self.state["longest_road"]
        most = max(lengths)
        if most < 5:
            now = None
        elif holder is not None and lengths[holder] == most:
            now = holder
        else:
            now = lengths.index(most) if lengths.count(most) == 1 else None
        if now != holder:
            self.state["longest_road"] = now
            self.log.append({"type": "award_changed", "award": "longest_road", "previous": holder, "holder": now})

    def to_main(self, turn, dice):
        self.state["phase"] = {"type": "main", "turn": turn, "dice": dice, "trade": {"offer": None, "proposals": []}}

    def ours(self, turn, **phase):
        self.state["phase"] = {"type": "expansion", "turn": turn, "phase": {"type": "voyages", "phase": phase}}

    def new_turn(self, number, first_, active, dice=None):
        turn = {"number": number, "first": first_, "active": active, "development_played": False, "bought": dict.fromkeys(DEVELOPMENT, 0)}
        for player in self.game["players"]:  # R-VOY-122
            for ship in player["ships"]:
                ship["sailed"] = 0
            for people, owed in player["favours"].items():
                player["favours"][people] = min(owed, READY)
        if dice:
            self.to_main(turn, dice)
        else:
            self.state["phase"] = {"type": "roll", "turn": turn}
        self.log.append({"type": "turn_started", "seat": active, "number": number})

    def do_roll_first(self, seat, _move, chance):
        dice = [chance.draw(6) + 1, chance.draw(6) + 1]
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
            return
        self.log.append({"type": "first_player_chosen", "seat": ahead[0]})
        self.state["phase"] = {"type": "setup_settlement", "first": ahead[0], "round": 1, "active": ahead[0]}

    def do_place_settlement(self, seat, move, _chance):
        phase, corner = self.state["phase"], move["corner"]
        if phase["round"] == 1:
            self.state["buildings"][corner] = {"seat": seat, "piece": "wharf"}
            self.tell("wharf_built", seat=seat, corner=corner, source="setup")
        else:
            self.state["buildings"][corner] = {"seat": seat, "piece": "settlement"}
            self.log.append({"type": "settlement_built", "seat": seat, "corner": corner, "source": "setup"})
            both = [c for c, building in enumerate(self.state["buildings"]) if building and building["seat"] == seat]
            around = [self.hexes[h] for c in both for h in self.map.hexes_at[c] if self.kind(h) == "land"]
            cards = collections.Counter(GIVES[one["terrain"]] for one in around)
            self.move_cards(seat, cards, 1)
            self.log.append({"type": "starting_resources", "seat": seat, "cards": hand(**cards)})
        self.state["phase"] = {**phase, "type": "setup_road", "settlement": corner}

    def placed(self):
        phase = self.state["phase"]
        start, active, n = phase["first"], phase["active"], self.seats
        order = [(1, (start + i) % n) for i in range(n)] + [(2, (start + n - 1 - i) % n) for i in range(n)]
        at = order.index((phase["round"], active)) + 1
        if at == len(order):
            self.new_turn(1, start, start)
        else:
            self.state["phase"] = {"type": "setup_settlement", "first": start, "round": order[at][0], "active": order[at][1]}

    def do_place_road(self, seat, move, _chance):
        self.state["roads"][move["edge"]] = seat
        self.log.append({"type": "road_built", "seat": seat, "edge": move["edge"], "source": "setup"})
        self.placed()

    def add_ship(self, seat, hex_, source):
        self.ships(seat).append({"hex": hex_, "cargo": [], "sailed": 0})
        self.tell("ship_built", seat=seat, ship=len(self.ships(seat)) - 1, hex=hex_, source=source)

    def do_place_ship(self, seat, move, _chance):
        self.add_ship(seat, move["hex"], "setup")
        self.placed()

    def do_roll_dice(self, seat, _move, chance):
        turn, dice = self.turn(), [chance.draw(6) + 1, chance.draw(6) + 1]
        self.log.append({"type": "dice_rolled", "seat": seat, "dice": dice})
        if sum(dice) == 7:
            return self.after_discards(turn, dice, [s for s in range(self.seats) if self.cards_of(s) > 7])
        producing = []
        due = [collections.Counter() for _ in range(self.seats)]
        for h, one in enumerate(self.hexes):
            # A den of nobody gives nothing to anybody, so it does not produce.
            works = one["type"] == "land" and h not in self.game["fevers"] or one["type"] == "den" and one["holder"] is not None
            if not works or one["number"] != sum(dice):
                continue
            producing.append(h)
            around = [self.state["buildings"][c] for c in self.map.corners[h]] if one["type"] == "land" else [{"seat": one["holder"]}]
            for building in filter(None, around):
                due[building["seat"]][GIVES[one["terrain"]]] += 1
        shortages = []
        for card in CARDS:
            left, asking = self.state["supply"][card], [s for s in range(self.seats) if due[s][card]]
            if sum(due[s][card] for s in asking) > left:
                alone = len(asking) == 1
                shortages.append({"resource": card, "supply": left, "receiver": asking[0] if alone else None})
                for s in asking:
                    due[s][card] = left if alone else 0
        for s in range(self.seats):
            self.move_cards(s, due[s], 1)
        gains = [{"seat": s, "cards": hand(**due[s])} for s in range(self.seats) if due[s].total()]
        self.log.append({"type": "resources_produced", "hexes": producing, "gains": gains, "shortages": shortages})
        self.to_main(turn, dice)

    def after_discards(self, turn, dice, pending):
        if pending:
            self.state["phase"] = {"type": "discard", "turn": turn, "dice": dice, "pending": pending}
            return
        opened = [h for h, one in enumerate(self.hexes) if one["type"] == "grove" and one["blooms"] < BLOOMS]
        for h in opened:
            self.hexes[h]["blooms"] += 1
        if opened:
            self.tell("blooms_opened", hexes=opened)
        if self.raider_places(turn["active"]) or self.fever_places(turn["active"]):
            self.ours(turn, type="trouble", dice=dice)
        else:
            self.to_main(turn, dice)

    def do_discard(self, seat, move, _chance):
        phase = self.state["phase"]
        self.move_cards(seat, move["cards"], -1)
        self.log.append({"type": "cards_discarded", "seat": seat, "cards": move["cards"]})
        self.after_discards(phase["turn"], phase["dice"], [s for s in phase["pending"] if s != seat])

    def do_move_raider(self, seat, move, chance):
        turn, dice, raider = self.turn(), self.state["phase"]["phase"]["phase"]["dice"], self.game["raiders"][move["raider"]]
        self.tell("raider_moved", seat=seat, raider=move["raider"], origin=raider["hex"], hex=move["hex"])
        raider["hex"] = move["hex"]
        there = self.owners(move["hex"]) | {s for s in range(self.seats) if any(ship["hex"] == move["hex"] for ship in self.ships(s))}
        targets = [s for s in sorted(there) if s != seat and self.cards_of(s)]
        if len(targets) > 1:
            return self.ours(turn, type="raid", dice=dice, raider=move["raider"], targets=targets)
        if targets:
            self.rob(move["raider"], targets[0], chance)
        self.to_main(turn, dice)

    def do_raid(self, _seat, move, chance):
        phase = self.state["phase"]["phase"]["phase"]
        self.rob(phase["raider"], move["seat"], chance)
        self.to_main(self.turn(), phase["dice"])

    def rob(self, raider, victim, chance):
        resources = self.state["players"][victim]["resources"]
        cards = [card for card in CARDS for _ in range(resources[card])]
        card = cards[chance.draw(len(cards))]
        resources[card] -= 1
        self.game["raiders"][raider]["hoard"][card] += 1
        self.tell("raider_robbed", raider=raider, seat=victim, resource=card)
        full = self.game["raiders"][raider]
        if sum(full["hoard"].values()) >= HOARD_FULL:
            for kind, count in full["hoard"].items():
                self.state["supply"][kind] += count
            self.tell("hoard_buried", raider=raider, hoard=full["hoard"])
            full["hex"], full["hoard"] = None, hand()

    def do_bring_fever(self, seat, move, _chance):
        fevers = self.game["fevers"]
        fevers.append(move["hex"])
        ended = fevers.pop(0) if len(fevers) > self.map.most_fevers else None
        self.tell("fever_came", seat=seat, hex=move["hex"], ended=ended)
        self.to_main(self.turn(), self.state["phase"]["phase"]["phase"]["dice"])

    def do_build_road(self, seat, move, _chance):
        self.move_cards(seat, PRICE["road"], -1)
        self.state["roads"][move["edge"]] = seat
        self.log.append({"type": "road_built", "seat": seat, "edge": move["edge"], "source": "purchase"})
        self.award()

    def do_build_settlement(self, seat, move, _chance):
        self.move_cards(seat, PRICE["settlement"], -1)
        self.state["buildings"][move["corner"]] = {"seat": seat, "piece": "settlement"}
        self.log.append({"type": "settlement_built", "seat": seat, "corner": move["corner"], "source": "purchase"})
        self.award()

    def do_build_wharf(self, seat, move, _chance):
        self.move_cards(seat, PRICE["wharf"], -1)
        self.state["buildings"][move["corner"]] = {"seat": seat, "piece": "wharf"}
        self.tell("wharf_built", seat=seat, corner=move["corner"], source="purchase")

    def do_build_ship(self, seat, move, _chance):
        self.move_cards(seat, PRICE["ship"], -1)
        self.add_ship(seat, move["hex"], "purchase")

    def do_load(self, seat, move, _chance):
        self.move_cards(seat, self.price_of(move["cargo"]), -1)
        self.ships(seat)[move["ship"]]["cargo"].append(move["cargo"])
        self.tell("loaded", seat=seat, ship=move["ship"], cargo=move["cargo"])

    def off(self, seat, move, cargo):
        """Of two pieces that are alike the one leaves that came on board first."""
        self.ships(seat)[move["ship"]]["cargo"].remove(cargo)

    def do_throw_away(self, seat, move, _chance):
        self.off(seat, move, move["cargo"])
        self.tell("thrown_away", seat=seat, ship=move["ship"], cargo=move["cargo"])

    def do_trade_supply(self, seat, move, _chance):
        self.move_cards(seat, {move["give"]: move["rate"]}, -1)
        self.move_cards(seat, {move["get"]: 1}, 1)
        self.log.append({"type": "supply_traded", "seat": seat, "give": move["give"], "rate": move["rate"], "get": move["get"]})

    def do_offer_trade(self, seat, move, _chance):
        give, get = move["give"], move["get"]
        offer = {"type": "offer", "give": give, "get": get, "answers": []}
        both = sum(give.values()) and sum(get.values())
        self.state["phase"]["trade"]["offer"] = offer if both else {"type": "request", "give": give, "get": get}
        self.log.append({"type": "offer_made", "seat": seat, "give": give, "get": get})

    def do_cancel_offer(self, seat, _move, _chance):
        self.state["phase"]["trade"]["offer"] = None
        self.log.append({"type": "offer_cancelled", "seat": seat})

    def answer(self, seat, accepted):
        trade = self.state["phase"]["trade"]
        others = [one for one in trade["offer"]["answers"] if one["seat"] != seat]
        trade["offer"]["answers"] = sorted([*others, {"seat": seat, "accepted": accepted}], key=lambda one: one["seat"])
        self.log.append({"type": "offer_accepted" if accepted else "offer_declined", "seat": seat})

    def do_accept_trade(self, seat, _move, _chance):
        trade = self.state["phase"]["trade"]
        trade["proposals"] = [one for one in trade["proposals"] if one["seat"] != seat]
        self.answer(seat, True)

    def do_decline_trade(self, seat, _move, _chance):
        self.answer(seat, False)

    def do_propose_trade(self, seat, move, _chance):
        trade = self.state["phase"]["trade"]
        others = [one for one in trade["proposals"] if one["seat"] != seat]
        trade["proposals"] = sorted([*others, {"seat": seat, "give": move["give"], "get": move["get"]}], key=lambda one: one["seat"])
        if trade["offer"] and "answers" in trade["offer"]:
            trade["offer"]["answers"] = [one for one in trade["offer"]["answers"] if one != {"seat": seat, "accepted": True}]
        self.log.append({"type": "proposal_made", "seat": seat, "give": move["give"], "get": move["get"]})

    def do_withdraw_proposal(self, seat, _move, _chance):
        trade = self.state["phase"]["trade"]
        trade["proposals"] = [one for one in trade["proposals"] if one["seat"] != seat]
        self.log.append({"type": "proposal_withdrawn", "seat": seat})

    def do_confirm_trade(self, seat, move, _chance):
        for card in CARDS:
            flow = move["get"][card] - move["give"][card]
            self.state["players"][seat]["resources"][card] += flow
            self.state["players"][move["seat"]]["resources"][card] -= flow
        self.log.append({"type": "trade_completed", "seat": seat, "partner": move["seat"], "give": move["give"], "get": move["get"]})

    def do_end_turn(self, _seat, _move, _chance):
        turn, dice = self.turn(), self.state["phase"]["dice"]
        number, start = turn["number"] + 1, turn["first"]
        if self.seats < 5:
            return self.new_turn(number, start, (start + number - 1) % self.seats)
        # O-BIG-1.
        k = (number - 1) // 2
        if number % 2 == 0:
            return self.new_turn(number, start, (start + k + 3) % self.seats, dice)
        return self.new_turn(number, start, (start + k) % self.seats)

    def turn_over(self, seat, hex_):
        """R-VOY-143 and the favour of the Tirrun."""
        hidden = self.state["expansion"]["hidden"]
        self.hexes[hex_], hidden[hex_] = hidden[hex_], None
        self.tell("hex_charted", seat=seat, hex=hex_, content=copy.deepcopy(self.hexes[hex_]))
        self.game["players"][seat]["charts"] = min(self.game["players"][seat]["charts"] + 1, COUNTED)

    def do_sail(self, seat, move, _chance):
        ship, end = self.ships(seat)[move["ship"]], move["hex"]
        far = self.distances(ship["hex"])
        # Which of two ways that are equally short is told does not matter to the rules: `same_events` checks it.
        self.tell("sailed", seat=seat, ship=move["ship"], way=(far, ship["hex"], end))
        ship["hex"] = end
        ship["sailed"] += far[end]

    def do_chart(self, seat, move, _chance):
        self.ships(seat)[move["ship"]]["sailed"] += CHARTING
        self.turn_over(seat, move["hex"])

    def do_found(self, seat, move, _chance):
        self.off(seat, move, SETTLERS)
        self.state["buildings"][move["corner"]] = {"seat": seat, "piece": "settlement"}
        self.tell("founded", seat=seat, ship=move["ship"], corner=move["corner"])
        self.award()

    def do_storm(self, seat, move, _chance):
        den = self.hexes[move["hex"]]
        spent, crews = den["crews"], min(self.crews_at(seat, move["hex"]) - den["crews"], GARRISON)
        leave = spent + crews
        for number, ship in enumerate(self.ships(seat)):
            while leave and CREW in ship["cargo"] and ship["hex"] in self.map.beside[move["hex"]]:
                self.off(seat, {"ship": number}, CREW)
                leave -= 1
        self.tell("den_stormed", seat=seat, hex=move["hex"], loser=den["holder"], spent=spent, crews=crews)
        den["holder"], den["crews"] = seat, crews

    def do_land_crew(self, seat, move, _chance):
        self.off(seat, move, CREW)
        self.hexes[move["hex"]]["crews"] += 1
        self.tell("crew_landed", seat=seat, ship=move["ship"], hex=move["hex"])

    def do_chase(self, seat, move, _chance):
        raider = self.game["raiders"][move["raider"]]
        self.off(seat, move, CREW)
        for card, n in raider["hoard"].items():
            self.state["players"][seat]["resources"][card] += n
        self.tell("raider_chased", seat=seat, ship=move["ship"], raider=move["raider"], hoard=raider["hoard"])
        raider["hex"], raider["hoard"] = None, hand()

    def do_give_crate(self, seat, move, _chance):
        village, mine = self.hexes[move["hex"]], self.game["players"][seat]
        people, wanted = village["people"], village["wants"]
        self.off(seat, move, {"type": "crate", "resource": wanted})
        is_first = mine["crates"][people] == 0
        mine["crates"][people] = min(mine["crates"][people] + 1, COUNTED)
        mine["favours"][people] = EARNED
        village["wants"] = CARDS[(CARDS.index(wanted) + 1) % 5]
        facts = {"people": people, "is_first": is_first, "wants": village["wants"]}
        self.tell("crate_given", seat=seat, ship=move["ship"], hex=move["hex"], **facts)

    def do_pick_bloom(self, seat, move, _chance):
        self.hexes[move["hex"]]["blooms"] -= 1
        self.ships(seat)[move["ship"]]["cargo"].append(BLOOM)
        self.tell("bloom_picked", seat=seat, ship=move["ship"], hex=move["hex"])

    def do_cure(self, seat, move, _chance):
        self.off(seat, move, BLOOM)
        self.game["fevers"].remove(move["hex"])
        steps = max(1, len(self.owners(move["hex"])))
        self.game["players"][seat]["cures"] = min(self.game["players"][seat]["cures"] + steps, COUNTED)
        self.tell("cured", seat=seat, ship=move["ship"], hex=move["hex"], steps=steps)

    def use_favour(self, seat, people, ship=None, **cards):
        self.game["players"][seat]["favours"][people] = 0
        self.tell("favour_used", seat=seat, people=people, ship=ship, cards=hand(**cards))

    def do_ask_nerevi(self, seat, move, _chance):
        self.ships(seat)[move["ship"]]["sailed"] = 0
        self.use_favour(seat, "nerevi", move["ship"])

    def do_ask_oskani(self, seat, move, _chance):
        self.ships(seat)[move["ship"]]["cargo"].append({"type": "crate", "resource": move["resource"]})
        self.use_favour(seat, "oskani", move["ship"], **{move["resource"]: 2})

    def do_ask_veluma(self, seat, move, _chance):
        cards = {move["resource"]: min(2, self.state["supply"][move["resource"]])}
        self.move_cards(seat, cards, 1)
        self.use_favour(seat, "veluma", **cards)

    def do_ask_tirrun(self, seat, move, _chance):
        self.use_favour(seat, "tirrun")
        self.turn_over(seat, move["hex"])

    # ---- What a seat sees

    def view(self, seat):
        """O-VIEW-1 to O-VIEW-7 and O-VOY-101: the state without what is hidden, and what follows from it."""
        state, phase, seats = self.state, self.state["phase"], range(self.seats)
        shown = {key: value for key, value in phase.items() if key != "pending"}
        if "turn" in phase:
            shown["turn"] = {key: value for key, value in phase["turn"].items() if key != "bought"}
        if phase["type"] == "discard":
            shown["owed"] = [{"seat": s, "count": self.cards_of(s) // 2} for s in phase["pending"]]
        if phase["type"] == "finished":
            shown |= {"winner": phase["turn"]["active"], "results": self.results()}
        players = [
            {
                "seat": s,
                "colour": state["config"]["colours"][s],
                "resource_cards": self.cards_of(s),
                "development_cards": 0,
                "played": state["players"][s]["played"],
                "roads_left": 15 - state["roads"].count(s),
                "settlements_left": 5 - self.count(s, "settlement"),
                "cities_left": 4 - self.count(s, "wharf"),
                "route_length": self.route(s),
                "public_points": self.points(s),
                "rates": {card: [self.rate(s)] for card in CARDS},
            }
            for s in seats
        ]
        same_as_state = ("rules_version", "board", "robber", "buildings", "roads", "longest_road", "largest_army")
        public = {key: state[key] for key in same_as_state} | {
            "mode": state["config"]["mode"],
            "players": players,
            "supply": {card: ["none", "one", "two_or_more"][min(n, 2)] for card, n in state["supply"].items()},
            "deck_cards": 0,
            "phase": shown,
            "must_act": self.acts(),
            "expansion": {"type": "voyages", "game": self.game},
        }
        nothing = dict.fromkeys(DEVELOPMENT, 0)
        own = {"resources": state["players"][seat]["resources"], "development": nothing, "development_new": nothing, "points": self.points(seat)}
        return {"type": "seat", "seat": seat, "own": own, "public": public}

    def legal(self, seat):
        """O-MOVE-3."""
        phase, cards = self.phase(), self.state["players"][seat]["resources"]
        limit = None
        if phase == "discard" and seat in self.acts():
            limit = {"type": "discard", "count": self.cards_of(seat) // 2, "cards": cards}
        elif phase == "main" and not self.paired():
            if seat in self.acts():
                limit = {"type": "offer_trade", "max_each": self.stack}
            elif self.cards_of(seat):
                limit = {"type": "propose_trade", "cards": cards, "max_each": self.stack}
        moves = [move for move in every_move(self, seat) if verdict(self, seat, move) is None]
        return {"seat": seat, "moves": moves, "limit": limit, "default": self.default(seat, moves) if seat in self.acts() else None}

    def default(self, seat, moves):
        """O-TIME-2 and section 10."""

        def away(places):
            """The lowest one without a building of the player, or else the lowest."""
            return next((h for h in places if seat not in self.owners(h)), places[0])

        def pips(move):
            numbers = [self.hexes[h]["number"] for h in self.map.hexes_at[move["corner"]] if self.kind(h) == "land"]
            return sum(6 - abs(7 - number) for number in numbers)

        match self.phase():
            case "setup_settlement":
                return max(moves, key=pips)  # the first of the best
            case "discard":
                keeps, gone = dict(self.state["players"][seat]["resources"]), hand()
                for _ in range(self.cards_of(seat) // 2):
                    card = max(CARDS, key=keeps.get)
                    keeps[card] -= 1
                    gone[card] += 1
                return {"type": "discard", "cards": gone}
            case "trouble":
                if places := self.raider_places(seat):
                    return wrap("move_raider", raider=0, hex=away(places))
                return wrap("bring_fever", hex=away(self.fever_places(seat)))
            case "raid":
                clockwise = sorted(self.state["phase"]["phase"]["phase"]["targets"], key=lambda s: (s - seat) % self.seats)
                return wrap("raid", seat=max(clockwise, key=self.cards_of))
            case "main":
                return {"type": "end_turn"}
        return moves[0]


# ---- The checks


def wrap(type_, **facts):
    return {"type": "expansion", "move": {"type": "voyages", "move": {"type": type_, **facts}}}


def kind_of(move):
    return move["move"]["move"]["type"] if move["type"] == "expansion" else move["type"]


def every_move(referee, seat):
    """Every move that could be legal for the seat now, in the order of `LegalMoves`, but those that have only limits."""
    hexes, corners = range(len(referee.hexes)), range(len(referee.state["buildings"]))
    edges, phase = range(len(referee.state["roads"])), referee.phase()
    ships, raiders = range(len(referee.ships(seat))), range(len(referee.game["raiders"]))
    match phase:
        case "first_player":
            return [{"type": "roll_first"}]
        case "setup_settlement":
            return [{"type": "place_settlement", "corner": c} for c in corners]
        case "setup_road":
            return [{"type": "place_road", "edge": e} for e in edges] + [wrap("place_ship", hex=h) for h in hexes]
        case "roll":
            return [{"type": "roll_dice"}]
        case "trouble":
            return [wrap("move_raider", raider=r, hex=h) for r in raiders for h in hexes] + [wrap("bring_fever", hex=h) for h in hexes]
        case "raid":
            return [wrap("raid", seat=s) for s in range(referee.seats)]
        case "main":
            moves = [{"type": "build_road", "edge": e} for e in edges] + [{"type": "build_settlement", "corner": c} for c in corners]
            moves += [{"type": "trade_supply", "give": a, "rate": n, "get": b} for a in CARDS for n in (2, 3, 4) for b in CARDS]
            moves.append({"type": "cancel_offer"})
            for other in range(referee.seats):
                if terms := referee.agreed(other):
                    moves.append({"type": "confirm_trade", "seat": other, "give": terms[0], "get": terms[1]})
            moves.append({"type": "end_turn"})
            offer = referee.state["phase"]["trade"]["offer"]
            if offer and offer["type"] == "offer":
                terms = {"turn": referee.turn()["number"], "give": offer["give"], "get": offer["get"]}
                moves += [{"type": "accept_trade", **terms}, {"type": "decline_trade", **terms}]
            moves.append({"type": "withdraw_proposal"})
            moves += [wrap("build_wharf", corner=c) for c in corners] + [wrap("build_ship", hex=h) for h in hexes]
            moves += [wrap("load", ship=s, cargo=c) for s in ships for c in CARGO[:-1]]
            moves += [wrap("throw_away", ship=s, cargo=c) for s in ships for c in CARGO]
            moves += [wrap("sail", ship=s, hex=h) for s in ships for h in hexes]
            moves += [wrap("chart", ship=s, hex=h) for s in ships for h in hexes]
            moves += [wrap("found", ship=s, corner=c) for s in ships for c in corners]
            moves += [wrap("storm", hex=h) for h in hexes]
            moves += [wrap(kind, ship=s, hex=h) for kind in ("land_crew", "give_crate", "pick_bloom", "cure") for s in ships for h in hexes]
            moves += [wrap("chase", ship=s, raider=r) for s in ships for r in raiders]
            moves += [wrap("ask_nerevi", ship=s) for s in ships] + [wrap("ask_oskani", ship=s, resource=card) for s in ships for card in CARDS]
            return moves + [wrap("ask_veluma", resource=card) for card in CARDS] + [wrap("ask_tirrun", hex=h) for h in hexes]
    return []


def wild(referee, seat, luck):
    """Any move with any data, mostly around the ships of the seat, where something could be right about it."""
    state, ships = referee.state, referee.ships(seat)
    number = luck.randrange(4 if luck.random() < 0.1 or not ships else len(ships))
    ship = ships[number] if number < len(ships) else None
    around = [ship["hex"], *referee.map.beside[ship["hex"]]] if ship else [0]
    sites = [h for h in around if referee.kind(h) in ("den", "village", "grove")]
    raiders = [raider["hex"] for raider in referee.game["raiders"] if raider["hex"] is not None]
    hex_ = luck.choice([*around, *around, *sites * 5, *raiders, *referee.game["fevers"], *luck.choices(range(len(referee.hexes)), k=5)])
    corner = luck.choice([*referee.map.corners[around[0]], *luck.choices(range(len(state["buildings"])), k=3)])
    if luck.random() < 0.02:
        hex_, corner = len(referee.hexes) + luck.randrange(20), len(state["buildings"]) + luck.randrange(20)
    raider, card = luck.randrange(2) if luck.random() < 0.2 else 0, luck.choice([*CARDS, min(CARDS, key=state["supply"].get)])
    cargo = luck.choice(ship["cargo"] if ship and ship["cargo"] and luck.random() < 0.5 else CARGO)
    data = {"ship": number, "hex": hex_, "corner": corner, "raider": raider, "resource": card, "seat": luck.randrange(6), "cargo": cargo}
    needs = {"build_wharf": ["corner"], "load": ["ship", "cargo"], "throw_away": ["ship", "cargo"], "found": ["ship", "corner"]}
    needs |= {"chase": ["ship", "raider"], "ask_nerevi": ["ship"], "ask_oskani": ["ship", "resource"], "ask_veluma": ["resource"]}
    needs |= {"move_raider": ["raider", "hex"], "raid": ["seat"]}
    needs |= dict.fromkeys(("place_ship", "build_ship", "storm", "ask_tirrun", "bring_fever"), ["hex"])
    roll = luck.random()
    if roll < 0.02:  # a wrong shape
        strange = {"type": "expansion", "move": {"type": "mareas", "move": {"type": "strike"}}}
        return luck.choice([strange, wrap("sail", ship=4, hex=3), wrap("chase", ship=0, raider=2), wrap("load", ship=0, cargo=BLOOM), wrap("storm", hex=100)])
    owed = [people for people, n in referee.game["players"][seat]["favours"].items() if n]
    if roll < 0.12 and owed and referee.phase() == "main":
        kind = "ask_" + luck.choice(owed)
        return wrap(kind, **{key: data[key] for key in needs[kind]})
    if roll < 0.75 and referee.phase() == "setup_settlement":
        taken = [c for c, building in enumerate(state["buildings"]) if building]
        near = [n for c in taken for n in (c, *referee.map.next_to[c])]
        return {"type": "place_settlement", "corner": luck.choice([corner, *near])}
    if roll < 0.75:
        # In a phase of its own, one of its own moves half of the time.
        own = {"trouble": ["move_raider", "bring_fever"], "raid": ["raid"], "setup_road": ["place_ship"]}.get(referee.phase(), OURS)
        kind = luck.choice(own if luck.random() < 0.5 else OURS)
        return wrap(kind, **{key: data[key] for key in needs.get(kind, ["ship", "hex"])})
    turn = referee.turn() or {"number": 1}
    most = max(CARDS, key=state["players"][seat]["resources"].get)
    one, two = hand(**{card: luck.randint(1, 3)}), hand(**{CARDS[CARDS.index(card) - 1]: 1})
    terms = {"turn": turn["number"] + (luck.random() < 0.1), "give": one, "get": two}
    return luck.choice([
        {"type": "build_city", "corner": corner}, {"type": "buy_development"}, {"type": "play_knight"}, {"type": "play_monopoly", "resource": card},
        {"type": "play_year_of_plenty", "cards": hand(wood=2)}, {"type": "play_road_building"}, {"type": "move_robber", "hex": 3}, {"type": "steal", "seat": 1},
        {"type": "build_settlement", "corner": corner}, {"type": "place_settlement", "corner": corner}, {"type": "roll_dice"}, {"type": "roll_first"},
        {"type": "build_road", "edge": luck.randrange(len(state["roads"]) + 2)}, {"type": "place_road", "edge": luck.randrange(len(state["roads"]) + 2)},
        {"type": "trade_supply", "give": most, "rate": luck.choice([2, 3, 4, 5, referee.rate(seat)]), "get": card}, {"type": "end_turn"},
        {"type": "discard", "cards": hand(**{card: luck.randint(3, 5)})}, {"type": "accept_trade", **terms}, {"type": "decline_trade", **terms},
        {"type": "propose_trade", **terms}, {"type": "withdraw_proposal"}, {"type": "cancel_offer"},
        {"type": "confirm_trade", "seat": luck.randrange(referee.seats), "give": one, "get": two},
    ])  # fmt: skip


def verdict(referee, seat, move):
    """The code, the rule and the case, or None for a legal move."""
    try:
        referee.check(seat, move)
    except No as no:
        return no.args
    return None


def same(a, b, what):
    if a == b:
        return
    where = "$"
    while type(a) is type(b) and isinstance(a, dict | list) and (a.keys() == b.keys() if isinstance(a, dict) else len(a) == len(b)):
        key = next(k for k in (a if isinstance(a, dict) else range(len(a))) if a[k] != b[k])
        a, b, where = a[key], b[key], f"{where}.{key}"
    raise AssertionError(f"{what}: {where} is {json.dumps(a)[:300]}, and the rules give {json.dumps(b)[:300]}")


def same_events(told, log, referee):
    """The way of a ship may be any shortest one."""
    log = copy.deepcopy(log)
    for one, right in zip(told, log, strict=False):
        event = right["event"]["event"] if right["type"] == "expansion" else {}
        if event.get("type") == "sailed" and one["type"] == "expansion":
            (far, start, end), way = event["way"], one["event"]["event"].get("way", [])
            assert way[0] == start and way[-1] == end and [far.get(h) for h in way] == list(range(far[end] + 1)), f"a wrong way {way}"
            assert all(b in referee.map.beside[a] for a, b in zip(way, way[1:], strict=False)), f"a way with a gap {way}"
            event["way"] = way
    same(told, log, "events")


def promises(referee):
    """Section 11, asked of the state alone."""
    state, game, roads = referee.state, referee.game, referee.state["roads"]
    for card in CARDS:
        held = sum(p["resources"][card] for p in state["players"]) + sum(raider["hoard"][card] for raider in game["raiders"])
        assert state["supply"][card] + held == referee.stack, "INV-1"
    for corner, building in enumerate(state["buildings"]):
        if building:
            assert referee.on_land(corner) and referee.free(corner), "INV-3 or INV-VOY-103"
            assert building["piece"] == "settlement" or referee.at_sea(corner), "INV-VOY-103"
    for seat, player in enumerate(game["players"]):
        built = {c for c, building in enumerate(state["buildings"]) if building and building["seat"] == seat}
        mine = {e for e, owner in enumerate(roads) if owner == seat}
        while joined := {e for e in mine if built & set(referee.map.edges[e])}:
            mine -= joined
            built |= {c for e in joined for c in referee.map.edges[e]}
        assert not mine, "INV-3: roads without a building"
        ships, wharves = player["ships"], referee.count(seat, "wharf")
        assert referee.count(seat, "settlement") <= 5 and len(ships) <= wharves <= 4 and roads.count(seat) <= 15, "INV-VOY-101"
        assert len({ship["hex"] for ship in ships}) == len(ships), "INV-VOY-102"
        assert all(referee.load_of(ship["cargo"]) <= HOLDS for ship in ships), "INV-VOY-102"
        assert all(referee.kind(ship["hex"]) == "sea" for ship in ships), "INV-VOY-103"
    lairs = [raider["hex"] for raider in game["raiders"] if raider["hex"] is not None]
    assert len(set(lairs)) == len(lairs) and all(referee.kind(h) == "sea" for h in lairs), "INV-VOY-103"
    for one in referee.hexes:
        assert one["type"] != "den" or 1 <= one["crews"] <= GARRISON, "INV-VOY-104"
        assert one["type"] != "grove" or 0 <= one["blooms"] <= BLOOMS, "INV-VOY-106"
    fevers = game["fevers"]
    assert len(set(fevers)) == len(fevers) <= referee.map.most_fevers and all(referee.kind(h) == "land" for h in fevers), "INV-VOY-105"
    if turn := referee.turn():
        assert (referee.points(turn["active"]) >= referee.map.points) == (referee.phase() == "finished"), "INV-10"


def look(referee, state, luck):
    """INV-4, INV-5, INV-11 and INV-VOY-107 for one seat, and for who must act. `state` is the engine's own."""
    twin = copy.deepcopy(state)
    hidden = twin["expansion"]["hidden"]
    under = [h for h, one in enumerate(hidden) if one]
    for h, one in zip(under, luck.sample([hidden[h] for h in under], len(under)), strict=True):
        hidden[h] = one
    for seat in {luck.randrange(referee.seats), *referee.acts()}:
        viewer = {"type": "seat", "seat": seat}
        view = call("engine_view", {"state": state, "viewer": viewer})["view"]
        assert view == call("engine_view", {"state": twin, "viewer": viewer})["view"], "INV-5: a view tells what is hidden"
        same(view, referee.view(seat), f"the view of seat {seat}")
        legal, right = call("engine_legal", {"view": view})["legal"], referee.legal(seat)
        for move in legal["moves"]:
            assert move in right["moves"], f"INV-4: seat {seat} is offered {move}, and the rules give {verdict(referee, seat, move)}"
        for move in right["moves"]:
            assert move in legal["moves"], f"INV-4: seat {seat} is not offered {move}"
        same(legal, right, f"engine_legal of seat {seat}")
    everyone = call("engine_view", {"state": state, "viewer": {"type": "spectator"}})["view"]
    same(everyone, {"type": "spectator", "public": referee.view(0)["public"]}, "the view of a spectator")


def talk(referee, luck):
    """An offer or a proposal by chance, inside the limits. Bots make few."""
    seat = luck.randrange(referee.seats)
    give, get = hand(), hand()
    for card in CARDS:
        side = luck.choice([give, get, None, None])
        most = referee.state["players"][seat]["resources"][card] if side is give and luck.random() < 0.9 else 3
        if side is not None:
            side[card] = luck.randint(0, most)
    both = sum(give.values()) and sum(get.values())
    if seat == referee.turn()["active"]:
        return (seat, {"type": "offer_trade", "give": give, "get": get}) if sum(give.values()) or sum(get.values()) else None
    move = {"type": "propose_trade", "turn": referee.turn()["number"], "give": give, "get": get}
    return (seat, move) if both and verdict(referee, seat, move) is None else None


def hoard(referee, seat):
    """Keeps every card of the scarcest kind, until the supply has none: nobody plays so, and rules wait for it."""
    cards, scarce = referee.state["players"][seat]["resources"], min(CARDS, key=referee.state["supply"].get)
    if referee.phase() == "discard":
        rest, gone = referee.cards_of(seat) // 2, hand()
        for card in sorted(CARDS, key=lambda card: card == scarce):
            gone[card] = min(cards[card], rest)
            rest -= gone[card]
        return {"type": "discard", "cards": gone}
    trades = [{"type": "trade_supply", "give": card, "rate": referee.rate(seat), "get": scarce} for card in CARDS if card != scarce]
    return next((move for move in trades if verdict(referee, seat, move) is None), {"type": "end_turn"})


def siege(referee, seat, moves):
    """Brings the crews of two ships or more to one den until a storm fills it. Bots storm as soon as they can."""
    by_kind = collections.defaultdict(list)
    for move in moves:
        by_kind[kind_of(move)].append(move)
    targets = [(move, move["move"]["move"]["hex"]) for move in by_kind["storm"]]
    storms = [move for move, h in targets if referee.crews_at(seat, h) >= referee.hexes[h]["crews"] + GARRISON]
    crews = [move for move in by_kind["load"] if move["move"]["move"]["cargo"] == CREW]
    trades = [move for move in by_kind["trade_supply"] if move["get"] in ("wheat", "ore") and move["give"] in ("wood", "brick", "wool")]
    other = [move for move in by_kind["throw_away"] if move["move"]["move"]["cargo"] != CREW]
    for some in (storms, by_kind["land_crew"], other, by_kind["build_ship"], crews, trades):
        if some:
            return some[0]
    dens = [h for h, one in enumerate(referee.hexes) if one["type"] == "den" and one["holder"] != seat]
    ends = [n for h in dens[:1] for n in referee.map.beside[h] if referee.kind(n) == "sea"]
    far = [referee.distances(end) for end in ends]
    homes = [h for h in range(len(referee.hexes)) if referee.kind(h) == "sea" and seat in referee.owners(h)]
    home = [referee.distances(h) for h in homes]
    for number, ship in enumerate(referee.ships(seat)):
        ways = far if ship["cargo"].count(CREW) == HOLDS else home

        def steps(hex_, ways=ways):
            return min((way.get(hex_, 99) for way in ways), default=99)

        sails = [move for move in by_kind["sail"] if move["move"]["move"]["ship"] == number]
        best = min(sails, key=lambda move: steps(move["move"]["move"]["hex"]), default=None)
        if best and steps(best["move"]["move"]["hex"]) < steps(ship["hex"]):
            return best
    return {"type": "end_turn"}


def next_move(referee, state, luck, levels, chance, hoarding, besieger):
    """As the server does: first everybody who may answer an offer, then who must act. Sometimes chance plays."""
    acting, seats = referee.acts(), range(referee.seats)
    main = referee.phase() == "main"
    if hoarding and (main or referee.phase() == "discard"):
        return acting[0], hoard(referee, acting[0])
    if main and acting[0] == besieger and "dens" in referee.map.missions and len(referee.ships(besieger)) > 1 and luck.random() > chance / 4:
        return besieger, siege(referee, besieger, referee.legal(besieger)["moves"])
    if main and not referee.paired() and luck.random() < chance / 4 and (said := talk(referee, luck)):
        return said
    open_ = main and (state["phase"]["trade"]["offer"] or state["phase"]["trade"]["proposals"])
    for seat in [s for s in seats if open_ and s not in acting] + [luck.choice(acting)]:
        view = call("engine_view", {"state": state, "viewer": {"type": "seat", "seat": seat}})["view"]
        if luck.random() < chance and (moves := call("engine_legal", {"view": view})["legal"]["moves"]):
            # First the kind, or a hundred roads and hexes hide the rest.
            kinds = sorted({kind_of(move) for move in moves})
            kind = luck.choices(kinds, [5 if kind in RARE else 1 for kind in kinds])[0]
            some = [move for move in moves if kind_of(move) == kind]
            crews = [move for move in some if kind == "load" and move["move"]["move"]["cargo"] == CREW]
            return seat, luck.choice(crews if crews and luck.random() < 0.5 else some)
        if move := call("engine_bot", {"view": view, "level": levels[seat], "entropy": luck.randbytes(8).hex()})["move"]:
            return seat, move
    raise AssertionError("a bot that must act has no move")


def refused(referee, state, seat, move, tally):
    """A wild move gets the error of the referee, or is legal for both."""
    answer = call("engine_apply", {"state": state, "seat": seat, "move": move, "entropy": "00" * 8})
    got = (answer["error"]["code"], answer["error"]["rule"]) if answer["type"] == "error" else None
    want = verdict(referee, seat, move)
    assert got == (want and want[:2]), f"INV-4: seat {seat} gets {got} for {json.dumps(move)}, and the rules give {want}"
    if want:
        tally["error", want[0], want[1], kind_of(move), want[2]] += 1


def play(seed, tally):
    luck = random.Random(seed)
    scenario, seats = SCENARIOS[seed % 5], [4, 3, 6, 4, 5][seed // 5 % 5]
    config = {"mode": "variable", "colours": luck.sample(COLOURS[: 4 if seats < 5 else 6], seats)}
    entropy = luck.randbytes(700).hex()
    new = {"config": config, "entropy": entropy, "expansion": {"type": "voyages", "scenario": scenario}}
    short = {"code": "not_enough_entropy", "rule": "O-RAND-6"}
    same(call("engine_new", new | {"entropy": entropy[2:]}), {"type": "error", "error": short}, "engine_new with 699 bytes")
    state = call("engine_new", new)["state"]
    referee = Referee(config, scenario, entropy)
    same(state, referee.state, "engine_new")
    levels, chance = [luck.choice(LEVELS) for _ in range(seats)], luck.choice([0.02, 0.1, 0.3, 0.6])
    log, hoarding, besieger = [], luck.choice([0, 0, 0, 300]), luck.choice([None, 0])
    while referee.phase() != "finished":
        assert len(log) < 6000, "the game does not end"
        if luck.random() < 0.25:
            look(referee, state, luck)
        for _ in range(3):
            seat = luck.choice(referee.acts()) if luck.random() < 0.8 else luck.randrange(seats)
            refused(referee, state, seat, wild(referee, seat, luck), tally)
        # Hoarding begins when somebody can ask the Veluma for a card that is not there, or without them after a while.
        owed = any(player["favours"]["veluma"] for player in referee.game["players"]) or "trust" not in referee.map.missions
        hoards = hoarding > 0 and owed and len(log) > 60
        hoarding -= hoards
        seat, move = next_move(referee, state, luck, levels, chance, hoards, besieger)
        assert verdict(referee, seat, move) is None, f"INV-4: seat {seat} makes the illegal move {move}: {verdict(referee, seat, move)}"
        bytes_ = luck.randbytes(8).hex()
        answer = call("engine_apply", {"state": state, "seat": seat, "move": move, "entropy": bytes_})
        assert answer["type"] == "ok", f"INV-4: {move} is refused: {answer}"
        referee.play(seat, move, bytes_)
        state = answer["state"]
        same(state, referee.state, f"after {json.dumps(move)} of seat {seat}")
        audiences = [{"type": "seat", "seat": s} for s in range(seats)] + [{"type": "spectator"}]
        same([{k: v for k, v in one.items() if k != "events"} for one in answer["deliveries"]], audiences, "deliveries")
        for delivery in answer["deliveries"]:
            same_events(delivery["events"], referee.log, referee)
        promises(referee)
        log.append((seat, move, bytes_))
        tally["move", kind_of(move)] += 1
        for event in referee.log:
            tally["event", event["event"]["event"]["type"] if event["type"] == "expansion" else event["type"]] += 1
            for fact in facts(event):
                tally["fact", fact] += 1
    look(referee, state, luck)
    refused(referee, state, 0, wild(referee, 0, luck), tally)
    again = call("engine_new", new)["state"]
    for seat, move, bytes_ in log:
        again = call("engine_apply", {"state": again, "seat": seat, "move": move, "entropy": bytes_})["state"]
    assert again == state, "INV-7: the log gives another end"
    tally["moves",] += len(log)
    tally["games", scenario, f"{seats} players"] += 1


# ---- What came up


FACTS = {
    "production: the supply is short, and one player gets the rest": lambda e: any(one["receiver"] is not None for one in e.get("shortages", [])),
    "production: the supply is short, and nobody gets any": lambda e: any(one["receiver"] is None for one in e.get("shortages", [])),
    "the longest road goes back to nobody": lambda e: e["type"] == "award_changed" and e["holder"] is None,
    "the longest road goes from one player to another": lambda e: e["type"] == "award_changed" and None not in (e["previous"], e["holder"]),
    "a den is taken from another player": lambda e: e["type"] == "den_stormed" and e["loser"] is not None,
    "a storm leaves the most crews": lambda e: e["type"] == "den_stormed" and e["crews"] == GARRISON,
    "an old fever ends for a new one": lambda e: e["type"] == "fever_came" and e["ended"] is not None,
    "a cure helps one player or nobody": lambda e: e["type"] == "cured" and e["steps"] == 1,
    "a cure helps several players": lambda e: e["type"] == "cured" and e["steps"] > 1,
    "a chase brings a hoard": lambda e: e["type"] == "raider_chased" and any(e["hoard"].values()),
    "a hoard is buried": lambda e: e["type"] == "hoard_buried",
    "a raider comes out of hiding": lambda e: e["type"] == "raider_moved" and e["origin"] is None,
    "the Veluma have only one card": lambda e: e["type"] == "favour_used" and e["people"] == "veluma" and sum(e["cards"].values()) == 1,
    "a second crate for the same people": lambda e: e["type"] == "crate_given" and not e["is_first"],
}


def facts(event):
    inner = event["event"]["event"] if event["type"] == "expansion" else event
    return [fact for fact, holds in FACTS.items() if holds(inner)]


def section(number):
    return RULES.split(f"\n## {number}.")[1].split("\n## ")[0]


def rows_of_errors():
    """Section 12: the code, the rule and the moves of each row. A row that names no move is about any."""
    code = None
    for line in section(12).splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 3 or cells[0].startswith("-") or cells[0] == "Code":
            continue
        code = cells[0].strip("`") or code
        yield code, cells[2], cells[1], [name for name in re.findall(r"`(\w+)`", cells[1]) if name in OURS or name.startswith(("place_", "build_"))]


def show(tally):
    """Everything of the contract with how often it came up, and the cases of the errors as the referee tells them apart."""
    never = []

    def line(count, what):
        print(f"  {count:8} {what}")
        if not count:
            never.append(what)

    for key, count in sorted(tally.items()):
        if key[0] == "games":
            line(count, " ".join(key))
    for move in BASE + OURS:
        line(tally["move", move], f"move {move}")
    ours = re.findall(r"`(\w+)`", " ".join(row.split("|")[2] for row in section(13).splitlines() if row.startswith("| `")))
    seen = {key[1] for key in tally if key[0] == "event"}
    for event in sorted(seen | set(ours)):
        line(tally["event", event], f"event {event}")
    for fact in FACTS:
        line(tally["fact", fact], f"fact {fact}")
    for code, rule, case, moves in rows_of_errors():
        hits = [n for key, n in tally.items() if key[:3] == ("error", code, rule) and (not moves or key[3] in moves)]
        line(sum(hits), f"row {code} {rule}: {case}")
    for key, count in sorted((key, count) for key, count in tally.items() if key[0] == "error"):
        print(f"  {count:8} {' '.join(key[:4])}{': ' if key[4] else ''}{key[4]}")
    print(f"never came up: {'; '.join(never) or 'nothing'}")


def main():
    global CASES
    start, games = int(sys.argv[1]), int(sys.argv[2])
    if len(sys.argv) > 3:
        CASES = open(sys.argv[3], "wb")
    tally = collections.Counter()
    for seed in range(start, start + games):
        try:
            play(seed, tally)
        except AssertionError as error:
            sys.exit(f"voyages: seed {seed}, after {tally['moves',]} moves of earlier games: {error}")
    if os.environ.get("SHOW"):
        show(tally)
    print(f"voyages: {games} games, {tally['moves',]} moves, the same as the second implementation of the rules")


if __name__ == "__main__":
    main()
