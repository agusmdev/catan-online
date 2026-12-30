"""Who has a socket, in every server process.

Each process tells the others about its sockets when something changes, and hears about
theirs. It is for what one process cannot know alone: the five sockets of a user, who
is online, who looks at a waiting room, and how many sockets one address has. Who holds
a seat in a game is in the database instead (``presence.py``), because clocks depend on
it.

What others see is late by the time of a note, some milliseconds. A process that is
silent for ``PROCESS_ENDED_SECONDS`` has no sockets any more.
"""

import asyncio
import itertools
import time
import uuid
from collections import Counter
from collections.abc import Callable, Collection
from dataclasses import dataclass, field

import asyncpg

from app.core.config import settings
from app.modules.play.clients import MAX_SOCKETS_PER_USER, Client, Clients
from app.modules.play.limits import AddressCount, AddressLimit
from app.modules.play.line import Line, Note

# Changes within this time go out together. Most strangers sign in within it.
_GATHER_S = 0.05
# So many entries fit in one note.
_ENTRIES = 40
_NONE = AddressCount()


@dataclass(frozen=True)
class Here:
    """A signed-in socket."""

    user_id: uuid.UUID
    opened_at: float
    # The room it looks at, or the game it plays: they share their id.
    place: uuid.UUID | None
    plays: bool
    # The game it watches without a seat.
    watches: uuid.UUID | None = None


@dataclass
class _Process:
    heard_at: float
    sockets: dict[int, Here] = field(default_factory=dict)
    addresses: dict[str, AddressCount] = field(default_factory=dict)


class Roll:
    def __init__(
        self,
        name: str,
        clients: Clients,
        addresses: AddressLimit,
        line: Line,
        place_changed: Callable[[uuid.UUID], None],
    ) -> None:
        self._name = name
        self._clients = clients
        self._addresses = addresses
        self._line = line
        self._place_changed = place_changed
        self._others: dict[str, _Process] = {}
        self._changed = asyncio.Event()
        # What the others know of this process.
        self._told_sockets: dict[int, Here] = {}
        self._told_addresses: dict[str, AddressCount] = {}
        # They may know something else, so tell them everything.
        self._tell_all = True
        self._asking: asyncio.Task[None] | None = None

    # --- Read ---------------------------------------------------------------

    @property
    def processes(self) -> int:
        """How many server processes there are, with this one."""
        return 1 + len(self._others)

    def hears(self, process_id: uuid.UUID) -> bool:
        """Whether another process said something lately."""
        return str(process_id) in self._others

    def users_elsewhere(self, place: uuid.UUID) -> set[uuid.UUID]:
        """Who looks at a room, or plays its game, through another process."""
        return {
            here.user_id
            for process in self._others.values()
            for here in process.sockets.values()
            if here.place == place
        }

    def online(self, user_ids: Collection[uuid.UUID]) -> set[uuid.UUID]:
        """Who of them has a socket, in any process."""
        asked = set(user_ids)
        here = {user_id for user_id in asked if self._clients.of_user(user_id)}
        return here | {
            socket.user_id
            for process in self._others.values()
            for socket in process.sockets.values()
            if socket.user_id in asked
        }

    def watchers_elsewhere(self, game_id: uuid.UUID) -> set[uuid.UUID]:
        """Who watches a game without a seat, through another process."""
        return {
            here.user_id
            for process in self._others.values()
            for here in process.sockets.values()
            if here.watches == game_id
        }

    def address_elsewhere(self, address: str) -> AddressCount:
        counts = [p.addresses.get(address, _NONE) for p in self._others.values()]
        return AddressCount(
            sum(count.open for count in counts), sum(count.unsigned for count in counts)
        )

    def limit_sockets(self, user_id: uuid.UUID) -> None:
        """Close what a user has too many of (WS-LIMIT-2). Every process finds the same
        sockets, and closes its own."""
        mine = {
            client.number: client
            for client in self._clients.of_user(user_id)
            if not client.connection.is_closing
        }
        found = [(_here(client), self._name, n) for n, client in mine.items()]
        for name, process in self._others.items():
            found += [
                (here, name, number)
                for number, here in process.sockets.items()
                if here.user_id == user_id
            ]
        excess = len(found) - MAX_SOCKETS_PER_USER
        if excess <= 0:
            return
        found.sort(key=lambda one: (one[0].opened_at, one[1], one[2]))
        found.pop()  # The newest always stays.
        found.sort(key=lambda one: one[0].plays)
        for _, name, number in found[:excess]:
            if name == self._name:
                mine[number].connection.close("replaced")

    # --- Tell ---------------------------------------------------------------

    def changed(self) -> None:
        """Something about the sockets of this process may have changed."""
        self._changed.set()

    async def run(self) -> None:
        """Tell the others every change, and now and then that nothing changed."""
        while True:
            try:
                await asyncio.wait_for(
                    self._changed.wait(), settings.PROCESS_ALIVE_SECONDS
                )
                await asyncio.sleep(_GATHER_S)
                heartbeat = False
            except TimeoutError:
                heartbeat = True
            self._changed.clear()
            self._drop_silent()
            if self._line.is_up:
                await self._tell(heartbeat)

    async def _tell(self, heartbeat: bool) -> None:
        sockets = {client.number: _here(client) for client in self._clients.all()}
        addresses = self._addresses.counts()
        everything, self._tell_all = self._tell_all, False
        if everything:
            self._told_sockets, self._told_addresses = {}, {}
        entries: list[Note] = [
            {"socket": number, **_write(here)}
            for number, here in sockets.items()
            if self._told_sockets.get(number) != here
        ]
        entries += [{"closed": n} for n in self._told_sockets if n not in sockets]
        entries += [
            {"address": address, "count": count.unsigned, "open": count.open}
            for address in {*addresses, *self._told_addresses}
            if (count := addresses.get(address, _NONE))
            != self._told_addresses.get(address, _NONE)
        ]
        if not (entries or everything or heartbeat):
            return
        notes: list[Note] = [
            {"kind": "roll", "from": self._name, "all": False, "entries": list(some)}
            for some in itertools.batched(entries, _ENTRIES)
        ] or [{"kind": "roll", "from": self._name, "all": False, "entries": []}]
        notes[0]["all"] = everything
        self._told_sockets, self._told_addresses = sockets, addresses
        try:
            await self._line.send(notes)
        except (OSError, asyncpg.PostgresError, asyncpg.InterfaceError):
            self._tell_all = True

    def restored(self) -> None:
        """The line is up, for the first time or again: ask, and tell everything."""
        self._tell_all = True
        self._asking = asyncio.create_task(self._ask())
        self.changed()

    async def _ask(self) -> None:
        try:
            await self._line.send([{"kind": "who", "from": self._name}])
        except (OSError, asyncpg.PostgresError, asyncpg.InterfaceError):
            pass  # Broken again: ``restored`` comes again too.

    async def leave(self) -> None:
        """This process ends: its sockets are gone."""
        await self._line.send([{"kind": "bye", "from": self._name}])

    # --- Hear ---------------------------------------------------------------

    def asked(self, note: Note) -> None:
        if note["from"] != self._name:
            self._tell_all = True
            self.changed()

    def left(self, note: Note) -> None:
        self._forget(note["from"])

    def hear(self, note: Note) -> None:
        name, now = note["from"], time.monotonic()
        if name == self._name:
            return
        if name not in self._others:
            # Its changes mean nothing without the beginning, which comes: a process
            # tells everything when it starts and when somebody asks.
            self._others[name] = _Process(now)
        process = self._others[name]
        process.heard_at = now
        places: set[uuid.UUID | None] = set()
        if note["all"]:
            places |= {here.place for here in process.sockets.values()}
            process.sockets, process.addresses = {}, {}
        arrived: set[uuid.UUID] = set()
        for entry in note["entries"]:
            if "address" in entry:
                # An older version does not tell how many are open.
                count = AddressCount(entry.get("open", 0), entry["count"])
                process.addresses[entry["address"]] = count
                if count == _NONE:
                    del process.addresses[entry["address"]]
                continue
            number = entry.get("socket", entry.get("closed"))
            old = process.sockets.pop(number, None)
            new = _read(entry) if "socket" in entry else None
            if new is not None:
                process.sockets[number] = new
                if old is None:
                    arrived.add(new.user_id)
            old_place = old.place if old else None
            new_place = new.place if new else None
            if old_place != new_place:
                places |= {old_place, new_place}
        if arrived:
            count = Counter(client.user_id for client in self._clients.all())
            for other in self._others.values():
                count.update(here.user_id for here in other.sockets.values())
            for user_id in arrived:
                if count[user_id] > MAX_SOCKETS_PER_USER:
                    self.limit_sockets(user_id)
        self._tell_places(places)

    def _drop_silent(self) -> None:
        if not self._line.is_up:
            return  # Nobody can be heard. Keep what is known until the line is back.
        limit = time.monotonic() - settings.PROCESS_ENDED_SECONDS
        for name in [n for n, p in self._others.items() if p.heard_at < limit]:
            self._forget(name)

    def _forget(self, name: str) -> None:
        process = self._others.pop(name, None)
        if process is not None:
            self._tell_places({here.place for here in process.sockets.values()})

    def _tell_places(self, places: Collection[uuid.UUID | None]) -> None:
        for place in places:
            if place is not None:
                self._place_changed(place)


def _here(client: Client) -> Here:
    following = client.following
    plays = following is not None and following.seat is not None
    game_id = following.game_id if following is not None and plays else None
    place = client.room_id or game_id
    return Here(client.user_id, client.opened_at, place, plays, client.watches)


def _write(here: Here) -> Note:
    return {
        "user": str(here.user_id),
        "at": here.opened_at,
        "place": str(here.place) if here.place else None,
        "plays": here.plays,
        "watches": str(here.watches) if here.watches else None,
    }


def _read(entry: Note) -> Here:
    place = uuid.UUID(entry["place"]) if entry["place"] else None
    # Not there in a note of an older version, during a deploy.
    watches = uuid.UUID(entry["watches"]) if entry.get("watches") else None
    return Here(uuid.UUID(entry["user"]), entry["at"], place, entry["plays"], watches)
