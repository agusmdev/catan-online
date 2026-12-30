"""Friend services - business logic layer.

- A change to a friendship first locks both people, always in the same order. So of
  two crossing requests the second one sees the first, and they become friends.
- Only registered accounts have friends: the router turns guests away, and nobody can
  ask a guest.
- ``FriendRepository.may_contact`` is the one rule about who may write to whom.
- Who is blocked must not notice (``app.modules.moderation``).
- An invitation stores only the answer to it. Whether it still works is asked of the
  room and the friendship each time, so nobody has to end it.
"""

import uuid
from collections.abc import Callable, Collection
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi_filter.base.filter import BaseFilterModel
from fastapi_pagination import Page, Params

from app.core.logging import log_entity
from app.modules.friends.exceptions import (
    AlreadyInRoomError,
    CannotBefriendYourselfError,
    FriendCodeNotFoundError,
    FriendRequestLimitReachedError,
    FriendRequestNotFoundError,
    FriendRequestTooSoonError,
    InvitationDeclinedError,
    InvitationLimitReachedError,
    InvitationNotFoundError,
    NoSharedGameError,
    NotFriendsError,
    PersonBlockedError,
    PersonIsGuestError,
    PersonNotFoundError,
    TooManyOpenRequestsError,
)
from app.modules.friends.models import (
    Friendship,
    FriendshipStatus,
    InvitationStatus,
    RoomInvitation,
)
from app.modules.friends.news import (
    FriendMessage,
    InvitationMessage,
    friend_added,
    friend_note,
    friend_request,
    invitation_ended,
    invitation_note,
    room_invitation,
)
from app.modules.friends.repository import FriendRepository, InvitationRepository, pair
from app.modules.friends.schemas import (
    Direction,
    FriendCodeResponse,
    FriendRequestCreate,
    FriendRequestResponse,
    FriendRequestResult,
    FriendResponse,
    InvitationCreate,
    InvitationResponse,
    Presence,
)
from app.modules.games import GameService, GameStatus, RoomSettings
from app.modules.games.invite_code import normalize_invite_code
from app.modules.play.messages import Room
from app.modules.rooms import RoomService
from app.modules.rooms.exceptions import RoomFullError
from app.repositories.base_repository import QueryOptions
from app.user.models import User
from app.user.schemas import PublicProfileResponse

MAX_OPEN_REQUESTS = 30
REQUESTS_PER_DAY = 20
# After somebody declined, or ended the friendship, the other one waits this long.
WAIT_AFTER_REFUSAL = timedelta(days=30)
# From one request to the next one to the same person, if the first was withdrawn.
WAIT_AFTER_WITHDRAWAL = timedelta(days=1)

INVITATION_LASTS = timedelta(hours=1)
INVITATIONS_PER_HOUR = 30
# By then its room was closed as abandoned or has started.
FORGET_INVITATION_AFTER = timedelta(days=2)

# Who of these people has an open socket.
WhoIsOnline = Callable[[Collection[uuid.UUID]], set[uuid.UUID]]


def _profile(user: User) -> PublicProfileResponse:
    return PublicProfileResponse.model_validate(user)


class FriendService:
    def __init__(self, repo: FriendRepository, games: GameService) -> None:
        self.repo = repo
        self.games = games

    # --- Friends --------------------------------------------------------------

    async def list_friends(
        self,
        user_id: uuid.UUID,
        pagination: Params,
        friend_filter: BaseFilterModel,
        who_is_online: WhoIsOnline,
    ) -> Page[FriendResponse]:
        page: Page[Any] = await self.repo.get_all_paginated(
            pagination,
            friend_filter,
            QueryOptions(base_query=self.repo.friends_of(user_id)),
        )
        online = who_is_online([user.id for user, _ in page.items])
        places = await self.repo.where_they_are(online, user_id) if online else {}

        def presence(friend_id: uuid.UUID) -> Presence:
            if friend_id not in online:
                return "offline"
            place = places.get(friend_id)
            if place is None:
                return "online"
            return "in_room" if place == GameStatus.LOBBY else "in_game"

        return _page(
            page,
            [
                FriendResponse(
                    player=_profile(user),
                    friends_since=friendship.friends_since,
                    presence=presence(user.id),
                )
                for user, friendship in page.items
            ],
        )

    async def remove(self, user_id: uuid.UUID, friend_id: uuid.UUID) -> None:
        """End a friendship. Only who ended it can ask again soon."""
        friendship = await self._locked_pair(user_id, friend_id)
        if friendship is None or friendship.status != FriendshipStatus.FRIENDS:
            raise NotFriendsError()
        await self._end(friendship, user_id)
        await self.repo.commit()

    async def part(self, user_id: uuid.UUID, person_id: uuid.UUID) -> None:
        """End what there is between them, because the user blocks the person.

        A request of the person stays, unseen. The caller commits.
        """
        friendship = await self._locked_pair(user_id, person_id)
        if friendship is None:
            return
        if friendship.status == FriendshipStatus.FRIENDS:
            await self._end(friendship, user_id)
        elif self._waits_for(friendship, person_id):
            friendship.status = FriendshipStatus.ENDED

    async def _end(self, friendship: Friendship, user_id: uuid.UUID) -> None:
        self._refuse(friendship, user_id)
        # The invitations between them end with it.
        invitations = await self.repo.open_invitations_between(
            friendship.low_id, friendship.high_id
        )
        await self.repo.notify(invitation_note(i.invited_id, i.id) for i in invitations)

    # --- Requests -------------------------------------------------------------

    async def list_requests(
        self, user_id: uuid.UUID, direction: Direction, pagination: Params
    ) -> Page[FriendRequestResponse]:
        query = self.repo.requests_of(user_id, sent=direction == Direction.SENT)
        page: Page[Any] = await self.repo.get_all_paginated(
            pagination, options=QueryOptions(base_query=query)
        )
        return _page(
            page,
            [
                FriendRequestResponse(
                    player=_profile(user), asked_at=friendship.asked_at
                )
                for user, friendship in page.items
            ],
        )

    async def ask(
        self, user_id: uuid.UUID, request: FriendRequestCreate
    ) -> FriendRequestResult:
        """Ask somebody to be friends, or accept if they had asked first.

        Asking twice is the same as asking once.
        """
        if request.code is not None:
            person_id = (await self.find_by_code(request.code)).id
        elif request.user_id is not None:
            person_id = request.user_id
        else:
            raise PersonNotFoundError()
        if person_id == user_id:
            raise CannotBefriendYourselfError()
        friendship = await self._locked_pair(user_id, person_id)
        person = await self.repo.get_person(person_id)
        if person is None or not person.is_active:
            raise PersonNotFoundError()
        if await self.repo.has_blocked(user_id, person_id):
            raise PersonBlockedError()
        # If the other one blocked this user, it goes on: the request looks sent, and
        # nobody sees it (``requests_of``).
        if person.is_guest:
            raise PersonIsGuestError()

        status = friendship.status if friendship else FriendshipStatus.ENDED
        if status == FriendshipStatus.ENDED:
            if request.code is None and not await self.repo.have_shared_a_game(
                user_id, person_id
            ):
                raise NoSharedGameError()
            await self._check_limits(user_id, friendship)
            self._store_request(user_id, person_id, friendship)
            await self.repo.notify([friend_note(person_id, user_id)])
            status = FriendshipStatus.ASKED
        elif friendship and self._waits_for(friendship, user_id):
            await self._befriend(friendship)
            status = FriendshipStatus.FRIENDS
        await self.repo.commit()
        return FriendRequestResult(
            player=_profile(person),
            status="friends" if status == FriendshipStatus.FRIENDS else "asked",
        )

    async def accept(
        self, user_id: uuid.UUID, person_id: uuid.UUID
    ) -> FriendRequestResult:
        friendship = await self._locked_pair(user_id, person_id)
        person = await self.repo.get_person(person_id)
        if friendship is None or person is None:
            raise FriendRequestNotFoundError()
        # A second click finds a friend already.
        if friendship.status != FriendshipStatus.FRIENDS:
            if not self._waits_for(friendship, user_id):
                raise FriendRequestNotFoundError()
            if not await self.repo.may_contact(user_id, person_id):
                raise PersonNotFoundError()
            await self._befriend(friendship)
        await self.repo.commit()
        return FriendRequestResult(player=_profile(person), status="friends")

    async def decline(self, user_id: uuid.UUID, person_id: uuid.UUID) -> None:
        friendship = await self._locked_pair(user_id, person_id)
        if friendship is None or not self._waits_for(friendship, user_id):
            raise FriendRequestNotFoundError()
        self._refuse(friendship, user_id)
        await self.repo.commit()

    async def withdraw(self, user_id: uuid.UUID, person_id: uuid.UUID) -> None:
        friendship = await self._locked_pair(user_id, person_id)
        if friendship is None or not self._waits_for(friendship, person_id):
            raise FriendRequestNotFoundError()
        friendship.status = FriendshipStatus.ENDED
        await self.repo.commit()

    # --- News (WS-NEWS) -------------------------------------------------------

    async def news_about(
        self, user_id: uuid.UUID, person_id: uuid.UUID
    ) -> FriendMessage | None:
        """Return what the user may hear about this person now, as the lists show it. So
        nothing of a request from somebody whom they blocked.
        """
        for person, friendship in await self.repo.open_requests(user_id, person_id):
            return friend_request(person, friendship.asked_at)
        friendship = await self.repo.get_pair(user_id, person_id)
        person = await self.repo.get_person(person_id)
        if friendship is None or person is None or not person.is_active:
            return None
        if friendship.friends_since is not None:
            return friend_added(person, friendship.friends_since)
        return None

    async def open_news(self, user_id: uuid.UUID) -> list[FriendMessage]:
        return [
            friend_request(person, friendship.asked_at)
            for person, friendship in await self.repo.open_requests(user_id)
        ]

    # --- Codes ----------------------------------------------------------------

    async def get_code(self, user_id: uuid.UUID) -> FriendCodeResponse:
        code = await self.repo.get_code(user_id)
        await self.repo.commit()
        return FriendCodeResponse(code=code)

    async def renew_code(self, user_id: uuid.UUID) -> FriendCodeResponse:
        """Replace the code. The old one, and its link, stop working."""
        code = await self.repo.renew_code(user_id)
        await self.repo.commit()
        return FriendCodeResponse(code=code)

    async def find_by_code(self, code: str) -> PublicProfileResponse:
        user = await self.repo.find_by_code(normalize_invite_code(code))
        if user is None:
            raise FriendCodeNotFoundError()
        return _profile(user)

    # --- Helpers --------------------------------------------------------------

    async def _locked_pair(
        self, user_id: uuid.UUID, other_id: uuid.UUID
    ) -> Friendship | None:
        """Lock both people until the commit, and return what they are."""
        await self.games.lock_users([user_id, other_id])
        log_entity("user", other_id)
        return await self.repo.get_pair(user_id, other_id)

    @staticmethod
    def _waits_for(friendship: Friendship, user_id: uuid.UUID) -> bool:
        """Tell whether there is a request that this person can answer."""
        return (
            friendship.status == FriendshipStatus.ASKED
            and friendship.asked_by_id != user_id
        )

    async def _check_limits(
        self, user_id: uuid.UUID, before: Friendship | None
    ) -> None:
        now = datetime.now(UTC)
        if before is not None:
            refused = before.refused_at and before.refused_by_id != user_id
            if refused and before.refused_at > now - WAIT_AFTER_REFUSAL:
                raise FriendRequestTooSoonError()
            withdrawn = before.refused_at is None and before.asked_by_id == user_id
            if withdrawn and before.asked_at > now - WAIT_AFTER_WITHDRAWAL:
                raise FriendRequestTooSoonError()
        if await self.repo.count_open_requests(user_id) >= MAX_OPEN_REQUESTS:
            raise TooManyOpenRequestsError()
        today = await self.repo.count_requests_since(user_id, now - timedelta(days=1))
        if today >= REQUESTS_PER_DAY:
            raise FriendRequestLimitReachedError()

    def _store_request(
        self, user_id: uuid.UUID, person_id: uuid.UUID, before: Friendship | None
    ) -> None:
        if before is None:
            low, high = pair(user_id, person_id)
            before = Friendship(low_id=low, high_id=high)
            self.repo.add_pair(before)
        before.status = FriendshipStatus.ASKED
        before.asked_by_id = user_id
        before.asked_at = datetime.now(UTC)
        before.refused_by_id = before.refused_at = None

    async def _befriend(self, friendship: Friendship) -> None:
        friendship.status = FriendshipStatus.FRIENDS
        friendship.friends_since = datetime.now(UTC)
        one, other = friendship.low_id, friendship.high_id
        await self.repo.notify([friend_note(one, other), friend_note(other, one)])

    @staticmethod
    def _refuse(friendship: Friendship, user_id: uuid.UUID) -> None:
        friendship.status = FriendshipStatus.ENDED
        friendship.friends_since = None
        friendship.refused_by_id = user_id
        friendship.refused_at = datetime.now(UTC)


class InvitationService:
    def __init__(
        self, repo: InvitationRepository, friends: FriendRepository, rooms: RoomService
    ) -> None:
        self.repo = repo
        self.friends = friends
        self.rooms = rooms

    async def list_open(
        self, user_id: uuid.UUID, direction: Direction, pagination: Params
    ) -> Page[InvitationResponse]:
        query = self.repo.open_ones(
            user_id, _oldest(), sent=direction == Direction.SENT
        )
        page: Page[Any] = await self.repo.get_all_paginated(
            pagination, options=QueryOptions(base_query=query)
        )
        return _page(page, [_invitation(*row) for row in page.items])

    async def invite(
        self, user_id: uuid.UUID, request: InvitationCreate
    ) -> InvitationResponse:
        """Invite a friend to the waiting room where the user is.

        Again is the same as once, while the first one is open. After an hour it is a
        new invitation, unless they declined. Whom the host removed can only be invited
        by the host, and that lets them enter again.
        """
        friend_id = request.user_id
        async with self.rooms.waiting_room(request.room_id, user_id) as room:
            friend = await self.friends.get_person(friend_id)
            friendship = await self.friends.get_pair(user_id, friend_id)
            if (
                friend is None
                or friendship is None
                or friendship.status != FriendshipStatus.FRIENDS
            ):
                raise NotFriendsError()
            if not await self.friends.may_contact(user_id, friend_id):
                raise PersonNotFoundError()
            people = [seat.user_id for seat in room.seats if seat.user_id]
            if friend_id in people:
                raise AlreadyInRoomError()
            if len(people) >= room.players:
                raise RoomFullError()
            # If anything below fails, they are not let back either.
            await self.rooms.admit(room, user_id, friend_id)
            invitation = await self._store(room.id, user_id, friend_id)
        return _invitation(invitation, friend, room, len(people))

    async def _store(
        self, room_id: uuid.UUID, user_id: uuid.UUID, friend_id: uuid.UUID
    ) -> RoomInvitation:
        """Runs under the lock of the room, so two at once cannot both be the first."""
        invitation = await self.repo.find(room_id, friend_id)
        if invitation is None:
            invitation = RoomInvitation(room_id=room_id, invited_id=friend_id)
            self.repo.add(invitation)
        elif invitation.status == InvitationStatus.DECLINED:
            raise InvitationDeclinedError()
        elif (
            invitation.status == InvitationStatus.OPEN
            and invitation.inviter_id == user_id
            and invitation.sent_at > _oldest()
        ):
            return invitation
        now = datetime.now(UTC)
        invitation.inviter_id = user_id
        invitation.status = InvitationStatus.OPEN
        invitation.sent_at = now
        lately = await self.repo.count_since(user_id, now - timedelta(hours=1))
        if lately >= INVITATIONS_PER_HOUR:
            raise InvitationLimitReachedError()
        self.repo.count_one(user_id)
        await self.repo.forget_old(user_id, now - FORGET_INVITATION_AFTER)
        await self.repo.flush()
        await self.repo.notify([invitation_note(friend_id, invitation.id)])
        return invitation

    async def accept(self, user_id: uuid.UUID, invitation_id: uuid.UUID) -> Room:
        """Enter the room, as with its code. It may be full or started by now."""
        room_id = await self.repo.room_to_enter(invitation_id, user_id, _oldest())
        if room_id is None:
            raise InvitationNotFoundError()
        room = await self.rooms.enter(user_id, room_id)
        await self.repo.answer(invitation_id, user_id, InvitationStatus.ACCEPTED)
        # The news of the room is only for invitations without an answer, and it may look
        # after this one.
        await self.repo.notify([invitation_note(user_id, invitation_id)])
        await self.repo.commit()
        return room

    async def decline(self, user_id: uuid.UUID, invitation_id: uuid.UUID) -> None:
        if not await self.repo.answer(
            invitation_id, user_id, InvitationStatus.DECLINED
        ):
            raise InvitationNotFoundError()
        await self.repo.notify([invitation_note(user_id, invitation_id)])
        await self.repo.commit()

    # --- News (WS-NEWS) -------------------------------------------------------

    async def news_about(
        self, user_id: uuid.UUID, invitation_id: uuid.UUID
    ) -> InvitationMessage:
        news = await self._read_news(user_id, invitation_id)
        return news[0] if news else invitation_ended(invitation_id)

    async def open_news(self, user_id: uuid.UUID) -> list[InvitationMessage]:
        return await self._read_news(user_id)

    async def _read_news(
        self, user_id: uuid.UUID, invitation_id: uuid.UUID | None = None
    ) -> list[InvitationMessage]:
        rows = await self.repo.read_open(user_id, _oldest(), invitation_id)
        return [
            room_invitation(
                invitation, inviter, room, people, invitation.sent_at + INVITATION_LASTS
            )
            for invitation, inviter, room, people in rows
        ]

    async def announce_room(self, room_id: uuid.UUID, changed_at: float) -> None:
        """Have everybody who is invited to this room look at it again."""
        invitations = await self.repo.unanswered(room_id, _oldest())
        await self.repo.notify(
            invitation_note(i.invited_id, i.id, changed_at) for i in invitations
        )
        await self.repo.commit()


def _oldest() -> datetime:
    """An invitation that was sent before this has expired."""
    return datetime.now(UTC) - INVITATION_LASTS


def _invitation(
    invitation: RoomInvitation, other: User, room: Any, people: int
) -> InvitationResponse:
    return InvitationResponse(
        id=invitation.id,
        player=_profile(other),
        settings=RoomSettings.model_validate(room, from_attributes=True),
        people=people,
        sent_at=invitation.sent_at,
        expires_at=invitation.sent_at + INVITATION_LASTS,
    )


def _page[T](page: Page[Any], items: list[T]) -> Page[T]:
    return Page(
        items=items,
        total=page.total,
        page=page.page,
        size=page.size,
        pages=page.pages,
    )
