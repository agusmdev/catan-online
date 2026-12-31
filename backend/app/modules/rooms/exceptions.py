"""Room exceptions. A room that the user is not in is a plain ``NotFoundError``."""

from app.exceptions import HTTPExceptionMixin


class RoomNotFoundError(HTTPExceptionMixin):
    detail = "No room has this invite code"
    error_code = "room_not_found"
    status_code = 404


class RoomClosedError(HTTPExceptionMixin):
    detail = "This room is closed"
    error_code = "room_closed"
    status_code = 410


class RoomFullError(HTTPExceptionMixin):
    detail = "Every seat of this room has a person"
    error_code = "room_full"
    status_code = 409


class RoomStartedError(HTTPExceptionMixin):
    detail = "The game of this room has started"
    error_code = "room_started"
    status_code = 409


class AlreadyPlayingError(HTTPExceptionMixin):
    detail = "Finish or leave your game before you enter a room"
    error_code = "already_playing"
    status_code = 409


class OnlyHostCanInviteError(HTTPExceptionMixin):
    """The host removed this person. It does not say so: it is between those two."""

    detail = "Only the host can invite this person to the room"
    error_code = "only_host_can_invite"
    status_code = 409


class RemovedFromRoomError(HTTPExceptionMixin):
    detail = "The host took you out of this room"
    error_code = "removed_from_room"
    status_code = 403


class NotRoomHostError(HTTPExceptionMixin):
    detail = "Only the host of the room can do this"
    error_code = "not_room_host"
    status_code = 403


class SeatNotAvailableError(HTTPExceptionMixin):
    detail = "This seat is taken or does not exist"
    error_code = "seat_not_available"
    status_code = 409


class ColourTakenError(HTTPExceptionMixin):
    detail = "Another player has this colour"
    error_code = "colour_taken"
    status_code = 409


class ColourNotAllowedError(HTTPExceptionMixin):
    detail = "This game does not use this colour"
    error_code = "colour_not_allowed"
    status_code = 409


class ExpansionNotAvailableError(HTTPExceptionMixin):
    detail = "This expansion cannot be played yet"
    error_code = "expansion_not_available"
    status_code = 409


class BotsNotAllowedError(HTTPExceptionMixin):
    detail = "The settings of this room allow no bots"
    error_code = "bots_not_allowed"
    status_code = 409


class PlayerNotInRoomError(HTTPExceptionMixin):
    detail = "This person is not in the room"
    error_code = "player_not_in_room"
    status_code = 404


class CannotRemoveYourselfError(HTTPExceptionMixin):
    detail = "The host leaves the room instead"
    error_code = "cannot_remove_yourself"
    status_code = 409


class TooManyPlayersError(HTTPExceptionMixin):
    detail = "There are more people in the room than seats in these settings"
    error_code = "too_many_players"
    status_code = 409


class SeatsEmptyError(HTTPExceptionMixin):
    detail = "The game cannot start with an empty seat"
    error_code = "seats_empty"
    status_code = 409


class PlayersNotReadyError(HTTPExceptionMixin):
    detail = "Not everybody is ready"
    error_code = "players_not_ready"
    status_code = 409


class StartNotAvailableError(HTTPExceptionMixin):
    detail = "The rules engine is not available. Try again later."
    error_code = "start_not_available"
    status_code = 503


class RoomLimitReachedError(HTTPExceptionMixin):
    detail = "Too many rooms were created. Try again later."
    error_code = "room_limit_reached"
    status_code = 429


class TooManyWrongCodesError(HTTPExceptionMixin):
    detail = "Too many wrong codes. Try again later."
    error_code = "too_many_wrong_codes"
    status_code = 429


class SpectatorsNotAllowedError(HTTPExceptionMixin):
    detail = "The host of this room does not allow spectators"
    error_code = "spectators_not_allowed"
    status_code = 403


class TooManySpectatorsError(HTTPExceptionMixin):
    detail = "As many people as possible already watch this game"
    error_code = "too_many_spectators"
    status_code = 409


class SpectatorsTooLateError(HTTPExceptionMixin):
    detail = "Spectators can only be allowed before the game starts"
    error_code = "spectators_too_late"
    status_code = 409


class GameNotEndedError(HTTPExceptionMixin):
    detail = "A rematch comes after the end of the game"
    error_code = "game_not_ended"
    status_code = 409


class NoRematchInRankedError(HTTPExceptionMixin):
    detail = "Ranked games have no rematch"
    error_code = "no_rematch_in_ranked"
    status_code = 409
