#!/usr/bin/env python3
"""Whole games of Murallas y Estandartes: the engine against a second implementation of its rules.

    main.py run FIRST GAMES     every seed is a game. Stops at the first difference and prints the seed and the move
        --cores N               as many processes
        --show                  the table of what came up, and what of expected.txt did not
        --go-on                 every kind of difference once: the game goes on as the rules say, not as the engine does
        --cases FILE            keeps the calls for parity/wasm.mjs, which must give the same bytes (INV-6)
        --itself                the referee plays against itself: no engine is needed
    main.py faults [NAME] [--cores N] [--share 1/3]
                                proves that the games find errors: each fault of faults.py, planted in the rules, must fall

After every move the state and what each audience is told are, byte for byte, what `Referee` gives: it is written from
the contracts and asks nothing of the engine. Then come the invariants (promises.py), and in some of the states the
views, the legal moves, limits and defaults of the seats, a twin that nobody may tell apart (INV-M7), and what the
events told. Before every move two wild ones, most of them illegal, must get the error of contracts/engine.md. At the
end the log gives the same state again (INV-7).

While the engine answers the roll of the dice with "not there yet", its missing moves are counted and everything else is
compared. From the first roll that it answers, nothing may be missing. ENGINE names another library than
dist/libengine.so.
"""

import argparse
import collections
import ctypes
import functools
import json
import multiprocessing
import os
import pathlib
import random
import struct
import sys
import time

import notes
import player
import promises
import referee as rules
import sight
from table import ACTIONS, COLOURS

HERE = pathlib.Path(__file__).resolve().parent
DIST = HERE.parents[1] / "dist"
EXPORTS = ("engine_new", "engine_apply", "engine_view", "engine_legal")
ROOM = 1 << 18
LONGEST = 1500  # moves. A random game has no end of its own (O-BOT-3)
NOT_YET = ["malformed_move", "O-EXP-3"]  # what the engine answers to a move that it cannot carry out yet


class Difference(Exception):
    """`kind` names the difference without the numbers of one game."""

    def __init__(self, kind, text, not_yet=None):
        super().__init__(text)
        self.kind, self.not_yet = kind, not_yet


def compact(value):
    return json.dumps(value, separators=(",", ":")).encode()


class Library:
    """The engine through its real exports."""

    def __init__(self, cases=None):
        self.engine, self.cases = ctypes.CDLL(os.environ.get("ENGINE", str(DIST / "libengine.so"))), cases
        self.buffer = ctypes.create_string_buffer(ROOM)
        for name in EXPORTS:
            getattr(self.engine, name).restype = ctypes.c_uint64
            getattr(self.engine, name).argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]

    def call(self, name, data):
        size = getattr(self.engine, name)(data, len(data), self.buffer, ROOM)
        if self.engine.blood_last_trap_code():
            raise Difference(f"trap in {name}", f"trap in {name}: {data.decode()}")
        answer = ctypes.string_at(self.buffer, size)
        if self.cases:
            self.cases.write(struct.pack("<BIIII", len(name), len(data), ROOM, size, size) + name.encode() + data + answer)
        return answer


class Itself:
    """The referee, or a copy with a fault in it, behind the same exports."""

    def __init__(self, rules_=rules, sight_=sight):
        self.rules, self.sight = rules_, sight_

    def call(self, name, data):
        try:
            return self.answer(name, json.loads(data))
        except (LookupError, TypeError, ValueError, AttributeError) as error:  # what a trap is in the engine
            raise Difference(f"trap in {name}", f"trap in {name}: {error!r}") from error

    def answer(self, name, value):
        if name == "engine_new":
            return compact({"type": "ok", "state": self.rules.Referee.new(value["config"], value["entropy"]).state})
        if name == "engine_legal":  # it gets the state, because a view does not make a Referee
            one = self.rules.Referee(value["state"])
            return compact({"type": "ok", "legal": self.sight.legal(one, value["seat"])})
        one = self.rules.Referee(value["state"])
        if name == "engine_view":
            return compact({"type": "ok", "view": self.sight.view(one, value["viewer"].get("seat"))})
        return answer_to(one, value["seat"], value["move"], value["entropy"])


ALL_OF_OURS = {name for name in rules.OUR_MOVES if name != "play_action"} | {f"play_action {card}" for card in ACTIONS} | {"roll_dice"}


@functools.cache
def unfinished(engine):
    """The moves that may be missing: all of Murallas while the engine cannot roll its dice, and none from then on."""
    if isinstance(engine, Itself):
        return frozenset()
    luck = random.Random(0)
    referee = rules.Referee.new({"mode": "variable", "colours": COLOURS[:3]}, luck.randbytes(192).hex())
    while referee.phase() != "roll":
        seat = referee.acts()[0]
        referee.play(seat, luck.choice(sight.legal_moves(referee, seat)), luck.randbytes(40).hex())
    answer = engine.call("engine_apply", compact({"state": referee.state, "seat": referee.active(), "move": {"type": "roll_dice"}, "entropy": "00" * 40}))
    return frozenset(ALL_OF_OURS if answer == refusal(NOT_YET) else ())


def expected_error(referee, seat, move):
    if move in player.BROKEN and referee.phase() != "finished":
        return ["malformed_move", "O-MOVE-1"]
    no = referee.verdict(seat, move)
    return list(no) if no else None


def refusal(no):
    return compact({"type": "error", "error": {"code": no[0], "rule": no[1]}})


def answer_to(referee, seat, move, entropy):
    """What engine_apply must answer. The move is played on `referee` if it is legal."""
    if no := expected_error(referee, seat, move):
        return refusal(no)
    referee.play(seat, move, entropy)
    heard = [{"type": "seat", "seat": s, "events": referee.heard_by(s)} for s in range(referee.seats)]
    return compact({"type": "ok", "state": referee.state, "deliveries": [*heard, {"type": "spectator", "events": referee.heard_by(None)}]})


def compare(got, want, what):
    """Two answers, byte for byte, and in words where they part."""
    if got == want:
        return
    a, b = json.loads(got), json.loads(want)
    if a == b:
        raise Difference(f"{what}: order", f"{what}: the keys are not in the order of the schema")
    where = ""
    while type(a) is type(b) and (isinstance(a, dict) and a.keys() == b.keys() or isinstance(a, list) and len(a) == len(b)):
        key = next(k for k in (a if isinstance(a, dict) else range(len(a))) if a[k] != b[k])
        a, b, where = a[key], b[key], f"{where}.{key}"
    name = "".join("" if part.isdigit() else "." + part for part in where.split(".")[1:])
    raise Difference(f"{what}{name}", f"{what}{where}: the engine gives {json.dumps(a)[:600]}, and the rules give {json.dumps(b)[:600]}")


def as_jsonb(value):
    """Postgres orders keys by length, then by bytes."""
    if isinstance(value, dict):
        return {k: as_jsonb(value[k]) for k in sorted(value, key=lambda k: (len(k), k))}
    return [as_jsonb(v) for v in value] if isinstance(value, list) else value


def same_list(got, want, not_yet):
    """INV-4 and INV-11, with the first wrong move by its name. `not_yet` are the kinds that the engine cannot play yet."""
    if got == want:
        return
    if not_yet:
        given, wanted = json.loads(got), json.loads(want)
        wanted["legal"]["moves"] = [move for move in wanted["legal"]["moves"] if name_of(move) not in not_yet or move in given["legal"]["moves"]]
        if given["legal"]["default"] is None and wanted["legal"]["default"] and name_of(wanted["legal"]["default"]) in not_yet:
            wanted["legal"]["default"] = None
        got, want = compact(given), compact(wanted)
    listed, right = json.loads(got)["legal"]["moves"], json.loads(want)["legal"]["moves"]
    for move in listed:
        if move not in right:
            raise Difference(f"INV-4: {name_of(move)} offered", f"INV-4: engine_legal gives {json.dumps(move)}, which is not legal")
    for move in right:
        if move not in listed:
            raise Difference(f"INV-4: {name_of(move)} missing", f"INV-4: engine_legal does not give {json.dumps(move)}")
    compare(got, want, "engine_legal")


def name_of(move):
    kind = player.kind_of(move)
    return f"{kind} {move['move']['move']['action']['type']}" if kind == "play_action" and "action" in move["move"]["move"] else kind


def jumps(seed):
    """Whether this game goes on in the middle of one: four seeds, of 4, 3, 6 and 5 players, do and four do not."""
    return seed // 4 % 2 == 1


class Game:
    def __init__(self, seed, engine, tally, go_on=None):
        self.seed, self.engine, self.tally, self.go_on = seed, engine, tally, go_on
        self.luck = random.Random(seed)
        self.last = None
        self.waiting = unfinished(engine)

    def apart(self, one):
        """Stops the game, or keeps the first difference of its kind."""
        if one.not_yet and self.waiting:
            self.tally[f"not there yet {one.not_yet}"] += 1
            return
        if self.go_on is None:
            raise one
        kind, text = one.kind, str(one)
        self.tally[f"difference {kind}"] += 1
        if kind not in self.go_on:
            self.go_on[kind] = f"seed {self.seed}, after {self.count} moves: {text}"

    def check(self, function, *args):
        try:
            function(*args)
        except Difference as one:
            self.apart(one)
        except AssertionError as error:
            self.apart(Difference(str(error).split(":")[0] if "EVENTS" not in str(error) else ":".join(str(error).split(":")[:2]), str(error)))

    def ask(self, name, value, want, what):
        self.check(lambda: compare(self.engine.call(name, value), want, what))

    def apply(self, state, seat, move, entropy, want, what):
        def go():
            self.last = compact({"seat": seat, "move": move, "entropy": entropy})
            answer = self.engine.call("engine_apply", b'{"state":%b,"seat":%d,"move":%b,"entropy":"%b"}' % (state, seat, compact(move), entropy.encode()))
            if answer != want and answer.startswith(b'{"type":"error"') and want.startswith(b'{"type":"error"'):
                got, right = (list(json.loads(one)["error"].values()) for one in (answer, want))
                text = f"INV-4: seat {seat} gets {got} for {json.dumps(move)}, and the rules give {right}"
                raise Difference(f"{what}: error {right}, not {got}", text, name_of(move) if got == NOT_YET else None)
            if answer.startswith(b'{"type":"error"') and want.startswith(b'{"type":"ok"'):
                got = list(json.loads(answer)["error"].values())
                raise Difference(f"{what}: refused with {got}", f"INV-4: seat {seat} gets {got} for the legal {json.dumps(move)}", name_of(move) if got == NOT_YET else None)
            compare(answer, want, what)

        self.check(go)

    def start(self):
        """The first state, and with luck the middle of a game."""
        luck, seed = self.luck, self.seed
        seats = [4, 3, 6, 5][seed % 4]
        config = {"mode": "variable", "colours": luck.sample(COLOURS[: 4 if seats < 5 else 6], seats)}
        entropy = luck.randbytes(192 if seats < 5 else 416).hex()
        self.count, self.log = 0, []
        first = rules.Referee.new(config, entropy)
        if isinstance(self.engine, Library):
            short = {"config": config, "entropy": entropy[2:], "expansion": {"type": "murallas"}}
            self.ask("engine_new", compact(short), refusal(["not_enough_entropy", "O-RAND-6"]), "engine_new with a byte less")
        self.ask("engine_new", compact({"config": config, "entropy": entropy, "expansion": {"type": "murallas"}}), compact({"type": "ok", "state": first.state}), "engine_new")
        self.player = player.Player(luck, seats)
        self.tally[f"games, {seats} players"] += 1
        self.tally[f"games of {self.player.theme}"] += 1
        self.jump = jumps(seed)
        return first

    def look(self, referee, state):
        """The views, and what each seat may do."""
        luck, seats = self.luck, range(referee.seats)
        for who in {luck.choice([None, *seats]), luck.choice(seats), *referee.acts()[:1]}:
            viewer = {"type": "spectator"} if who is None else {"type": "seat", "seat": who}
            view = sight.view(referee, who)
            want = compact({"type": "ok", "view": view})
            self.ask("engine_view", b'{"state":%b,"viewer":%b}' % (state, compact(viewer)), want, "engine_view")
            twin = compact(sight.twin(referee.state, who, luck))
            self.ask("engine_view", b'{"state":%b,"viewer":%b}' % (twin, compact(viewer)), want, "INV-M7: the view of a twin")
            if who is not None:
                right = compact({"type": "ok", "legal": sight.legal(referee, who, self.legal(referee, who))})
                self.check(lambda: same_list(self.list_of(view, state, who), right, self.waiting))  # noqa: B023
            if who == self.listener.who:
                self.check(self.listener.agrees, view)

    def list_of(self, view, state, who):
        if isinstance(self.engine, Itself):
            return self.engine.call("engine_legal", b'{"state":%b,"seat":%d}' % (state, who))
        return self.engine.call("engine_legal", b'{"view":%b}' % compact(view))

    def legal(self, referee, seat):
        """Once for each seat and state."""
        if seat not in self.lists:
            self.lists[seat] = sight.legal_moves(referee, seat)
        return self.lists[seat]

    def play(self):
        luck = self.luck
        referee = self.start()
        listen = luck.choice([None, *range(referee.seats)])
        self.listener = promises.Listener(referee.state, listen)
        state = compact(referee.state)
        origin = state
        while referee.phase() != "finished" and self.count < LONGEST:
            self.lists = {}
            if self.jump and referee.phase() == "roll":
                self.jump = False
                if later := player.middle(referee.state, luck):
                    referee = rules.Referee(later)
                    self.listener = promises.Listener(later, listen)
                    state = origin = compact(later)
                    self.log = []
                    self.tally["games from the middle"] += 1
            if luck.random() < (0.7 if referee.phase() in ("steal", "sack", "retreat", "discard") else 0.2):
                self.look(referee, state)
            for _ in range(2):
                seat, move = player.wild(referee, luck)
                if no := expected_error(referee, seat, move):
                    self.apply(state, seat, move, "00" * 40, refusal(no), "a wild move")
                    self.tally[f"error {no[0]} {no[1]}"] += 1
            seat, move = self.player.step(referee, lambda one: self.legal(referee, one))  # noqa: B023
            if no := referee.verdict(seat, move):
                raise AssertionError(f"the player makes the illegal move {move}: {no}")
            self.turn(referee, state, seat, move)
            state = compact(referee.state)
        self.lists = {}
        self.look(referee, state)
        view = sight.view(referee, listen)
        self.check(self.listener.agrees, view)
        if referee.phase() == "finished":
            for seat in range(referee.seats):
                self.apply(state, seat, {"type": "end_turn"}, "00" * 40, refusal(["game_finished", "O-MOVE-1"]), "after the end")
                self.tally["error game_finished O-MOVE-1"] += 1
        self.tally["games finished" if referee.phase() == "finished" else "games stopped"] += 1
        if isinstance(self.engine, Library) and self.go_on is None and not self.waiting:
            self.again(origin, state)

    def turn(self, referee, state, seat, move):
        luck, was = self.luck, referee.phase()
        entropy = luck.randbytes(40).hex()
        self.tally.update(notes.before(referee, seat, move))
        mixed = compact(as_jsonb(json.loads(state))) if luck.random() < 0.03 and isinstance(self.engine, Library) else None
        want = answer_to(referee, seat, move, entropy)
        self.apply(state, seat, move, entropy, want, f"after {name_of(move)}")
        if luck.random() < 0.02 and isinstance(self.engine, Library):
            self.apply(state, seat, move, entropy[2:], refusal(["not_enough_entropy", "O-RAND-6"]), "with 39 bytes")
        if mixed:
            self.apply(mixed, seat, move, entropy, want, "with its keys in the order of Postgres")
        self.count += 1
        self.log.append((seat, move, entropy))
        self.tally.update(["moves", *notes.after(referee, seat, move, was)])
        self.listener.hear(referee.heard_by(self.listener.who))
        seats = range(referee.seats)
        self.check(promises.invariants, referee.state, [referee.route(s) for s in seats], [referee.points(s) for s in seats])

    def again(self, state, end):
        """INV-7."""
        for seat, move, entropy in self.log:
            answer = self.engine.call("engine_apply", b'{"state":%b,"seat":%d,"move":%b,"entropy":"%b"}' % (state, seat, compact(move), entropy.encode()))
            state = answer[len(b'{"type":"ok","state":') : answer.rindex(b',"deliveries":[')]
        if state != end:
            raise Difference("INV-7", "INV-7: the log gives another end")


def one_game(seed, engine, tally, go_on=None):
    """Plays a seed. Gives what went wrong, with what is needed to see it again, or None."""
    game = Game(seed, engine, tally, go_on)
    try:
        game.play()
    except (Difference, AssertionError) as error:
        return f"seed {seed}, after {game.count} moves: {error}\n  the last call: {(game.last or b'none').decode()}"
    return None


def part(job):
    """What one process plays."""
    seeds, itself, go_on, file = job
    tally, kinds, failed = collections.Counter(), {} if go_on else None, None
    cases = open(file, "wb") if file else None
    engine = Itself() if itself else Library(cases)
    for seed in seeds:
        if failed := one_game(seed, engine, tally, kinds):
            break
    if cases:
        cases.close()
    return tally, kinds or {}, failed


def table(tally):
    for name, count in sorted(tally.items()):
        print(f"{count:12,}  {name}")
    never = [name for name in (HERE / "expected.txt").read_text().splitlines() if not tally[name]]
    print("never came up: " + ("; ".join(never) if never else "nothing on the list"))
    known = set((HERE / "expected.txt").read_text().splitlines())
    if new := sorted(name for name in tally if name not in known and not name.startswith(("difference", "not there yet", "games stopped"))):
        print("not in expected.txt: " + "; ".join(new))


def run(args):
    started, seeds = time.monotonic(), range(args.first, args.first + args.games)
    pieces = [list(seeds[i : i + 5]) for i in range(0, len(seeds), 5)] if args.cores > 1 else [list(seeds)]
    assert not (args.cases and args.cores > 1), "--cases takes one core"
    jobs = [(piece, args.itself, args.go_on, args.cases) for piece in pieces]
    tally, kinds, failures = collections.Counter(), {}, []
    with multiprocessing.Pool(args.cores) if args.cores > 1 else contextless() as pool:
        for done, found, failed in pool.imap_unordered(part, jobs) if pool else map(part, jobs):
            tally += done
            kinds = found | kinds
            if failed:
                failures.append(failed)
                break
    if args.show:
        table(tally)
    for kind, text in sorted(kinds.items()):
        print(f"{tally['difference ' + kind]:8,}  {kind}\n            {text}")
    if failures:
        sys.exit("murallas: " + "\n".join(failures))
    games = tally["games finished"] + tally["games stopped"]
    print(f"murallas: {games} games, {tally['moves']} moves in {time.monotonic() - started:.0f} s, " + (f"{len(kinds)} kinds of difference" if kinds else "the same as the second implementation of the rules"))
    if late := sorted(name.removeprefix("not there yet ") for name in tally if name.startswith("not there yet")):
        print(f"murallas: THE ENGINE CANNOT ROLL ITS DICE YET. The games went on by the rules, and {len(late)} kinds of move were not compared: {', '.join(late)}")
    if kinds:
        sys.exit(1)


class contextless:
    def __enter__(self):
        return None

    def __exit__(self, *_):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("run")
    one.add_argument("first", type=int)
    one.add_argument("games", type=int)
    one.add_argument("--cores", type=int, default=1)
    one.add_argument("--cases")
    for name in ("show", "go-on", "itself"):
        one.add_argument(f"--{name}", action="store_true")
    other = commands.add_parser("faults")
    other.add_argument("name", nargs="?")
    other.add_argument("--cores", type=int, default=1)
    other.add_argument("--share", default="1/1", help="2/3 is the second third of them")
    args = parser.parse_args()
    if args.command == "run":
        return run(args)
    import faults

    return faults.prove(args.name, args.cores, *map(int, args.share.split("/")))


if __name__ == "__main__":
    main()
