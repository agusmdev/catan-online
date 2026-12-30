"""Friend repositories - database access layer. The services commit."""

import uuid
from collections.abc import Collection, Iterable, Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import (
    ColumnElement,
    Row,
    Select,
    and_,
    case,
    delete,
    exists,
    func,
    or_,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.friends.models import (
    FriendCode,
    Friendship,
    FriendshipStatus,
    InvitationStatus,
    RoomInvitation,
    new_friend_code,
)
from app.modules.games import (
    BotReason,
    Game,
    GameSeat,
    GameStatus,
    RoomAttempt,
    RoomAttemptKind,
    RoomRemoval,
)
from app.modules.games.spectating import still_shown
from app.modules.moderation.models import Block
from app.modules.play.quick_games import CHANNEL
from app.repositories.sql_repository import SQLAlchemyRepository
from app.user.models import User


async def _notify(session: AsyncSession, notes: Iterable[str]) -> None:
    for note in notes:
        await session.execute(select(func.pg_notify(CHANNEL, note)))


def pair(one: uuid.UUID, other: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID]:
    """The key of their row. Python and Postgres order UUIDs in the same way."""
    return (one, other) if one < other else (other, one)


def _has_blocked(blocker_id: uuid.UUID, other_id: Any) -> ColumnElement[bool]:
    return exists().where(Block.blocker_id == blocker_id, Block.blocked_id == other_id)


def _pairs_with(user_id: uuid.UUID) -> Select[Any]:
    """Each active person who has a row with this user, and that row."""
    other = case(
        (Friendship.low_id == user_id, Friendship.high_id), else_=Friendship.low_id
    )
    return (
        select(User, Friendship)
        .join(Friendship, User.id == other)
        .where(
            or_(Friendship.low_id == user_id, Friendship.high_id == user_id),
            User.is_active,
        )
    )


class FriendRepository(SQLAlchemyRepository[Friendship]):
    model = Friendship

    @SQLAlchemyRepository.translate_commit_errors
    async def commit(self) -> None:
        await self._session.commit()

    async def notify(self, notes: Iterable[str]) -> None:
        """Send notes to every server process when the transaction commits."""
        await _notify(self._session, notes)

    # --- May they, and who ----------------------------------------------------

    async def may_contact(self, sender_id: uuid.UUID, receiver_id: uuid.UUID) -> bool:
        """Tell whether one person may send another a request or an invitation.

        The one place for this rule: neither of them blocked the other. Only a friend
        request goes on without it, because a refusal would tell about the block:
        ``requests_of`` hides it from the receiver.
        """
        receiver = await self._session.scalar(
            select(User.id).where(
                User.id == receiver_id,
                User.is_active,
                ~_has_blocked(sender_id, receiver_id),
                ~_has_blocked(receiver_id, sender_id),
            )
        )
        return receiver is not None and sender_id != receiver_id

    async def has_blocked(self, blocker_id: uuid.UUID, other_id: uuid.UUID) -> bool:
        return bool(
            await self._session.scalar(select(_has_blocked(blocker_id, other_id)))
        )

    async def get_person(self, user_id: uuid.UUID) -> User | None:
        return await self._session.scalar(
            select(User)
            .where(User.id == user_id)
            .execution_options(populate_existing=True)
        )

    async def have_shared_a_game(self, one: uuid.UUID, other: uuid.UUID) -> bool:
        """Tell whether both have a seat in one room or game, open or ended."""
        mine, theirs = aliased(GameSeat), aliased(GameSeat)
        shared = exists().where(
            mine.user_id == one,
            theirs.user_id == other,
            mine.game_id == theirs.game_id,
        )
        return bool(await self._session.scalar(select(shared)))

    # --- Pairs ----------------------------------------------------------------

    async def get_pair(self, one: uuid.UUID, other: uuid.UUID) -> Friendship | None:
        low, high = pair(one, other)
        return await self._session.scalar(
            select(Friendship)
            .where(Friendship.low_id == low, Friendship.high_id == high)
            .execution_options(populate_existing=True)
        )

    def add_pair(self, friendship: Friendship) -> None:
        self._session.add(friendship)

    async def count_open_requests(self, user_id: uuid.UUID) -> int:
        return await self._count_asked(
            user_id, Friendship.status == FriendshipStatus.ASKED
        )

    async def count_requests_since(self, user_id: uuid.UUID, since: datetime) -> int:
        """Count the people asked. A pair keeps its last request, however it ended."""
        return await self._count_asked(user_id, Friendship.asked_at > since)

    async def _count_asked(
        self, user_id: uuid.UUID, condition: ColumnElement[bool]
    ) -> int:
        count = await self._session.scalar(
            select(func.count())
            .select_from(Friendship)
            .where(Friendship.asked_by_id == user_id, condition)
        )
        return count or 0

    @staticmethod
    def friends_of(user_id: uuid.UUID) -> Select[Any]:
        return _pairs_with(user_id).where(Friendship.status == FriendshipStatus.FRIENDS)

    @staticmethod
    def requests_of(user_id: uuid.UUID, *, sent: bool) -> Select[Any]:
        """The open requests, newest first. Not those of people whom the user blocked."""
        by_me = Friendship.asked_by_id == user_id
        return (
            _pairs_with(user_id)
            .where(
                Friendship.status == FriendshipStatus.ASKED,
                by_me if sent else ~by_me & ~_has_blocked(user_id, User.id),
            )
            .order_by(Friendship.asked_at.desc(), User.id)
        )

    async def open_requests(
        self, user_id: uuid.UUID, person_id: uuid.UUID | None = None
    ) -> Sequence[Row[Any]]:
        """Return (person, friendship) for the requests that the user's list shows, or
        for the one of this person."""
        query = self.requests_of(user_id, sent=False)
        if person_id is not None:
            query = query.where(User.id == person_id)
        return (await self._session.execute(query)).all()

    async def open_invitations_between(
        self, one: uuid.UUID, other: uuid.UUID
    ) -> Sequence[RoomInvitation]:
        both = (one, other)
        invitations = await self._session.scalars(
            select(RoomInvitation).where(
                RoomInvitation.inviter_id.in_(both),
                RoomInvitation.invited_id.in_(both),
                RoomInvitation.status == InvitationStatus.OPEN,
            )
        )
        return invitations.all()

    async def where_they_are(
        self, user_ids: Collection[uuid.UUID], reader_id: uuid.UUID
    ) -> dict[uuid.UUID, GameStatus]:
        """Return who of them waits in a room or plays a game, and which of the two.

        For a reader who does not play in it, a game goes on until its spectators see the
        end, wherever its people are by then.
        """
        mine = aliased(GameSeat)
        plays_too = exists().where(
            mine.game_id == Game.id,
            mine.user_id == reader_id,
            mine.bot_reason.is_distinct_from(BotReason.LEFT),
        )
        goes_on = or_(Game.status == GameStatus.RUNNING, still_shown() & ~plays_too)
        rows = await self._session.execute(
            select(GameSeat.user_id, goes_on)
            .join(Game, Game.id == GameSeat.game_id)
            .where(
                GameSeat.user_id.in_(user_ids),
                GameSeat.bot_reason.is_distinct_from(BotReason.LEFT),
                or_(Game.status == GameStatus.LOBBY, goes_on),
            )
        )
        places: dict[uuid.UUID, GameStatus] = {}
        for user_id, is_game in rows:
            if is_game or user_id not in places:
                places[user_id] = GameStatus.RUNNING if is_game else GameStatus.LOBBY
        return places

    # --- Codes ----------------------------------------------------------------

    async def get_code(self, user_id: uuid.UUID) -> str:
        """Return the code of a user, who gets one the first time."""
        await self._session.execute(
            insert(FriendCode)
            .values(user_id=user_id, code=new_friend_code())
            .on_conflict_do_nothing(index_elements=[FriendCode.user_id])
        )
        code = await self._session.scalar(
            select(FriendCode.code).where(FriendCode.user_id == user_id)
        )
        return code or ""

    async def renew_code(self, user_id: uuid.UUID) -> str:
        code = new_friend_code()
        await self._session.execute(
            insert(FriendCode)
            .values(user_id=user_id, code=code)
            .on_conflict_do_update(
                index_elements=[FriendCode.user_id], set_={"code": code}
            )
        )
        return code

    async def find_by_code(self, code: str) -> User | None:
        return await self._session.scalar(
            select(User)
            .join(FriendCode, FriendCode.user_id == User.id)
            .where(FriendCode.code == code, User.is_active)
        )


# How many people are in the room of the invitation.
_PEOPLE = (
    select(func.count())
    .select_from(GameSeat)
    .where(GameSeat.game_id == Game.id, GameSeat.user_id.is_not(None))
    .correlate(Game)
    .scalar_subquery()
)


def _is_seated(user_id: Any) -> ColumnElement[bool]:
    """Whether this column's person sits in the room of the invitation."""
    return exists().where(
        GameSeat.game_id == RoomInvitation.room_id, GameSeat.user_id == user_id
    )


def _stands(oldest: datetime) -> ColumnElement[bool]:
    """In time, not declined, from a friend who is still in the room."""
    both = (RoomInvitation.inviter_id, RoomInvitation.invited_id)
    return and_(
        RoomInvitation.sent_at > oldest,
        RoomInvitation.status != InvitationStatus.DECLINED,
        _is_seated(RoomInvitation.inviter_id),
        exists().where(
            Friendship.low_id == func.least(*both),
            Friendship.high_id == func.greatest(*both),
            Friendship.status == FriendshipStatus.FRIENDS,
        ),
    )


class InvitationRepository(SQLAlchemyRepository[RoomInvitation]):
    model = RoomInvitation

    @SQLAlchemyRepository.translate_commit_errors
    async def commit(self) -> None:
        await self._session.commit()

    async def flush(self) -> None:
        await self._session.flush()

    async def notify(self, notes: Iterable[str]) -> None:
        """Send notes to every server process when the transaction commits."""
        await _notify(self._session, notes)

    async def read_open(
        self,
        user_id: uuid.UUID,
        oldest: datetime,
        invitation_id: uuid.UUID | None = None,
    ) -> Sequence[Row[Any]]:
        """Return the rows of ``open_ones`` that this user received, or one of them."""
        query = self.open_ones(user_id, oldest, sent=False)
        if invitation_id is not None:
            query = query.where(RoomInvitation.id == invitation_id)
        return (await self._session.execute(query)).all()

    async def unanswered(
        self, room_id: uuid.UUID, oldest: datetime
    ) -> Sequence[RoomInvitation]:
        """Return the invitations to a room that have no answer, working or not."""
        invitations = await self._session.scalars(
            select(RoomInvitation).where(
                RoomInvitation.room_id == room_id,
                RoomInvitation.status == InvitationStatus.OPEN,
                RoomInvitation.sent_at > oldest,
            )
        )
        return invitations.all()

    @staticmethod
    def open_ones(user_id: uuid.UUID, oldest: datetime, *, sent: bool) -> Select[Any]:
        """The invitations that work now, newest first: (invitation, other, room, people)."""
        mine, other = RoomInvitation.invited_id, RoomInvitation.inviter_id
        if sent:
            mine, other = other, mine
        return (
            select(RoomInvitation, User, Game, _PEOPLE)
            .join(User, User.id == other)
            .join(Game, Game.id == RoomInvitation.room_id)
            .where(
                mine == user_id,
                User.is_active,
                RoomInvitation.status == InvitationStatus.OPEN,
                _stands(oldest),
                ~_is_seated(RoomInvitation.invited_id),
                ~exists().where(
                    RoomRemoval.room_id == RoomInvitation.room_id,
                    RoomRemoval.user_id == RoomInvitation.invited_id,
                ),
                Game.status == GameStatus.LOBBY,
                _PEOPLE < Game.players,
            )
            .order_by(RoomInvitation.sent_at.desc(), RoomInvitation.id)
        )

    async def room_to_enter(
        self, invitation_id: uuid.UUID, invited_id: uuid.UUID, oldest: datetime
    ) -> uuid.UUID | None:
        """Return the room of an invitation that stands. The room itself then says
        whether it is full or started. An accepted one counts, for a second click.
        """
        return await self._session.scalar(
            select(RoomInvitation.room_id).where(
                RoomInvitation.id == invitation_id,
                RoomInvitation.invited_id == invited_id,
                _stands(oldest),
            )
        )

    async def answer(
        self,
        invitation_id: uuid.UUID,
        invited_id: uuid.UUID,
        status: InvitationStatus,
    ) -> bool:
        """Store the answer. An accepted invitation cannot be declined any more."""
        change = (
            update(RoomInvitation)
            .where(
                RoomInvitation.id == invitation_id,
                RoomInvitation.invited_id == invited_id,
            )
            .values(status=status)
            .returning(RoomInvitation.id)
        )
        if status == InvitationStatus.DECLINED:
            change = change.where(RoomInvitation.status != InvitationStatus.ACCEPTED)
        answered = await self._session.scalar(change)
        return answered is not None

    async def find(
        self, room_id: uuid.UUID, invited_id: uuid.UUID
    ) -> RoomInvitation | None:
        return await self._session.scalar(
            select(RoomInvitation)
            .where(
                RoomInvitation.room_id == room_id,
                RoomInvitation.invited_id == invited_id,
            )
            .execution_options(populate_existing=True)
        )

    def add(self, invitation: RoomInvitation) -> None:
        self._session.add(invitation)

    async def count_since(self, inviter_id: uuid.UUID, since: datetime) -> int:
        """Count what they sent. Not the invitations: a new one to the same person and
        room replaces the old one, whoever sent it.
        """
        count = await self._session.scalar(
            select(func.count())
            .select_from(RoomAttempt)
            .where(
                RoomAttempt.user_id == inviter_id,
                RoomAttempt.kind == RoomAttemptKind.INVITE,
                RoomAttempt.created_at > since,
            )
        )
        return count or 0

    def count_one(self, inviter_id: uuid.UUID) -> None:
        # Only the person has a limit, so their address is not stored.
        self._session.add(
            RoomAttempt(
                kind=RoomAttemptKind.INVITE, user_id=inviter_id, client_address=""
            )
        )

    async def forget_old(self, inviter_id: uuid.UUID, before: datetime) -> None:
        await self._session.execute(
            delete(RoomInvitation).where(
                RoomInvitation.inviter_id == inviter_id,
                RoomInvitation.sent_at < before,
            )
        )
