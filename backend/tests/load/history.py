"""What a server that is open for a while has stored: accounts with ratings and finished
games, so that pages and moves do not work on empty tables."""

from __future__ import annotations

import random
import uuid
from typing import TYPE_CHECKING

from tests.e2e.past_games import play_a_game, store
from tests.e2e.table import COLOURS

if TYPE_CHECKING:
    from tests.e2e.stack import Database

_DIFFERENT_GAMES = 20


def store_the_past(db: Database, accounts: int, games: int) -> None:
    rng = random.Random(7)
    people = [
        str(uuid.UUID(int=rng.getrandbits(128), version=4)) for _ in range(accounts)
    ]
    db.execute(
        'INSERT INTO "user" (id, email, display_name, avatar, is_active, password, '
        "created_at, updated_at) SELECT id, id || '@example.com', "
        "'Persona ' || substr(id::text, 1, 6), 'lion', true, NULL, now(), now() "
        "FROM unnest(%s::uuid[]) AS id",
        (people,),
    )
    db.execute(
        "INSERT INTO ratings (user_id, rating, games_played, created_at, updated_at) "
        "SELECT id, 700 + (random() * 800)::int, 5 + (random() * 60)::int, now(), now() "
        "FROM unnest(%s::uuid[]) AS id",
        (people,),
    )
    first = []
    for seed in range(min(_DIFFERENT_GAMES, games)):
        game = play_a_game(seed)
        first.append(store(db, game, rng.sample(people, 4), kind="ranked"))
        winner = game.states[-1]["phase"]["turn"]["active"]
        db.execute(
            "UPDATE game_seats SET outcome = 'finished', points = 5 + (seat = %s)::int * 5, "
            "place = CASE WHEN seat = %s THEN 1 ELSE 2 END WHERE game_id = %s",
            (winner, winner, first[-1]),
        )
        for seat, colour in enumerate(COLOURS):
            db.execute(
                "UPDATE game_seats SET colour = %s WHERE game_id = %s AND seat = %s",
                (colour, first[-1], seat),
            )
    for number in range(len(first), games):
        _copy(db, first[number % len(first)], rng.sample(people, 4), rng.randrange(720))
    db.execute("ANALYZE")


def _columns(db: Database, table: str, *but: str) -> str:
    rows = db.fetch_all(
        "SELECT quote_ident(column_name) FROM information_schema.columns WHERE "
        "table_schema = 'public' AND table_name = %s AND is_generated = 'NEVER' "
        "AND column_name <> ALL(%s) ORDER BY ordinal_position",
        (table, list(but)),
    )
    return ", ".join(name for (name,) in rows)


def _copy(db: Database, game_id: str, people: list[str], hours_ago: int) -> None:
    """The same game again, played by others at another time."""
    new = str(uuid.uuid4())
    games = _columns(db, "games", "id", "finished_at")
    db.execute(
        f"INSERT INTO games (id, finished_at, {games}) SELECT %s, "
        f"now() - make_interval(hours => %s), {games} FROM games WHERE id = %s",
        (new, hours_ago, game_id),
    )
    seats = _columns(db, "game_seats", "game_id", "user_id")
    db.execute(
        f"INSERT INTO game_seats (game_id, user_id, {seats}) SELECT %s, "
        f"(%s::uuid[])[seat + 1], {seats} FROM game_seats WHERE game_id = %s",
        (new, people, game_id),
    )
    moves = _columns(db, "game_moves", "game_id", "client_move_id")
    db.execute(
        f"INSERT INTO game_moves (game_id, client_move_id, {moves}) SELECT %s, "
        "CASE WHEN client_move_id IS NULL THEN NULL ELSE gen_random_uuid() END, "
        f"{moves} FROM game_moves WHERE game_id = %s",
        (new, game_id),
    )
