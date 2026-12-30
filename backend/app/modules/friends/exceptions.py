"""Friend and invitation exceptions."""

from app.exceptions import HTTPExceptionMixin


class PersonNotFoundError(HTTPExceptionMixin):
    """Also the answer to who may not contact this person: it must not tell why."""

    detail = "This person does not exist or cannot be contacted"
    error_code = "person_not_found"
    status_code = 404


class FriendCodeNotFoundError(HTTPExceptionMixin):
    detail = "Nobody has this friend code"
    error_code = "friend_code_not_found"
    status_code = 404


class CannotBefriendYourselfError(HTTPExceptionMixin):
    detail = "You cannot be your own friend"
    error_code = "cannot_befriend_yourself"
    status_code = 409


class PersonBlockedError(HTTPExceptionMixin):
    """Only for who blocked the other one. The other one is never told."""

    detail = "You blocked this person: unblock them first"
    error_code = "person_blocked"
    status_code = 409


class PersonIsGuestError(HTTPExceptionMixin):
    detail = "Guests cannot have friends until they register"
    error_code = "person_is_guest"
    status_code = 409


class NoSharedGameError(HTTPExceptionMixin):
    detail = "You have not played with this person: ask for their friend code"
    error_code = "no_shared_game"
    status_code = 403


class FriendRequestNotFoundError(HTTPExceptionMixin):
    detail = "There is no open request with this person"
    error_code = "friend_request_not_found"
    status_code = 404


class FriendRequestTooSoonError(HTTPExceptionMixin):
    """The same after a refusal and after a withdrawal, on purpose."""

    detail = "You cannot ask this person again yet"
    error_code = "friend_request_too_soon"
    status_code = 409


class TooManyOpenRequestsError(HTTPExceptionMixin):
    detail = "Too many of your requests wait for an answer"
    error_code = "too_many_open_requests"
    status_code = 409


class FriendRequestLimitReachedError(HTTPExceptionMixin):
    detail = "You sent too many friend requests today"
    error_code = "friend_request_limit_reached"
    status_code = 429


class NotFriendsError(HTTPExceptionMixin):
    detail = "Only friends can do this"
    error_code = "not_friends"
    status_code = 409


class AlreadyInRoomError(HTTPExceptionMixin):
    detail = "This person is already in the room"
    error_code = "already_in_room"
    status_code = 409


class InvitationDeclinedError(HTTPExceptionMixin):
    detail = "This person declined an invitation to this room"
    error_code = "invitation_declined"
    status_code = 409


class InvitationNotFoundError(HTTPExceptionMixin):
    detail = "This invitation is no longer valid"
    error_code = "invitation_not_found"
    status_code = 404


class InvitationLimitReachedError(HTTPExceptionMixin):
    detail = "Too many invitations in the last hour. Try again later."
    error_code = "invitation_limit_reached"
    status_code = 429
