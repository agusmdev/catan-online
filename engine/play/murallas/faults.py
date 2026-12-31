"""Faults planted in the rules, one at a time. The games must find each of them, or they prove nothing about the engine.

A fault is a line of referee.py or sight.py and what a careless author could have written in its place. The copy with
the fault plays the part of the engine, behind the same exports and in JSON, against the right referee. The situations
of hand_made.py are asked too: a rule that only the referee gets wrong shows there and nowhere else.
"""

import collections
import multiprocessing
import pathlib
import sys
import time
import types

HERE = pathlib.Path(__file__).resolve().parent
GAMES = 150  # after so many games without a difference a fault counts as missed
FEWER = 40  # for one that hand_made.py finds
MOVES = 200  # of each game: many positions find more than long games

FAULTS = {
    # Workshops and goods
    "a workshop works twice": (' and corner not in self.part["turn"]["worked"], "illegal_target", "R-SHOP-1")', ', "illegal_target", "R-SHOP-1")'),
    "a workshop in a ruin": ('need(self.stands(seat, corner), "illegal_target", "R-SHOP-1")', 'need(corner in self.pieces(seat, "city"), "illegal_target", "R-SHOP-1")'),
    "works save the terrain card": ('return {YIELD[MADE_ON[good]]: 1} | ({} if corner in self.part["quarters"]["works"] else {"wood": 1})', 'return {"wood": 1} | ({} if corner in self.part["quarters"]["works"] else {YIELD[MADE_ON[good]]: 1})'),
    "works save wood everywhere": ('({} if corner in self.part["quarters"]["works"] else {"wood": 1})', '({} if self.able(self.owner(corner), "works") else {"wood": 1})'),
    "the empty supply comes first": ('''        need(self.pays(seat, self.price_to_make(corner, good)), "not_enough_cards", "R-SHOP-1")
        need(self.state["supply"].get(good), "supply_empty", "R-SHOP-2")''', '''        need(self.state["supply"].get(good), "supply_empty", "R-SHOP-2")
        need(self.pays(seat, self.price_to_make(corner, good)), "not_enough_cards", "R-SHOP-1")'''),
    "goods do not count for a 7": ("return sum(self.hand(seat).values())", "return sum(self.hand(seat)[c] for c in RESOURCES)"),
    "a fair gives goods 2:1 only": ("rates |= {3, 2} if card in GOODS else {3}", "rates |= {2} if card in GOODS else {3}"),
    "a fair in a ruin": ('if self.able(seat, "fair"):', 'if any(c in self.part["quarters"]["fair"] for c in self.pieces(seat, "city")):'),
    "a 3:1 port serves no goods": ("                    rates.add(3)\n", "                    rates.add(3 if card in RESOURCES else 4)\n"),
    # Quarters, landmarks, walls and ruins
    "quarters cost by the player": ('QUARTER_PRICES[len(self.quarters(corner))]', 'QUARTER_PRICES[min(sum(len(self.quarters(c)) for c in self.standing(self.owner(corner))), 2)]'),
    "every quarter costs 1": ('QUARTER_PRICES = (1, 1, 2)', 'QUARTER_PRICES = (1, 1, 1)'),
    "the second quarter costs 2": ('QUARTER_PRICES = (1, 1, 2)', 'QUARTER_PRICES = (1, 2, 2)'),
    "no point for a thriving city": ('THRIVING = 1', 'THRIVING = 0'),
    "a landmark costs 2 ale": ('LANDMARK_PRICE = {"tile": 1, "ale": 1, "steel": 1}', 'LANDMARK_PRICE = {"tile": 1, "ale": 2, "steel": 1}'),
    "a landmark in a ruin counts": ('sum(LANDMARK for c in standing if self.marked(c))', 'sum(LANDMARK for c in self.pieces(seat, "city") if self.marked(c))'),
    "a laurel is worth nothing": ('LAUREL * self.part["laurels"][seat]', '0 * self.part["laurels"][seat]'),
    "two landmarks in a city": (' and not self.marked(corner), "illegal_target", "R-MARK-1")', ', "illegal_target", "R-MARK-1")'),
    "a landmark adds 1 splendour": ("+ 2 * self.marked(corner)", "+ self.marked(corner)"),
    "a ruin yields like a city": ("+= 2 if self.stands(seat, corner) else 1", '+= 2 if corner in self.pieces(seat, "city") else 1'),
    "a wall around a ruin": ('need(self.stands(seat, move["corner"]) and move["corner"] not in self.part["walls"]', 'need(move["corner"] in self.pieces(seat, "city") and move["corner"] not in self.part["walls"]'),
    "a sack leaves the wall": ('        self.part["walls"] = [c for c in self.part["walls"] if c != city]\n', ""),
    "a repair for 2 ore": ('REPAIR = {"brick": 1, "wheat": 1, "ore": 1}', 'REPAIR = {"brick": 1, "wheat": 1, "ore": 2}'),
    # Banners
    "4 banners": ("BANNERS = 3", "BANNERS = 4"),
    "one banner on a hex": ("return hex_ != self.state[\"robber\"] and not self.own_banner(seat, hex_)", 'return hex_ != self.state["robber"] and all(one["hex"] != hex_ for one in self.part["banners"])'),
    "banners beside the robber": ('return hex_ != self.state["robber"] and not', "return not"),
    "the robber goes to own banners": ('need(all(one["hex"] != move["hex"] for one in self.part["banners"])', 'need(all(one["hex"] != move["hex"] or one["seat"] == _seat for one in self.part["banners"])'),
    "recruits always start with 1": ("return 2 if any(c in self", "return 1 if any(c in self"),
    "a watch in a ruin trains": ('in self.map.hexes_at[c] for c in self.standing(seat)) else 1', 'in self.map.hexes_at[c] for c in self.pieces(seat, "city")) else 1'),
    "no recruit beside a ruin": ('need(self.builds_on(seat, move["hex"]), "illegal_target", "R-BAN-2")', 'need(any(self.owner(c) == seat and c not in self.part["ruins"] for c in self.map.corners[move["hex"]]), "illegal_target", "R-BAN-2")'),
    "no recruit beside a settlement": ('need(self.builds_on(seat, move["hex"]), "illegal_target", "R-BAN-2")', 'need(any(c in self.pieces(seat, "city") for c in self.map.corners[move["hex"]]), "illegal_target", "R-BAN-2")'),
    "a recruit beside anybody": ('need(self.builds_on(seat, move["hex"]), "illegal_target", "R-BAN-2")', 'need(any(self.owner(c) is not None for c in self.map.corners[move["hex"]]), "illegal_target", "R-BAN-2")'),
    "a march of one step": ('move["to"] in self.map.near[move["origin"]]', 'move["to"] in self.map.beside[move["origin"]]'),
    "the rows of a march change places": ('''        need(self.free_hex(seat, move["to"]), "illegal_target", "R-BAN-1")
        need(self.own_banner(seat, move["origin"]) and move["to"] in self.map.near[move["origin"]], "illegal_target", "R-BAN-3")''', '''        need(self.own_banner(seat, move["origin"]) and move["to"] in self.map.near[move["origin"]], "illegal_target", "R-BAN-3")
        need(self.free_hex(seat, move["to"]), "illegal_target", "R-BAN-1")'''),
    "a march loses the rank": ('self.put(move["to"], seat, one["rank"])', 'self.put(move["to"], seat, 1)'),
    # The raid
    "a day in the first round": ("if number > 1 and active == first and not dice:", "if active == first and not dice:"),
    "a day for a second part": ("if number > 1 and active == first and not dice:", "if number > 1 and active == first:"),
    "no day on a 7": ("        self.day()  # R-WIN-3: if that wins, `play` drops what the 7 asks for\n", ""),
    "one day for everybody": ('DAYS_LARGE = 2', 'DAYS_LARGE = 1'),
    "two days for everybody": ('for _ in range(1 if self.seats < 5 else DAYS_LARGE):', 'for _ in range(DAYS_LARGE):'),
    "two days on a 7": ('        self.day()  # R-WIN-3', '''        self.day()
        if self.seats > 4:
            self.day()  # R-WIN-3'''),
    "a campaign that ends takes the second day": ('''            for _ in range(1 if self.seats < 5 else DAYS_LARGE):
                self.day()''', '''            campaign = self.part["raid"]["campaign"]
            for _ in range(1 if self.seats < 5 else DAYS_LARGE):
                if self.part["raid"]["campaign"] == campaign:
                    self.day()'''),
    "a win stops the second day": ('''            for _ in range(1 if self.seats < 5 else DAYS_LARGE):
                self.day()''', '''            for _ in range(1 if self.seats < 5 else DAYS_LARGE):
                if self.points(active) < POINTS_TO_WIN:
                    self.day()'''),
    "the strength counts campaigns": ('strength = min(STRENGTH + STRONGER * raid["attacks"], STRONGEST)', 'strength = min(STRENGTH + STRONGER * (raid["campaign"] - 1), STRONGEST)'),
    "one stronger for each attack": ('STRENGTH, STRONGER, STRONGEST = 6, 2, 9', 'STRENGTH, STRONGER, STRONGEST = 6, 1, 9'),
    "a first attack of 5": ('STRENGTH, STRONGER, STRONGEST = 6, 2, 9', 'STRENGTH, STRONGER, STRONGEST = 5, 2, 9'),
    "strength without a limit": ('strength = min(STRENGTH + STRONGER * raid["attacks"], STRONGEST)', 'strength = STRENGTH + STRONGER * raid["attacks"]'),
    "an ambush of 1": ('AMBUSH = 2', 'AMBUSH = 1'),
    "an ambush comes before the limit": ('strength = min(STRENGTH + STRONGER * raid["attacks"], STRONGEST)', 'strength = min(STRENGTH + STRONGER * raid["attacks"], STRONGEST + AMBUSH * raid["ambushed"])'),
    "a passing raid was an attack": ('                self.attack(raid["target"])\n', '                self.attack(raid["target"])\n            else:\n                raid["attacks"] += 1\n'),
    "a defence must be larger": ("held = defence >= strength", "held = defence > strength"),
    "only the owner defends": ('return self.alone(target) + sum(self.ranks(s, target) for s in range(self.seats) if s != self.owner(target))', "return self.alone(target)"),
    "a wall is worth 2": ('WALL, WATCH = 3, 1', 'WALL, WATCH = 2, 1'),
    "a watch does not defend": ('WALL, WATCH = 3, 1', 'WALL, WATCH = 3, 0'),
    "the owner always takes the laurel": ("hero = owner if self.alone(city) >= strength else max", "hero = owner if self.alone(city) else max"),
    "helpers from seat 0 on": ("helpers = [s for s in self.clockwise(owner) if s != owner]", "helpers = [s for s in range(self.seats) if s != owner]"),
    "a helper needs more than the owner": ("hero = owner if self.alone(city) >= strength else max", "hero = owner if self.alone(city) >= strength or self.ranks(owner, city) >= max(self.ranks(s, city) for s in helpers) else max"),
    "only the banners of the winner rise": ('                if one["rank"] < 3:\n', '                if one["rank"] < 3 and one["seat"] == hero:\n'),
    "banners rise to 4": ('                if one["rank"] < 3:\n', '                if one["rank"] < 4:\n'),
    "helpers stay after a sack": ("        for one in ground:\n            self.part[\"banners\"].remove(one)", "        for one in [one for one in ground if one[\"seat\"] == owner]:\n            self.part[\"banners\"].remove(one)"),
    "the same city twice": ("cities = [c for c in cities if c != before] or cities", "cities = [*cities]"),
    "no other city, no target": ("cities = [c for c in cities if c != before] or cities", "cities = [c for c in cities if c != before]"),
    "equal cities by the corner": ("(-self.splendour(c), -self.public_points(self.owner(c)), c)", "(-self.splendour(c), c)"),
    "the target by hidden points": ("(-self.splendour(c), -self.public_points(self.owner(c)), c)", "(-self.splendour(c), -self.points(self.owner(c)), c)"),
    "the target by points first": ("(-self.splendour(c), -self.public_points(self.owner(c)), c)", "(-self.public_points(self.owner(c)), -self.splendour(c), c)"),
    "8 campaigns": ("CAMPAIGNS = 9", "CAMPAIGNS = 8"),
    "the raid never goes home": ("CAMPAIGNS = 9", "CAMPAIGNS = 10"),
    "edicts stay after the last campaign": ("        for kind in QUARTERS:\n            self.put_away(kind)\n            self.open_edict(kind)\n        number", "        for kind in QUARTERS if raid[\"campaign\"] < 9 else []:\n            self.put_away(kind)\n            self.open_edict(kind)\n        number"),
    "edicts stay when the raid passes": ("        for kind in QUARTERS:\n            self.put_away(kind)\n            self.open_edict(kind)\n        number", "        for kind in QUARTERS if raid[\"target\"] is not None else []:\n            self.put_away(kind)\n            self.open_edict(kind)\n        number"),
    # The board of edicts
    "never the same edict again": ("for _ in range(COPIES - proclaimed[card])]", "for _ in range(COPIES - proclaimed[card]) if card != self.part[\"board\"][kind]]"),
    "all kinds go back together": ("            for card in EDICTS[kind]:\n                proclaimed[card] = 0", "            for card in ALL_EDICTS:\n                proclaimed[card] = 0"),
    "the last one does not go back": ("            for card in EDICTS[kind]:\n                proclaimed[card] = 0", "            for card in EDICTS[kind]:\n                proclaimed[card] = int(card == self.part[\"board\"][kind])"),
    "two edicts in a turn": ('        need(not self.part["turn"]["proclaimed"], "card_not_playable", "R-EDICT-2")\n', ""),
    "a quarter in a ruin makes edicts cheaper": ('+ (not self.able(seat, kind))}', '+ (not any(c in self.part["quarters"][kind] for c in self.pieces(seat, "city")))}'),
    "any quarter makes edicts cheaper": ('+ (not self.able(seat, kind))}', '+ (not any(self.able(seat, one) for one in QUARTERS))}'),
    "edicts only with the quarter": ('''        getattr(self, "target_" + card)(seat, edict)
''', '''        need(self.able(seat, kind), "card_not_playable", "R-EDICT-2")
        getattr(self, "target_" + card)(seat, edict)
'''),
    "edicts only with a city": ('''        getattr(self, "target_" + card)(seat, edict)
''', '''        need(self.standing(seat), "card_not_playable", "R-EDICT-2")
        getattr(self, "target_" + card)(seat, edict)
'''),
    "an edict for 1 good without the quarter": ('return {GOOD_OF[kind]: (card not in FREE_EDICTS) + (not self.able(seat, kind))}', 'return {GOOD_OF[kind]: max(int(card not in FREE_EDICTS), int(not self.able(seat, kind)))}'),
    "the free edicts are free for all": ('return {GOOD_OF[kind]: (card not in FREE_EDICTS) + (not self.able(seat, kind))}', 'return {GOOD_OF[kind]: (card not in FREE_EDICTS) * (1 + (not self.able(seat, kind)))}'),
    "no edict is free": ('FREE_EDICTS = ("full_kilns", "alarm_bell")', 'FREE_EDICTS = ()'),
    "the bell costs 1": ('FREE_EDICTS = ("full_kilns", "alarm_bell")', 'FREE_EDICTS = ("full_kilns",)'),
    "the next edict comes before the tolls": ('''        getattr(self, "edict_" + edict["type"])(seat, edict)
        self.put_away(kind)
        self.open_edict(kind)''', '''        self.put_away(kind)
        self.open_edict(kind)
        getattr(self, "edict_" + edict["type"])(seat, edict)'''),
    # The edicts
    "a road_crew for one road": ('            "road": {"wood": 1} if turn["road_crew"] else', '            "road": {"wood": 1} if turn["road_crew"] and self.state["roads"].count(seat) % 2 else'),
    "masons last the turn": ('        self.part["turn"]["masons"] = False\n', ""),
    "good_seam under the robber": ('need(due and edict["hex"] != self.state["robber"]', "need(due"),
    "full_kilns without work": ('self.does(self.part["turn"]["worked"])', "pass"),
    "market_day lasts the turn": ('        self.part["turn"]["market_day"] = False\n', ""),
    "market_day needs 2 in the supply": ("count = min(2 if", 'count = 1 if self.state["supply"][move["get"]] < 3 else min(2 if'),
    "toll takes two from who has two": ("            self.rob(seat, victim)\n\n    def edict_town", "            self.rob(seat, victim)\n            if self.count(victim):\n                self.rob(seat, victim)\n\n    def edict_town"),
    "toll reaches cities only": ('guarded = {self.owner(c) for one in self.banners(seat) for c in self.map.corners[one["hex"]]}', 'guarded = {self.owner(c) for one in self.banners(seat) for c in self.map.corners[one["hex"]] if self.owner(c) is not None and self.stands(self.owner(c), c)}'),
    "toll from the lowest seat on": ("return [s for s in self.clockwise(seat)[1:] if s in guarded", "return [s for s in range(self.seats) if s != seat and s in guarded"),
    "a feast for ruins too": ("            if self.standing(other):\n", '            if self.pieces(other, "city"):\n'),
    "the ale of a feast is not there yet": ('self.does("ale" in edict["cards"] or self.has(edict["cards"]) or helped)', 'self.does(self.has(edict["cards"]) or helped)'),
    "a feast only for others does nothing": ('or self.has(edict["cards"]) or helped)', 'or self.has(edict["cards"]))'),
    "a caravan from ruins": ("for c in self.standing(seat) for terrain in", 'for c in self.pieces(seat, "city") for terrain in'),
    "2 marches from the bell": ('self.part["turn"]["free_marches"] = 3', 'self.part["turn"]["free_marches"] = 2'),
    "a levy beside cities only": ('need(self.builds_on(seat, edict["hex"]), "illegal_target", "R-CARD-10")', 'need(any(self.stands(seat, c) for c in self.map.corners[edict["hex"]]), "illegal_target", "R-CARD-10")'),
    "an ambush for nobody": (' and self.part["raid"]["target"] is not None)', ")"),
    "scouts twice in a campaign": ('self.does(not raid["scouted"] and raid', "self.does(raid"),
    "scouts bring day 6": ('min(origin + edict["days"], 5)', 'min(origin + edict["days"], 4)'),
    # Turns, points and the end
    "12 points win": ('POINTS_TO_WIN = 13', 'POINTS_TO_WIN = 12'),
    "always 13 points": ("return min(POINTS_TO_WIN, max(self.public_points(s) for s in range(self.seats)))", "return POINTS_TO_WIN"),
    "hidden points raise the bar": ("return min(POINTS_TO_WIN, max(self.public_points(s) for s in range(self.seats)))", "return min(POINTS_TO_WIN, max(self.points(s) for s in range(self.seats)))"),
    "a win waits for the discards": ("if self.turn() and self.won():", 'if self.turn() and self.won() and self.phase() != "discard":'),
    "a turn keeps its flags": ('        self.part["turn"] = new_turn_part()\n', '        self.part["turn"] = new_turn_part() | {"free_marches": self.part["turn"]["free_marches"]}\n'),
    "goods for year_of_plenty": ('return min(2, sum(self.state["supply"][card] for card in RESOURCES))', 'return min(2, sum(self.state["supply"].values()))'),
    "the thief is told to all": ('if event["type"] == "theft_seen" and who not in', 'if event["type"] == "theft_seen" and who is None and who not in'),
    "a bought card counts at once": ('need(held, "card_not_playable", "R-DEV-4")', "pass"),
    # Views, lists and defaults
    "the view tells the exact supply": ('"one" if count == 1 else "two_or_more"', '"one" if count == 1 else "two_or_more" if count < 9 else "many"'),
    "the view shows no ambush": ('"strength": referee.strength()', '"strength": min(6 + 2 * part["raid"]["attacks"], 9)'),
    "the default looks at every desert": ('places = [move["hex"] for move in moves]', 'places = [h for h in range(len(state["board"]["hexes"])) if h != state["robber"]]'),
    "goods first in the default discard": ("most = max(CARDS, key", "most = max(CARDS[::-1], key"),
    "scouts are listed days first": ('for way in ("back", "forward") for days in (1, 2)]', 'for days in (1, 2) for way in ("back", "forward")]'),
    "town_feast wants two kinds": ("itertools.combinations_with_replacement(GOODS, 2)]", "itertools.combinations(GOODS, 2)]"),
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


def by_hand(rules, sight):
    """Which situation of hand_made.py finds the fault, or None."""
    import hand_made

    right = hand_made.rules, hand_made.sight
    hand_made.rules, hand_made.sight = rules, sight
    try:
        for one in hand_made.TESTS:
            try:
                one()
            except (AssertionError, LookupError, TypeError, ValueError):
                return one.__name__
        return None
    finally:
        hand_made.rules, hand_made.sight = right


def look_for(name):
    """The first game that finds the fault, or None, and the situation that does."""
    import main

    main.LONGEST = MOVES
    planted, started = plant(name), time.process_time()
    hand, engine, tally = by_hand(*planted), main.Itself(*planted), collections.Counter()
    for seed in [seed for seed in range(2 * (FEWER if hand else GAMES)) if main.jumps(seed)]:
        try:
            main.Game(seed, engine, tally).play()
        except (main.Difference, AssertionError) as error:
            return name, hand, seed, tally["moves"], str(error)[:150], time.process_time() - started
    return name, hand, None, tally["moves"], "", time.process_time() - started


def prove(name, cores, share, shares):
    names = [name] if name else list(FAULTS)[share - 1 :: shares]
    for one in names:
        plant(one)
    missed, seen = [], 0
    with multiprocessing.Pool(cores) as pool:
        for one, hand, seed, moves, text, seconds in pool.imap_unordered(look_for, names):
            games = f"in no game, {moves} moves" if seed is None else f"game {seed}, after {moves} moves, {seconds:.0f} s: {text}"
            print(f"{'MISSED' if seed is None and hand is None else 'found '} {one}: by hand in {hand}; {games}", flush=True)
            missed += [one] * (seed is None and hand is None)
            seen += seed is not None
    print(f"faults: {len(names) - len(missed)} of {len(names)} found, {seen} of them in games")
    if missed:
        sys.exit(1)
