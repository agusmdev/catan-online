"""Write the messages about a game, for the one viewer who gets each.

Privacy (WS-HIDE-1): ``events`` come only from the viewer's own ``Delivery`` and
``view`` only from their own ``engine_view``. Everything else here is public.
"""

import uuid
from collections.abc import Iterable, Mapping
from typing import Any

from pydantic import Secret

from app.engine import Applied, EngineFault, view
from app.engine.contract import SeatView, SpectatorView, State
from app.modules.games import Game, GameKind, GameSeat, GameStatus, MoveOrigin
from app.modules.play.clocks import clocks_of, to_ms
from app.modules.play.messages import (
    Control,
    GameOutcome,
    GamePlayer,
    Person,
    RatingChange,
    ServerGameOver,
    ServerGameStatus,
    ServerSeatSnapshot,
    ServerSpectatorSnapshot,
)
from app.modules.play.news import MoveTold, News, for_everyone

# Who sees a view: a seat, or None for spectators.
Views = Mapping[int | None, Any]

_NOBODY = uuid.UUID(int=0)


class EngineBrokenError(Exception):
    """The engine failed, and it already raised the alert. Store nothing."""


def view_for(
    game: Game, state: Secret[State], seat: int | None
) -> SeatView | SpectatorView:
    return view_of(game.rules_version or 0, state, seat)


def view_of(
    rules_version: int, state: Secret[State], seat: int | None
) -> SeatView | SpectatorView:
    seen = view(
        rules_version,
        state,
        {"type": "spectator"} if seat is None else {"type": "seat", "seat": seat},
    )
    if isinstance(seen, EngineFault):
        raise EngineBrokenError(seen.kind)
    return seen


def views_for(game: Game, state: Secret[State], viewers: Iterable[int | None]) -> Views:
    return {viewer: view_for(game, state, viewer) for viewer in viewers}


def move_news(game: Game, origin: MoveOrigin, applied: Applied, views: Views) -> News:
    """The update for each viewer, and ``game_over`` if the move ended the game."""
    over = None if game.status == GameStatus.RUNNING else game_over(game)
    told = MoveTold(origin.value, events_of(applied), clocks_of(game), over)
    return write_move(game.id, game.seq, told, views)


def events_of(applied: Applied) -> dict[int | None, Any]:
    return {
        delivery["seat"] if delivery["type"] == "seat" else None: delivery["events"]
        for delivery in applied.deliveries
    }


def write_move(game_id: uuid.UUID, seq: int, told: MoveTold, views: Views) -> News:
    """``views`` has the viewers to write for."""
    same_for_all = {"game_id": str(game_id), "seq": seq}
    ending = [told.over] if told.over else []

    def messages(viewer: int | None) -> list[Any]:
        update = {
            "type": "spectator_update" if viewer is None else "seat_update",
            **same_for_all,
            "origin": told.origin_for(viewer),
            "events": told.events[viewer],
            "view": views[viewer],
            "clocks": told.clocks,
        }
        return [update, *ending]

    return News(
        game_id,
        seq,
        {viewer: messages(viewer) for viewer in views if viewer is not None},
        messages(None) if None in views else (),
        move=told,
    )


def snapshot(
    game: Game,
    state: Secret[State],
    seat: int | None,
    recent: list[Any],
) -> ServerSeatSnapshot | ServerSpectatorSnapshot:
    message: Any = {
        "type": "spectator_snapshot" if seat is None else "seat_snapshot",
        "game_id": str(game.id),
        "seq": game.seq,
        "ranked": game.kind == GameKind.RANKED,
        "view": view_for(game, state, seat),
        "clocks": clocks_of(game),
        "players": players_of(game),
        "recent": recent,
        "outcome": outcome_of(game),
    }
    return message


def game_status(game: Game) -> ServerGameStatus:
    return {
        "type": "game_status",
        "game_id": str(game.id),
        "seq": game.seq,
        "clocks": clocks_of(game),
        "players": players_of(game),
    }


def who_plays(game: Game) -> Any:
    """What a ``game_status`` shows, but for the time: tell it only if this changed."""
    return players_of(game), clocks_of(game)["seats"]


def status_news(game: Game) -> News:
    return for_everyone(game.id, game.players, game_status(game))


def game_over(game: Game) -> ServerGameOver:
    outcome = outcome_of(game)
    if outcome is None:
        raise ValueError("The game goes on")
    return {"type": "game_over", "game_id": str(game.id), "outcome": outcome}


def outcome_of(game: Game) -> GameOutcome | None:
    if game.status not in (GameStatus.FINISHED, GameStatus.ABORTED):
        return None
    return {
        "ending": "won" if game.status == GameStatus.FINISHED else "stopped",
        "ratings": _ratings_of(game),
        "rematch_room_id": str(game.rematch_room_id) if game.rematch_room_id else None,
    }


def _ratings_of(game: Game) -> list[RatingChange]:
    if game.kind != GameKind.RANKED or game.status != GameStatus.FINISHED:
        return []
    by_user = {change.user_id: change for change in game.rating_changes}
    # Who deleted their account has none.
    return [
        {
            "seat": seat.seat,
            "before": change.rating_before,
            "after": change.rating_after,
        }
        for seat in game.seats
        if seat.user_id and (change := by_user.get(seat.user_id))
    ]


def players_of(game: Game) -> list[GamePlayer]:
    return [_player(seat) for seat in game.seats]


def _player(seat: GameSeat) -> GamePlayer:
    if seat.bot_level is not None:
        return {"type": "bot", "seat": seat.seat, "level": seat.bot_level.value}
    return {
        "type": "person",
        "seat": seat.seat,
        "player": _person(seat),
        # In any server process (WS-AWAY-1).
        "connected": seat.process_id is not None,
        "control": _control(seat),
    }


def _person(seat: GameSeat) -> Person:
    user = seat.player
    if user is None:
        # They deleted their account. The contract has no word for it: a person
        # with no name, whose seat a bot plays because they left.
        return {
            "user_id": str(_NOBODY),
            "display_name": "",
            "avatar": "lion",
            "is_guest": False,
        }
    return {
        "user_id": str(user.id),
        "display_name": user.display_name,
        "avatar": user.avatar.value,
        "is_guest": user.is_guest,
    }


def _control(seat: GameSeat) -> Control:
    if seat.user_id is None:
        return {"type": "bot", "reason": "left"}
    if seat.bot_reason is not None:
        return {"type": "bot", "reason": seat.bot_reason.value}
    if seat.grace_ends_at is not None:
        return {"type": "grace", "bot_at": to_ms(seat.grace_ends_at)}
    return {"type": "player"}
