"""The repository of a game that is being played: one lock, one read, one write.

A move changes one game, its seats and the move log. With SQLAlchemy's session that took
about ten statements and most of the processor time of a move. Here it is one statement
to lock, one to read and one to write everything, together with the NOTIFY that
announces it. ``LockedGame`` and its rules are the same: they get the same ``Game``,
which belongs to no session.
"""

import uuid
from collections.abc import AsyncGenerator, Callable, Iterable, Mapping, Sequence
from contextlib import asynccontextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, NoReturn

import asyncpg
from sqlalchemy.dialects.postgresql.asyncpg import dialect as asyncpg_dialect
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.orm import class_mapper
from sqlalchemy.orm.attributes import instance_state
from sqlalchemy.pool import PoolProxiedConnection
from sqlalchemy.sql.elements import KeyedColumnElement

from app.database.base import Base, remove_error_detail
from app.modules.games.exceptions import GameBusyError, GameNotLockedError
from app.modules.games.models import (
    Game,
    GameKind,
    GameMove,
    GameSeat,
    GameStatus,
    RatingChange,
)
from app.modules.games.repository import CurrentRating, GameRepository
from app.modules.games.spectating import NOT_TOLD_YET
from app.modules.ratings.elo import INITIAL_RATING
from app.user.models import User

CHANNEL = "comarca_live"


@dataclass(frozen=True)
class Announcement:
    note: str
    # The same for the spectators, who see it later: game, move and news as JSON.
    trail: tuple[uuid.UUID, int | None, str] | None = None
    # Gets the id of the entry in the trail. Who gives this says later when the players
    # were told (``PlayRepository.store_told``). Without it, they are told right now.
    stored: Callable[[int], None] | None = None


# What to announce with the games that are about to be stored, or None. The transaction
# sends it, so a stored change is always announced and an undone one never is.
announcing: ContextVar[Callable[[Iterable[Game]], Announcement | None] | None] = (
    ContextVar("announcing", default=None)
)

# lock_not_available, deadlock_detected, and a connection that Postgres closed, also
# because its transaction did nothing or lasted for too long.
_BUSY = {"55P03", "40P01", "25P03", "25P04", "57P01"}

_dialect = asyncpg_dialect()
Convert = Callable[[Any], Any] | None
Columns = list[KeyedColumnElement[Any]]


class _Columns:
    """The columns of a model that a game in play needs, and how to convert them."""

    def __init__(self, model: type[Base], alias: str, columns: Columns):
        self._model = model
        self._mapper = class_mapper(model)
        self.sql = ", ".join(f'{alias}."{column.name}"' for column in columns)
        self.count = len(columns)
        self._read: list[tuple[str, Convert]] = [
            (
                column.name,
                column.type.dialect_impl(_dialect).result_processor(_dialect, None),
            )
            for column in columns
        ]
        self._write: dict[str, Convert] = {
            column.name: column.type.dialect_impl(_dialect).bind_processor(_dialect)
            for column in columns
        }

    def build(self, values: Iterable[Any]) -> Any:
        """Make a row as if a session had read it and let it go. Reading a column that
        is not here raises."""
        return self.of(
            {
                name: convert(value) if convert else value
                for (name, convert), value in zip(self._read, values, strict=True)
            }
        )

    def of(self, values: Mapping[str, Any]) -> Any:
        row = self._mapper.class_manager.new_instance()
        state = instance_state(row)
        state.dict.update(values)
        state.key = self._mapper.identity_key_from_instance(row)
        return row

    def stored(self, name: str, value: Any) -> Any:
        convert = self._write[name]
        return convert(value) if convert else value


def _all_but(model: type[Base], *names: str) -> Columns:
    return [c for c in model.__table__.columns if c.name not in names]


_game = _Columns(Game, "g", _all_but(Game, "initial_entropy"))
_seat = _Columns(GameSeat, "s", _all_but(GameSeat))
_user = _Columns(
    User,
    "u",
    [User.__table__.c[name] for name in ("id", "display_name", "avatar", "email")],
)
_move = _Columns(GameMove, "m", _all_but(GameMove))
_change = _Columns(RatingChange, "c", _all_but(RatingChange))

# One row for each seat. The state is 4 KB, so only the first of them has it.
_STATE_ONCE = "CASE WHEN row_number() OVER (ORDER BY s.seat) = 1 THEN g.state END"
_READ = f"""
SELECT {_game.sql.replace('g."state"', _STATE_ONCE)}, {_seat.sql}, {_user.sql},
    (SELECT max(id) FROM outages)
FROM games g
LEFT JOIN game_seats s ON s.game_id = g.id
LEFT JOIN "user" u ON u.id = s.user_id
WHERE g.id = $1
ORDER BY s.seat
"""


# The outages after $1 that a game lost time to, which began at $2.
_MISSED = """
SELECT max(id), min(began_at) FILTER (WHERE ended_at > $2::timestamptz),
    sum(ended_at - greatest(began_at, $2)) FILTER (WHERE ended_at > $2)
FROM outages WHERE id > $1
"""
_SIGNS = """
SELECT id, greatest(started_at, last_alive_at) FROM server_processes
WHERE id = ANY($1::uuid[])
"""


# Whether it began, the seat of a user and whether they left it.
_GLANCE = """
SELECT g.started_at IS NOT NULL, s.seat, s.bot_reason = 'left'
FROM games g
LEFT JOIN game_seats s ON s.game_id = g.id AND s.user_id = $2
WHERE g.id = $1
"""


@dataclass(frozen=True)
class MissedOutages:
    """What happened while no server process was alive, and the game does not have yet."""

    last_id: int
    # When the first one began. None: all ended before the game started.
    began_at: datetime | None
    lost: timedelta
    # The last sign of life of each process that holds a seat.
    signs: Mapping[uuid.UUID, datetime]


@dataclass(frozen=True)
class Glance:
    """What a user is to a game, read without its lock. It only serves to refuse: who
    passes is checked again with the lock."""

    # Also after they left it.
    has_seat: bool
    # From their seat, as it is now: spectators are in ``gallery.py``.
    may_watch: bool


_STRANGER = Glance(has_seat=False, may_watch=False)


class QuickGameRepository(GameRepository):
    """Only for changes to games that started. Rooms use ``GameRepository``."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine
        self._connection: asyncpg.Connection | None = None
        self._new_moves: list[GameMove] = []
        # The newest outage when the games were read, and those that did not get it yet.
        self._newest_outage: int | None = None
        self._behind: set[uuid.UUID] = set()

    @property
    def _session(self) -> NoReturn:  # type: ignore[override]
        raise GameNotLockedError(
            "A game in play has no session, and another transaction would not hold its "
            "lock. Give this class its own version of the method."
        )

    async def glance(self, game_id: uuid.UUID, user_id: uuid.UUID) -> Glance:
        """Look who asks before the game is locked: people without a seat must not be
        able to hold up those who play."""
        pooled = await self._engine.raw_connection()
        connection: Any = pooled.driver_connection
        try:
            row = await connection.fetchrow(_GLANCE, game_id, user_id)
        except BaseException as error:
            pooled.invalidate()
            if _is_busy(error, connection):
                raise GameBusyError() from error
            raise
        finally:
            pooled.close()
        if row is None:
            return _STRANGER
        started, seat, has_left = row
        has_seat = seat is not None
        return Glance(has_seat, started and has_seat and not has_left)

    # --- The transaction ----------------------------------------------------

    @asynccontextmanager
    async def locked(
        self, game_ids: Iterable[uuid.UUID]
    ) -> AsyncGenerator[dict[uuid.UUID, Game]]:
        if self._connection is not None:
            raise GameNotLockedError("A `locked` block inside another one")
        pooled = await self._engine.raw_connection()
        connection: Any = pooled.driver_connection
        self._connection, self._new_moves, self._behind = connection, [], set()
        try:
            games = await self._lock_all(connection, sorted(set(game_ids)))
            yield games
            await self._store(connection, games.values())
            await connection.execute("COMMIT")
        except BaseException as error:
            await _undo(pooled, connection)
            remove_error_detail(error)
            if _is_busy(error, connection):
                raise GameBusyError() from error
            raise
        finally:
            self._connection = None
            # The transaction is over, so this only gives it back.
            pooled.close()

    async def _lock_all(
        self, connection: asyncpg.Connection, game_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, Game]:
        locks = (
            f"SELECT 1 FROM games WHERE id = '{id_}' FOR UPDATE" for id_ in game_ids
        )
        await connection.execute("; ".join(["BEGIN", *locks]))
        games = {}
        for game_id in game_ids:
            # A statement of its own: one that waited for the lock would show the
            # seats as they were before it.
            rows = await connection.fetch(_READ, game_id)
            if rows:
                *_, newest = rows[0]
                self._newest_outage = newest
                games[game_id] = game = _build_game([tuple(row)[:-1] for row in rows])
                if newest is not None and newest > (game.outage_id or 0):
                    self._behind.add(game_id)
                if game.kind == GameKind.RANKED and game.status == GameStatus.FINISHED:
                    changes = await connection.fetch(
                        f"SELECT {_change.sql} FROM rating_changes c "
                        "WHERE c.game_id = $1",
                        game_id,
                    )
                    game.__dict__["rating_changes"] = [
                        _change.build(tuple(row)) for row in changes
                    ]
        return games

    async def _store(
        self, connection: asyncpg.Connection, games: Iterable[Game]
    ) -> None:
        write = _Write()
        for game in games:
            if "status" in _changes(game):
                # The end of a game, as `locking.py` counts it for a session.
                game.version += 1
            write.update(_game, game, ["id"])
            for seat in game.seats:
                write.update(_seat, seat, ["game_id", "seat"])
        for move in self._new_moves:
            write.insert(_move, move)
        announce = announcing.get()
        announced = announce(games) if announce else None
        if announced is not None and announced.trail is not None:
            write.trail(*announced.trail, is_told=announced.stored is None)
        if announced is not None or write.parts:
            entry, newest = await write.run(
                connection, announced.note if announced else None
            )
            if newest != self._newest_outage:
                # This server hung since it read the game, and others found that nobody was
                # alive. A deadline from after that must not move with those of before.
                raise GameBusyError()
            if announced is not None and announced.stored is not None and entry:
                announced.stored(entry)

    # --- What LockedGame asks -----------------------------------------------

    def _open(self) -> asyncpg.Connection:
        if self._connection is None:
            raise GameNotLockedError("No game is locked")
        return self._connection

    def add_move(self, move: GameMove) -> None:
        move.created_at = datetime.now(UTC)
        self._new_moves.append(move)

    async def find_move(
        self, game_id: uuid.UUID, seat: int, client_move_id: uuid.UUID
    ) -> GameMove | None:
        row = await self._open().fetchrow(
            f"SELECT {_move.sql} FROM game_moves m "
            "WHERE m.game_id = $1 AND m.seat = $2 AND m.client_move_id = $3",
            game_id,
            seat,
            client_move_id,
        )
        return _move.build(row) if row else None

    async def has_moved_since(self, game_id: uuid.UUID, seat: int, seq: int) -> bool:
        return await self._open().fetchval(
            "SELECT EXISTS (SELECT 1 FROM game_moves "
            "WHERE game_id = $1 AND seq > $2 AND seat = $3)",
            game_id,
            seq,
            seat,
        )

    async def missed_outages(self, game: Game) -> MissedOutages | None:
        if game.id not in self._behind:
            return None
        self._behind.discard(game.id)
        last_id, began_at, lost = await self._open().fetchrow(
            _MISSED, game.outage_id or 0, game.started_at
        )
        signs = await self._open().fetch(
            _SIGNS, [seat.process_id for seat in game.seats if seat.process_id]
        )
        return MissedOutages(last_id, began_at, lost or timedelta(), dict(signs))

    async def last_move_at(self, game_id: uuid.UUID, seat: int) -> datetime | None:
        for move in reversed(self._new_moves):  # A move of this transaction counts.
            if move.seat == seat:
                return move.created_at
        return await self._open().fetchval(
            "SELECT created_at + coalesce("
            "(SELECT sum(ended_at - greatest(began_at, created_at)) FROM outages "
            "WHERE ended_at > created_at), '0') "
            "FROM game_moves WHERE game_id = $1 AND seat = $2 ORDER BY seq DESC LIMIT 1",
            game_id,
            seat,
        )

    async def ensure_process(self, process_id: uuid.UUID) -> None:
        await self._open().execute(
            "INSERT INTO server_processes (id, started_at, last_alive_at) "
            # As `PlayRepository.store_start`: `processes.py` says when it is alive.
            "VALUES ($1, now(), to_timestamp(0)) ON CONFLICT DO NOTHING",
            process_id,
        )

    async def lock_ratings(
        self, user_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, CurrentRating]:
        # By user id in each statement: two games with the same people that end at once
        # must not wait for each other. The first lock also keeps the accounts.
        accounts = await self._open().fetch(
            'SELECT id FROM "user" WHERE id = ANY($1::uuid[]) AND email IS NOT NULL '
            "ORDER BY id FOR KEY SHARE",
            user_ids,
        )
        account_ids = [row["id"] for row in accounts]
        await self._open().execute(
            "INSERT INTO ratings (user_id, rating, games_played, created_at, updated_at) "
            "SELECT id, $2, 0, now(), now() "
            "FROM unnest($1::uuid[]) WITH ORDINALITY AS a(id, place) ORDER BY place "
            "ON CONFLICT DO NOTHING",
            account_ids,
            INITIAL_RATING,
        )
        rows = await self._open().fetch(
            "SELECT user_id, rating, games_played FROM ratings "
            "WHERE user_id = ANY($1::uuid[]) ORDER BY user_id FOR UPDATE",
            account_ids,
        )
        return {
            row["user_id"]: CurrentRating(row["rating"], row["games_played"])
            for row in rows
        }

    async def change_ratings(self, game: Game, changes: list[RatingChange]) -> None:
        # `now()` is when the transaction began. The changes of one person must have the
        # order in which they were made, so take the time after the locks.
        await self._open().execute(
            "WITH c AS (INSERT INTO rating_changes "
            "(game_id, user_id, rating_before, rating_after, created_at) "
            "SELECT $1, n.*, clock_timestamp() FROM unnest($2::uuid[], $3::int[], $4::int[]) AS n "
            "RETURNING user_id, rating_after) "
            "UPDATE ratings r SET rating = c.rating_after, "
            "games_played = r.games_played + 1, updated_at = clock_timestamp() "
            "FROM c WHERE r.user_id = c.user_id",
            game.id,
            [change.user_id for change in changes],
            [change.rating_before for change in changes],
            [change.rating_after for change in changes],
        )
        game.__dict__["rating_changes"] = changes


def _build_game(rows: list[tuple[Any, ...]]) -> Game:
    game = _game.build(rows[0][: _game.count])
    first_user = _game.count + _seat.count
    seats = []
    for row in rows:
        if row[_game.count] is None:
            continue  # A game without seats.
        seat = _seat.build(row[_game.count : first_user])
        user = row[first_user:]
        seat.__dict__["player"] = _user.build(user) if user[0] is not None else None
        seats.append(seat)
    game.__dict__["seats"] = seats
    return game


def _changes(row: Any) -> list[str]:
    """The columns that were set, if one of them has another value now."""
    state = instance_state(row)
    names = [name for name in state.committed_state if name in state.dict]
    if any(state.dict[name] != state.committed_state[name] for name in names):
        # All of them, so that there are few different statements to prepare.
        return sorted(names)
    return []


def ends_now(game: Game) -> bool:
    """Whether the change that is about to be stored ends the game."""
    return "status" in _changes(game)


class _Write:
    """One statement that writes everything."""

    def __init__(self) -> None:
        self.parts: list[str] = []
        self._values: list[Any] = []
        self._entry = "NULL"

    def _add(self, columns: _Columns, name: str, value: Any) -> str:
        self._values.append(columns.stored(name, value))
        return f"${len(self._values)}"

    def update(self, columns: _Columns, row: Any, key: list[str]) -> None:
        names = _changes(row)
        if not names:
            return
        if "updated_at" not in names:
            row.updated_at = datetime.now(UTC)
            names.append("updated_at")
        sets = [f'"{n}" = {self._add(columns, n, getattr(row, n))}' for n in names]
        where = [f'"{n}" = {self._add(columns, n, getattr(row, n))}' for n in key]
        self.parts.append(
            f"UPDATE {row.__tablename__} SET {', '.join(sets)} "
            f"WHERE {' AND '.join(where)}"
        )

    def insert(self, columns: _Columns, row: Any) -> None:
        names = [column.name for column in row.__table__.columns]
        values = [self._add(columns, name, getattr(row, name)) for name in names]
        self.parts.append(
            f"INSERT INTO {row.__tablename__} "
            f"({', '.join(names)}) VALUES ({', '.join(values)})"
        )

    def trail(
        self, game_id: uuid.UUID, seq: int | None, news: str, *, is_told: bool
    ) -> None:
        first = len(self._values) + 1
        self._values += [game_id, seq, news, timedelta() if is_told else NOT_TOLD_YET]
        self._entry = f"(SELECT id FROM w{len(self.parts)})"
        self.parts.append(
            "INSERT INTO game_trail (game_id, seq, news, at) VALUES "
            f"(${first}, ${first + 1}, ${first + 2}, clock_timestamp() + ${first + 3}) "
            "RETURNING id"
        )

    async def run(
        self, connection: asyncpg.Connection, note: str | None
    ) -> tuple[int | None, int | None]:
        """Return the id of the entry in the trail, if there is one, and of the newest
        outage."""
        steps = [f"w{number} AS ({part})" for number, part in enumerate(self.parts)]
        last = f"SELECT {self._entry}, (SELECT max(id) FROM outages)"
        if note is not None:
            self._values += [CHANNEL, note]
            last += f", pg_notify(${len(self._values) - 1}, ${len(self._values)})"
        sql = f"WITH {', '.join(steps)} {last}" if steps else last
        entry, newest, *_ = await connection.fetchrow(sql, *self._values)
        return entry, newest


async def _undo(pooled: PoolProxiedConnection, connection: asyncpg.Connection) -> None:
    try:
        await connection.execute("ROLLBACK", timeout=5)
    except BaseException:
        # Nobody may get a connection with an open transaction.
        pooled.invalidate()


def _is_busy(error: BaseException, connection: asyncpg.Connection) -> bool:
    """Another one held the lock for too long, or this one lost its connection."""
    if isinstance(error, asyncpg.PostgresError):
        code = getattr(error, "sqlstate", None) or ""
        return code in _BUSY or code.startswith("08")
    return isinstance(error, asyncpg.InterfaceError | OSError) and (
        connection.is_closed()
    )
