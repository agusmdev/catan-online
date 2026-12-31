# E2E testing

This project has **end-to-end tests only**. There are no unit tests and no
mocks, fakes, patches, dependency overrides, network interception, fake clocks,
in-process apps or SQLite. Guards fail the run when someone adds one.

Every new feature, endpoint, page or module gets e2e tests in the same change.

| Suite | Where tests go | Run (from project root) | Needs |
|---|---|---|---|
| Backend API | `backend/tests/e2e/test_<feature>.py` | `make test-backend` | Docker, uv |
| Full stack (browser) | `frontend/e2e/<feature>.spec.ts` | `make test-e2e` | Docker, uv, bun, Chromium |
| Both | | `make test` | all of the above |

---

## Backend suite

### How the stack starts

Run `cd backend && uv run pytest` (or `make test`; `make test-cov` adds a
coverage report that includes the server process). No `.env` and no running
database are needed. Two pytest-xdist workers run the tests in parallel (`-n0`:
one process, for example with `--pdb`). Per run:

1. testcontainers starts Postgres with the `db` image from `docker-compose.yml`.
2. `alembic upgrade head`, then `alembic check` (Guard 3), once, in one process, on a
   template database.
3. Each worker copies the template to its own database and starts its own server,
   so tests in different workers never see each other. The server is the real app
   in a child process:
   `uvicorn --factory app.main:create_app` on 127.0.0.1, free port, settings
   from env vars only (`LOG_FORMAT=json`, `ENVIRONMENT=test` so Sentry is off,
   `PASSWORD_HASH_COST=minimal` because password hashes were most of the CPU time,
   sign-in with Google goes to the OpenID server below). `tests/e2e/run_server.py`
   stops the server if pytest dies.
4. Before **each** test, every application table of that worker is emptied. Tests pass in
   any order.

If the stack cannot start, the run stops with one message.

Code: `tests/e2e/stack.py`, fixtures in `tests/e2e/conftest.py` (read its
docstring first), guard hooks in `tests/conftest.py`, guard logic in
`tests/e2e/guards.py`.

### Fixtures (`tests/e2e/conftest.py`)

| Fixture | What |
|---|---|
| `api` | anonymous `httpx.Client` for the live server |
| `auth_client` | client of a new registered and logged-in user |
| `register_user(email=..., password=..., display_name=...)` | returns `RegisteredUser` (`.client`, `.id`, `.email`, `.password`, `.display_name`, `.session_id`) |
| `new_guest()` | a signed-in guest (`.client`, `.id`, `.session_id`). Prefer it when the account does not matter: it hashes no password |
| `open_socket(user=None)` | a `SocketClient` on `/ws` (`tests/e2e/sockets.py`), signed in as `user` if given. It checks every message against the contract |
| `make_client(token=None)` | a new client, with a Bearer token if given |
| `server_log` | server output of this test: `.wide_event_for(response)`, `.events()`, `.lines()`, `.text()`, `.wait_for(...)` |
| `all_logs` | `all_logs()`: the events of every server on the test's database. For what a server does by itself, such as forming ranked games: any of them may be the first |
| `db` | raw SQL (`.execute`, `.fetch_one`, `.fetch_all`): **only** for state no endpoint can create |
| `quick_server` | (session) `(server, db)`: a server whose bots hardly pause, with its own database that no test empties |
| `server` | (session) the live server: `.base_url`, `.log` |

Helpers (`tests/e2e/helpers.py`): `assert_error(response, status, error_code, detail=None)`,
`login`, `unique_email`, `password_reset_token`,
`email_verification_token`, `deactivate_user`, `create_passwordless_user`,
`drop_server_connections(db, client)`, a context manager (`with drop_server_connections(db, client): response = client.get(...)`) that simulates a database outage until the block ends, then waits until the server's pool works again, constants
`DEFAULT_PASSWORD`, `EXPIRED`, `NUL`. Put a `create_<entity>` helper here for
each new resource.

### Worked example: tests for a new `notes` resource

`tests/e2e/helpers.py`:

```python
def create_note(
    client: httpx.Client, name: str = "Note", description: str | None = None
) -> dict[str, Any]:
    """Create a note through POST /notes and return the response body."""
    payload: dict[str, Any] = {"name": name}
    if description is not None:
        payload["description"] = description
    response = client.post("/notes", json=payload)
    assert response.status_code == 201, response.text
    return response.json()
```

`tests/e2e/test_notes.py`:

```python
"""Notes CRUD and ownership."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.e2e.helpers import assert_error, create_note

if TYPE_CHECKING:
    from collections.abc import Callable

    import httpx

    from tests.e2e.helpers import RegisteredUser
    from tests.e2e.stack import ServerLogView


def test_create_then_get(auth_client: httpx.Client) -> None:
    response = auth_client.post("/notes", json={"name": "Groceries"})

    assert response.status_code == 201
    note = response.json()
    assert auth_client.get(f"/notes/{note['id']}").json() == note


def test_rename(auth_client: httpx.Client, server_log: ServerLogView) -> None:
    note = create_note(auth_client, name="Old")

    response = auth_client.patch(f"/notes/{note['id']}", json={"name": "New"})

    assert response.status_code == 200
    assert auth_client.get(f"/notes/{note['id']}").json()["name"] == "New"
    assert server_log.wide_event_for(response)["action"] == "update"


def test_delete(auth_client: httpx.Client) -> None:
    note = create_note(auth_client)

    assert auth_client.delete(f"/notes/{note['id']}").status_code == 204
    assert_error(auth_client.get(f"/notes/{note['id']}"), 404, "not_found")


def test_list_is_paged(auth_client: httpx.Client) -> None:
    for name in ("A", "B", "C"):
        create_note(auth_client, name=name)

    page = auth_client.get("/notes", params={"size": 2, "page": 2}).json()

    assert [n["name"] for n in page["items"]] == ["C"]
    assert (page["total"], page["pages"]) == (3, 2)


def test_empty_name_is_rejected(auth_client: httpx.Client) -> None:
    response = auth_client.post("/notes", json={"name": ""})

    body = assert_error(response, 422, "validation_error")
    assert [issue["loc"] for issue in body["detail"]] == [["body", "name"]]


def test_other_users_note_is_not_found(
    auth_client: httpx.Client, register_user: Callable[..., RegisteredUser]
) -> None:
    note = create_note(register_user().client)

    response = auth_client.get(f"/notes/{note['id']}")

    assert_error(response, 404, "not_found", f"Note {note['id']} not found")


def test_requires_a_session(api: httpx.Client) -> None:
    assert_error(api.get("/notes"), 401, "http_error", "Not authenticated")
```

Style:
- Plain sync test functions. Arrange through the API, act with one request,
  assert on the response **and** on a follow-up GET.
- `from __future__ import annotations`; type-only imports under
  `TYPE_CHECKING` (ruff strict type-checking).
- Never import `app` in tests: the app runs in another process.
- Use `unique_email()` for emails (real TLD `@example.com`; the backend
  rejects reserved TLDs like `.test`).

### Backend guards

| Guard | When | Fails when | Fix |
|---|---|---|---|
| 1. End-to-end only | collection, before Docker starts (+ ruff `TID251`) | a test file outside `tests/e2e/`; `import app` under `tests/`; a banned fixture (`monkeypatch`, `mocker`, `httpx_mock`, `respx_mock`, `requests_mock`, `freezer`, `time_machine`, `httpserver`, `vcr`, `fs`, ...); a banned construct in `tests/**` or any backend `conftest.py` (`unittest.mock`, `Mock`, `patch`, `monkeypatch`, `setattr(`, `sys.modules`, `dependency_overrides`, `TestClient`, `ASGITransport`, `MockTransport`, `transport=`, `sqlite`, `.create_all(`, ...) | Use the live-server fixtures. Only `tests/e2e/guards.py` may name these. |
| 2. Route coverage | end of a **full** run | an app route (HEAD ignored) has no response < 400. Message: `never requested` or `only error responses (codes)` | Add a test that calls the route successfully. |
| 3. `alembic check` | session start | models and migrations differ | `uv run alembic revision --autogenerate -m "..."`, review, commit. |

- Guard 2 is skipped for partial runs (a path or node id, `-k`, `-m`, `--lf`,
  `-x` stop, `--collect-only`) and when the stack never started.
- `ROUTE_COVERAGE_ALLOWLIST` in `tests/e2e/guards.py` is only for
  a route that cannot succeed without a third party; every entry needs a reason. A WebSocket route goes there with the test that covers it, and the guard checks that this test exists.
  `KNOWN_GAPS` lists covered routes with a path no test can reach; each full run
  prints it.
- `.pre-commit-config.yaml` has a faster grep guard (`no-mocks-backend-tests`).

### CI: the tests of a change, and shards

A pull request and a push to `main` run a selection. `tools/select-tests` chooses it from the
changed files: the core of both suites, and the tests of each area in its `AREAS` that has a
changed file. `tools/select-tests` prints what the commits of your branch would run.

- **A new spec or test file** needs an area in `AREAS`, and so does a new folder in
  `frontend/src/features/`, `frontend/src/features/game/` or `backend/app/modules/`.
  `tools/select-tests --check` fails without it (`make check`, and the `build` job).
- A file that most of the app uses is in no area. Only the core runs for it, so a selection can
  miss a failure. The whole suite runs every night at 4:00 (Buenos Aires) on `main`, and by hand:
  `gh workflow run ci.yml --ref <branch>`. Its `report` job lists the failures that the selection
  left out. Add those tests to the area of the change that broke them.
- The guards of the route coverage need every test, so they run only at night and with `make test`.

`.github/workflows/ci.yml` runs the tests in shards, one job each. `tools/select-tests` decides how
many, by the time of the tests. The `build` job makes the engine library and the frontend build
once, for all of them.

- Backend: `uv run pytest --shard=1/2` runs one of two parts with the same amount of
  work (`tests/e2e/shards.py`), by the seconds in `tests/e2e/durations.json`. Tests that
  need the same extra server go together. A fixture that starts a server for several
  tests goes in `SERVERS` there. Each shard of a night writes the
  routes it requested to `backend/.pytest_cache/e2e-shards/`, and
  `uv run python -m tests.e2e.guards` runs Guard 2 on all shards together (the
  `report` job). It fails if a shard is missing.
- Browser: `bun run test:e2e:part 1/5` runs one of five parts with the same amount of
  work (`frontend/e2e/support/shards.ts`), by the seconds in `durations.json` beside it. Specs
  after it limit it to those: `bun run test:e2e:part 1/1 e2e/room.spec.ts`.
  A new test needs no entry. When the parts become uneven, give it the output of a run:
  `bun run test:e2e | tee run.log`, then `bun run test:e2e:part learn < run.log`.
- The `report` job shows the time of each job, and warns when the run of a change passes 180
  seconds. If the durations of the backend are old, run the whole suite
  with `uv run pytest --store-durations` and commit the file.

### Run one backend test

```bash
cd backend
uv run pytest tests/e2e/test_users.py -v
uv run pytest tests/e2e/test_users.py::test_updated_email_is_the_new_login -v
uv run pytest -k "login"
```

On failure, pytest prints "Captured server output" (the server's log lines for
that test).

---

## Frontend (full-stack) suite

### How the stack starts

`cd frontend && bun run test:e2e` (same as `bun run test`). Playwright starts
six `webServer` entries through `e2e/support/stack.sh`, in order:

| Piece | Address | Details |
|---|---|---|
| build | none | the production build (`vite build`) with `VITE_API_BASE_URL` = the e2e backend, in `node_modules/.e2e/<runner pid>/`. It runs while db and backend start. Builds are kept in `~/.cache/comarca-e2e` by the content of their inputs, so only a run with a changed frontend or engine builds (20 to 50 s) |
| db | 127.0.0.1, free port | container `e2e-postgres-<port>`, tmpfs, image of the compose `db` service |
| openid | 127.0.0.1, free port | `backend/tests/e2e/openid_server.py`: stands where Google does |
| mail | 127.0.0.1, free port | `backend/tests/e2e/mail_server.py`: keeps every email in a temporary folder |
| backend | 127.0.0.1, free port | `uv run alembic upgrade head`, then uvicorn with explicit env (`DB_URL`, `FRONTEND_URL`, `LOG_LEVEL=ERROR`) |
| frontend | 127.0.0.1, free port | that build, on the server the Dockerfile runs (`bun run .../server/index.mjs`) |

`e2e/support/stack.ts` picks 5 free ports per run, so a run does not use the
ports of the dev stack or of another run. A runner that stays alive between
runs (the Playwright VS Code extension) keeps the ports of its first run: if one
gets busy, restart it or set `E2E_*_PORT`. Each piece stops if the Playwright runner
dies, and a run removes the containers that killed runs of this checkout left.

Every run has its own ports, container and build folder, so several runs can go
at the same time, also in one checkout. Both suites use 2 workers because agents
share the machine.

The TanStack devtools event bus always listens on port 42069.
`vite.config.ts` turns it off when `E2E_RUNNER_PID` is set (Playwright sets
it), so the e2e frontend shares no port with `bun run dev` or another e2e run.

One-time setup: `bun install`, `cd ../backend && uv sync`,
`bunx playwright install --with-deps chromium`. Linux, macOS and CI only (bash).

Env overrides: `E2E_DB_PORT`, `E2E_BACKEND_PORT`, `E2E_FRONTEND_PORT`, `E2E_OPENID_PORT`, `E2E_MAIL_PORT` (fixed
ports instead of free ones), `E2E_DB_IMAGE`. `E2E_REUSE=1` (never in CI) uses
the fixed ports 55432, 59095, 53000, 59096 and 59097 and reuses a stack that is already
running on them.

Config (`playwright.config.ts`): only `*.spec.ts` run, `forbidOnly: true`,
`retries: 0` (fix a flaky test, do not retry it; oxlint rejects a `retries` override in specs), traces and screenshots kept
on failure.

### Fixtures (`e2e/fixtures.ts`)

Every spec starts with:

```ts
import { test, expect } from './fixtures'
```

| Fixture | What |
|---|---|
| `page` | Playwright page (anonymous) |
| `api` | `APIRequestContext` with `baseURL` = the real backend, no auth header |
| `user` | a new user registered through `POST /auth/register` (`email`, `password`, `token`) |
| `authedPage` | a page in its own context, signed in as `user` |
| `loginAs(user)` | a new signed-in page for any other user |
| `boardView` | how the board is drawn, as the player's own setting. **It is `'flat'`** |

**The specs play on the flat board, not on the 3D table that most players get.** The browsers of the
tests draw 3D with the processor, which takes seconds for one frame on a shared machine. A spec about
the 3D table says `test.use({ boardView: 'low' })`, and the fixture then also makes the page patient
(`BOARD_VIEW_PATIENT_KEY`), or it would leave a level that draws this slowly. Names, order and keys of the places are the same in
both, and so are `data-target` and `data-piece`; the pictures of the pieces (`data-sprite`) are only on
the flat board. In a game, who has to act gets the flat board first when the table needs more than 4 s, and
the table comes when no place is offered: wait for a visible `canvas` before you offer one.

`support/bad-line.ts` is a real proxy between the browser and the pages, which holds files back or breaks
off in the middle of one. `loading3d.spec.ts` uses it.

Helpers:

| Helper | Signature / value |
|---|---|
| `registerUser` | `registerUser(api, email = uniqueEmail(), password = PASSWORD): Promise<TestUser>` (sends `{ email, raw_password }` to `POST /auth/register`) |
| `loginUser` | `loginUser(api, email, password): Promise<string>` (the new session token) |
| `authHeaders` | `authHeaders(user)` -> `{ Authorization: 'Bearer <token>' }` |
| `uniqueEmail` | `uniqueEmail(label = 'user')` -> `e2e-<label>-<uuid>@example.com` |
| `PASSWORD` | a password that meets the register rules |
| `errorToast(page)`, `storedToken(page)` | error toast locator; the stored session token or `null` |
| `BACKEND_URL`, `FRONTEND_URL` | the e2e stack URLs |

`TestUser` is `{ email, password, token }`.
Every context also fails the test on an uncaught app error.

### Worked example: `e2e/notes.spec.ts`

First add seed helpers to `e2e/fixtures.ts`, next to `registerUser` (they call the
real API; this is also how the endpoint guard sees `/notes`). The guard also
needs every `DETAIL` entry: for ``(id) => `/notes/${id}` ``, a
`` `/notes/${...}` `` string must appear in a spec or in `fixtures.ts`. The delete test
below does this with a direct `api.get`:

```ts
export async function createNote(
  api: APIRequestContext,
  owner: TestUser,
  data: CreateNoteData
): Promise<Note> {
  const response = await api.post('/notes', { data, headers: authHeaders(owner) })
  await expectOk(response, 'POST /notes')
  return (await response.json()) as Note
}

export async function listNotes(api: APIRequestContext, owner: TestUser): Promise<Note[]> {
  const response = await api.get('/notes?size=100', { headers: authHeaders(owner) })
  await expectOk(response, 'GET /notes')
  return ((await response.json()) as NotesResponse).items
}
```

Then the spec:

```ts
import { test, expect, authHeaders, createNote, listNotes, registerUser } from './fixtures'
import { t } from '../src/i18n/es'

test('creates a note through the dialog', async ({ authedPage: page, api, user }) => {
  await page.goto('/notes')
  await page.getByRole('button', { name: t.notes.create }).click()
  const dialog = page.getByRole('dialog', { name: t.notes.form.createTitle })
  await dialog.getByLabel(t.notes.fields.name).fill('Groceries')
  await dialog.getByRole('button', { name: t.notes.save }).click()

  await expect(dialog).toBeHidden()
  await expect(page.getByText('Groceries')).toBeVisible()
  expect((await listNotes(api, user)).map(n => n.name)).toEqual(['Groceries'])
})

test('deletes a note', async ({ authedPage: page, api, user }) => {
  const note = await createNote(api, user, { name: 'Old' })
  await page.goto('/notes')
  await page.getByRole('button', { name: t.notes.removeNamed('Old') }).click()
  const confirm = page.getByRole('alertdialog')
  await confirm.getByRole('button', { name: t.notes.remove }).click()

  // Wait for the dialog first: its text (¿Quieres eliminar "Old"?) also contains 'Old'.
  await expect(confirm).toBeHidden()
  await expect(page.getByText('Old', { exact: true })).toBeHidden()
  expect(await listNotes(api, user)).toEqual([])
  const gone = await api.get(`/notes/${note.id}`, { headers: authHeaders(user) })
  expect(gone.status()).toBe(404) // also covers API.NOTES.DETAIL for the guard
})

test('shows only my own notes', async ({ authedPage: page, api, user }) => {
  const other = await registerUser(api) // a second user
  await createNote(api, other, { name: 'Not mine' })
  await createNote(api, user, { name: 'Mine' })
  await page.goto('/notes')
  await expect(page.getByText('Mine', { exact: true })).toBeVisible() // list loaded
  await expect(page.getByText('Not mine')).toBeHidden()
})

test('sends anonymous users to login', async ({ page }) => {
  await page.goto('/notes')
  await expect(page).toHaveURL('/login?redirect=%2Fnotes')
})
```

Style:
- Find elements by role, label and text (`getByRole`, `getByLabel`); add a
  `data-testid` only when nothing else is unique (for example the cards of a list).
- shadcn `CardTitle` and `CardDescription` render a `<div>`, not a heading, so
  `getByRole('heading')` does not find them. Use `getByText` inside the card.
- Never sleep. `expect(...)` retries until the UI matches.
- Check the result twice: in the UI and through the `api` fixture.

### Frontend guards

**oxlint** (`bun run lint`, `oxlint.config.ts`, on all `e2e/**` JS/TS files):
- `page`/`context` `.route`, `routeFromHAR`, `unroute`, `unrouteAll`,
  `routeWebSocket`, `fulfill`, `addInitScript`, `addScriptTag`, `setContent`, `newCDPSession`,
  `newBrowserCDPSession`, `waitForTimeout`.
  The same network bans apply in `src/`. Specs may import from `src/` only
  `i18n/es`, `i18n/terms`, `lib/api-endpoints`, `lib/auth` and `types/*`.
- Assigning or defining `fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource`,
  `Response`, `Request`, `Headers`, or patching their `prototype`; using one of
  those names or a route method name as a string to reach it (`window['fetch']`,
  `Reflect.set(…, 'fetch')`, `const r = 'route'`). Plain strings such as
  `resourceType() === 'fetch'` are fine.
- CDP network commands as strings (`'Fetch.enable'`, `'Fetch.fulfillRequest'`, `'Network.…'`).
- Setting `retries` in a spec (`test.describe.configure({ retries })`);
  `retries: 0` in `playwright.config.ts` is the rule.
- A string of code passed to `evaluate`, `evaluateHandle`, `evaluateAll`,
  `$eval`, `$$eval` (pass a function).
- Importing `@playwright/test`, `playwright`, `playwright-core` (or subpaths)
  outside `fixtures.ts`; dynamic `import()` and `require()`.
- `.skip`, `.fixme`, `.only`, `.fail` (only with an `oxlint-disable-next-line` comment
  that gives a reason).
- In the whole frontend: importing `msw`, `nock`, `sinon`, `fetch-mock`,
  `miragejs`, `json-server`, `vitest`, `jest`, `@testing-library/*`, `jsdom`,
  `happy-dom`, ...

**`e2e/guards.spec.ts`** (runs with the suite; comments do not count):
- every test file in `e2e/` is a `*.spec.ts` (Playwright runs nothing else);
  helpers go in `e2e/support/`.
- every page route in `src/routeTree.gen.ts` is opened by a spec with
  `page.goto('/path')` or `toHaveURL('/path')`;
- every endpoint in `src/lib/api-endpoints.ts` appears as a string in a spec
  or in `e2e/fixtures.ts`. Keep each `API` entry a path with no query string,
  and build query strings in a helper next to it. The
  guard matches `'/notes'`, `'/notes?…'` and `` `/notes/${id}` `` in a spec;
- no mock or unit-test library is in `package.json`, and no
  `public/mockServiceWorker.js`.

`.pre-commit-config.yaml` also has a grep guard (`no-mocks-frontend-e2e`).

### Whole games in real browsers

`e2e/whole-game.spec.ts` plays with up to 4 people and any number of bots, one of the people on a phone of 360 x 740. They sign in, meet and
make every move with the buttons of the page; the program sends nothing itself. The parts are in
`e2e/support/whole-game/`:

| File | What |
|---|---|
| `site.ts` | A site with a database of its own, on two server processes as in production. `restart('replace' \| 'stop' \| 'kill')` |
| `people.ts`, `hands.ts`, `strategy.ts` | Who plays and how they meet, how a move is made by hand, and what they want |
| `screen.ts`, `watcher.ts` | What a page shows, against the view that it got. This runs after every move |
| `stored.ts`, `record.py`, `referee.ts` | The stored game played again, against what every page got, and each move against `contracts/rules.md`. The referee uses nothing of the engine |
| `expansion.ts`, `expansions/` | What an expansion adds: its choice in the room, its moves by hand, what the pages show and its rules for the referee. One expansion is one entry in `EXPANSIONS`, with files of its own |
| `advisor.ts`, `advisor.py` | With an expansion or 5 and 6 players the engine says what a player could do, from that player's view. The move is made by hand all the same |
| `trouble.ts`, `line.ts` | Reloads, second tabs, double presses, restarts, and a real TCP proxy for each browser, which cuts, stalls, slows and repeats |

CI plays the first turns. A whole game takes 10 to 25 minutes, so it is a command, for one game at a time:

```bash
tools/whole-game --players 3 --board fixed      # all the options: tools/whole-game --help x
tools/whole-game --trouble lines --seed 7
tools/whole-game --expansion murallas --trouble restarts
tools/whole-game --expansion caravanas:fair:chronicles --screens phone,tablet --players 4 --bots 2
```

It prints a folder with pictures, `log.txt`, `server.log` and `summary.json`, which counts the moves made by hand.

### Run one spec and debug

```bash
cd frontend
bun run test:e2e e2e/auth.spec.ts
bun run test:e2e -g "survives a page reload"
bunx playwright show-trace test-results/<test-folder>/trace.zip
```

Server output is prefixed `[db]`, `[backend]` (errors only) and `[frontend]`.

A run deletes `test-results/` first. Before you run a failed test again, read
its error, its trace and the `[backend]` and `[frontend]` lines. Save the whole
output (`bun run test:e2e 2>&1 | tee /tmp/e2e.log`), not only its last lines.

---

## Time-dependent features

The tests run on the real date. The backend guards ban fake clocks
(`freezegun`, `time_machine`). Do not use Playwright's `page.clock` either: it
changes only the browser's clock, so the browser and the backend disagree on
the date.

- **Backend:** create the past with the `db` fixture. Insert rows with past
  dates (a completion 3 days ago), then call the API and check the result. This
  is the "state no endpoint can create" case the fixture is for.
- **Frontend:** there is no `db` fixture (only the cards of a game and the age of a session: `e2e/support/`). Seed what the API can create (today's
  state) and check that the UI shows it. Test multi-day rules in the backend
  suite.
- Do not add API parameters only so tests can change the date. A parameter
  must be a product need (for example the user's local date).

## Third-party services

Never fake a third party (no mock server, no recorded responses, no patched
client). There are two exceptions. Emails go to `backend/tests/e2e/mail_server.py`, a real
SMTP server that keeps them in a folder (`inbox`, `linkTo`). And sign-in with Google: `backend/tests/e2e/openid_server.py`
is a real OpenID server with its own keys, in its own process, which both suites use
(`GOOGLE_TEST_SERVER`). The guards allow an HTTP server in that file only. For the rest:

1. Test every path that does not need the provider: input validation, the
   "provider is down" path (point its URL at a closed local port), error redirects, "not configured" behaviour.
2. Seed the state the provider would create through the API, or with `db`
   when no endpoint can (see `create_passwordless_user` in
   `tests/e2e/helpers.py`).
3. If a route cannot succeed at all without the provider, add it to
   `ROUTE_COVERAGE_ALLOWLIST` with the reason. If the route is covered but one
   path is not, add it to `KNOWN_GAPS`.
