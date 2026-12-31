"""Faults planted in the rules, one at a time. The games must find each of them, or they prove nothing about the engine.

A fault is a line of referee.py or sight.py and what a careless author could have written in its place. The copy with
the fault plays the part of the engine, behind the same exports and in JSON, against the right referee.
"""

import collections
import multiprocessing
import pathlib
import sys
import time
import types

HERE = pathlib.Path(__file__).resolve().parent
GAMES = 150  # after so many games without a difference a fault counts as missed
MOVES = 200  # of each game: many positions find more than long games

FAULTS = {
    # Goods and production
    "ruins yield like cities": ('or corner in self.part["ruins"]:\n            return', "or False:\n            return"),
    "forest yields a good of its own": ('return collections.Counter({YIELD[terrain]: 2})', 'return collections.Counter({YIELD[terrain]: 1})'),
    "a short good is shared out": ("due[s][card] = left if alone else 0", "due[s][card] = min(due[s][card], left) if alone or left > 1 else 0"),
    "the robber blocks nothing": (' and h != self.state["robber"]]\n        due', "]\n        due"),
    "a 12 has no event": ("        pending = []\n        if face in BRANCHES:", "        pending = []\n        if sum(dice) == 12:\n            pass\n        elif face in BRANCHES:"),
    # Branches and landmarks
    "level 4 costs 4": ("4: 5}", "4: 4}"),
    "an equal level takes the landmark": ('level > self.part["levels"][held["seat"]][branch]', 'level >= self.part["levels"][held["seat"]][branch]'),
    "a landmark goes beside another": ("if c not in marked]", "]"),
    "a landmark in a ruin counts": ('one["corner"] not in self.part["ruins"])', "True)"),
    "abilities at level 1": ('[branch] >= 2', '[branch] >= 1'),
    "Regateo gives rate 3 alone": ("rates |= {max(rate - 1, 2) for rate in rates}", "rates.add(3)"),
    "Andamios for walls only": ('"ore": 3 - less', '"ore": 3'),
    "Andamios takes a brick": ('"repair": {"brick": 1, "wheat": 1, "ore": 1 - less}', '"repair": {"brick": 1 - less, "wheat": 1, "ore": 1}'),
    # Walls, ruins, sevens
    "a wall allows 1 card": ("7 + 2 * len", "7 + len"),
    "walls of ruins stay": ('            self.part["walls"].remove(corner)\n', '            self.part["walls"].remove(corner)\n            self.part["ruins"] = sorted([*self.part["ruins"], corner])\n'),
    "safe players discard": ('> self.hand_limit(s) and s not in self.part["safe"]]', "> self.hand_limit(s)]"),
    "safe players are robbed": ('return sorted(there - {thief} - set(self.part["safe"]))', "return sorted(there - {thief})"),
    "goods do not count for a 7": ("return sum(self.hand(seat).values())", "return sum(self.hand(seat)[c] for c in RESOURCES)"),
    # Banners
    "a rally can act at once": ('one["today"] = "rallied"', 'one["today"] = "idle"'),
    "a second rally is free": ('            self.part["turn"]["free_rally_used"] = True', "            pass"),
    "who acted acts again after a rally": ('        if one["today"] == "idle":\n            one["today"] = "rallied"', '        one["today"] = "rallied"'),
    "a march passes banners": ("                    if not self.hostile(seat, other):\n                        waiting", '                    if not self.hostile(seat, other) or not self.state["buildings"][other]:\n                        waiting'),
    "equal ranks displace": ('there["rank"] < one["rank"]', 'there["rank"] <= one["rank"]'),
    "a displaced banner stays ready": ('"rank": rank, "ready": False', '"rank": rank, "ready": today == "idle" and rank > 1'),
    "a displaced banner loses its rank": ("self.put(to, seat, rank, \"idle\")", "self.put(to, seat, 1, \"idle\")"),
    "one place is asked for": ("            if len(places) > 1:", "            if len(places) >= 1:"),
    "a displaced banner goes to the lowest corner": ("            if len(places) > 1:", "            if len(places) > 9:"),
    "banners do not cut routes": ('there = self.state["buildings"][corner] or self.banner(corner)\n', 'there = self.state["buildings"][corner]\n'),
    "the award does not wait": ("                return self.to_ours(self.turn(), type=\"retreat\"", "                self.award()\n                return self.to_ours(self.turn(), type=\"retreat\""),
    "a recruit moves no award": ('tell("banner_recruited", seat=seat, corner=corner))\n        self.award()', 'tell("banner_recruited", seat=seat, corner=corner))'),
    "settlements on own banners": ("need(not self.takes_corner(corner) and self.own_roads(seat, corner), \"illegal_target\", \"R-BLD-5\")", "need(not self.state[\"buildings\"][corner] and self.own_roads(seat, corner), \"illegal_target\", \"R-BLD-5\")"),
    "a chase from anywhere": ('need(move["corner"] in self.map.corners[self.state["robber"]], "illegal_target", "R-BAN-8")', "pass"),
    # The raid
    "a muster takes the lowest corner": ('key=lambda one: (-one["rank"], one["corner"]))\n                best', 'key=lambda one: one["corner"])\n                best'),
    "days left over are kept": ('self.part["raid"] = {"day": 0, "attacks"', 'self.part["raid"] = {"day": 1 if shares[0] > 3 else 0, "attacks"'),
    "strength without a limit": ('min(self.part["raid"]["attacks"], 3)', 'self.part["raid"]["attacks"]'),
    "resting banners defend": ('if one["ready"]) + len', ') + len'),
    "a defence must be larger": ("held = sum(shares) >= strength", "held = sum(shares) > strength"),
    "a fourth laurel": ('self.part["laurels"][best[0]] < 3', 'self.part["laurels"][best[0]] < 4'),
    "nobody is paid at the limit of laurels": ("elif max(shares):", "elif len(best) > 1:"),
    "goods from the lowest seat on": ("best = [s for s in self.clockwise(active)", "best = [s for s in range(self.seats)"),
    "who has no city shields the rest": ("for s in range(self.seats) if choices[s]), default=None)", "for s in range(self.seats)), default=None)"),
    "only one is sacked": ("        for seat in sacked:\n", "        sacked = sacked[:1]\n        for seat in sacked:\n"),
    "a single city is asked for": ("return sorted(s for s in sacked if choices[s] > 1)", "return sorted(s for s in sacked if self.standing(s))"),
    "banners stay ready after an attack": ('        for one in self.part["banners"]:\n            one["ready"] = False\n', ""),
    "the dice count although a laurel won": ("elif not self.won():", "else:"),
    # Decks and the event die
    "the higher die decides": ("[face] >= min(dice)", "[face] >= max(dice)"),
    "five action cards": ("HAND_OF_ACTIONS = 4", "HAND_OF_ACTIONS = 5"),
    "draws start with seat 0": ("            for one in self.clockwise(seat):\n                if self.part[\"levels\"]", "            for one in range(self.seats):\n                if self.part[\"levels\"]"),
    "an empty deck stays empty": ("deck[card], played[card] = played[card], 0", "pass"),
    "a deck forms from every branch": ('            for card in DECKS[branch]:\n                deck[card], played', '            for card in ACTIONS:\n                deck[card], played'),
    "a third action card": ('["actions_played"] < 2, "card', '["actions_played"] < 3, "card'),
    "a sale counts as played": ('self.part["deck"][card] += 1\n', 'self.part["played"][card] += 1\n'),
    # Action cards
    "new_route takes any road": ("need(self.loose(seat, origin) and", 'need(self.state["roads"][origin] == seat and'),
    "new_route joins itself": ("need(self.joins(seat, to, gone=origin)", "need(self.joins(seat, to)"),
    "new_route moves no award": ('to=action["to"]))\n        self.award()', 'to=action["to"]))'),
    "good_seam under the robber": ('["type"] == "land" and hex_ != self.state["robber"]', '["type"] == "land"'),
    "market_day lasts the turn": ('        self.part["turn"]["market_day"] = False\n', ""),
    "market_day needs 2 in the supply": ('count = min(2 if', 'count = 1 if self.state["supply"][move["get"]] < 3 else min(2 if'),
    "toll compares each time": ("        for victim in self.tolls(seat):\n", "        for victim in self.tolls(seat):\n            if self.count(victim) <= self.count(seat):\n                continue\n"),
    "toll reaches who is safe": ('> self.count(seat) and s not in self.part["safe"]]', "> self.count(seat)]"),
    "a barter for nothing": ("self.hand_over(seat, other, {give: count})", "self.hand_over(seat, other, {give: 2})"),
    "a barter with who is safe": ('need(other not in self.part["safe"], "illegal_target", "R-CARD-15")', "pass"),
    "a caravan takes a good": ('return {YIELD[one["terrain"]]: 1 for one in', 'return {SECOND.get(one["terrain"], YIELD[one["terrain"]]): 1 for one in'),
    "a caravan from ruins": ('hexes = {h for c in self.standing(seat)', 'hexes = {h for c in self.pieces(seat, "city")'),
    "alarm_bell wakes who acted": ('            if one["today"] != "acted":\n', "            if True:\n"),
    "ambush keeps the rank": ('max(one["rank"] - 1, 1)', 'one["rank"]'),
    "scouts bring an attack": ("min(origin + 2, 5)", "min(origin + 2, 4)"),
    "safe for the turn only": ('[s for s in self.part["safe"] if s != active]', "[]"),
    "kilns without walls": ('{"tile": 1 + len(self.walls(seat))}', '{"tile": 1}'),
    # Turns, points and the end
    "13 points win": ("POINTS_TO_WIN = 14", "POINTS_TO_WIN = 13"),
    "banners stay tired": ('            one["today"] = "idle"\n        if dice:', "            pass\n        if dice:"),
    "a road_crew stays": ('        self.part["turn"] = new_turn_part()\n', '        self.part["turn"] = new_turn_part() | {"road_crew": self.part["turn"]["road_crew"]}\n'),
    "goods at the start": ("            self.gain(seat, got)\n            self.log.append({\"type\": \"starting", "            got = got + collections.Counter({\"ale\": 1})\n            self.gain(seat, got)\n            self.log.append({\"type\": \"starting"),
    "the thief is told to all": ('if event["type"] == "theft_seen" and who not in', 'if event["type"] == "theft_seen" and who is None and who not in'),
    "everybody sees what is drawn": ('and who != event["event"]["event"]["seat"]:', "and who is None:"),
    # Views, lists and defaults
    "the view counts a deck wrong": ("sum(part[\"deck\"][card] for card in DECKS[branch])", "sum(1 for card in DECKS[branch] if part[\"deck\"][card])"),
    "the view tells the exact supply": ('"one" if count == 1 else "two_or_more"', '"one" if count == 1 else "two_or_more" if count < 9 else "many"'),
    "the default sack is not walled": ('places = [c for c in places if c in referee.part["walls"]] or places', "pass"),
    "the default retreat is the highest": ('if phase == "main" else moves[0]', 'if phase == "main" else moves[-1]'),
    "safe players are listed for a theft": ('seen["targets"] = referee.targets(referee.active(), referee.state["robber"])', 'seen["targets"] = sorted({(referee.state["buildings"][c] or {"seat": referee.active()})["seat"] for c in referee.map.corners[referee.state["robber"]]} - {referee.active()})'),
    "town_feast wants both goods": ("itertools.combinations_with_replacement(GOODS, 2)]", "itertools.combinations(GOODS, 2)]"),
}  # fmt: skip


def plant(name):
    """referee.py and sight.py with one line changed, as modules of their own."""
    old, new = FAULTS[name]
    sources = {file: (HERE / f"{file}.py").read_text() for file in ("referee", "sight")}
    found = [file for file, text in sources.items() if text.count(old) == 1]
    assert len(found) == 1 and not any(text.count(old) > 1 for text in sources.values()), f"the line of the fault `{name}` is not there once: change faults.py with the rules"
    sources[found[0]] = sources[found[0]].replace(old, new)
    made = {}
    for file, text in sources.items():
        made[file] = types.ModuleType(file)
        exec(compile(text, f"{file} with `{name}`", "exec"), made[file].__dict__)
    return made["referee"], made["sight"]


def look_for(name):
    """The first game that finds the fault, or None."""
    import main

    main.LONGEST = MOVES
    engine, tally, started = main.Itself(*plant(name)), collections.Counter(), time.process_time()
    for seed in [seed for seed in range(2 * GAMES) if main.jumps(seed)]:
        try:
            main.Game(seed, engine, tally).play()
        except (main.Difference, AssertionError) as error:
            return name, seed, tally["moves"], str(error)[:150], time.process_time() - started
    return name, None, tally["moves"], "", time.process_time() - started


def prove(name, cores, share, shares):
    names = [name] if name else list(FAULTS)[share - 1 :: shares]
    for one in names:
        plant(one)
    missed = []
    with multiprocessing.Pool(cores) as pool:
        for one, seed, moves, text, seconds in pool.imap_unordered(look_for, names):
            print(f"{'MISSED' if seed is None else 'found '} {one}: " + (f"nothing in {GAMES} games, {moves} moves" if seed is None else f"game {seed}, after {moves} moves, {seconds:.0f} s: {text}"), flush=True)
            missed += [one] * (seed is None)
    print(f"faults: {len(names) - len(missed)} of {len(names)} found")
    if missed:
        sys.exit(1)
