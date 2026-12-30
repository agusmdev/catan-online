"""People who do not play now: they open the pages, look at the leaderboard, at a player
and at past games, sign in, and keep the socket open that every page has."""

from __future__ import annotations

import asyncio
import json
import random
import re
import time
from typing import TYPE_CHECKING

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed, InvalidHandshake, InvalidMessage

from tests.e2e.helpers import DEFAULT_PASSWORD, unique_email
from tests.e2e.transcript import PROTOCOL
from tests.load.people import Guest
from tests.load.server import ORIGIN

if TYPE_CHECKING:
    import httpx

    from tests.load.maker import Maker

# Between two pages: the median. The mean is about 10 s.
_LOOK_S, _SPREAD = 8.0, 0.7
# How often each page is opened.
_PAGES = {
    "home": 30,
    "leaderboard": 20,
    "player": 20,
    "friends": 10,
    "first visit": 6,
    # The server plays an old game again for these two, which takes about half a second.
    # Most people look at the game they just finished: ``Table`` does that.
    "summary": 2,
    "replay": 1,
    "sign in": 2,
}
_ASSETS = re.compile(r'(?:src|href)="(/[^"]+\.(?:js|css|woff2|svg|webp|png))"')


class Visitor:
    def __init__(self, maker: Maker, number: int, api: httpx.Client) -> None:
        self.maker = maker
        self.rng = random.Random(f"visitor {number}")
        rng = self.rng
        address = f"{rng.randint(128, 190)}.{rng.randrange(256)}.{rng.randrange(256)}.9"
        self._email = unique_email("visitor")
        login = {"email": self._email, "password": DEFAULT_PASSWORD}
        headers = {"x-forwarded-for": address}
        about = {"email": self._email, "raw_password": DEFAULT_PASSWORD}
        api.post("/auth/register", json=about, headers=headers).raise_for_status()
        answer = api.post("/auth/login", json=login, headers=headers)
        answer.raise_for_status()
        self.guest = Guest(answer.json()["id"], "", address)
        me = api.get("/users/me", headers=self.guest.headers)
        self.guest.user_id = me.raise_for_status().json()["id"]

    async def browse(self) -> None:
        await asyncio.sleep(self.rng.uniform(0, 10))
        async with asyncio.TaskGroup() as tasks:
            tasks.create_task(self._keep_a_socket())
            while True:
                (page,) = self.rng.choices(list(_PAGES), list(_PAGES.values()))
                await self._open(page)
                self.maker.count("pages")
                await asyncio.sleep(_LOOK_S * self.rng.lognormvariate(0, _SPREAD))

    async def _open(self, page: str) -> None:
        get, me = self._get, self.guest.user_id
        person, game = self.maker.somebody(self.rng), self.maker.past_game(self.rng)
        match page:
            case "home":
                await self._page("/home")
                await asyncio.gather(
                    get(
                        "/games?status__in=running&status__in=lobby&left=false&size=20"
                    ),
                    get("/games?status__in=finished&order_by=-finished_at&size=5"),
                    get("/friends/invitations?size=100&direction=received"),
                    get(f"/ratings/{me}"),
                )
            case "leaderboard":
                await self._page("/clasificacion")
                number = self.rng.choice((1, 1, 1, 2, 3))
                await asyncio.gather(
                    get(f"/ratings?page={number}&size=50"), get(f"/ratings/{me}/place")
                )
            case "player":
                await self._page(f"/jugador/{person}")
                await asyncio.gather(
                    get(f"/users/{person}"),
                    get(f"/users/{person}/games?page=1&size=10"),
                    get(f"/ratings/{person}"),
                )
            case "friends":
                await self._page("/amigos")
                await asyncio.gather(
                    get("/friends?size=100&page=1"),
                    get("/friends/requests?size=100&direction=received"),
                    get("/friends/code"),
                )
            case "summary":
                await self._page(f"/partida/{game}/resumen")
                await get(f"/games/{game}/statistics")
            case "replay":
                await self._page(f"/partida/{game}/repeticion")
                for since in (0, 100, 200):
                    await get(f"/games/{game}/replay?from_seq={since}&limit=100")
                    await asyncio.sleep(3)
            case "first visit":
                text = await self._page("/")
                files = sorted(set(_ASSETS.findall(text)))
                await asyncio.gather(*(self._page(file) for file in files))
            case "sign in":
                await self._page("/login")
                await self.maker.ask(
                    *(self.guest, "POST", "/auth/login"),
                    email=self._email,
                    password=DEFAULT_PASSWORD,
                )

    async def _get(self, path: str) -> None:
        await self.maker.ask(self.guest, "GET", path)

    async def _page(self, path: str) -> str:
        return await self.maker.load_page(path)

    async def _keep_a_socket(self) -> None:
        url = self.maker.options.base_url.replace("http", "ws", 1) + "/ws"
        wait_s = 0.5
        while True:
            opened_at = time.monotonic()
            try:
                async with connect(
                    url,
                    origin=ORIGIN,  # type: ignore[arg-type]
                    additional_headers={"x-forwarded-for": self.guest.address},
                    proxy=None,
                    ping_interval=None,
                ) as socket:
                    token = self.guest.token
                    hello = {"type": "hello", "protocol": PROTOCOL, "token": token}
                    await socket.send(json.dumps(hello))
                    async for _ in socket:
                        pass
            except (OSError, ConnectionClosed, InvalidHandshake, InvalidMessage):
                pass
            wait_s = 0.5 if time.monotonic() - opened_at > 30 else min(10, wait_s * 2)
            await asyncio.sleep(wait_s * self.rng.uniform(0.75, 1.25))
