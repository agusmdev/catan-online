"""What must hold whatever happened: the invariants, asked of the state alone, and a listener that only hears events."""

import collections
import copy

from referee import REPAIR, new_turn_part, the_map
from sight import level
from table import ALL_EDICTS, CARDS, DEVELOPMENT, EDICTS, GOOD_OF, GOODS, KIND_OF, QUARTERS, YIELD, cards, deck_of, none_of


def holds(right, name):
    if not right:
        raise AssertionError(f"{name} does not hold")


def invariants(state, routes, points, to_win):
    """Section 12 of murallas.md and section 16 of rules.md. `routes` and `points` are by seat, hidden cards included."""
    seats, part, small = range(len(state["players"])), state["expansion"], len(state["players"]) < 5
    map_, buildings, roads = the_map(len(seats)), state["buildings"], state["roads"]
    for card in CARDS:
        total = state["supply"].get(card, 0) + sum(p["resources"].get(card, 0) for p in state["players"])
        holds(total == ((14 if small else 20) if card in GOODS else (19 if small else 24)), "INV-M1" if card in GOODS else "INV-1")
    own = {s: [c for c, one in enumerate(buildings) if one and one["seat"] == s] for s in seats}
    cities = {c: one["seat"] for c, one in enumerate(buildings) if one and one["piece"] == "city"}
    for s in seats:
        holds(sum(1 for c in own[s] if c in cities) <= 4 and sum(1 for c in own[s] if c not in cities) <= 5 and roads.count(s) <= 15, "INV-2")
        joined, waiting = set(own[s]), list(own[s])
        while waiting:
            for edge in map_.edges_at[waiting.pop()]:
                if roads[edge] == s:
                    new = set(map_.ends[edge]) - joined
                    joined |= new
                    waiting += new
        holds(all(map_.ends[e][0] in joined for e, one in enumerate(roads) if one == s), "INV-3 (roads)")
    holds(not any(buildings[a] and buildings[b] for a, b in map_.ends), "INV-3 (distance)")
    deck = collections.Counter(state["deck"])
    for p in state["players"]:
        deck.update(p["development"])
        deck.update(p["played"])
    deck.update(state["phase"].get("turn", {}).get("bought", {}))
    holds(deck == collections.Counter(deck_of(len(seats))), "INV-8")
    for kind, open_ in part["board"].items():
        holds(open_ in EDICTS[kind], "INV-M2 (one of each kind)")
        holds(all(0 <= part["proclaimed"][card] + (card == open_) <= 3 for card in EDICTS[kind]), "INV-M2 (copies)")
    places = [(one["hex"], one["seat"]) for one in part["banners"]]
    holds(all(n <= 3 for n in collections.Counter(seat for _, seat in places).values()), "INV-M3 (three)")
    holds(places == sorted(set(places)) and all(0 <= h < len(state["board"]["hexes"]) for h, _ in places), "INV-M3 (hexes)")
    holds(state["robber"] not in [h for h, _ in places], "INV-M3 (robber)")
    standing = set(cities) - set(part["ruins"])
    lists = [part["walls"], part["ruins"], *part["quarters"].values(), part["turn"]["worked"]]
    holds(all(one == sorted(set(one)) for one in lists), "the lists of corners ascend")
    holds(set(part["walls"]) <= standing and set(part["turn"]["worked"]) <= standing, "INV-M4 (walls)")
    holds(all(c in cities for one in lists for c in one), "INV-M4 (cities)")
    marks = {kind: corner for kind, corner in part["landmarks"].items() if corner is not None}
    holds(all(corner in part["quarters"][kind] for kind, corner in marks.items()) and len(set(marks.values())) == len(marks), "INV-M4 (landmarks)")
    raid = part["raid"]
    holds(0 <= raid["day"] <= 5 and 1 <= raid["campaign"] <= 10 and 0 <= raid["attacks"] < raid["campaign"], "INV-M5")
    holds(raid["target"] is None or raid["target"] in standing, "INV-M5 (target)")
    holds(raid["campaign"] < 10 or raid == {"campaign": 10, "day": 0, "attacks": raid["attacks"], "target": None, "ambushed": False, "scouted": False}, "INV-M5 (home)")
    holds(sum(part["laurels"]) <= raid["attacks"], "a laurel for each attack at most")
    phase, holder, army = state["phase"], state["longest_road"], state["largest_army"]
    holds(holder is None or routes[holder] >= 5 and routes[holder] == max(routes), "INV-9 (road)")
    knights = [p["played"]["knight"] for p in state["players"]]
    holds(max(knights) < 3 if army is None else knights[army] >= 3 and knights[army] == max(knights), "INV-9 (army)")
    if "turn" in phase:
        turn = phase["turn"]
        holds((points[turn["active"]] >= to_win) == (phase["type"] == "finished"), "INV-10")
        rounds = (turn["number"] - 1) // (len(seats) * (1 if small else 2)) + 1
        holds(rounds <= (75 if small else 39), "R-MWIN-4")  # the raid is home after 72, or 36, and then somebody leads. The rest is for awards that go back


class Listener:
    """One audience that hears its events and keeps the game in its head. What it knows must be what its view shows."""

    def __init__(self, state, who):
        state = copy.deepcopy(state)
        part = state["expansion"]
        self.who = who
        self.map, self.terrain = the_map(len(state["players"])), [one.get("terrain") for one in state["board"]["hexes"]]
        self.supply = collections.Counter(state["supply"])
        self.counts = [sum(p["resources"].values()) for p in state["players"]]
        self.hand = collections.Counter(state["players"][who]["resources"]) if who is not None else None
        self.cards = state["players"][who]["development"] if who is not None else None
        self.new = none_of(DEVELOPMENT)  # those bought in this turn
        self.held, self.deck = [sum(p["development"].values()) for p in state["players"]], len(state["deck"])
        self.played = [p["played"] for p in state["players"]]
        self.board = {key: state[key] for key in ("robber", "buildings", "roads", "longest_road", "largest_army")}
        self.part = {key: part[key] for key in ("quarters", "landmarks", "walls", "ruins", "laurels", "board", "proclaimed", "turn")}
        self.banners = {(one["hex"], one["seat"]): one["rank"] for one in part["banners"]}
        self.raid = part["raid"]
        turn = state["phase"].get("turn") or {"active": None, "number": 0}
        self.active, self.number, self.over = turn["active"], turn["number"], None
        self.playing = None  # the edict that is being carried out
        self.trade = copy.deepcopy(state["phase"].get("trade")) or {"offer": None, "proposals": []}

    def moves(self, seat, what, sign=1, supply=True):
        for card, n in what.items():
            self.counts[seat] += sign * n
            if supply:
                self.supply[card] -= sign * n
            if seat == self.who:
                self.hand[card] += sign * n

    def pays(self, seat, **price):
        self.moves(seat, price, -1)

    def strength(self):
        """R-RAID-4, from what was told."""
        full = [5, 7, 9, 9, 9, 9, 9, 9, 9, 9][self.raid["attacks"]]
        return {5: 3, 7: 5, 9: 7}[full] if self.raid["ambushed"] else full

    def defence(self):
        """R-RAID-5, from what was told."""
        target = self.raid["target"]
        if target is None:
            return None
        ground = self.map.hexes_at[target]
        return 3 * (target in self.part["walls"]) + (target in self.part["quarters"]["watch"]) + sum(rank for (h, _), rank in self.banners.items() if h in ground)

    def hear(self, events):
        self.playing = None
        quiet = ("offer_made", "offer_cancelled", "offer_accepted", "offer_declined", "proposal_made", "proposal_withdrawn")
        if events[0]["type"] not in quiet:
            self.trade = {"offer": None, "proposals": []}
        for event in events:
            if event["type"] == "expansion":
                event = event["event"]["event"]
            getattr(self, "on_" + event["type"], lambda _event: None)(event)

    def on_turn_started(self, e):
        self.active, self.number = e["seat"], e["number"]
        self.part["turn"] = new_turn_part()
        if self.who is not None:
            self.cards = {card: n + self.new[card] for card, n in self.cards.items()}
        self.new = none_of(DEVELOPMENT)

    def on_resources_produced(self, e):
        for one in e["gains"]:
            self.moves(one["seat"], one["cards"])

    def on_cards_taken(self, e):
        self.moves(e["seat"], e["cards"])

    on_starting_resources = on_year_of_plenty_taken = on_cards_taken

    def on_cards_discarded(self, e):
        self.moves(e["seat"], e["cards"], -1)

    def on_robber_moved(self, e):
        self.board["robber"] = e["hex"]

    def on_theft_hidden(self, e):
        self.counts[e["victim"]] -= 1
        self.counts[e["thief"]] += 1

    def on_theft_seen(self, e):
        self.moves(e["victim"], {e["resource"]: 1}, -1, supply=False)
        self.moves(e["thief"], {e["resource"]: 1}, supply=False)

    def on_road_built(self, e):
        self.board["roads"][e["edge"]] = e["seat"]
        if e["source"] == "purchase":
            self.pays(e["seat"], wood=1, brick=0 if self.part["turn"]["road_crew"] else 1)

    def on_settlement_built(self, e):
        self.board["buildings"][e["corner"]] = {"seat": e["seat"], "piece": "settlement"}
        if e["source"] == "purchase":
            self.pays(e["seat"], wood=1, brick=1, wool=1, wheat=1)

    def on_city_built(self, e):
        self.board["buildings"][e["corner"]] = {"seat": e["seat"], "piece": "city"}
        self.pays(e["seat"], wheat=2, ore=3)

    def on_development_bought_hidden(self, e):
        self.pays(e["seat"], wool=1, wheat=1, ore=1)
        self.held[e["seat"]] += 1
        self.deck -= 1

    def on_development_bought_seen(self, e):
        self.on_development_bought_hidden(e)
        self.new[e["card"]] += 1

    def on_development_played(self, e):
        self.held[e["seat"]] -= 1
        self.played[e["seat"]][e["card"]] += 1
        if e["seat"] == self.who:
            self.cards[e["card"]] -= 1

    def on_monopoly_taken(self, e):
        for one in e["losses"]:
            self.moves(one["seat"], {e["resource"]: one["count"]}, -1, supply=False)
            self.moves(e["seat"], {e["resource"]: one["count"]}, supply=False)

    def on_supply_traded(self, e):
        self.moves(e["seat"], {e["give"]: e["rate"]}, -1)
        self.moves(e["seat"], {e["get"]: e.get("count", 1)})
        self.part["turn"]["market_day"] = False

    def on_offer_made(self, e):
        self.trade["offer"] = {"give": e["give"], "get": e["get"], "answers": {}}

    def on_offer_cancelled(self, _e):
        self.trade["offer"] = None

    def withdraw(self, seat):
        self.trade["proposals"] = [one for one in self.trade["proposals"] if one["seat"] != seat]

    def on_offer_accepted(self, e):
        self.withdraw(e["seat"])
        self.trade["offer"]["answers"][e["seat"]] = True

    def on_offer_declined(self, e):
        self.trade["offer"]["answers"][e["seat"]] = False

    def on_proposal_made(self, e):
        self.withdraw(e["seat"])
        self.trade["proposals"].append({key: e[key] for key in ("seat", "give", "get")})
        if self.trade["offer"] and self.trade["offer"]["answers"].get(e["seat"]):
            del self.trade["offer"]["answers"][e["seat"]]

    def on_proposal_withdrawn(self, e):
        self.withdraw(e["seat"])

    def on_trade_completed(self, e):
        for giver, taker, what in ((e["seat"], e["partner"], e["give"]), (e["partner"], e["seat"], e["get"])):
            self.moves(giver, what, -1, supply=False)
            self.moves(taker, what, supply=False)

    def on_award_changed(self, e):
        holds(self.board[e["award"]] == e["previous"] != e["holder"], "EVENTS: the holder before")
        self.board[e["award"]] = e["holder"]

    def on_game_finished(self, e):
        self.over = e["winner"]

    def on_good_made(self, e):
        terrain = {"tile": "hills", "ale": "fields", "steel": "mountains"}[e["good"]]
        holds(terrain in [self.terrain[h] for h in self.map.hexes_at[e["corner"]]], "EVENTS: the terrain of a workshop")
        self.pays(e["seat"], **({} if e["corner"] in self.part["quarters"]["works"] else {"wood": 1}))
        self.pays(e["seat"], **{YIELD[terrain]: 1})
        self.moves(e["seat"], {e["good"]: 1})
        self.part["turn"]["worked"].append(e["corner"])

    def on_quarter_opened(self, e):
        already = sum(e["corner"] in one for one in self.part["quarters"].values())
        if self.part["turn"]["masons"]:
            self.part["turn"]["masons"] = False
        else:
            self.pays(e["seat"], **{GOOD_OF[e["quarter"]]: 2 if already == 2 else 1})
        self.part["quarters"][e["quarter"]].append(e["corner"])

    def on_landmark_built(self, e):
        self.pays(e["seat"], tile=1, ale=1, steel=1)
        self.part["landmarks"][e["quarter"]] = e["corner"]

    def on_wall_built(self, e):
        self.pays(e["seat"], wood=1, brick=1, ore=1)
        self.part["walls"].append(e["corner"])

    def on_city_repaired(self, e):
        self.pays(e["seat"], **REPAIR)
        self.part["ruins"].remove(e["corner"])

    def on_banner_recruited(self, e):
        if self.playing != "levy":
            self.pays(e["seat"], wool=1, wheat=1)
        self.banners[e["hex"], e["seat"]] = e["rank"]

    def on_banner_marched(self, e):
        if self.part["turn"]["free_marches"]:
            self.part["turn"]["free_marches"] -= 1
        else:
            self.pays(e["seat"], wheat=1)
        self.banners[e["to"], e["seat"]] = self.banners.pop((e["origin"], e["seat"]))

    def on_banner_rose(self, e):
        holds(self.banners[e["hex"], e["seat"]] + 1 == e["rank"], "EVENTS: a banner rises by one")
        self.banners[e["hex"], e["seat"]] = e["rank"]

    def on_banner_lost(self, e):
        del self.banners[e["hex"], e["seat"]]

    def on_edict_proclaimed(self, e):
        card, turn = e["edict"]["type"], self.part["turn"]
        holds(self.part["board"][KIND_OF[card]] == card and not turn["proclaimed"], "EVENTS: the edict lay open")
        self.playing = card
        homes = [c for c in self.part["quarters"][KIND_OF[card]] if c not in self.part["ruins"]]
        right = any(self.board["buildings"][c]["seat"] == e["seat"] for c in homes)
        self.pays(e["seat"], **{GOOD_OF[KIND_OF[card]]: {(True, True): 0, (True, False): 1, (False, True): 1, (False, False): 2}[card in ("full_kilns", "alarm_bell"), right]})
        turn["proclaimed"] = True
        if card in ("road_crew", "masons", "market_day"):
            turn[card] = True
        elif card == "full_kilns":
            turn["worked"] = []
        elif card == "alarm_bell":
            turn["free_marches"] = 3
        elif card in ("ambush", "scouts"):
            self.raid["ambushed" if card == "ambush" else "scouted"] = True

    def on_edict_opened(self, e):
        """What lay there is put away. If that was the last of its kind, all go back."""
        kind, proclaimed = KIND_OF[e["card"]], self.part["proclaimed"]
        proclaimed[self.part["board"][kind]] += 1
        if sum(proclaimed[card] for card in EDICTS[kind]) == 12:
            proclaimed.update(dict.fromkeys(EDICTS[kind], 0))
        self.part["board"][kind] = e["card"]

    def on_raid_moved(self, e):
        holds(self.raid["day"] == e["origin"], "EVENTS: the day before")
        self.raid["day"] = e["day"]

    def on_raid_attacked(self, e):
        told = (e["corner"], e["seat"], e["strength"], e["defence"], e["held"])
        known = (self.raid["target"], self.board["buildings"][e["corner"]]["seat"], self.strength(), self.defence(), self.defence() >= self.strength())
        holds(told == known, f"EVENTS: the attack: the events told {told}, and it was {known}: this")
        self.raid["attacks"] += 1

    def on_laurel_won(self, e):
        self.part["laurels"][e["seat"]] += 1

    def on_city_ruined(self, e):
        self.part["ruins"].append(e["corner"])
        if e["corner"] in self.part["walls"]:
            self.part["walls"].remove(e["corner"])

    def campaign(self, number, target):
        holds(self.raid["day"] == 6 and self.raid["campaign"] + 1 == number, "EVENTS: a campaign ends on day 6")
        self.raid |= {"campaign": number, "day": 0, "target": target, "ambushed": False, "scouted": False}

    def on_campaign_started(self, e):
        self.campaign(e["campaign"], e["target"])

    def on_raid_ended(self, _e):
        self.campaign(10, None)

    def agrees(self, view):
        """Whether the view shows what this listener knows."""
        public = view["public"]
        shown, phase = public["expansion"], public["phase"]
        turn = phase.get("turn") or {"active": None, "number": 0}
        part = self.part | {key: sorted(self.part[key]) for key in ("walls", "ruins")}
        part |= {"quarters": {kind: sorted(self.part["quarters"][kind]) for kind in QUARTERS}, "turn": self.part["turn"] | {"worked": sorted(self.part["turn"]["worked"])}}
        pairs = {key: (self.board[key], public[key]) for key in self.board}
        pairs |= {key: (part[key], shown[key]) for key in part}
        pairs |= {
            "banners": ([{"hex": h, "seat": s, "rank": self.banners[h, s]} for h, s in sorted(self.banners)], shown["banners"]),
            "raid": (self.raid | {"strength": self.strength(), "defence": self.defence()}, shown["raid"]),
            "edicts": (list(shown["proclaimed"]), ALL_EDICTS),
            "hand sizes": (self.counts, [p["resource_cards"] for p in public["players"]]),
            "development cards": ([self.held, self.deck], [[p["development_cards"] for p in public["players"]], public["deck_cards"]]),
            "played cards": (self.played, [p["played"] for p in public["players"]]),
            "supply": ({c: level(self.supply[c]) for c in CARDS}, {c: public["supply"].get(c, "none") for c in CARDS}),
            "turn number": ([self.active, self.number], [turn["active"], turn["number"]]),
            "winner": (self.over, phase.get("winner")),
        }
        if self.who is not None:
            pairs |= {"own hand": (cards(self.hand), view["own"]["resources"]), "own development cards": ([self.cards, self.new], [view["own"]["development"], view["own"]["development_new"]])}
        if phase["type"] == "main":
            offer = phase["trade"]["offer"]
            seen = offer and {"give": offer["give"], "get": offer["get"], "answers": {one["seat"]: one["accepted"] for one in offer.get("answers", [])}}
            known = sorted(self.trade["proposals"], key=lambda one: one["seat"])
            pairs |= {"offer": (self.trade["offer"], seen), "proposals": (known, phase["trade"]["proposals"])}
        for name, (known, seen) in pairs.items():
            holds(known == seen, f"EVENTS: {name}: the events told {known}, the view shows {seen}: this")
