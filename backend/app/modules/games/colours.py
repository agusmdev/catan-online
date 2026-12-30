"""Which colours a game may use."""

from typing import get_args

from app.engine.contract import BoardMode, Colour

_LARGE_GAME_ONLY: set[Colour] = {"green", "brown"}


def allowed_colours(board: BoardMode, players: int) -> list[Colour]:
    """Green and brown need 5 or 6 players (R-BIG-7). White is not used in ``fixed``
    with 3 players (O-SEAT-1, R-FIX-6).
    """
    colours: list[Colour] = list(get_args(Colour))
    if players <= 4:
        colours = [c for c in colours if c not in _LARGE_GAME_ONLY]
    if board == "fixed" and players == 3:
        colours.remove("white")
    return colours
