"""What must hold whatever happened: the invariants, asked of the state alone, and a listener that only hears events."""

import collections
import copy

from referee import new_turn_part, the_map
from sight import level
from table import BRANCH_OF, BRANCHES, CARDS, DECKS, GOOD_OF, GOODS, cards


def holds(right, name):
    if not right:
        raise AssertionError(f"{name} does not hold")


def invariants(state, routes, points):
    """Section 15 of murallas.md, and of section 16 of rules.md what still applies. `routes` and `points` are by seat."""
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
    for deck in DECKS.values():
        for card, count in deck.items():
            holds(part["deck"][card] + part["played"][card] + sum(hand[card] for hand in part["hands"]) == count, "INV-M2 (cards)")
    holds(all(sum(hand.values()) <= 4 for hand in part["hands"]), "INV-M2 (hand)")
    places, banners = [one["corner"] for one in part["banners"]], collections.Counter(one["seat"] for one in part["banners"])
    holds(all(n <= 4 for n in banners.values()), "INV-M3 (four)")
    holds(places == sorted(set(places)) and not any(buildings[c] for c in places), "INV-M3 (corners)")
    holds(all(c in cities for c in part["walls"] + part["ruins"]) and not set(part["walls"]) & set(part["ruins"]), "INV-M4 (walls)")
    marks = [one for one in part["landmarks"].values() if one]
    holds(all(cities.get(one["corner"]) == one["seat"] for one in marks) and len({one["corner"] for one in marks}) == len(marks), "INV-M4 (landmarks)")
    for branch in BRANCHES:
        levels, mark = [one[branch] for one in part["levels"]], part["landmarks"][branch]
        holds((mark is not None) == (max(levels) >= 3) and (mark is None or levels[mark["seat"]] == max(levels)), "INV-M5")
    holds(0 <= part["raid"]["day"] <= 5, "INV-M6")
    holds(all(0 <= n <= 3 for n in part["laurels"]), "INV-M8")
    phase, holder = state["phase"], state["longest_road"]
    waits = phase["type"] == "expansion" and phase["phase"]["phase"]["type"] == "retreat"  # R-BAN-11
    holds(waits or holder is None or routes[holder] >= 5 and routes[holder] == max(routes), "INV-9")
    holds(state["largest_army"] is None and not state["deck"] and not any(sum(p["development"].values()) for p in state["players"]), "R-MUR-2")
    if "turn" in phase:
        holds((points[phase["turn"]["active"]] >= 14) == (phase["type"] == "finished"), "INV-10")
        holds(phase["turn"]["active"] not in part["safe"] or phase["type"] in ("main", "expansion", "move_robber", "steal", "finished"), "R-CARD-15")


class Listener:
    """One audience that hears its events and keeps the game in its head. What it knows must be what its view shows."""

    def __init__(self, state, who):
        state = copy.deepcopy(state)
        part = state["expansion"]
        self.who = who
        self.supply = collections.Counter(state["supply"])
        self.counts = [sum(p["resources"].values()) for p in state["players"]]
        self.hand = collections.Counter(state["players"][who]["resources"]) if who is not None else None
        self.actions = part["hands"][who] if who is not None else None
        self.held = [{b: sum(hand[card] for card in DECKS[b]) for b in BRANCHES} for hand in part["hands"]]
        self.deck_left = {b: sum(part["deck"][card] for card in DECKS[b]) for b in BRANCHES}
        self.board = {key: state[key] for key in ("robber", "buildings", "roads", "longest_road")}
        self.part = {key: part[key] for key in ("levels", "landmarks", "walls", "ruins", "laurels", "played", "safe", "turn")}
        self.banners = {one["corner"]: one for one in part["banners"]}
        self.day, self.attacks = part["raid"]["day"], part["raid"]["attacks"]
        turn = state["phase"].get("turn") or {"active": None, "number": 0}
        self.active, self.number, self.over = turn["active"], turn["number"], None
        self.out = self.playing = None  # a banner that waits for a place, and the action card that is being played
        self.trade = copy.deepcopy(state["phase"].get("trade")) or {"offer": None, "proposals": []}

    def moves(self, seat, what, sign=1, supply=True):
        for card, n in what.items():
            self.counts[seat] += sign * n
            if supply:
                self.supply[card] -= sign * n
            if seat == self.who:
                self.hand[card] += sign * n

    def pays(self, seat, **price):
        """Free if an action card pays."""
        if self.playing is None:
            self.moves(seat, price, -1)

    def able(self, seat, branch):
        return self.part["levels"][seat][branch] >= 2

    def hear(self, events):
        self.playing = None
        quiet = ("offer_made", "offer_cancelled", "offer_accepted", "offer_declined", "proposal_made", "proposal_withdrawn")
        if events[0]["type"] not in quiet:
            self.trade = {"offer": None, "proposals": []}
        for event in events:
            if event["type"].startswith("expansion"):
                event = event["event"]["event"]
            getattr(self, "on_" + event["type"], lambda _event: None)(event)

    def on_turn_started(self, e):
        self.active, self.number = e["seat"], e["number"]
        self.part["turn"] = new_turn_part()
        self.part["safe"] = [s for s in self.part["safe"] if s != e["seat"]]
        for one in self.banners.values():
            one["today"] = "idle"

    def on_resources_produced(self, e):
        for one in e["gains"]:
            self.moves(one["seat"], one["cards"])

    def on_cards_taken(self, e):
        self.moves(e["seat"], e["cards"])

    on_starting_resources = on_cards_taken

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
        free = self.board["buildings"][e["corner"]] is None  # in the setup
        self.board["buildings"][e["corner"]] = {"seat": e["seat"], "piece": "city"}
        if not free:
            self.pays(e["seat"], wheat=2, ore=2 if self.able(e["seat"], "works") else 3)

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
        self.board["longest_road"] = e["holder"]

    def on_game_finished(self, e):
        self.over = e["winner"]

    def on_raid_moved(self, e):
        self.day = e["day"]

    def on_raid_attacked(self, _e):
        self.day, self.attacks = 0, self.attacks + 1
        for one in self.banners.values():
            one["ready"] = False

    def on_laurel_won(self, e):
        self.part["laurels"][e["seat"]] += 1

    def on_wall_lost(self, e):
        self.part["walls"].remove(e["corner"])

    def on_city_ruined(self, e):
        self.part["ruins"].append(e["corner"])

    def on_wall_built(self, e):
        self.part["walls"].append(e["corner"])
        self.pays(e["seat"], wood=1, brick=1, ore=0 if self.able(e["seat"], "works") else 1)

    def on_city_repaired(self, e):
        self.part["ruins"].remove(e["corner"])
        self.pays(e["seat"], brick=1, wheat=1, ore=0 if self.able(e["seat"], "works") else 1)

    def on_branch_raised(self, e):
        self.part["levels"][e["seat"]][e["branch"]] = e["level"]
        self.pays(e["seat"], **{GOOD_OF[e["branch"]]: [1, 2, 3, 5][e["level"] - 1]})

    def on_landmark_taken(self, e):
        before = self.part["landmarks"][e["branch"]]
        holds((before and before["seat"]) == e["previous"], "EVENTS: the holder before")
        self.part["landmarks"][e["branch"]] = {"seat": e["seat"], "corner": e["corner"]}

    def on_banner_mustered(self, e):
        self.banners[e["corner"]]["ready"] = True

    def on_banner_recruited(self, e):
        self.banners[e["corner"]] = {"corner": e["corner"], "seat": e["seat"], "rank": 1, "ready": False, "today": "idle"}
        self.pays(e["seat"], wood=1, wool=1)

    def on_banner_promoted(self, e):
        self.banners[e["corner"]]["rank"] = e["rank"]
        self.pays(e["seat"], wool=1, ore=1)

    def on_banner_rallied(self, e):
        one = self.banners[e["corner"]]
        one["ready"], one["today"] = True, "acted" if one["today"] == "acted" else "rallied"
        if self.able(e["seat"], "watch") and not self.part["turn"]["free_rally_used"]:
            self.part["turn"]["free_rally_used"] = True
        else:
            self.pays(e["seat"], wheat=1)

    def on_banner_marched(self, e):
        self.out = self.banners.get(e["to"])
        self.banners[e["to"]] = self.banners.pop(e["origin"]) | {"corner": e["to"], "ready": False, "today": "acted"}

    def on_banner_retreated(self, e):
        self.banners[e["to"]] = self.out | {"corner": e["to"], "ready": False, "today": "idle"}

    def on_robber_chased(self, e):
        self.banners[e["corner"]] |= {"ready": False, "today": "acted"}

    def on_banner_ambushed(self, e):
        self.banners[e["corner"]] |= {"rank": e["rank"], "ready": False}

    def on_road_moved(self, e):
        self.board["roads"][e["origin"]], self.board["roads"][e["to"]] = None, e["seat"]

    def on_bartered(self, e):
        for giver, taker, card in ((e["victim"], e["seat"], e["get"]), (e["seat"], e["victim"], e["give"])):
            self.moves(giver, {card: e["count"]}, -1, supply=False)
            self.moves(taker, {card: e["count"]}, supply=False)

    def on_action_played(self, e):
        card, turn = e["action"]["type"], self.part["turn"]
        self.playing = card
        self.part["played"][card] += 1
        self.held[e["seat"]][BRANCH_OF[card]] -= 1
        turn["actions_played"] += 1
        if e["seat"] == self.who:
            self.actions[card] -= 1
        if card in ("road_crew", "market_day"):
            turn[card] = True
        elif card == "safe_conduct":
            self.part["safe"].append(e["seat"])
        elif card == "alarm_bell":
            for one in self.banners.values():
                if one["seat"] == e["seat"] and one["today"] != "acted":
                    one["ready"], one["today"] = True, "idle"

    def on_action_drawn_hidden(self, e):
        branch = e["branch"]
        if not self.deck_left[branch]:
            for card in DECKS[branch]:
                self.deck_left[branch] += self.part["played"][card]
                self.part["played"][card] = 0
        self.deck_left[branch] -= 1
        self.held[e["seat"]][branch] += 1

    def on_action_sold_hidden(self, e):
        self.deck_left[e["branch"]] += 1
        self.held[e["seat"]][e["branch"]] -= 1

    def on_action_drawn(self, e):
        self.on_action_drawn_hidden({"seat": e["seat"], "branch": BRANCH_OF[e["card"]]})
        self.actions[e["card"]] += 1

    def on_action_sold(self, e):
        self.on_action_sold_hidden({"seat": e["seat"], "branch": BRANCH_OF[e["card"]]})
        self.actions[e["card"]] -= 1

    def agrees(self, view):
        """Whether the view shows what this listener knows."""
        public = view["public"]
        shown, phase = public["expansion"], public["phase"]
        turn = phase.get("turn") or {"active": None, "number": 0}
        pairs = {key: (self.board[key], public[key]) for key in self.board}
        pairs |= {key: (sorted(self.part[key]) if key in ("walls", "ruins", "safe") else self.part[key], shown[key]) for key in self.part}
        pairs |= {
            "banners": ([self.banners[c] for c in sorted(self.banners)], shown["banners"]),
            "raid": ([self.day, self.attacks], [shown["raid"]["day"], shown["raid"]["attacks"]]),
            "deck_left": (self.deck_left, shown["deck_left"]),
            "held": (self.held, shown["held"]),
            "hand sizes": (self.counts, [p["resource_cards"] for p in public["players"]]),
            "supply": ({c: level(self.supply[c]) for c in CARDS}, {c: public["supply"].get(c, "none") for c in CARDS}),
            "turn number": ([self.active, self.number], [turn["active"], turn["number"]]),
            "winner": (self.over, phase.get("winner")),
        }
        if self.who is not None:
            own = view["own"]
            pairs |= {"own hand": (cards(self.hand), own["resources"]), "own action cards": (self.actions, own["expansion"]["actions"])}
        if phase["type"] == "main":
            offer = phase["trade"]["offer"]
            seen = offer and {"give": offer["give"], "get": offer["get"], "answers": {one["seat"]: one["accepted"] for one in offer.get("answers", [])}}
            known = sorted(self.trade["proposals"], key=lambda one: one["seat"])
            pairs |= {"offer": (self.trade["offer"], seen), "proposals": (known, phase["trade"]["proposals"])}
        for name, (known, seen) in pairs.items():
            holds(known == seen, f"EVENTS: {name}: the events told {known}, the view shows {seen}: this")
