"""Rooms and games, their seats and moves, ratings, and the server processes that run them.

The ``games`` row is the lock for everything in a game: whoever changes the game,
its seats or its moves does it inside ``GameService.locked``.

``state``, entropy and rejected moves are secret. They are not loaded unless a query asks for
them (reading them otherwise raises), and they come wrapped (see ``secrets.py``).
"""

import enum
import uuid
from datetime import UTC, datetime
from typing import Any, get_args

from pydantic import Secret
from sqlalchemy import (
    ARRAY,
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Identity,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import TimestampMixin
from app.engine.contract import BoardMode, Colour, Config, ExpansionChoice
from app.modules.games.invite_code import INVITE_CODE_LENGTH
from app.modules.games.secrets import SecretBinary, SecretJSON
from app.user.models import User


class GameStatus(enum.StrEnum):
    LOBBY = "lobby"
    RUNNING = "running"
    FINISHED = "finished"
    ABORTED = "aborted"  # Stopped with no winner (O-BOT-3).


class GameKind(enum.StrEnum):
    PRIVATE = "private"
    RANKED = "ranked"


class BotLevel(enum.StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class SeatOutcome(enum.StrEnum):
    """How a seat ended a finished game."""

    FINISHED = "finished"
    ABANDONED = "abandoned"  # The user left for good.
    REPLACED_BY_BOT = "replaced_by_bot"  # The user was away, and a bot played on.


class BotReason(enum.StrEnum):
    """Why a bot plays for a person (WS-AWAY-2). ``left`` is final."""

    DISCONNECTED = "disconnected"
    IDLE = "idle"
    LEFT = "left"


class RoomAttemptKind(enum.StrEnum):
    CREATE = "create"
    WRONG_CODE = "wrong_code"
    INVITE = "invite"


class MoveOrigin(enum.StrEnum):
    PLAYER = "player"
    TIMER = "timer"
    BOT = "bot"


def _enum(values: type[enum.StrEnum], name: str) -> Enum:
    return Enum(values, name=name, values_callable=lambda e: [m.value for m in e])


# From the engine contract, so that the two cannot disagree.
_board_type = Enum(*get_args(BoardMode), name="board_mode")
_colour_type = Enum(*get_args(Colour), name="colour")
_bot_level_type = _enum(BotLevel, "bot_level")


class Game(TimestampMixin, Base):
    """A room that becomes a game: one row from the lobby to the final result."""

    __tablename__ = "games"
    __table_args__ = (
        CheckConstraint("players BETWEEN 2 AND 6", name="players"),
        CheckConstraint("turn_seconds > 0", name="turn_seconds"),
        CheckConstraint("version >= 1", name="version"),
        CheckConstraint("seq >= 0", name="seq"),
        CheckConstraint(
            "status NOT IN ('running', 'finished') OR (rules_version IS NOT NULL "
            "AND config IS NOT NULL AND initial_entropy IS NOT NULL "
            "AND state IS NOT NULL AND started_at IS NOT NULL)",
            name="started",
        ),
        CheckConstraint(
            "(status IN ('finished', 'aborted')) = (finished_at IS NOT NULL)",
            name="ended",
        ),
        CheckConstraint(
            "(status = 'finished') = (winner_seat IS NOT NULL)", name="winner"
        ),
        CheckConstraint("winner_seat BETWEEN 0 AND players - 1", name="winner_seat"),
        # Ranked games are the base game (O-EXP-7).
        CheckConstraint(
            "expansion IS NULL OR kind = 'private'", name="ranked_without_expansion"
        ),
        # The base game is for 3 or more (R-COMP-1).
        CheckConstraint(
            "players >= 3 OR expansion IS NOT NULL", name="two_players_with_expansion"
        ),
        # An ended game gives its code back and waits for nobody.
        CheckConstraint(
            "invite_code IS NULL OR status IN ('lobby', 'running')", name="invite_code"
        ),
        CheckConstraint(
            "status = 'running' OR "
            "(deadline IS NULL AND awaited_seats = '{}' AND empty_since IS NULL)",
            name="waiting",
        ),
        # A restarted server: WHERE deadline <= now() ORDER BY deadline
        Index(
            "games_deadline_idx",
            "deadline",
            postgresql_where=text("deadline IS NOT NULL"),
        ),
        # The few games that run, among all that ended.
        Index("games_running_idx", "id", postgresql_where=text("status = 'running'")),
        # The list of public rooms looks for those that did not end, or ended just now.
        Index("games_public_idx", "finished_at", postgresql_where=text("is_public")),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    status: Mapped[GameStatus] = mapped_column(
        _enum(GameStatus, "game_status"), default=GameStatus.LOBBY
    )
    kind: Mapped[GameKind] = mapped_column(_enum(GameKind, "game_kind"))
    # Private rooms only, and only while the room or its game is open.
    invite_code: Mapped[str | None] = mapped_column(
        String(INVITE_CODE_LENGTH), unique=True
    )
    # The code it had, so that an old link says "closed" and not "wrong code".
    # Not unique: codes are used again.
    closed_code: Mapped[str | None] = mapped_column(
        String(INVITE_CODE_LENGTH), index=True
    )
    # NULL in a ranked game, or when the host deleted their account.
    host_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user.id", ondelete="SET NULL"), index=True
    )

    board: Mapped[BoardMode] = mapped_column(_board_type)
    # With its options, as ``engine_new`` takes it (O-EXP-1). NULL: the base game.
    expansion: Mapped[ExpansionChoice | None] = mapped_column(JSON(none_as_null=True))
    players: Mapped[int] = mapped_column(SmallInteger)
    turn_seconds: Mapped[int | None] = mapped_column(SmallInteger)  # NULL: no timer
    # Whether people with the link may watch without a seat, some time later
    # (WS-HIDE-3). It can only be turned on before the start.
    spectators_allowed: Mapped[bool] = mapped_column(
        default=False, server_default=text("false")
    )
    # Whether everybody finds it in the list of public rooms: to join before the start,
    # and to watch later if spectators are allowed.
    is_public: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    # Level of the bots that fill empty seats. NULL: bots are not allowed.
    bots: Mapped[BotLevel | None] = mapped_column(_bot_level_type)

    # Goes up with each change of the room (WS-ROOM-2).
    version: Mapped[int] = mapped_column(default=1)

    # Set at the start. With game_moves, enough to rebuild the state exactly.
    rules_version: Mapped[int | None] = mapped_column(SmallInteger)
    config: Mapped[Config | None] = mapped_column(JSON(none_as_null=True))
    initial_entropy: Mapped[Secret[bytes] | None] = mapped_column(
        SecretBinary, deferred=True, deferred_raiseload=True
    )

    # The state after move number `seq`.
    state: Mapped[Secret[dict[str, Any]] | None] = mapped_column(
        SecretJSON, deferred=True, deferred_raiseload=True
    )
    seq: Mapped[int] = mapped_column(default=0)
    awaited_seats: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger), default=list)
    # When the server must act next: the earliest clock or end of grace of a seat,
    # or a bot's turn. A game that waits for nothing but people has none.
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The clock of `roll` or `main` while cards or a 7 interrupt it (WS-CLOCK-3).
    stopped_clock_left_ms: Mapped[int | None] = mapped_column()
    stopped_clock_raised: Mapped[bool] = mapped_column(
        default=False, server_default=text("false")
    )
    # Since when no person is connected: 10 minutes stop a private game (WS-AWAY-6).
    empty_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The last ``Outage`` that it got back. NULL: none since it started.
    outage_id: Mapped[int | None] = mapped_column()

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    winner_seat: Mapped[int | None] = mapped_column(SmallInteger)

    # The room where the people of this ended private game play again (WS-END-1).
    rematch_room_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("games.id", ondelete="SET NULL"), unique=True
    )

    seats: Mapped[list["GameSeat"]] = relationship(
        order_by="GameSeat.seat", lazy="raise"
    )
    # Loaded only with the lock on a finished ranked game (``QuickGameRepository``).
    rating_changes: Mapped[list["RatingChange"]] = relationship(
        lazy="raise", viewonly=True
    )


class GameSeat(TimestampMixin, Base):
    """A taken seat. An empty one has no row."""

    __tablename__ = "game_seats"
    __table_args__ = (
        # This order also finds a user's games.
        UniqueConstraint("user_id", "game_id", name="game_seats_user_id_game_id_key"),
        UniqueConstraint("game_id", "colour", name="game_seats_game_id_colour_key"),
        CheckConstraint("seat BETWEEN 0 AND 5", name="seat"),
        CheckConstraint("place BETWEEN 1 AND 6", name="place"),
        CheckConstraint("user_id IS NULL OR bot_level IS NULL", name="occupant"),
        # No clock, or one that either runs or is paused.
        CheckConstraint(
            "num_nonnulls(clock_deadline, clock_left_ms) "
            "= num_nonnulls(clock_total_ms)",
            name="clock",
        ),
        CheckConstraint(
            "num_nonnulls(grace_starts_at, grace_ends_at, bot_reason) <= 1",
            name="control",
        ),
        # The seats of a server process that ended.
        Index(
            "game_seats_process_id_idx",
            "process_id",
            postgresql_where=text("process_id IS NOT NULL"),
        ),
        CheckConstraint("grace_used_ms >= 0", name="grace_used_ms"),
        CheckConstraint("starting_rating >= 0", name="starting_rating"),
    )

    game_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("games.id", ondelete="CASCADE"), primary_key=True
    )
    seat: Mapped[int] = mapped_column(
        SmallInteger, primary_key=True, autoincrement=False
    )
    # A guest who registers keeps their user id, and so their seats. With no user
    # and no bot level, the player deleted their account.
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user.id", ondelete="SET NULL")
    )
    # Set for a seat that was a bot from the start.
    bot_level: Mapped[BotLevel | None] = mapped_column(_bot_level_type)
    colour: Mapped[Colour | None] = mapped_column(_colour_type)
    ready: Mapped[bool] = mapped_column(default=False)

    # The clock of this seat, if it must act (WS-CLOCK-3). Several run at once in
    # `discard`. It has `clock_deadline` while it runs, `clock_left_ms` when paused.
    clock_total_ms: Mapped[int | None] = mapped_column()
    clock_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    clock_left_ms: Mapped[int | None] = mapped_column()
    # Whether this clock had its one raise to 10 s (WS-AWAY-4).
    clock_raised: Mapped[bool] = mapped_column(
        default=False, server_default=text("false")
    )

    # The process that holds the socket that plays this seat. NULL: nobody watches.
    process_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("server_processes.id", ondelete="SET NULL")
    )
    # Goes up with each `watch` from this seat. The socket that got the current
    # number is the newest tab (WS-TAB-1).
    watch_number: Mapped[int] = mapped_column(default=0, server_default=text("0"))

    # Who plays: a bot if `bot_reason` is set; else the person, who is away while
    # `grace_ends_at` is set (WS-AWAY-1). `grace_used_ms` counts past absences.
    # `grace_starts_at`: they have until then to come before grace (WS-CLOCK-4).
    bot_reason: Mapped[BotReason | None] = mapped_column(_enum(BotReason, "bot_reason"))
    grace_starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    grace_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    grace_used_ms: Mapped[int] = mapped_column(default=0)
    # Turns in a row in which this seat timed out, once per turn, and the last of
    # them, as `locked_game.turn_of` numbers it. The person's own move clears both.
    timeouts_in_row: Mapped[int] = mapped_column(SmallInteger, default=0)
    last_timeout_turn: Mapped[int | None] = mapped_column()

    # The last move that got a final "no" (WS-MOVE-4), as `StoredRejection`. Secret:
    # a refused `confirm_trade` tells the others about a bluff (WS-HIDE-2).
    last_rejection: Mapped[Secret[dict[str, Any]] | None] = mapped_column(
        SecretJSON, deferred=True, deferred_raiseload=True
    )

    # The rating at the start of a ranked game, which outlives a deleted account.
    # NULL: not ranked, or this user had no rating yet.
    starting_rating: Mapped[int | None] = mapped_column()

    points: Mapped[int | None] = mapped_column(SmallInteger)
    place: Mapped[int | None] = mapped_column(SmallInteger)
    outcome: Mapped[SeatOutcome | None] = mapped_column(
        _enum(SeatOutcome, "seat_outcome")
    )
    # When the person gave up the seat: they left, or the game ended while a bot had it.
    abandoned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    player: Mapped[User | None] = relationship(lazy="raise")

    @property
    def left(self) -> bool:
        """The person gave up this seat for good."""
        return self.bot_reason == BotReason.LEFT


class ServerProcess(Base):
    """A server process that holds sockets (WS-CLOCK-4).

    It stores ``last_alive_at`` every 5 s. After 15 s without, it ended at that time.
    """

    __tablename__ = "server_processes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=UTC)
    )
    last_alive_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=UTC)
    )
    # It said goodbye, so nobody has to wait whether it says something more.
    has_left: Mapped[bool] = mapped_column(default=False, server_default=text("false"))


class Outage(Base):
    """A time without any server process: every stored deadline of the games that ran
    moves by it (WS-CLOCK-4). ``app.modules.play.outages`` does so.
    """

    __tablename__ = "outages"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    # The last sign of life of any process.
    began_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class RoomAttempt(TimestampMixin, Base):
    """Something with a limit per hour for a user and for an address
    (``app.modules.rooms``). It is deleted when it no longer counts.
    """

    __tablename__ = "room_attempts"
    __table_args__ = (
        Index("room_attempts_kind_client_address_idx", "kind", "client_address"),
        Index("room_attempts_user_id_kind_idx", "user_id", "kind"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    kind: Mapped[RoomAttemptKind] = mapped_column(
        _enum(RoomAttemptKind, "room_attempt_kind")
    )
    client_address: Mapped[str] = mapped_column()
    # Null when the account is gone: the address keeps its count.
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user.id", ondelete="SET NULL")
    )


class RoomRemoval(TimestampMixin, Base):
    """Somebody the host took out of a room. They stay out until the host says so."""

    __tablename__ = "room_removals"

    room_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("games.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class GameSpectator(Base):
    """Somebody who opened the link of a room to watch. They may do so while its host
    allows it and did not take them out.

    ``game_id`` is no foreign key: checking one takes a lock on the ``games`` row, and
    a crowd that comes to watch would hold up the moves. The sweeper cleans up.
    """

    __tablename__ = "game_spectators"

    game_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class TrailEntry(Base):
    """What everybody may know of one change to a game with spectators, for those who
    see it later (``app.modules.play.gallery``).

    ``news`` is what the server processes tell each other: never a card, nor the move
    itself. It is written in the transaction of the change, so ``id`` has their order.
    No foreign key, as in ``GameSpectator``.
    """

    __tablename__ = "game_trail"

    # The game first, and no index on the id alone: through that, Postgres would look for
    # what is new in one game among the entries of all games.
    game_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    # When the players were told, or later (``spectating.NOT_TOLD_YET``). By the clock of
    # the database, which is also the one that says when it is due.
    at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("clock_timestamp()")
    )
    # Of the move, if there is one in `news`.
    seq: Mapped[int | None] = mapped_column()
    news: Mapped[list[dict[str, Any]]] = mapped_column(JSON)


class GameMove(Base):
    """An accepted move. Rows are only ever added, so there is no TimestampMixin."""

    __tablename__ = "game_moves"
    __table_args__ = (
        # With the seat: one player's id can neither block nor reveal another's move.
        UniqueConstraint(
            "game_id", "seat", "client_move_id", name="game_moves_client_move_id_key"
        ),
        CheckConstraint("seq >= 1", name="seq"),
        CheckConstraint("seat BETWEEN 0 AND 5", name="seat"),
        CheckConstraint(
            "(origin = 'player') = (client_move_id IS NOT NULL)", name="client_move_id"
        ),
    )

    # No cascade: a game with moves cannot be deleted by mistake.
    game_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("games.id"), primary_key=True)
    # 1 for the first move. The primary key lets only one move take each number.
    seq: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    seat: Mapped[int] = mapped_column(SmallInteger)
    origin: Mapped[MoveOrigin] = mapped_column(_enum(MoveOrigin, "move_origin"))
    client_move_id: Mapped[uuid.UUID | None] = mapped_column()
    move: Mapped[dict[str, Any]] = mapped_column(JSON)
    entropy: Mapped[Secret[bytes]] = mapped_column(
        SecretBinary, deferred=True, deferred_raiseload=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=UTC)
    )


class Rating(TimestampMixin, Base):
    """The current rating of a registered user. Guests have none."""

    __tablename__ = "ratings"
    __table_args__ = (
        CheckConstraint("rating >= 0", name="rating"),
        # The leaderboard. The user id gives equal ratings a fixed order.
        Index("ratings_leaderboard_idx", text("rating DESC"), "user_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), primary_key=True
    )
    rating: Mapped[int] = mapped_column()
    games_played: Mapped[int] = mapped_column(default=0)


class RatingChange(Base):
    """What one ranked game did to one rating.

    ``LockedGame`` inserts it in the transaction that ends the game and updates
    ``ratings``. So a game never ends without its changes, and they never count twice:
    a second time would also fail on the primary key.
    """

    __tablename__ = "rating_changes"
    __table_args__ = (
        CheckConstraint("rating_before >= 0 AND rating_after >= 0", name="rating"),
    )

    game_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("games.id"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    rating_before: Mapped[int] = mapped_column()
    rating_after: Mapped[int] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(tz=UTC)
    )
