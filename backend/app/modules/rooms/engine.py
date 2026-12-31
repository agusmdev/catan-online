"""The one call to the rules engine that a room needs."""

from dataclasses import dataclass

from app.engine import EngineFault, NewGame, new_game, view
from app.engine.contract import Config, ExpansionChoice
from app.modules.rooms.exceptions import StartNotAvailableError


@dataclass(frozen=True)
class FirstState:
    game: NewGame
    awaited_seats: list[int]


def first_state(config: Config, expansion: ExpansionChoice | None) -> FirstState:
    """Make a new game and tell whom it waits for.

    The room is locked during this call, and nothing is stored if it raises.
    """
    game = new_game(config, expansion)
    if isinstance(game, EngineFault):
        raise StartNotAvailableError()
    # What everybody may see is enough to know who must act.
    seen = view(game.rules_version, game.state, {"type": "spectator"})
    if isinstance(seen, EngineFault):
        raise StartNotAvailableError()
    return FirstState(game, list(seen["public"]["must_act"]))
