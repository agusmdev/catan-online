"""Which expansions a room may choose."""

from app.core.config import settings
from app.engine.contract import ExpansionChoice
from app.modules.rooms.exceptions import ExpansionNotAvailableError

# The `type` of each expansion that is complete. The change that completes one adds it
# here and to the room page (`frontend/src/features/expansions/registry.ts`).
COMPLETE: frozenset[str] = frozenset({"caravanas", "mareas", "murallas", "voyages"})


def check_available(expansion: ExpansionChoice | None) -> None:
    if (
        expansion is not None
        and expansion["type"] not in COMPLETE
        and not settings.UNFINISHED_EXPANSIONS
    ):
        raise ExpansionNotAvailableError()
