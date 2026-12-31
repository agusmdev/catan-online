"""What a room must know of an expansion before the engine sees it.

The engine refuses the same choices (``expansion_takes`` in
``engine/expansions/dispatch.blood``), but only when the game starts: a host has to
learn it in the room.
"""

from collections.abc import Container

from app.engine.contract import ExpansionChoice


def players_of(expansion: ExpansionChoice | None) -> Container[int]:
    """How many can play. The base game is for 3 to 6 (R-COMP-1, R-BIG-1)."""
    if expansion and expansion["type"] == "caravanas":
        # The duel is for two, and nothing else is (CF-CFG-1).
        return (2,) if expansion["scenario"] == "duel" else range(3, 7)
    return range(3, 7)


def is_playable(expansion: ExpansionChoice | None) -> bool:
    """Whether the options fit together."""
    if expansion and expansion["type"] == "caravanas":
        # The open road is the base game with variants, so it needs one (CF-CFG-2).
        return expansion["scenario"] != "open_road" or any(
            expansion["variants"].values()
        )
    return True
