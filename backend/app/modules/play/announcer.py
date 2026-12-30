"""How news of a game reaches its viewers, in whichever server process they are.

``Announcer`` is the only way to tell them anything. ``postgres_announcer.py`` has the
one that the server uses.
"""

import uuid
from contextlib import AbstractAsyncContextManager
from typing import Protocol

from app.modules.play.news import News


class Tell(Protocol):
    def __call__(self, news: News) -> None: ...

    def viewers(self) -> set[int | None]:
        """Who watches the game in this process: seats, and None for spectators. News of
        a move are written for them; other processes write their own."""
        ...


class Announcer(Protocol):
    def changing(self, game_id: uuid.UUID) -> AbstractAsyncContextManager[Tell]:
        """Wrap the transaction that changes a game, and tell the news inside it.

        Viewers get them after the commit, in the order in which the changes were stored
        (WS-WATCH-4). An error in the block discards them. After the block, the viewers
        of this process have them. Enter it before ``GameService.locked``.
        """
        ...
