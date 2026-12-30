"""History exceptions."""

from app.exceptions import HTTPExceptionMixin


class GameNotFinishedError(HTTPExceptionMixin):
    detail = "The game has not finished, or it was stopped without a winner"
    error_code = "game_not_finished"
    status_code = 409


class ReplayNotAvailableError(HTTPExceptionMixin):
    """The engine of this server does not make the same game out of the stored moves."""

    detail = "This game cannot be shown again"
    error_code = "replay_not_available"
    status_code = 409
