"""What each message of the browser does, one at a time for each socket.

A handler decides who gets which answer. Anything about sessions, rooms and games is
in a service.
"""

import asyncio
import json
import uuid
from typing import Any, Literal, get_args

from loguru import logger
from pydantic import SecretStr, TypeAdapter, ValidationError

from app.core import metrics
from app.modules.games import ByPlayer
from app.modules.play.clients import Client
from app.modules.play.connection import Connection
from app.modules.play.dependencies import play_service
from app.modules.play.limits import MAX_MESSAGE_BYTES, MessageLimit
from app.modules.play.live import Live
from app.modules.play.messages import (
    ClientHello,
    ClientMessage,
    ClientMove,
    ProtocolVersion,
    Rejection,
    RequestError,
    ServerError,
    ServerMoveAccepted,
    ServerMoveRejected,
    WatchTarget,
)
from app.modules.play.moves import play_for_user
from app.modules.play.tables import NotAllowedError
from app.user.auth.tokens import fingerprint

_HELLO_S = 5.0
# Less than the 10 s after which a browser gives up and connects again (WS-CONN-2). What
# it asked for then would still be done, for nobody.
_AT_THE_DOOR_S = 8.0
(_PROTOCOL,) = get_args(ProtocolVersion)
# The types that `ServerError.about` can name.
_ANSWERABLE = {"watch", "move", "resume_play", "react", "ping"}

# Not final: the browser sends the same message again (WS-MOVE-8).
Failure = Literal["rate_limited", "server_error"]

_hello: TypeAdapter[ClientHello] = TypeAdapter(ClientHello)
_message: TypeAdapter[ClientMessage] = TypeAdapter(ClientMessage)


async def serve(client: Client, live: Live, limit: MessageLimit) -> None:
    """Handle the messages of a signed-in socket until it closes."""
    try:
        while (raw := await client.connection.receive()) is not None:
            await _handle(client, live, limit, raw)
    finally:
        live.clients.remove(client)
        live.rooms.stop_watching(client)
        live.gallery.leave(client)
        live.roll.changed()
        await live.tables.stop_watching(client)


async def greet(
    connection: Connection, live: Live, limit: MessageLimit
) -> Client | None:
    """Wait for a good ``hello``. None: there was none, and the socket is closed."""
    client = await _answer_hello(connection, live, limit)
    while client is None and await connection.receive() is not None:
        pass  # `closing` is on its way.
    return client


async def _answer_hello(
    connection: Connection, live: Live, limit: MessageLimit
) -> Client | None:
    """Wait for ``hello`` and answer it (WS-AUTH-2). None: the socket is closing."""
    try:
        async with asyncio.timeout(_HELLO_S):
            raw = await connection.receive()
    except TimeoutError:
        connection.close("hello_expected")
        return None
    if raw is None:
        return None
    limit.admits()
    if _is_too_large(raw):
        connection.close("message_too_large")
        return None
    if _is_older(raw):
        connection.close("outdated_client")
        return None
    try:
        hello = _hello.validate_json(raw) if isinstance(raw, str) else None
    except ValidationError:
        hello = None
    if hello is None:
        connection.close("hello_expected")
        return None
    if hello["protocol"] > _PROTOCOL or live.is_stopping:
        # A newer browser: another server process already runs the new version.
        connection.close("server_restart")
        return None

    token = SecretStr(hello["token"])
    if not await _passes_the_door(live):
        connection.close("server_restart")  # It comes back within 3 s.
        return None
    try:
        async with play_service() as play:
            user_id = await play.sign_in(token)
            if user_id is None:
                connection.close("sign_in_failed")
                return None
            welcome = await play.welcome(user_id)
    finally:
        live.door.release()
    if live.is_stopping:
        connection.close("server_restart")
        return None
    waits = welcome["queue"]["type"] == "waiting"
    game_id = uuid.UUID(welcome["game_id"]) if welcome["game_id"] else None
    session = fingerprint(token.get_secret_value())
    client = Client(connection, user_id, session, waits=waits, game_id=game_id)
    connection.send(welcome)
    live.clients.add(client)
    live.roll.limit_sockets(user_id)
    live.roll.changed()
    return client


async def _passes_the_door(live: Live) -> bool:
    """Wait for a place, and give it back with ``live.door.release``. False: no place."""
    try:
        async with asyncio.timeout(_AT_THE_DOOR_S):
            await live.door.acquire()
    except TimeoutError:
        return False
    return True


async def _handle(
    client: Client, live: Live, limit: MessageLimit, raw: str | bytes
) -> None:
    metrics.message_received()
    if _is_too_large(raw):
        client.connection.close("message_too_large")
        return
    admitted = limit.admits()
    message: Any
    try:
        # A binary frame is not a message.
        message = _message.validate_json(raw) if isinstance(raw, str) else None
    except ValidationError:
        message = None
    if admitted and message is not None and message["type"] == "react":
        admitted = limit.admits_reaction()

    if not admitted:
        if message is None:
            about = _claimed_type(raw)
            # About `move`, `rate_limited` would make the browser send it again.
            _error(
                client, "invalid_message" if about == "move" else "rate_limited", about
            )
        else:
            _fail(client, message, "rate_limited")
        if limit.refuse():
            client.connection.close("rate_limited")
    elif message is None or message["type"] == "hello":
        _error(client, "invalid_message", _claimed_type(raw))
    else:
        try:
            await _answer(client, live, message)
        except Exception:
            # Never the message itself: a move can show a hidden card.
            logger.bind(
                alert="socket_message_failed",
                message_type=message["type"],
                user_id=str(client.user_id),
            ).opt(exception=True).error("socket_message_failed")
            _fail(client, message, "server_error")


async def _answer(client: Client, live: Live, message: Any) -> None:
    match message["type"]:
        case "ping":
            client.connection.send({"type": "pong"})
        case "watch":
            await _watch(client, live, message["target"])
        case "move":
            await _move(client, live, message)
        case "react":
            game_id = uuid.UUID(message["game_id"])
            if not await live.tables.react(client, game_id, message["reaction"]):
                _error(client, "not_allowed", "react")
        case "resume_play":
            game_id = uuid.UUID(message["game_id"])
            try:
                status = await live.tables.resume_play(client, game_id)
            except NotAllowedError:
                _error(client, "not_allowed", "resume_play")
            else:
                if status is not None:
                    client.connection.send(status)


async def _watch(client: Client, live: Live, target: WatchTarget | None) -> None:
    if target is not None and target["type"] == "game":
        # Not at the door, where those would wait who only say hello.
        await live.processes.until_settled()
    # In place of the last (WS-WATCH-1). A game that is watched again stays followed.
    live.rooms.stop_watching(client)
    live.gallery.leave(client)
    if not await _passes_the_door(live):
        await live.tables.stop_watching(client)
        _error(client, "rate_limited", "watch")  # It asks again (WS-WATCH-5).
        return
    try:
        found = await _follow(client, live, target)
    finally:
        live.door.release()
        live.roll.changed()
    if isinstance(found, uuid.UUID):
        # Outside the door: their game may have to be played again from its beginning,
        # one game at a time, and players must not wait for that.
        found = await live.gallery.watch(client, found)
        live.roll.changed()
    if not found:
        _error(client, "not_found", "watch")


async def _follow(
    client: Client, live: Live, target: WatchTarget | None
) -> bool | uuid.UUID:
    """Whether it follows this now. An id: it may watch that game, as a spectator."""
    if target is not None and target["type"] == "game":
        return await _follow_game(client, live, uuid.UUID(target["game_id"]))
    await live.tables.stop_watching(client)
    if target is None:
        return True
    return await live.rooms.watch(client, uuid.UUID(target["room_id"]))


async def _follow_game(
    client: Client, live: Live, game_id: uuid.UUID
) -> bool | uuid.UUID:
    """From the user's seat, if they play it, or else late, as a spectator."""
    role = None
    try:
        async with play_service() as play:
            role = await play.repo.role(game_id, client.user_id)
    finally:
        if role != "player":
            await live.tables.stop_watching(client)
    if role == "player":
        return await live.tables.watch(client, game_id)
    return game_id if role == "spectator" else False


async def _move(client: Client, live: Live, message: ClientMove) -> None:
    game_id = uuid.UUID(message["game_id"])
    answer = await play_for_user(
        live.announcer,
        game_id,
        client.user_id,
        message["move"],
        ByPlayer(uuid.UUID(message["client_move_id"]), message["expected_seq"]),
        is_seated=live.tables.is_seated(client, game_id),
    )
    if isinstance(answer, int):
        client.connection.send(
            ServerMoveAccepted(
                type="move_accepted",
                game_id=message["game_id"],
                client_move_id=message["client_move_id"],
                seq=answer,
            )
        )
        await live.tables.catch_up(game_id, answer)
    else:
        _reject(client, message, answer)


# --- Answers -----------------------------------------------------------------


def _fail(client: Client, message: Any, code: Failure) -> None:
    """Answer a readable message with something that may work later."""
    if message["type"] == "move":
        _reject(client, message, {"type": "server", "reason": code})
    else:
        _error(client, code, message["type"])


def _reject(client: Client, message: ClientMove, rejection: Rejection) -> None:
    metrics.move_refused(rejection)
    client.connection.send(
        ServerMoveRejected(
            type="move_rejected",
            game_id=message["game_id"],
            client_move_id=message["client_move_id"],
            rejection=rejection,
        )
    )


def _error(client: Client, code: RequestError, about: Any) -> None:
    client.connection.send(
        ServerError(
            type="error", code=code, about=about if about in _ANSWERABLE else None
        )
    )


def _claimed_type(raw: str | bytes) -> str | None:
    """Return the ``type`` of a message that is wrong in some other way."""
    try:
        message = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    claimed = message.get("type") if isinstance(message, dict) else None
    return claimed if isinstance(claimed, str) else None


def _is_older(raw: str | bytes) -> bool:
    """Tell whether this is the ``hello`` of an older browser (WS-VER-2), also of one
    from before version 1, which the contract's type cannot hold."""
    if _claimed_type(raw) != "hello":
        return False
    protocol = json.loads(raw).get("protocol")
    return type(protocol) is int and protocol < _PROTOCOL


def _is_too_large(raw: str | bytes) -> bool:
    size = len(raw.encode()) if isinstance(raw, str) else len(raw)
    return size > MAX_MESSAGE_BYTES
