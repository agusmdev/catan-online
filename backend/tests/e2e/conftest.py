"""Backend end-to-end suite: the fixtures. Start reading here.

The suite runs the real system:

  Postgres (the docker-compose.yml image, started with testcontainers)
    -> ``alembic upgrade head`` and ``alembic check``
    -> the real app (``uvicorn --factory app.main:create_app``) in a child process
    -> tests send real HTTP requests with httpx.

Run it with ``uv run pytest`` (Docker must be running). The tests run in
parallel pytest-xdist workers. The run has one Postgres container; each worker
has its own database (a copy of the migrated one) and its own server, so tests
in different workers never see each other. ``-n0`` runs everything in one process.

How to add a test
-----------------
Put it in ``tests/e2e/test_<feature>.py``. Tests are plain sync functions that
use the fixtures below and assert on real outcomes (follow-up GETs)::

    def test_change_name(auth_client):
        response = auth_client.patch("/users/me", json={"display_name": "Ada"})
        assert response.status_code == 200
        assert auth_client.get("/users/me").json()["display_name"] == "Ada"

Fixtures
--------
``api``            anonymous httpx client for the live server
``auth_client``    client of a freshly registered and logged-in user
``register_user``  factory: ``register_user(email=..., password=...)`` returns a
                   ``RegisteredUser`` (``.client``, ``.id``, ``.email``, ...)
``new_guest``      factory: ``new_guest()`` returns a signed-in ``Guest`` (``.client``,
                   ``.id``, ``.session_id``), much faster than ``register_user``
``make_client``    factory: ``make_client(token=None)`` returns a new client
``open_socket``    factory: ``open_socket(user)`` returns a signed-in ``SocketClient``
                   on /ws; ``open_socket()`` one that has not said hello
``server_log``     the server output during this test (``.wide_event_for(response)``)
``all_logs``       the same, of every server on this database: what a server does by
                   itself, such as forming ranked games, any of them may do
``inbox``          the emails that arrived: ``.emails_to(address)``. First
                   ``helpers.wait_for_emails(db)``
``db``             raw SQL, only for state the public API cannot create
``fast_server``    (session) the same server without the rate limit of sockets, for
                   whole games
``server``         (session) the live server: ``.base_url``, ``.log``

Helpers for assertions and set-up live in ``tests/e2e/helpers.py``.

Rules the run enforces (``tests/e2e/guards.py``, hooked in ``tests/conftest.py``)
------------------------------------------------------------------------------
- End-to-end only: tests live in ``tests/e2e/`` and do not import app code.
- No mocks, patches, fake servers (the OpenID server and the mail server are the exceptions), dependency overrides or in-process apps.
- Every app route gets at least one successful request somewhere in the suite.
- The models and the migrations agree (``alembic check``).

Failure paths are real too: ``with helpers.drop_server_connections(db, client):``
cuts the server off from Postgres (an outage). Google is a real OpenID server on this
machine (``openid_server.py``), which can also be down or send a bad token.

Every test starts with empty tables: all application tables are emptied
before each test, so tests pass in any order.
"""

from __future__ import annotations

import ssl
import uuid
from pathlib import Path
from typing import TYPE_CHECKING, Any, NoReturn

import httpx
import pytest

from tests.e2e.guards import LOG_MARK, OTHER_MARKS, RUN_STATE
from tests.e2e.helpers import (
    DEFAULT_PASSWORD,
    Guest,
    RegisteredUser,
    from_elsewhere,
    guest_session,
    unique_email,
)
from tests.e2e.sockets import SocketClient, open_sockets
from tests.e2e.stack import (
    Database,
    LiveServer,
    MailServer,
    OpenIdServer,
    ServerLogView,
    SharedPostgres,
    copy_database,
    quick_environment,
    server_environment,
    unlimited_environment,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator


# Shared by all clients: httpx otherwise loads the CA bundle (40 ms) for each one.
_TLS_CONTEXT = ssl.create_default_context()


def _stop_the_run(exc: RuntimeError, config: pytest.Config) -> NoReturn:
    # One clear message instead of the same error for every test.
    message = f"{exc}\nCause: {exc.__cause__!r}" if exc.__cause__ else str(exc)
    if (workeroutput := getattr(config, "workeroutput", None)) is not None:
        workeroutput["e2e_stack_error"] = message  # the controller prints it
    pytest.exit(message, returncode=pytest.ExitCode.INTERNAL_ERROR)


@pytest.fixture(scope="session")
def _template_url(pytestconfig: pytest.Config) -> Iterator[str]:
    """(session) The migrated template database in the run's Postgres container."""
    workerinput = getattr(pytestconfig, "workerinput", None)
    if workerinput is not None:
        # The controller wrote this before it sent out the first test
        # (pytest_xdist_node_collection_finished in tests/conftest.py).
        yield Path(workerinput["e2e_template_url_file"]).read_text(encoding="utf-8")
        return
    postgres = SharedPostgres()
    try:
        yield postgres.start()
    except RuntimeError as exc:
        _stop_the_run(exc, pytestconfig)
    finally:
        postgres.stop()


@pytest.fixture(scope="session")
def database(_template_url: str, pytestconfig: pytest.Config) -> Iterator[Database]:
    """(session) This worker's own copy of the migrated database."""
    workerinput = getattr(pytestconfig, "workerinput", {"workerid": "main"})
    handle = Database(copy_database(_template_url, f"e2e_{workerinput['workerid']}"))
    try:
        yield handle
    finally:
        handle.close()


@pytest.fixture(scope="session")
def openid_url() -> Iterator[str]:
    """(session) The address of the OpenID server that stands where Google does."""
    provider = OpenIdServer()
    provider.start()
    try:
        yield provider.url
    finally:
        provider.stop()


@pytest.fixture(scope="session")
def inbox(tmp_path_factory: pytest.TempPathFactory) -> Iterator[MailServer]:
    """(session) The mail server that gets every email: ``.emails_to(address)``."""
    mail = MailServer(tmp_path_factory.mktemp("emails"))
    mail.start()
    try:
        yield mail
    finally:
        mail.stop()


@pytest.fixture(scope="session")
def server(
    database: Database,
    openid_url: str,
    inbox: MailServer,
    pytestconfig: pytest.Config,
) -> Iterator[LiveServer]:
    """(session) The real app of this worker, served by uvicorn on a free port."""
    live = LiveServer(server_environment(database.url, openid_url, inbox.port))
    try:
        live.start()
    except RuntimeError as exc:
        _stop_the_run(exc, pytestconfig)
    state = pytestconfig.stash[RUN_STATE]
    state.server_log = live.log
    state.stack_started = True
    try:
        yield live
    finally:
        live.stop()
        state.route_hits |= live.log.route_hits


@pytest.fixture(scope="session")
def fast_server(
    database: Database, pytestconfig: pytest.Config
) -> Iterator[LiveServer]:
    """(session) A second server on the same database, without a limit on the messages
    of a socket. It starts only if a test plays more than a person could."""
    live = LiveServer(unlimited_environment(database.url))
    pytestconfig.stash[RUN_STATE].other_logs["fast_server"] = live.log
    live.start()
    try:
        yield live
    finally:
        live.stop()


@pytest.fixture(scope="session")
def new_database(
    _template_url: str, pytestconfig: pytest.Config
) -> Iterator[Callable[[], Database]]:
    """Factory: one more database, which no test empties and no other server uses."""
    workerinput = getattr(pytestconfig, "workerinput", {"workerid": "main"})
    databases: list[Database] = []

    def _new() -> Database:
        name = f"e2e_{workerinput['workerid']}_{len(databases)}"
        databases.append(Database(copy_database(_template_url, name)))
        return databases[-1]

    yield _new
    for handle in databases:
        handle.close()


@pytest.fixture(scope="session")
def quick_server(
    new_database: Callable[[], Database], pytestconfig: pytest.Config
) -> Iterator[tuple[LiveServer, Database]]:
    """(session) A server whose bots hardly pause, with a database of its own: the
    other servers would play its games at their pace."""
    handle = new_database()
    live = LiveServer(quick_environment(handle.url))
    pytestconfig.stash[RUN_STATE].other_logs["quick_server"] = live.log
    live.start()
    try:
        yield live, handle
    finally:
        live.stop()
        pytestconfig.stash[RUN_STATE].route_hits |= live.log.route_hits


@pytest.fixture(autouse=True)
def _isolated_test(
    request: pytest.FixtureRequest, database: Database, server: LiveServer
) -> None:
    """Empty every application table and mark where this test's server output starts."""
    database.empty_all()
    request.node.stash[LOG_MARK] = server.log.mark()
    others = request.config.stash[RUN_STATE].other_logs
    request.node.stash[OTHER_MARKS] = {name: log.mark() for name, log in others.items()}


@pytest.fixture
def db(database: Database) -> Database:
    """Raw SQL on the test database, only for state the public API cannot create."""
    return database


def _tag_request(request: httpx.Request) -> None:
    # The server logs this header as `trace_id` in the request's wide event.
    if "x-request-id" not in request.headers:
        request.headers["x-request-id"] = uuid.uuid4().hex


@pytest.fixture
def make_client(server: LiveServer) -> Iterator[Callable[..., httpx.Client]]:
    """Factory: ``make_client(token=None)`` returns an httpx client for the live server."""
    clients: list[httpx.Client] = []

    def _make(token: str | None = None) -> httpx.Client:
        client = httpx.Client(
            base_url=server.base_url,
            headers={"Authorization": f"Bearer {token}"} if token else None,
            timeout=60.0,
            verify=_TLS_CONTEXT,
            event_hooks={"request": [_tag_request]},
        )
        clients.append(client)
        return client

    yield _make
    for client in clients:
        client.close()


@pytest.fixture
def api(make_client: Callable[..., httpx.Client]) -> httpx.Client:
    """Anonymous httpx client for the live server."""
    return make_client()


@pytest.fixture
def register_user(
    api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> Callable[..., RegisteredUser]:
    """Factory: register a user through the API, which signs them in; returns a RegisteredUser."""

    def _register(
        *,
        email: str | None = None,
        password: str = DEFAULT_PASSWORD,
        display_name: str = "E2E User",
    ) -> RegisteredUser:
        email = email or unique_email()
        registered = api.post(
            "/auth/register",
            json={
                "email": email,
                "raw_password": password,
                "display_name": display_name,
            },
            headers=from_elsewhere(),
        )
        assert registered.status_code == 201, registered.text
        # Registering signs the user in. A login on top would hash the password
        # again, which is most of the CPU time of a test.
        session_id = registered.json()["id"]
        client = make_client(session_id)
        me = client.get("/users/me")
        assert me.status_code == 200, me.text
        return RegisteredUser(
            id=me.json()["id"],
            email=email,
            password=password,
            display_name=display_name,
            session_id=session_id,
            client=client,
        )

    return _register


@pytest.fixture
def new_guest(
    api: httpx.Client, make_client: Callable[..., httpx.Client]
) -> Callable[..., Guest]:
    """Factory: a signed-in guest. Much faster than ``register_user``: no password to hash."""

    def _new(display_name: str = "E2E Guest") -> Guest:
        session_id = guest_session(api, display_name=display_name)
        client = make_client(session_id)
        return Guest(client.get("/users/me").json()["id"], session_id, client)

    return _new


@pytest.fixture
def auth_client(register_user: Callable[..., RegisteredUser]) -> httpx.Client:
    """httpx client of a freshly registered and logged-in user."""
    return register_user().client


@pytest.fixture
def open_socket(server: LiveServer) -> Iterator[Callable[..., SocketClient]]:
    """Factory: connect to /ws, and say hello for ``user`` if there is one."""
    with open_sockets(server) as sockets:

        def _open(user: RegisteredUser | Guest | None = None, **options: Any) -> Any:
            socket = SocketClient(server.base_url, **options)
            sockets.append(socket)
            if user is not None:
                socket.hello(user.session_id)
            return socket

        yield _open


@pytest.fixture
def server_log(request: pytest.FixtureRequest, server: LiveServer) -> ServerLogView:
    """The server output printed during this test (wide events are parsed)."""
    return ServerLogView(server.log, request.node.stash[LOG_MARK])


@pytest.fixture
def all_logs(
    request: pytest.FixtureRequest, server_log: ServerLogView
) -> Callable[[], list[dict[str, Any]]]:
    """The events of every server that works on the test's database, in this test."""
    logs = request.config.stash[RUN_STATE].other_logs
    marks = request.node.stash[OTHER_MARKS]

    def _events() -> list[dict[str, Any]]:
        events = server_log.events()
        if (fast := logs.get("fast_server")) is not None:
            events += fast.events(marks.get("fast_server", 0))
        return events

    return _events
