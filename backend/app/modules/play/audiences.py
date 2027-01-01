"""Who follows which game in this process, and what they get."""

import json
import uuid
from collections import OrderedDict, deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from app.modules.play.clients import Client
from app.modules.play.connection import encode
from app.modules.play.messages import ServerMessage
from app.modules.play.news import MoveTold, News, SeatTaken

# `ServerSeatSnapshot.recent` holds at most 30 moves.
_RECENT_MOVES = 30
# 35 KB for each game, as text. As objects it was 113 KB, and the garbage collector looked
# at all of them.
_RECENT_GAMES = 500


@dataclass(eq=False)
class Follower:
    """A socket that follows a game, from a seat or as a spectator (``seat`` None)."""

    client: Client
    game_id: uuid.UUID
    seat: int | None
    # What arrived before the snapshot was sent. None: it was sent (WS-WATCH-3).
    waiting: list[News] | None = field(default_factory=list)
    # The latest move it was shown.
    shown_seq: int = -1
    # Of the seat, as ``LockedGame.hold_seat`` gave it. 0: not yet.
    watch_number: int = 0
    # Whether the transaction that reads its snapshot is known (``claim``).
    claimed: bool = False


@dataclass(frozen=True)
class _SeenMove:
    seq: int
    # The JSON of what the event log of a snapshot has.
    by_viewer: Mapping[int | None, str]


class Audiences:
    def __init__(self) -> None:
        self._followers: dict[uuid.UUID, set[Follower]] = {}
        # What each viewer saw of the latest moves, by game. Events are not stored, so
        # after a restart the event log starts empty.
        self._recent: OrderedDict[uuid.UUID, deque[_SeenMove]] = OrderedDict()

    # --- Read ---------------------------------------------------------------

    def has_seat(self, game_id: uuid.UUID, seat: int) -> bool:
        """Whether a socket of this process watches from the seat."""
        followers = self._followers.get(game_id, ())
        return any(follower.seat == seat for follower in followers)

    def viewers(self, game_id: uuid.UUID) -> set[int | None]:
        """The seats that somebody watches from here, and None for spectators."""
        return {follower.seat for follower in self._followers.get(game_id, ())}

    def games(self) -> list[uuid.UUID]:
        return list(self._followers)

    def connected_users(self, game_id: uuid.UUID) -> set[uuid.UUID]:
        """The people who watch from their seat, with a socket of this process."""
        return {
            follower.client.user_id
            for follower in self._followers.get(game_id, ())
            if follower.seat is not None
        }

    def recent_moves(self, game_id: uuid.UUID, seat: int | None, seq: int) -> list[Any]:
        """The latest moves up to ``seq``, as this viewer saw them."""
        recent = self._recent.get(game_id)
        if not recent or recent[-1].seq != seq:
            return []
        return [json.loads(move.by_viewer[seat]) for move in recent]

    def behind(self, game_id: uuid.UUID, seq: int) -> list[Follower]:
        """The sockets that should have been shown move ``seq``, and were not."""
        return [
            follower
            for follower in self._followers.get(game_id, ())
            if follower.waiting is None and follower.shown_seq < seq
        ]

    # --- Follow -------------------------------------------------------------

    def follow(self, client: Client, game_id: uuid.UUID, seat: int | None) -> Follower:
        """Follow a game in place of what the socket followed. ``start`` must come next.

        Only the newest socket plays a seat: an older one closes (WS-TAB-1).
        """
        self.leave(client)
        follower = Follower(client, game_id, seat)
        followers = self._followers.setdefault(game_id, set())
        if seat is not None:
            for old in [other for other in followers if other.seat == seat]:
                self.replace(old)
        # `leave` may have dropped the set when it became empty.
        self._followers.setdefault(game_id, set()).add(follower)
        client.following = follower
        return follower

    def hold(self, game_id: uuid.UUID, seq: int | None) -> list[Follower]:
        """Let the sockets behind move ``seq``, or all of them, wait for a new
        snapshot. ``start`` must come next."""
        if seq is None:
            followers = list(self._followers.get(game_id, ()))
        else:
            followers = self.behind(game_id, seq)
        for follower in followers:
            follower.waiting, follower.claimed = [], False
        return followers

    def let_go(self, followers: list[Follower]) -> None:
        """There is no new snapshot. The next move shows that they still need one, but
        what arrived meanwhile counts: it can say that somebody left."""
        for follower in followers:
            self._give_waiting(follower)

    def claim(self, game_id: uuid.UUID) -> list[Follower]:
        """The sockets whose snapshot is read in the transaction that ends now."""
        new = [
            follower
            for follower in self._followers.get(game_id, ())
            if follower.waiting is not None and not follower.claimed
        ]
        for follower in new:
            follower.claimed = True
        return new

    def start(self, follower: Follower, snapshot: ServerMessage, seq: int) -> None:
        """Send the snapshot, and then what arrived meanwhile."""
        if follower.client.following is not follower or seq < follower.shown_seq:
            return  # It follows something else now, or a later one was faster.
        follower.client.connection.send(snapshot)
        follower.shown_seq = seq
        self._give_waiting(follower)

    def _give_waiting(self, follower: Follower) -> None:
        waiting, follower.waiting = follower.waiting or [], None
        for news in waiting:
            if follower.client.following is follower:  # Until they left the game.
                self._give(follower, news, {})

    def leave(self, client: Client) -> Follower | None:
        """Follow nothing. Return what the socket followed."""
        follower, client.following = client.following, None
        if follower is not None:
            followers = self._followers[follower.game_id]
            followers.discard(follower)
            if not followers:
                del self._followers[follower.game_id]
        return follower

    # --- Tell ---------------------------------------------------------------

    def deliver(self, news: News) -> bool:
        """Send the news to everyone here. False: somebody missed an earlier move."""
        if news.seq is not None and news.move is not None:
            self._remember(news.game_id, news.seq, news.move)
        texts: dict[int | None, list[str]] = {}
        complete = True
        for follower in list(self._followers.get(news.game_id, ())):
            if follower.waiting is not None:
                follower.waiting.append(news)
            elif not self._give(follower, news, texts):
                complete = False
        if news.taken is not None:
            self._close_older(news.game_id, news.taken)
        return complete

    def _give(
        self, follower: Follower, news: News, texts: dict[int | None, list[str]]
    ) -> bool:
        """``texts`` has what was written for others with the same view."""
        if news.seq is not None:
            if news.seq <= follower.shown_seq:
                return True
            if news.seq > follower.shown_seq + 1:
                return False
            follower.shown_seq = news.seq
        if follower.seat not in texts:
            texts[follower.seat] = _encode_all(news.messages_for(follower.seat))
        for text in texts[follower.seat]:
            follower.client.connection.send_text(text)
        self._dismiss(follower, news)
        return True

    def _close_older(self, game_id: uuid.UUID, taken: SeatTaken) -> None:
        for follower in list(self._followers.get(game_id, ())):
            if (
                follower.seat == taken.seat
                and 0 < follower.watch_number < taken.watch_number
            ):
                self.replace(follower)

    def replace(self, follower: Follower) -> None:
        """A newer socket plays its seat (WS-TAB-1)."""
        self.leave(follower.client)
        follower.client.connection.close("replaced")

    def dismiss(self, follower: Follower, status: ServerMessage) -> None:
        """Its person left the game. This is the last that it gets (WS-WATCH-2)."""
        follower.client.connection.send(status)
        self.leave(follower.client)

    def _dismiss(self, follower: Follower, news: News) -> None:
        left = news.leaver is not None and follower.seat == news.leaver
        if left and follower.client.following is follower:
            self.leave(follower.client)

    def _remember(self, game_id: uuid.UUID, seq: int, told: MoveTold) -> None:
        recent = self._recent.setdefault(game_id, deque(maxlen=_RECENT_MOVES))
        if recent and recent[-1].seq != seq - 1:
            recent.clear()  # A gap: the log must be complete up to its end.
        entries = {
            viewer: json.dumps(
                {
                    "seq": seq,
                    "origin": told.origin_for(viewer),
                    "events": events,
                },
                separators=(",", ":"),
            )
            for viewer, events in told.events.items()
        }
        recent.append(_SeenMove(seq, entries))
        self._recent.move_to_end(game_id)
        if len(self._recent) > _RECENT_GAMES:
            self._recent.popitem(last=False)


def _encode_all(messages: Sequence[ServerMessage]) -> list[str]:
    return [encode(message) for message in messages]
