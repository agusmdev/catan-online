"""Game exceptions."""

from app.exceptions import HTTPExceptionMixin
from app.repositories.exceptions import RepositoryError


class GameNotReadyError(HTTPExceptionMixin):
    detail = "The game cannot start yet"
    error_code = "game_not_ready"
    status_code = 409


class GameNotRunningError(HTTPExceptionMixin):
    detail = "The game is not running"
    error_code = "game_not_running"
    status_code = 409


class GameBusyError(RepositoryError):
    """The game was locked for too long, or the lock was lost. Try again.

    Nothing was stored, except perhaps when the connection broke during the
    commit itself: a retry with the same ``client_move_id`` settles that.
    """

    detail = "The game is busy. Try again"
    error_code = "game_busy"
    status_code = 503


class GameNotLockedError(RuntimeError):
    """A bug: code tried to change a game without going through ``locked_game``."""
