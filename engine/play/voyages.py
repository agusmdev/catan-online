#!/usr/bin/env python3
"""Whole games of Voyages through the real exports, against a second implementation of the rules.

    voyages.py FIRST GAMES [CASES_FILE]

Bots and chance play each seed: another scenario and number of players each time. After every move

- the state and every event are what `Referee` gives, which is written from contracts/voyages.md and rules.md and asks
  nothing of the engine: not a table, not a number;
- `engine_legal` lists what the referee allows, and random moves get the error that the referee gives;
- the promises of section 11 hold, a view hides what it must, and it stays the same when the hidden hexes change.

At the end the log gives the same bytes again (INV-7). With CASES_FILE the calls are saved for parity/wasm.mjs, which
must give the same bytes (INV-6). A failure prints the seed, the move and the difference. It needs dist/libengine.so.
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
MISSIONS = ["charts", "dens", "blooms", "trust"]
PEOPLES = ["nerevi", "oskani", "veluma", "tirrun"]
GIVES = {"forest": "wood", "hills": "brick", "pasture": "wool", "fields": "wheat", "mountains": "ore"}
SCENARIOS = ["first_light", "watchfires", "moon_gardens", "four_hearths", "whole_horizon"]
LEVELS = ["easy", "medium", "hard"]
COLOURS = ["blue", "red", "orange", "white", "green", "brown"]
PRICE = {
    "road": {"wood": 1, "brick": 1},
    "settlement": {"wood": 1, "brick": 1, "wool": 1, "wheat": 1},
    "wharf": {"brick": 1, "ore": 2},
    "ship": {"wood": 1, "wool": 1},
    "settlers": {"wood": 1, "brick": 1, "wool": 1, "wheat": 1},
    "crew": {"wheat": 1, "ore": 1},
}
POINTS_AT = {"charts": [3, 6, 10], "dens": [1, 3, 5], "blooms": [1, 3, 5], "trust": [1, 3, 5]}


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
        self.pools = {
            region: [int(n) for n in counts.split("|")] for region, counts in re.findall(rf"\| {size} \| (near|far) \| ([\d| ]+) \|\n", part + "\n")
        }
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
    """A move that is not legal: the code and the rule of contracts/engine.md."""


def need(holds, code, rule):
    if not holds:
        raise No(code, rule)


class Referee:
    def __init__(self, config, scenario, entropy):
        self.map = Map(scenario, len(config["colours"]))
        self.scenario = scenario
        self.seats = len(config["colours"])
        self.stack = 19 if self.seats < 5 else 24
        self.state = self.new(config, Bytes(entropy))
        self.log = []

    def new(self, config, chance):
        """Section 4 and O-VOY-3."""
        m, terrains = self.map, ["mountains", "forest", "pasture", "hills", "fields"]
        homes = m.signs.count("h")
        home = list(zip(chance.shuffled(first(terrains, homes)), chance.shuffled([6, 8, 5, 9, 4, 10, 3, 11, 6, 8, 5, 9, 4, 10, 3, 11, 2, 12, 5, 9, 4, 10, 6, 8][:homes]), strict=True))
        regions = {}
        for region in ("near", "far"):
            sea, land, den, village, grove = m.pools.get(region, [0] * 5)
            kinds = chance.shuffled(["sea"] * sea + ["land"] * land + ["den"] * den + ["village"] * village + ["grove"] * grove)
            grounds = list(zip(chance.shuffled(first(terrains, land + den)), chance.shuffled(first([8, 5, 10, 3, 9, 6, 4, 11, 2, 12], land + den)), strict=True))
            strengths = chance.shuffled(first([2, 3], den))
            contents = []
            for kind in kinds:
                if kind == "sea":
                    contents.append({"type": "sea"})
                elif kind in ("land", "den"):
                    terrain, number = grounds.pop(0)
                    one = {"type": kind, "terrain": terrain, "number": number}
                    contents.append(one | ({"strength": strengths.pop(0), "crews": [0] * 6} if kind == "den" else {}))
                else:
                    contents.append({"type": kind} | ({"blooms": self.seats} if kind == "grove" else {}))
            regions[region[0]] = contents
        peoples, wishes = chance.shuffled(PEOPLES), chance.shuffled(CARDS)
        for one in regions["n"] + regions["f"]:
            if one["type"] == "village":
                one |= {"people": peoples.pop(0), "wants": wishes.pop(0)}
        hexes, hidden = [], []
        for sign in m.signs:
            under = regions[sign].pop(0) if sign in regions else None
            if sign == "h":
                terrain, number = home.pop(0)
                hexes.append({"type": "land", "terrain": terrain, "number": number})
            else:
                hexes.append({"type": {".": "sea", "S": "infirmary"}.get(sign, "uncharted")})
            hidden.append(under)
        nobody = dict.fromkeys(["knight", "victory_point", "road_building", "year_of_plenty", "monopoly"], 0)
        played = {kind: 0 for kind in nobody if kind != "victory_point"}
        sailor = {"silver": 2, "ships": [], "steps": dict.fromkeys(MISSIONS, 0), "crates": dict.fromkeys(PEOPLES, 0)}
        return {
            "rules_version": 1, "config": config, "board": {"hexes": hexes, "ports": []}, "robber": m.signs.index("."),
            "buildings": [None] * len(m.hexes_at), "roads": [None] * len(m.edges),
            "players": [{"resources": hand(), "development": dict(nobody), "played": dict(played)} for _ in range(self.seats)],
            "supply": dict.fromkeys(CARDS, self.stack), "deck": [], "longest_road": None, "largest_army": None,
            "phase": {"type": "first_player", "round": [{"seat": s, "dice": None} for s in range(self.seats)]},
            "expansion": {
                "type": "voyages",
                "game": {
                    "scenario": self.scenario, "players": [copy.deepcopy(sailor) for _ in range(self.seats)],
                    "banners": dict.fromkeys(MISSIONS), "raiders": [None] * m.raiders, "cards_bought": 0,
                },
                "hidden": hidden,
            },
        }  # fmt: skip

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

    def friend(self, seat, people):
        return self.game["players"][seat]["crates"][people] > 0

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

    def wharf_at(self, seat, hex_):
        return any(self.state["buildings"][c] == {"seat": seat, "piece": "wharf"} for c in self.map.corners[hex_])

    def is_at(self, seat, hex_):
        """R-VOY-27: a ship on the hex, or a building around it."""
        ships = any(ship["hex"] == hex_ for ship in self.game["players"][seat]["ships"])
        return ships or any(b and b["seat"] == seat for b in (self.state["buildings"][c] for c in self.map.corners[hex_]))

    def pays(self, seat, price):
        return all(self.state["players"][seat]["resources"][card] >= n for card, n in price.items())

    def points(self, seat):
        total = self.count(seat, "settlement") + 2 * self.count(seat, "wharf")
        for mission in MISSIONS:
            total += sum(self.game["players"][seat]["steps"][mission] >= step for step in POINTS_AT[mission])
            total += self.game["banners"][mission] == seat
        return total

    @staticmethod
    def room(cargo):
        return sum(2 if one["type"] == "settlers" else 1 for one in cargo)

    def distances(self, start):
        """R-VOY-41: how far each hex is. Nobody passes a raider or goes on along an uncharted coast."""
        far, edge = {start: 0}, [start]
        while edge:
            following = []
            for h in edge:
                closed = h in self.game["raiders"] or any(self.kind(n) == "uncharted" for n in self.map.beside[h])
                if h != start and closed:
                    continue
                for n in self.map.beside[h]:
                    if self.kind(n) == "sea" and n not in far:
                        far[n] = far[h] + 1
                        following.append(n)
            edge = following
        return far

    # ---- Whether a move is legal

    def check(self, seat, move):
        """Raises No for the first check of O-MOVE-1 that fails."""
        state, phase = self.state, self.phase()
        need(phase != "finished", "game_finished", "O-MOVE-1")
        ours = move["type"] == "expansion"
        kind = move["move"]["move"]["type"] if ours else move["type"]
        body = move["move"]["move"] if ours else move
        turn = self.turn()
        mine = turn is not None and turn["active"] == seat
        early = phase in ("roll", "discard", "move_raider", "raid", "voyage")
        if kind == "place_ship":
            need(phase == "setup_road" and state["phase"]["round"] == 1, "wrong_phase", "O-MOVE-1")
            need(state["phase"]["active"] == seat, "seat_may_not_act", "R-SET-1")
        elif kind in ("sail", "fair_wind", "found", "land_crew", "give_crate", "pick_bloom", "deliver_bloom", "chase", "move_raider", "raid"):
            need(phase == (kind if kind in ("move_raider", "raid") else "voyage"), "wrong_phase", "O-MOVE-1")
            need(mine, "seat_may_not_act", "R-TURN-6")
        elif ours:
            need(phase == "main" or (kind == "throw_away" and phase == "voyage"), "wrong_phase", "R-TURN-3" if early else "O-MOVE-1")
            need(mine, "seat_may_not_act", "R-TURN-6")
        else:
            return self.check_base(seat, move, phase, mine, early)
        return getattr(self, "check_" + kind)(seat, body)

    def check_base(self, seat, move, phase, mine, early):
        state, kind = self.state, move["type"]
        where = {
            "roll_first": ["first_player"], "place_settlement": ["setup_settlement"], "place_road": ["setup_road"], "roll_dice": ["roll"],
            "discard": ["discard"], "move_robber": [], "steal": [], "end_turn": ["main", "voyage"],
            "play_knight": ["roll", "main"], "play_road_building": ["roll", "main"], "play_monopoly": ["roll", "main"],
        }.get(kind, ["main"])  # fmt: skip
        paid = kind in ("build_road", "build_settlement", "build_city", "buy_development", "trade_supply") or "trade" in kind or kind in ("cancel_offer", "withdraw_proposal")
        need(phase in where, "wrong_phase", "R-TURN-3" if early and paid else "O-MOVE-1")
        answer = kind in ("accept_trade", "decline_trade", "propose_trade", "withdraw_proposal")
        between = answer or kind in ("offer_trade", "cancel_offer", "confirm_trade")
        if phase == "main" and between:
            need(not (self.seats > 4 and self.turn()["number"] % 2 == 0), "seat_may_not_act", "R-BIG-10")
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
        cards = state["players"][seat]["resources"]
        if kind == "place_settlement":
            corner = move["corner"]
            need(corner < len(state["buildings"]), "malformed_move", "O-MOVE-1")
            need(state["buildings"][corner] is None and self.on_land(corner), "illegal_target", "R-SET-3")
            need(self.free(corner), "illegal_target", "R-BLD-6")
            need(state["phase"]["round"] == 2 or self.at_sea(corner), "illegal_target", "R-VOY-13")
        elif kind == "place_road":
            edge = move["edge"]
            need(edge < len(state["roads"]), "malformed_move", "O-MOVE-1")
            need(state["phase"]["round"] == 2, "illegal_target", "R-VOY-13")
            need(self.open_edge(edge) and state["phase"]["settlement"] in self.map.edges[edge], "illegal_target", "R-SET-4")
        elif kind == "build_road":
            edge = move["edge"]
            need(edge < len(state["roads"]), "malformed_move", "O-MOVE-1")
            need(state["roads"].count(seat) < 15, "nothing_left", "R-BLD-2")
            need(self.open_edge(edge), "illegal_target", "R-BLD-3")
            joins = any(
                (state["buildings"][c]["seat"] == seat if state["buildings"][c] else self.own_road(seat, c)) for c in self.map.edges[edge]
            )
            need(joins, "illegal_target", "R-BLD-4")
            need(self.pays(seat, PRICE["road"]), "not_enough_cards", "R-BLD-1")
        elif kind == "build_settlement":
            corner = move["corner"]
            need(corner < len(state["buildings"]), "malformed_move", "O-MOVE-1")
            need(self.count(seat, "settlement") < 5, "nothing_left", "R-BLD-2")
            need(state["buildings"][corner] is None and self.on_land(corner) and self.own_road(seat, corner), "illegal_target", "R-BLD-5")
            need(self.free(corner), "illegal_target", "R-BLD-6")
            need(self.pays(seat, PRICE["settlement"]), "not_enough_cards", "R-BLD-1")
        elif kind == "build_city":
            need(move["corner"] < len(state["buildings"]), "malformed_move", "O-MOVE-1")
            raise No("nothing_left", "R-VOY-1")
        elif kind == "buy_development":
            raise No("nothing_left", "R-DEV-1")
        elif kind.startswith("play_"):
            raise No("card_not_playable", "O-MOVE-1")
        elif kind == "discard":
            need(sum(move["cards"].values()) == sum(cards.values()) // 2, "illegal_target", "R-SEVEN-1")
            need(self.pays(seat, move["cards"]), "not_enough_cards", "R-SEVEN-1")
        elif kind == "trade_supply":
            need(move["rate"] == 3, "illegal_target", "R-TRADE-10")
            need(cards[move["give"]] >= 3, "not_enough_cards", "R-TRADE-8")
            need(state["supply"][move["get"]] > 0, "supply_empty", "R-TRADE-12")
        elif between:
            self.check_trade(seat, move)

    def open_edge(self, edge):
        a, b = self.map.edges[edge]
        return self.state["roads"][edge] is None and any(self.kind(h) == "land" for h in set(self.map.hexes_at[a]) & set(self.map.hexes_at[b]))

    def check_trade(self, seat, move):
        """Section 13 of rules.md. Only trades of a bot come here, and their answers."""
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
        ships = self.game["players"][seat]["ships"]
        need(move["ship"] < len(ships), "illegal_target", rule)
        return ships[move["ship"]]

    def board_has(self, hex_):
        need(hex_ < len(self.hexes), "malformed_move", "O-MOVE-1")

    def check_place_ship(self, _seat, move):
        self.board_has(move["hex"])
        need(self.kind(move["hex"]) == "sea" and self.state["phase"]["settlement"] in self.map.corners[move["hex"]], "illegal_target", "R-VOY-13")

    def check_build_wharf(self, seat, move):
        corner = move["corner"]
        need(corner < len(self.state["buildings"]), "malformed_move", "O-MOVE-1")
        need(self.count(seat, "wharf") < 4, "nothing_left", "R-BLD-2")
        need(self.state["buildings"][corner] == {"seat": seat, "piece": "settlement"} and self.at_sea(corner), "illegal_target", "R-VOY-32")
        need(self.pays(seat, PRICE["wharf"]), "not_enough_cards", "R-VOY-2")

    def check_build_ship(self, seat, move):
        self.board_has(move["hex"])
        ships = self.game["players"][seat]["ships"]
        need(len(ships) < 3, "nothing_left", "R-BLD-2")
        fits = self.kind(move["hex"]) == "sea" and self.wharf_at(seat, move["hex"]) and move["hex"] not in self.game["raiders"]
        need(fits, "illegal_target", "R-VOY-33")
        need(all(ship["hex"] != move["hex"] for ship in ships), "illegal_target", "R-VOY-34")
        need(self.pays(seat, PRICE["ship"]), "not_enough_cards", "R-VOY-2")

    @staticmethod
    def price_of(cargo):
        return {cargo["resource"]: 2} if cargo["type"] == "crate" else PRICE[cargo["type"]]

    def holds(self, seat):
        return 3 if self.friend(seat, "oskani") else 2

    def check_load(self, seat, move):
        ship = self.ship(seat, move, "R-VOY-35")
        fits = self.room([*ship["cargo"], move["cargo"]]) <= self.holds(seat) and self.wharf_at(seat, ship["hex"]) and ship["hex"] not in self.game["raiders"]
        need(fits, "illegal_target", "R-VOY-35")
        need(self.pays(seat, self.price_of(move["cargo"])), "not_enough_cards", "R-VOY-2")

    def check_throw_away(self, seat, move):
        need(move["cargo"] in self.ship(seat, move, "R-VOY-36")["cargo"], "illegal_target", "R-VOY-36")

    def check_buy_card(self, seat, move):
        need(self.game["cards_bought"] < 2, "illegal_target", "R-VOY-37")
        need(self.game["players"][seat]["silver"] >= 2, "not_enough_cards", "R-VOY-37")
        need(self.state["supply"][move["resource"]] > 0, "supply_empty", "R-VOY-37")

    def check_set_sail(self, seat, _move):
        need(self.game["players"][seat]["ships"], "illegal_target", "R-VOY-20")

    def sailing(self, ship):
        return self.state["phase"]["phase"]["phase"]["ships"][ship]

    def check_sail(self, seat, move):
        self.board_has(move["hex"])
        ship, hex_ = self.ship(seat, move, "R-VOY-40"), move["hex"]
        left = self.sailing(move["ship"])["movement"]
        need(self.kind(hex_) == "sea" and hex_ != ship["hex"] and left > 0, "illegal_target", "R-VOY-41")
        need(all(one["hex"] != hex_ for one in self.game["players"][seat]["ships"]), "illegal_target", "R-VOY-42")
        need(self.distances(ship["hex"]).get(hex_, 99) <= left, "illegal_target", "R-VOY-41")
        free = hex_ not in self.game["raiders"] or self.friend(seat, "tirrun")
        need(free or self.game["players"][seat]["silver"] >= 1, "not_enough_cards", "R-VOY-45")

    def check_fair_wind(self, seat, move):
        self.ship(seat, move, "R-VOY-44")
        left = self.sailing(move["ship"])
        need(not left["fair_wind"] and not left["stopped"], "illegal_target", "R-VOY-44")
        need(self.game["players"][seat]["silver"] >= 1, "not_enough_cards", "R-VOY-44")

    def check_found(self, seat, move):
        corner = move["corner"]
        need(corner < len(self.state["buildings"]), "malformed_move", "O-MOVE-1")
        need(self.count(seat, "settlement") < 5, "nothing_left", "R-BLD-2")
        ship = self.ship(seat, move, "R-VOY-46")
        fits = {"type": "settlers"} in ship["cargo"] and corner in self.map.corners[ship["hex"]]
        need(fits and self.state["buildings"][corner] is None and self.on_land(corner), "illegal_target", "R-VOY-46")
        need(self.free(corner), "illegal_target", "R-BLD-6")

    def site(self, seat, move, kind, rule):
        """The site, if the ship is beside it."""
        self.board_has(move["hex"])
        need(self.kind(move["hex"]) == kind, "illegal_target", rule)
        ship = self.ship(seat, move, rule)
        need(move["hex"] in self.map.beside[ship["hex"]], "illegal_target", rule)
        return self.hexes[move["hex"]], ship

    def check_land_crew(self, seat, move):
        need({"type": "crew"} in self.site(seat, move, "den", "R-VOY-56")[1]["cargo"], "illegal_target", "R-VOY-56")

    def check_give_crate(self, seat, move):
        village, ship = self.site(seat, move, "village", "R-VOY-62")
        need({"type": "crate", "resource": village["wants"]} in ship["cargo"], "illegal_target", "R-VOY-62")
        need(self.game["players"][seat]["crates"][village["people"]] < 2, "illegal_target", "R-VOY-62")

    def check_pick_bloom(self, seat, move):
        grove, ship = self.site(seat, move, "grove", "R-VOY-71")
        need(grove["blooms"] > 0 and self.room(ship["cargo"]) < self.holds(seat), "illegal_target", "R-VOY-71")

    def check_deliver_bloom(self, seat, move):
        ship = self.ship(seat, move, "R-VOY-72")
        there = any(self.kind(h) == "infirmary" for h in self.map.beside[ship["hex"]])
        need({"type": "bloom"} in ship["cargo"] and there, "illegal_target", "R-VOY-72")

    def check_chase(self, seat, move):
        raiders = self.game["raiders"]
        need(move["raider"] < len(raiders), "malformed_move", "O-MOVE-1")
        need(raiders[move["raider"]] is not None, "illegal_target", "R-VOY-47")
        ship, there = self.ship(seat, move, "R-VOY-47"), raiders[move["raider"]]
        near = ship["hex"] == there or ship["hex"] in self.map.beside[there]
        need(near and {"type": "crew"} in ship["cargo"] and not self.sailing(move["ship"])["chased"], "illegal_target", "R-VOY-47")

    def check_move_raider(self, _seat, move):
        self.board_has(move["hex"])
        need(move["raider"] < len(self.game["raiders"]), "malformed_move", "O-MOVE-1")
        need(self.kind(move["hex"]) == "sea" and move["hex"] not in self.game["raiders"], "illegal_target", "R-VOY-26")

    def check_raid(self, _seat, move):
        need(move["seat"] in self.state["phase"]["phase"]["phase"]["targets"], "illegal_target", "R-VOY-27")

    # ---- What a move does

    def play(self, seat, move, entropy):
        """Plays a legal move. The events for everybody end up in `log`; a theft is there as thief and victim see it."""
        self.log, chance = [], Bytes(entropy)
        ours = move["type"] == "expansion"
        body = move["move"]["move"] if ours else move
        if body["type"] not in ("offer_trade", "cancel_offer", "accept_trade", "decline_trade", "propose_trade", "withdraw_proposal") and self.phase() == "main":
            self.state["phase"]["trade"] = {"offer": None, "proposals": []}
        getattr(self, "do_" + body["type"])(seat, body, chance)
        turn = self.turn()
        if turn and self.points(turn["active"]) >= self.map.points:
            self.state["phase"] = {"type": "finished", "turn": turn}
            results = [{"seat": s, "victory_point_cards": 0, "points": self.points(s)} for s in range(self.seats)]
            self.log.append({"type": "game_finished", "winner": turn["active"], "results": results})

    def tell(self, type_, **facts):
        self.log.append({"type": "expansion", "event": {"type": "voyages", "event": {"type": type_, **facts}}})

    def move_cards(self, seat, cards, sign):
        for card, n in cards.items():
            self.state["players"][seat]["resources"][card] += sign * n
            self.state["supply"][card] -= sign * n

    def pay_silver(self, seat, silver):
        player = self.game["players"][seat]
        gets = min(silver, 50 - player["silver"])
        player["silver"] += gets
        return gets

    def advance(self, seat, mission, steps):
        if mission not in self.map.missions:
            return
        mine = self.game["players"][seat]["steps"]
        mine[mission] = min(mine[mission] + steps, 99)
        if self.game["banners"][mission] is None and mine[mission] >= POINTS_AT[mission][1]:
            self.game["banners"][mission] = seat
            self.tell("banner_taken", seat=seat, mission=mission)

    def to_main(self, turn, dice):
        self.state["phase"] = {"type": "main", "turn": turn, "dice": dice, "trade": {"offer": None, "proposals": []}}

    def ours(self, turn, **phase):
        self.state["phase"] = {"type": "expansion", "turn": turn, "phase": {"type": "voyages", "phase": phase}}

    def new_turn(self, number, first_, active, dice=None):
        turn = {"number": number, "first": first_, "active": active, "development_played": False, "bought": dict.fromkeys(["knight", "victory_point", "road_building", "year_of_plenty", "monopoly"], 0)}
        self.game["cards_bought"] = 0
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
            cards = collections.Counter(GIVES[self.hexes[h]["terrain"]] for h in self.map.hexes_at[corner] if self.kind(h) == "land")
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

    def do_place_ship(self, seat, move, _chance):
        self.game["players"][seat]["ships"].append({"hex": move["hex"], "cargo": []})
        self.tell("ship_built", seat=seat, ship=0, hex=move["hex"], source="setup")
        self.placed()

    def do_roll_dice(self, seat, _move, chance):
        turn, dice = self.turn(), [chance.draw(6) + 1, chance.draw(6) + 1]
        self.log.append({"type": "dice_rolled", "seat": seat, "dice": dice})
        if sum(dice) == 7:
            pending = [s for s in range(self.seats) if sum(self.state["players"][s]["resources"].values()) > 7]
            return self.after_discards(turn, dice, pending)
        producing = [h for h, one in enumerate(self.hexes) if one["type"] == "land" and one["number"] == sum(dice)]
        due = [collections.Counter() for _ in range(self.seats)]
        for h in producing:
            for corner in self.map.corners[h]:
                if building := self.state["buildings"][corner]:
                    due[building["seat"]][GIVES[self.hexes[h]["terrain"]]] += 1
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
        paid = [{"seat": s, "silver": self.pay_silver(s, 2 if self.friend(s, "veluma") else 1)} for s in range(self.seats) if not due[s].total()]
        if paid := [one for one in paid if one["silver"]]:
            self.tell("silver_paid", paid=paid)
        self.to_main(turn, dice)

    def after_discards(self, turn, dice, pending):
        if pending:
            self.state["phase"] = {"type": "discard", "turn": turn, "dice": dice, "pending": pending}
        elif self.map.raiders:
            self.ours(turn, type="move_raider", dice=dice)
        else:
            self.to_main(turn, dice)

    def do_discard(self, seat, move, _chance):
        phase = self.state["phase"]
        self.move_cards(seat, move["cards"], -1)
        self.log.append({"type": "cards_discarded", "seat": seat, "cards": move["cards"]})
        self.after_discards(phase["turn"], phase["dice"], [s for s in phase["pending"] if s != seat])

    def do_move_raider(self, seat, move, chance):
        turn, dice = self.turn(), self.state["phase"]["phase"]["phase"]["dice"]
        self.tell("raider_moved", seat=seat, raider=move["raider"], origin=self.game["raiders"][move["raider"]], hex=move["hex"])
        self.game["raiders"][move["raider"]] = move["hex"]
        targets = [s for s in range(self.seats) if s != seat and self.is_at(s, move["hex"]) and not self.friend(s, "tirrun")]
        if len(targets) > 1:
            return self.ours(turn, type="raid", dice=dice, targets=targets)
        if targets:
            self.rob(seat, targets[0], chance)
        self.to_main(turn, dice)

    def do_raid(self, seat, move, chance):
        turn, dice = self.turn(), self.state["phase"]["phase"]["phase"]["dice"]
        self.rob(seat, move["seat"], chance)
        self.to_main(turn, dice)

    def rob(self, thief, victim, chance):
        cards = [card for card in CARDS for _ in range(self.state["players"][victim]["resources"][card])]
        if not cards:
            self.log.append({"type": "theft_empty", "thief": thief, "victim": victim})
            return
        card = cards[chance.draw(len(cards))]
        self.state["players"][victim]["resources"][card] -= 1
        self.state["players"][thief]["resources"][card] += 1
        self.log.append({"type": "theft_seen", "thief": thief, "victim": victim, "resource": card})

    def do_build_road(self, seat, move, _chance):
        self.move_cards(seat, PRICE["road"], -1)
        self.state["roads"][move["edge"]] = seat
        self.log.append({"type": "road_built", "seat": seat, "edge": move["edge"], "source": "purchase"})

    def do_build_settlement(self, seat, move, _chance):
        self.move_cards(seat, PRICE["settlement"], -1)
        self.state["buildings"][move["corner"]] = {"seat": seat, "piece": "settlement"}
        self.log.append({"type": "settlement_built", "seat": seat, "corner": move["corner"], "source": "purchase"})

    def do_build_wharf(self, seat, move, _chance):
        self.move_cards(seat, PRICE["wharf"], -1)
        self.state["buildings"][move["corner"]] = {"seat": seat, "piece": "wharf"}
        self.tell("wharf_built", seat=seat, corner=move["corner"], source="purchase")

    def do_build_ship(self, seat, move, _chance):
        self.move_cards(seat, PRICE["ship"], -1)
        ships = self.game["players"][seat]["ships"]
        ships.append({"hex": move["hex"], "cargo": []})
        self.tell("ship_built", seat=seat, ship=len(ships) - 1, hex=move["hex"], source="purchase")

    def do_load(self, seat, move, _chance):
        self.move_cards(seat, self.price_of(move["cargo"]), -1)
        self.game["players"][seat]["ships"][move["ship"]]["cargo"].append(move["cargo"])
        self.tell("loaded", seat=seat, ship=move["ship"], cargo=move["cargo"])

    def off(self, seat, move, cargo):
        self.game["players"][seat]["ships"][move["ship"]]["cargo"].remove(cargo)

    def do_throw_away(self, seat, move, _chance):
        self.off(seat, move, move["cargo"])
        self.tell("thrown_away", seat=seat, ship=move["ship"], cargo=move["cargo"])

    def do_buy_card(self, seat, move, _chance):
        self.game["players"][seat]["silver"] -= 2
        self.game["cards_bought"] += 1
        self.move_cards(seat, {move["resource"]: 1}, 1)
        self.tell("card_bought", seat=seat, resource=move["resource"])

    def do_trade_supply(self, seat, move, _chance):
        self.move_cards(seat, {move["give"]: 3}, -1)
        self.move_cards(seat, {move["get"]: 1}, 1)
        self.log.append({"type": "supply_traded", "seat": seat, "give": move["give"], "rate": 3, "get": move["get"]})

    def do_offer_trade(self, seat, move, _chance):
        give, get = move["give"], move["get"]
        both = sum(give.values()) and sum(get.values())
        self.state["phase"]["trade"]["offer"] = {"type": "offer", "give": give, "get": get, "answers": []} if both else {"type": "request", "give": give, "get": get}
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
        phase, turn = self.state["phase"], self.turn()
        dice = phase["dice"] if phase["type"] == "main" else phase["phase"]["phase"]["dice"]
        number, start = turn["number"] + 1, turn["first"]
        if self.seats < 5:
            return self.new_turn(number, start, (start + number - 1) % self.seats)
        # O-BIG-1.
        k = (number - 1) // 2
        if number % 2 == 0:
            return self.new_turn(number, start, (start + k + 3) % self.seats, dice)
        return self.new_turn(number, start, (start + k) % self.seats)

    def do_set_sail(self, seat, _move, _chance):
        ships = [{"movement": 5 if self.friend(seat, "nerevi") else 4, "fair_wind": False, "chased": False, "stopped": False} for _ in self.game["players"][seat]["ships"]]
        self.ours(self.turn(), type="voyage", dice=self.state["phase"]["dice"], ships=ships)
        self.tell("sail_set", seat=seat)

    def do_sail(self, seat, move, _chance):
        player, left = self.game["players"][seat], self.sailing(move["ship"])
        ship, end = player["ships"][move["ship"]], move["hex"]
        far = self.distances(ship["hex"])
        toll = 1 if end in self.game["raiders"] and not self.friend(seat, "tirrun") else 0
        player["silver"] -= toll
        left["movement"] -= far[end]
        # Which of two ways that are equally short is told does not matter to the rules: `same_way` checks it.
        self.tell("sailed", seat=seat, ship=move["ship"], way=(far, ship["hex"], end), toll=toll)
        ship["hex"] = end
        found = [h for h in self.map.beside[end] if self.kind(h) == "uncharted"]
        if not found:
            return
        hidden = self.state["expansion"]["hidden"]
        for h in found:
            self.hexes[h], hidden[h] = hidden[h], None
        left["movement"], left["stopped"] = 0, True
        silver = self.pay_silver(seat, sum(self.kind(h) == "land" for h in found))
        self.tell("hexes_charted", seat=seat, ship=move["ship"], hexes=[{"hex": h, "content": copy.deepcopy(self.hexes[h])} for h in found], silver=silver)
        self.advance(seat, "charts", len(found))

    def do_fair_wind(self, seat, move, _chance):
        self.game["players"][seat]["silver"] -= 1
        left = self.sailing(move["ship"])
        left["movement"], left["fair_wind"] = left["movement"] + 2, True
        self.tell("wind_bought", seat=seat, ship=move["ship"])

    def do_found(self, seat, move, _chance):
        self.off(seat, move, {"type": "settlers"})
        self.state["buildings"][move["corner"]] = {"seat": seat, "piece": "settlement"}
        self.tell("founded", seat=seat, ship=move["ship"], corner=move["corner"])

    def do_land_crew(self, seat, move, _chance):
        self.off(seat, move, {"type": "crew"})
        den = self.hexes[move["hex"]]
        den["crews"][seat] += 1
        self.tell("crew_landed", seat=seat, ship=move["ship"], hex=move["hex"])
        if sum(den["crews"]) < den["strength"]:
            return
        steps = {s: 2 if n == max(den["crews"]) else 1 for s, n in enumerate(den["crews"]) if n}
        self.hexes[move["hex"]] = {"type": "land", "terrain": den["terrain"], "number": den["number"]}
        self.tell("den_fell", seat=seat, hex=move["hex"], winners=[{"seat": s, "steps": n} for s, n in steps.items()])
        for s in sorted(steps, key=lambda s: (s - seat) % self.seats):
            self.advance(s, "dens", steps[s])

    def do_give_crate(self, seat, move, _chance):
        village, crates = self.hexes[move["hex"]], self.game["players"][seat]["crates"]
        self.off(seat, move, {"type": "crate", "resource": village["wants"]})
        crates[village["people"]] += 1
        new = crates[village["people"]] == 1
        self.tell("crate_given", seat=seat, ship=move["ship"], hex=move["hex"], people=village["people"], befriended=new)
        if new and village["people"] == "nerevi":
            for left in self.state["phase"]["phase"]["phase"]["ships"]:
                left["movement"] += not left["stopped"]
        self.advance(seat, "trust", 1)

    def do_pick_bloom(self, seat, move, _chance):
        self.hexes[move["hex"]]["blooms"] -= 1
        self.game["players"][seat]["ships"][move["ship"]]["cargo"].append({"type": "bloom"})
        self.tell("bloom_picked", seat=seat, ship=move["ship"], hex=move["hex"])

    def do_deliver_bloom(self, seat, move, _chance):
        self.off(seat, move, {"type": "bloom"})
        self.tell("bloom_delivered", seat=seat, ship=move["ship"], silver=self.pay_silver(seat, 1))
        self.advance(seat, "blooms", 1)

    def do_chase(self, seat, move, chance):
        die = chance.draw(6) + 1
        crews = self.game["players"][seat]["ships"][move["ship"]]["cargo"].count({"type": "crew"})
        total = die + crews - 1 + self.friend(seat, "tirrun")
        won, left = total >= 5, self.sailing(move["ship"])
        silver = self.pay_silver(seat, 2) if won else 0
        self.tell("raider_chased", seat=seat, ship=move["ship"], raider=move["raider"], die=die, total=total, driven_off=won, silver=silver)
        left["chased"] = True
        if won:
            self.game["raiders"][move["raider"]] = None
            self.advance(seat, "dens", 1)
        else:
            left["movement"], left["stopped"] = 0, True


# ---- The checks


def wrap(type_, **facts):
    return {"type": "expansion", "move": {"type": "voyages", "move": {"type": type_, **facts}}}


def every_move(referee, seat):
    """Every move that could be legal for the seat now, but those that have only limits (O-MOVE-3)."""
    hexes, corners = range(len(referee.hexes)), range(len(referee.state["buildings"]))
    edges, phase = range(len(referee.state["roads"])), referee.phase()
    ships, raiders = range(len(referee.game["players"][seat]["ships"])), range(len(referee.game["raiders"]))
    crates = [{"type": "crate", "resource": card} for card in CARDS]
    goods = [{"type": "settlers"}, {"type": "crew"}, *crates]
    away = [wrap("throw_away", ship=s, cargo=c) for s in ships for c in [*goods, {"type": "bloom"}]]
    match phase:
        case "first_player":
            return [{"type": "roll_first"}]
        case "setup_settlement":
            return [{"type": "place_settlement", "corner": c} for c in corners]
        case "setup_road":
            return [{"type": "place_road", "edge": e} for e in edges] + [wrap("place_ship", hex=h) for h in hexes]
        case "roll":
            return [{"type": "roll_dice"}]
        case "move_raider":
            return [wrap("move_raider", raider=r, hex=h) for r in raiders for h in hexes]
        case "raid":
            return [wrap("raid", seat=s) for s in range(referee.seats)]
        case "voyage":
            sites = [wrap(kind, ship=s, hex=h) for kind in ("sail", "land_crew", "give_crate", "pick_bloom") for s in ships for h in hexes]
            rest = [wrap(kind, ship=s) for kind in ("fair_wind", "deliver_bloom") for s in ships]
            found = [wrap("found", ship=s, corner=c) for s in ships for c in corners]
            return [{"type": "end_turn"}, *sites, *rest, *found, *away, *(wrap("chase", ship=s, raider=r) for s in ships for r in raiders)]
        case "main":
            base = [{"type": "build_road", "edge": e} for e in edges] + [{"type": "build_settlement", "corner": c} for c in corners]
            base += [{"type": "trade_supply", "give": a, "rate": 3, "get": b} for a in CARDS for b in CARDS if a != b]
            ours = [wrap("build_wharf", corner=c) for c in corners] + [wrap("build_ship", hex=h) for h in hexes]
            ours += [wrap("load", ship=s, cargo=c) for s in ships for c in goods] + [wrap("buy_card", resource=card) for card in CARDS]
            moves = [*base, *ours, *away, wrap("set_sail"), {"type": "end_turn"}, {"type": "cancel_offer"}, {"type": "withdraw_proposal"}]
            for other in range(referee.seats):
                if terms := referee.agreed(other):
                    moves.append({"type": "confirm_trade", "seat": other, "give": terms[0], "get": terms[1]})
            offer = referee.state["phase"]["trade"]["offer"]
            if offer and offer["type"] == "offer":
                terms = {"turn": referee.turn()["number"], "give": offer["give"], "get": offer["get"]}
                moves += [{"type": "accept_trade", **terms}, {"type": "decline_trade", **terms}]
            return moves
    return []


def wild(referee, luck):
    """Any move of Voyages with any data."""
    ship, raider = luck.randrange(3), luck.randrange(2)
    hex_ = luck.randrange(len(referee.hexes) + (luck.random() < 0.05) * 20)
    corner = luck.randrange(len(referee.state["buildings"]) + (luck.random() < 0.05) * 20)
    goods = luck.choice([{"type": "settlers"}, {"type": "crew"}, {"type": "crate", "resource": luck.choice(CARDS)}])
    return luck.choice([
        wrap("place_ship", hex=hex_), wrap("build_wharf", corner=corner), wrap("build_ship", hex=hex_), wrap("load", ship=ship, cargo=goods),
        wrap("throw_away", ship=ship, cargo=luck.choice([goods, {"type": "bloom"}])), wrap("buy_card", resource=luck.choice(CARDS)), wrap("set_sail"),
        wrap("sail", ship=ship, hex=hex_), wrap("fair_wind", ship=ship), wrap("found", ship=ship, corner=corner), wrap("land_crew", ship=ship, hex=hex_),
        wrap("give_crate", ship=ship, hex=hex_), wrap("pick_bloom", ship=ship, hex=hex_), wrap("deliver_bloom", ship=ship),
        wrap("chase", ship=ship, raider=raider), wrap("move_raider", raider=raider, hex=hex_), wrap("raid", seat=luck.randrange(referee.seats)),
        {"type": "build_city", "corner": corner}, {"type": "buy_development"}, {"type": "build_settlement", "corner": corner},
        {"type": "build_road", "edge": luck.randrange(len(referee.state["roads"]))}, {"type": "end_turn"}, {"type": "move_robber", "hex": 3},
        {"type": "trade_supply", "give": "ore", "rate": luck.choice([2, 3, 4]), "get": "wood"}, {"type": "play_knight"},
        {"type": "place_settlement", "corner": corner}, {"type": "roll_dice"},
    ])  # fmt: skip


def verdict(referee, seat, move):
    try:
        referee.check(seat, move)
    except No as no:
        return no.args
    return None


def same(a, b, what):
    if a == b:
        return
    where = "$"
    while type(a) is type(b) and isinstance(a, dict | list) and (isinstance(a, dict) and a.keys() == b.keys() or isinstance(a, list) and len(a) == len(b)):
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
    state, game = referee.state, referee.game
    for card in CARDS:
        assert state["supply"][card] + sum(p["resources"][card] for p in state["players"]) == referee.stack, "INV-1"
    for corner, building in enumerate(state["buildings"]):
        if building:
            assert referee.on_land(corner) and referee.free(corner), "INV-3 or INV-VOY-3"
            assert building["piece"] == "settlement" or referee.at_sea(corner), "INV-VOY-3"
    for seat, player in enumerate(game["players"]):
        assert referee.count(seat, "settlement") <= 5 and referee.count(seat, "wharf") <= 4 and state["roads"].count(seat) <= 15 and len(player["ships"]) <= 3, "INV-VOY-1"
        assert len({ship["hex"] for ship in player["ships"]}) == len(player["ships"]), "INV-VOY-2"
        assert all(referee.kind(ship["hex"]) == "sea" and referee.room(ship["cargo"]) <= referee.holds(seat) for ship in player["ships"]), "INV-VOY-2 or INV-VOY-3"
        assert 0 <= player["silver"] <= 50, "R-VOY-3"
    for one in referee.hexes:
        assert one["type"] != "den" or sum(one["crews"]) < one["strength"], "INV-VOY-4"
    for mission in MISSIONS:
        holder, reached = game["banners"][mission], [s for s, p in enumerate(game["players"]) if p["steps"][mission] >= POINTS_AT[mission][1]]
        assert holder in reached if holder is not None else not reached, "INV-VOY-6"


def look(referee, luck):
    """INV-4, INV-5, INV-11 and INV-VOY-7 for one seat, and for who must act."""
    state = referee.state
    twin = copy.deepcopy(state)
    hidden = twin["expansion"]["hidden"]
    under = [h for h, one in enumerate(hidden) if one]
    for h, one in zip(under, luck.sample([hidden[h] for h in under], len(under)), strict=True):
        hidden[h] = one
    acting = referee.acts()
    for seat in {luck.randrange(referee.seats), *acting}:
        viewer = {"type": "seat", "seat": seat}
        view = call("engine_view", {"state": state, "viewer": viewer})["view"]
        assert view == call("engine_view", {"state": twin, "viewer": viewer})["view"], "INV-5: a view tells what is hidden"
        same(view["public"]["board"], state["board"], "INV-VOY-7")
        same(view["public"]["expansion"], {"type": "voyages", "game": referee.game}, "the view of the expansion")
        same(view["public"]["must_act"], acting, "must_act")
        same([p["public_points"] for p in view["public"]["players"]], [referee.points(s) for s in range(referee.seats)], "points")
        legal = call("engine_legal", {"view": view})["legal"]
        right = [move for move in every_move(referee, seat) if verdict(referee, seat, move) is None]
        listed = legal["moves"]
        assert len({json.dumps(m) for m in listed}) == len(listed), "INV-4: a move twice"
        for move in listed:
            assert move in right, f"INV-4: seat {seat} is offered {move}, which is not legal"
        for move in right:
            assert move in listed, f"INV-4: seat {seat} is not offered {move}"
        assert (legal["default"] is not None) == (seat in acting), "INV-11"
        assert legal["default"] is None or legal["limit"] or legal["default"] in listed, "INV-11"


def play(seed, tally):
    luck = random.Random(seed)
    scenario, seats = SCENARIOS[seed % 5], [4, 3, 6, 4, 5][seed // 5 % 5]
    config = {"mode": "variable", "colours": luck.sample(COLOURS[: 4 if seats < 5 else 6], seats)}
    entropy = luck.randbytes(700).hex()
    new = {"config": config, "entropy": entropy, "expansion": {"type": "voyages", "scenario": scenario}}
    start = call("engine_new", new)["state"]
    referee = Referee(config, scenario, entropy)
    same(start, referee.state, "engine_new")
    levels, chance = [luck.choice(LEVELS) for _ in range(seats)], luck.choice([0.02, 0.1, 0.3])
    log, state = [], start
    while referee.phase() != "finished":
        assert len(log) < 4000, "the game does not end"
        if luck.random() < 0.25:
            look(referee, luck)
        for _ in range(2):
            seat, move = luck.randrange(seats), wild(referee, luck)
            answer = call("engine_apply", {"state": state, "seat": seat, "move": move, "entropy": "00" * 8})
            got = (answer["error"]["code"], answer["error"]["rule"]) if answer["type"] == "error" else None
            want = verdict(referee, seat, move)
            assert got == want, f"INV-4: seat {seat} gets {got} for {move}, and the rules give {want}"
            if want:
                tally[f"error {want[0]} {want[1]}"] += 1
        # As the server does: first everybody who may answer an offer, then who must act.
        seat, move = referee.acts()[0], None
        open_ = state["phase"]["type"] == "main" and state["phase"]["trade"]["offer"]
        for one in [s for s in range(seats) if open_ and s != seat] + [luck.choice(referee.acts())]:
            view = call("engine_view", {"state": state, "viewer": {"type": "seat", "seat": one}})["view"]
            move = call("engine_bot", {"view": view, "level": levels[one], "entropy": luck.randbytes(8).hex()})["move"]
            if move:
                seat = one
                break
        if seat in referee.acts() and luck.random() < chance:
            if moves := call("engine_legal", {"view": view})["legal"]["moves"]:
                move = luck.choice(moves)
        assert verdict(referee, seat, move) is None, f"INV-4: a bot makes the illegal move {move}"
        bytes_ = luck.randbytes(8).hex()
        answer = call("engine_apply", {"state": state, "seat": seat, "move": move, "entropy": bytes_})
        assert answer["type"] == "ok", f"INV-4: {move} is refused: {answer}"
        referee.play(seat, move, bytes_)
        state = answer["state"]
        same(state, referee.state, f"after {json.dumps(move)}")
        for delivery in answer["deliveries"]:
            events = []
            for event in referee.log:
                if event["type"] == "theft_seen" and delivery.get("seat") not in (event["thief"], event["victim"]):
                    event = {"type": "theft_hidden", "thief": event["thief"], "victim": event["victim"]}
                events.append(event)
            same_events(delivery["events"], events, referee)
        promises(referee)
        log.append((seat, move, bytes_))
        tally[move["move"]["move"]["type"] if move["type"] == "expansion" else move["type"]] += 1
    look(referee, luck)
    again = call("engine_new", new)["state"]
    for seat, move, bytes_ in log:
        again = call("engine_apply", {"state": again, "seat": seat, "move": move, "entropy": bytes_})["state"]
    assert again == state, "INV-7: the log gives another end"
    tally["moves"] += len(log)
    tally[f"games {scenario}, {seats} players"] += 1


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
            sys.exit(f"voyages: seed {seed}, after {tally['moves']} moves of earlier games: {error}")
    if os.environ.get("SHOW"):
        for name, count in sorted(tally.items()):
            print(f"  {count:7} {name}")
    print(f"voyages: {games} games, {tally['moves']} moves, the same as the second implementation of the rules")


if __name__ == "__main__":
    main()
