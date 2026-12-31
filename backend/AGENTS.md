# AGENTS.md — backend

**Before writing or changing code, read `.claude/skills/project-standards/SKILL.md` (at the project root, one level up: `../.claude/skills/project-standards/SKILL.md`) and follow it.** Start-up steps and the Definition of Done are in [../AGENTS.md](../AGENTS.md).

## Commands (run in `backend/`)

| Task | Command |
|---|---|
| Install deps | `uv sync` |
| Run the API (port 9095, reload) | `make run` = `uv run uvicorn --factory app.main:create_app --reload --port 9095` |
| All tests (e2e, needs Docker) | `make test` = `uv run pytest` |
| One test file / test | `uv run pytest tests/e2e/test_users.py` / `uv run pytest tests/e2e/test_users.py::test_name` |
| Tests + coverage | `make test-cov` (report in `htmlcov/`) |
| Lint + format (changes files) | `make lint-all` (`ruff check . --fix`, `ruff format .`) |
| Check only (what CI runs) | `make check` (`ruff check .`, `ruff format --check .`) |
| Type check (advisory) | `make backend-typecheck` at the root (runs `cd backend && uvx ty@0.0.84 check app`; version pinned by `TY_VERSION` in the root `Makefile`). Do not run `uvx ty` without a version: it fetches the newest release and skips the 7-day supply-chain floor. `ty` is not a dependency and reports known diagnostics; it is not in CI |
| New migration | `make migrate-new message="add orders"` = `uv run alembic revision --autogenerate -m "..."` |
| Apply / undo migration | `make migrate` / `make migrate-down` |
| Git hooks | `make pre-commit` (install), `make pre-commit-all` (run on all files). Both use `../.pre-commit-config.yaml` |

`.env.example` is for runs **outside** Docker only (`cp .env.example .env`). Docker Compose does not read it: the container gets its settings from `../docker-compose.yml` and the root `.env`.

## Stack

Python 3.12, FastAPI 0.133 (async), SQLAlchemy 2 (`Mapped[]`, `mapped_column`, asyncpg), Pydantic 2, Alembic, fastapi-filter, fastapi-pagination, Loguru, argon2, uv. Ruff (`ruff==0.13.3`) is the linter and the formatter; default line length 88, E501 ignored. There is no black.

## Layout

```
app/
├── main.py           # create_app(): exception handlers, middleware (SecurityHeaders → CORS → Busy → WideEvent → RequestBody → Compression), Sentry, /health
├── routers.py        # Registers every feature router
├── exceptions.py     # ErrorResponse {detail, error_code}, HTTPExceptionMixin
├── core/             # config.py (Settings), busy.py and garbage.py (see "Speed"), client_address.py, logging/, metrics/ (numbers for Prometheus, alerts), optional_model.py (partial_model)
├── middlewares/      # BusyMiddleware: 503 for what can wait. RequestBodyMiddleware: body size and time limits, valid Unicode. SecurityHeadersMiddleware. CompressionMiddleware: gzip for answers over 4 KB, only of endpoints with `Depends(may_be_compressed)`. Never add it where an answer holds a session, an invite code, an email or a hand in a running game (BREACH, see its docstring)
├── database/         # Base, engine/session, mixins (TimestampMixin), db/ (select_from_pydantic), server_role.py (the server is no superuser)
├── repositories/     # BaseRepository, SQLAlchemyRepository, QueryOptions, on-conflict clauses, exceptions
├── engine/           # The rules engine: typed calls, library loading, build. See "Rules engine"
├── services/         # BaseService (generic CRUD)
├── dependencies/     # get_engine (singleton), get_db_session, get_repository()
├── integrations/     # ExternalApiService: async httpx wrapper for third-party APIs (unused by default)
├── user/             # User model, /users/me routes, public profiles, cleanup_guests command
│   └── auth/         # Sessions, guests, register/login/logout, password reset, email verification, Google OAuth
├── modules/          # games/ (tables, games, moves), rooms/ (private rooms until the start; sweeper.py closes abandoned ones), play/ (the WebSocket), friends/ (friends, invitations to a room), chat/ (what the players of a game write), ratings/ (the rating of ranked games, the leaderboard), matchmaking/ (the queue for them), history/ (finished games), moderation/ (blocks, reports, the name filter). See "The socket", "Friends", "Chat", "Ratings", "Matchmaking", "History" and "Moderation"
└── migrations/       # Alembic env.py + versions/
tests/
├── conftest.py       # Guard hooks (no mocks, route coverage)
└── e2e/              # The only test folder: conftest.py (fixtures), helpers.py, test_<feature>.py
```

New cross-cutting HTTP middleware goes in `app/middlewares/`. Middleware tied to one feature stays in its package (for example `app/core/logging/middleware.py`).

## Architecture

**Router → Service → Repository**, strict.

- **Router:** HTTP only. No business logic. Gets the service with `Depends(get_<x>_service)`.
- **Service:** all business logic. Inherits `BaseService[T]` (`app/services/base_crud_service.py`).
- **Repository:** data access only. Inherits `SQLAlchemyRepository[T]` (`app/repositories/sql_repository.py`). A custom method that writes needs `@SQLAlchemyRepository.translate_commit_errors`, or a constraint violation is a 500.
- **Feature module:** `app/modules/<name>/` with `models.py`, `schemas.py`, `repository.py`, `service.py`, `filters.py`, `dependencies.py`, `routers.py`, `__init__.py`. The full code of each file: `../.claude/skills/project-standards/references/backend-entity.md`.
- **DI:** FastAPI `Depends()` with factory functions (`get_repository(RepoType)` in `app/dependencies/`). No DI container.
- **PATCH schemas:** `@partial_model` (`app/core/optional_model.py`). Fields can be left out but keep their type; `null` is accepted only for nullable fields (else 422).
- **`__init__.py`:** every package has one. Packages with a public API set `__all__`.

## Rules engine

`app/engine/` is the only code that calls the engine or looks inside a `State`. Everyone else imports from `app.engine`: `new_game`, `first_state` and `knows_rules` (for replays), `draw_entropy`, `apply_move`, `view`, `legal_moves`, `bot_move`, `check_health`. A call returns its result, `Refused` (the player broke a rule: tell them) or `EngineFault` (ours: store nothing, answer `server_error`; it is already logged). It does not raise.

- **Threads.** Call it directly from async code. Measured on 2026-12-27, `end_turn`, 4 KB state: the engine 33 us, the same call through `asyncio.to_thread` 236 us; a whole typed call with its JSON is 0.15 to 0.35 ms. Calls on the event loop run one after the other. Calls from other threads run at the same time and are safe. Measure again if a rule or a bot makes a call slower than 2 ms.
- **The library** is `<ENGINE_LIBRARY_DIR>/<rules version>/libengine.so`. The Docker image builds it from `../engine`. Everywhere else the variable is empty: the server and the test suites build it at start-up when a source changed (about 5 s, kept in `~/.cache/comarca-libengine` by content), with the tools of `tools/setup-machine` or else Docker. `--reload` does not watch `../engine`: restart the server after an engine change. Next to each library is its checksum, `libengine.so.sha256`. A library that does not match it is never loaded (`damage` in `build.py`), because half a file would stop the whole process: the fault is then `broken_library`. A repaired file works at once, with no restart.
- **A new rules version** gets its own folder next to the old ones, and running games keep theirs. The types in `contract.py` and `_OUTPUTS` in `client.py` are of version 1: keep a copy for each version.
- **Alerts.** Every fault of a game is an ERROR line with `alert="engine_fault"`, `fault`, `export`, `rules_version`, `traps` and `replace_process`. Sentry gets it too. What stays broken (a library, or a failing `/health`) alerts when it breaks and then once an hour (`REPEAT_ALERT_AFTER`), and `alert="engine_recovered"` says that it works again. The request line of a 503 from `/health` is only a WARNING.
- **`/health`** starts a throwaway game. `engine.status` is `ok`, `degraded` (200: 1000 traps in this process, restart it at a quiet moment) or `unavailable` (503: no game can be played, accounts still work). It speaks for the process that answers.
- **Proof** of threads, traps, memory and equal bytes: `make engine-prove` in the root, about a minute.

## The socket

`/ws` is in `app/modules/play/`. `../contracts/socket.md` says what it must do, and `messages.py` is generated from its schema.

| File | What it has |
|---|---|
| `routers.py`, `connection.py`, `limits.py` | One socket: origin check, what waits to be sent, how it ends, how much it may send. They know nothing of games |
| `handlers.py` | What each message does and who gets which answer. No SQL |
| `clients.py`, `audiences.py` | The signed-in sockets of this process; who follows which game, and what they get |
| `tables.py` | Watch a game, stop watching, react |
| `gallery.py`, `gallery_repository.py` | The spectators, who see a game late. See "Spectators" |
| `room_watch.py` | Watch a room. It listens to `modules/rooms/live.py`, sends the room after each change and when somebody comes or goes, and takes out who stays away |
| `moves.py` | Play a move for a person. `play` also takes the moves of timers and bots |
| `timers.py` | The search for games whose stored `deadline` passed, and what happens then: a time-out, the end of a grace, a bot's move, the end of an empty game |
| `schedule.py` | `Game.deadline`: when the server must act next. Every change of who is here, who plays or whose turn it is ends with `reschedule` |
| `presence.py` | Who plays each seat: people who come, go, leave or come back, and bots that take over |
| `bots.py` | What to ask the bots, in which order, and when |
| `processes.py` | Which server processes are alive, the seats of one that ended, and the times without any |
| `outages.py` | How each game gets such a time back: around every `games.locked` |
| `game_messages.py`, `news.py` | Write the messages for each viewer. The only place that calls `view` for a socket |
| `announcer.py` | The one way to tell viewers anything: `async with announcer.changing(game_id) as tell`, around `games.locked` |
| `postgres_announcer.py` | How the news reach every server process: a note in the transaction, and each process writes for its own viewers |
| `quick_games.py` | The repository behind `game_service()`: a move in one lock, one read and one write, without SQLAlchemy's session |
| `line.py`, `roll.py` | The connection that listens to the other processes; who has a socket in any of them |
| `protocol.py` | The WebSocket class of uvicorn (`UVICORN_WS`), with less memory for each person |
| `supervisor.py` | Runs `SERVER_PROCESSES` servers, replaces those that end, hang or stay deaf, and restarts all without a gap (SIGHUP) |
| `clocks.py` | Which clocks a position has, and how viewers see them |
| `service.py`, `repository.py`, `dependencies.py` | Sessions, what a user is in the middle of, and how to get a service: one database session per operation, never one per socket |
| `live.py` | The memory and the background tasks of this process, in `app.state.live` |

- **Several processes.** People of one table may be in different ones, so nothing about a game may live only in memory. Notes on one channel (`comarca_live`) tell the others: `game`, `room`, `roll`, `who`, `bye`. A process hears its own notes too, and tells its own viewers only then, so there is one order everywhere: that of the commits. A note has ids, `seq` and what everybody may know, never a card, a move or a code, and less than 8000 bytes. A process with viewers of a game reads the stored move once and plays it again on the state it knows (`_play_again`). Whatever it cannot follow (a gap, a broken line, an error) ends in `_look_again`: a new snapshot for all its viewers of that game.
- **Limits over all processes:** five sockets for each user, sockets and strangers for each address (all late by some milliseconds, so a sudden crowd can pass once for each process), the newest tab, who is connected, guests and rooms for each hour. For each process or socket only: messages and reactions for each socket (a socket is in one process), 1 MB that waits to be sent, and the database connections.
- **The event log** of a snapshot (`recent`) starts when somebody first watches the game in that process, as after a restart.
- **`QuickGameRepository`** has no session. A new method of `LockedGame` that asks the repository for something needs its own version there: otherwise it raises `GameNotLockedError`. New columns come by themselves.
- **The database connections of sockets** are their own pool (`play_engine`), so HTTP requests cannot take them.
- **What makes a game go on** is only in the database: `games.deadline` and the clocks and graces of its seats. Every process searches for passed deadlines (`DEADLINE_SEARCH_SECONDS`), decides again under the lock what is due, and moves the deadline in the same transaction. So a restart loses nothing and nothing happens twice. A game that starts with no deadline of its own is due at once: `LockedGame.start` needs nothing else.
- **A time without any process** (an outage, or a machine that froze) is given back to every deadline, once. `Processes._settle` stores it in `outages`: of several processes that start or wake together one does, and until then no game changes through any of them (`until_settled`). Then whoever locks a game first moves its deadlines, before anything else and in the same transaction, and `games.outage_id` says so (`outages.py`). So code inside `games.locked` never sees a game that did not get its time back, and needs no case for it. A process that was silent for `PROCESS_ENDED_SECONDS` is `is_overdue` and waits in the same way.
- **A process that starts** hears within milliseconds from the others that they live (`Roll.hears`). If nobody answers and somebody did not say goodbye (`has_left`), it waits 1.5 times `PROCESS_ALIVE_SECONDS` from the last sign of life, and so do the people who want to watch.
- **Left as it is, on purpose.** Each needs two or three rare things at once. A living process that said nothing for 7.5 s, exactly while another one starts that does not hear it, counts as ended: its people connect again. When all processes hang and wake again, who sat at the one that hung first loses that difference, some seconds. `app.modules.moderation deactivate` does not wait for an outage to be settled, as it is no server. An invitation that a tab knows only from HTTP stays there until the next news, if it ended while the line was broken.
- **Who is connected** is `game_seats.process_id`, not the sockets of this process.
- **Test time** with `table.pass_time`: it moves the stored deadlines. `quick_server` has bots that hardly pause and its own database.
- **Privacy.** `events` come only from the viewer's own `Delivery`, `view` only from their own `engine_view`. `make play-prove` plays 1,000 games and searches every byte that each viewer received (`tests/e2e/audit.py`). Run it after a change to what is sent. `uv run python -m tests.e2e.whole_games --murallas --games 100` does it for Murallas, whose hands have goods too, and compares the statistics of each whole game.
- `Connection.send` and `.close` never wait, so a slow browser delays nobody.
- uvicorn sends the pings. Its settings (`UVICORN_WS_*`) are in the `Dockerfile`, both Makefiles and `tests/e2e/stack.py`. `supervisor.py` starts the usual `uvicorn` command, so they count there too.
- Every socket logs one `socket_closed` line. Never log a message, a token or an invite code.
- On SIGTERM `live.py` says goodbye to the sockets before uvicorn cuts them.

## New entity checklist

1. `app/modules/<name>/` with the files above (code to copy: `../.claude/skills/project-standards/references/backend-entity.md`).
2. Register the router in `app/routers.py`.
3. Import the model module in `app/migrations/env.py` (explicit list). If you skip this, autogenerate does not see the table.
4. `make migrate` first (autogenerate fails if the database is not up to date), then `make migrate-new message="add <name>"` (database settings: `../.claude/skills/project-standards/references/backend-entity.md` step 11), then `make lint-all` (alembic output is not ruff-formatted), review the file, `make migrate`.
5. List endpoints: `note_filter: NoteFilter = FilterDepends(NoteFilter)` (from `fastapi_filter`) — not `Depends()`, which moves list fields such as `order_by` into the request body. Pagination: `Params = Depends()` (`page` default 1, `size` default 50, max 100).
6. Write `tests/e2e/test_<name>.py` (see Testing). Put a `create_<name>()` helper in `tests/e2e/helpers.py`.

## Changing a game

`async with games.locked(game_id) as locked:` is the only way (docstring of `app/modules/games/service.py`). It holds the lock on the `games` row from the first read to the commit, and an error undoes the whole block.

- A new kind of change is a new method of `LockedGame` (`locked_game.py`), or of `LockedRoom` (`app/modules/rooms/locked_room.py`) for a room. `games.locked_all(ids, LockedRoom)` changes several in one block. A write without the lock raises `GameNotLockedError` where it happens (`locking.py`). `version` goes up by itself.
- Between read and commit do only the engine call and SQL. One new database session per operation, never one per socket.
- `GameBusyError` (503): the lock took over `DB_LOCK_TIMEOUT_MS`, or Postgres ended a transaction that was idle for `DB_IDLE_IN_TRANSACTION_TIMEOUT_MS` or lasted `DB_TRANSACTION_TIMEOUT_MS`. Try again with the same `client_move_id`.
- One user, one running game: call `games.lock_users(ids)`, look for another game, and write, all in one transaction. Lock users before the game.
- Events are not stored. Announce them after the block, or with `NOTIFY` inside it.

- **Who may enter a room.** Every way in (code, invitation, rematch) ends in `LockedRoom.sit_down`, which refuses the people in `room_removals`. The host lets them in again with `DELETE /rooms/{id}/removed/{user}`. `POST /rooms/preview` tells names and avatars, and no ids, to somebody with the code.
- **Avatars.** A guest who sits down where somebody has the same avatar gets a free one (`free_guest_avatar`). Accounts keep theirs.
- **Limits.** Count a user first and the address only as a much higher second limit (`rooms/service.py`), so that nobody can lock out the people who share their network.
- **Rematch.** `RoomService.rematch` makes one new room under the lock of the ended game, whose `rematch_room_id` points to it. Whoever asks later enters that room. If it closed before its start, the next to ask makes another one.

- **Public rooms.** The host puts a waiting room in the list with `PUT /rooms/{id}/public` (`Game.is_public`), and that also allows spectators. `GET /rooms/public` gives the code of each room, so joining and watching go through the same doors as an invitation. `RoomRepository.public_rooms` decides who finds what: never one's own room, one that a host took them out of, or one with somebody in a block with them. A rematch starts out of the list.

## Spectators

`app/modules/play/gallery.py`, for private games whose host allows it (`Game.spectators_allowed`). WS-HIDE-3 says what they may see, `SPECTATOR_DELAY_SECONDS` how late.

- **Two worlds.** `Audiences` has only seats, and tells them at once. The gallery has only spectators, and reads what is older than `spectating.lag()` from the database. The age counts from the moment when the players were told: their server stores it right after (`PostgresAnnouncer.store_told`), and until then the entry has a time in the future (`NOT_TOLD_YET`). So a server that stands still never makes a spectator the first. Never give a spectator anything that did not come through `GalleryRepository`.
- **The trail.** With `spectators_allowed`, the transaction that announces a change also writes the same public news to `game_trail` (`PostgresAnnouncer._note`). News without a transaction, such as a reaction, needs `PlayRepository.leave_in_trail`. A new kind of news for everybody comes by itself. The gallery plays the stored moves again for the views.
- **Who may watch** is `may_spectate` together with a row in `game_spectators`, which `POST /rooms/watch` writes for somebody with the code. The gallery asks again four times a second, so watching ends by itself when the host turns it off or takes a person out (`room_removals`). The socket then gets `not_found` about `watch`: the contract has no better word.
- **Nobody without a seat in play may notice the end** before the spectators see it: neither who left, nor somebody with the code, nor a friend who sees "in a game". `hides_its_end_from` decides it, and every answer to them stays as it was. A new endpoint about a room or a game goes in `Ending.answers` (`test_spectators.py`), which compares them all.
- **HTTP must not be faster than the socket.** While `is_still_shown(game)`, the end is no news for people without a seat: they get the answers of a running game. Who left a game for good is such a person: `GET /games` and `GET /games/{id}` do not show it while it runs, and then not before `end_is_public`.
- **A look reads only what is new.** It runs four times a second in each process, so it may not read the past of a game, or other games. That is why `game_trail` has its key by game and no index on the id alone: with one, Postgres went through the entries of every game that was played, 99 million rows for one look. `test_a_look_reads_only_what_is_new` counts them. A look that takes long is followed by a pause as long.
- **They never slow a move.** Nothing in the gallery locks a game or uses `play_engine`, and `game_spectators` and `game_trail` have no foreign key to `games`, because checking one takes a lock on it. At most `MAX_SPECTATORS` people for each game, over all processes.
- `RoomService.sweep` deletes the trail and the spectators two hours after the end.
- In tests the delay is 1 s. `table.watch_late` adds a spectator, and `audit.py` checks each of their bytes and how late it came.

## Friends

`app/modules/friends/`, for registered accounts only (`require_registered_user`).

- **May A contact B?** Only `FriendRepository.may_contact` decides. Every new way to reach a person must ask it: it says no if one of them blocked the other. A friend request is the exception, see "Moderation".
- A pair of people is one row of `friendships`, whoever asked. Lock both with `games.lock_users` before you read it to change it.
- People find each other by friend code, or by user id if they have a seat in the same room or game. There is no search of everybody.
- The limits and waiting times are constants at the top of `service.py`.
- A `room_invitations` row stores only the answer. Whether it works now is a query on the room and the friendship (`InvitationRepository.open_ones`), so a room that fills up, starts or closes has nothing to clean. While a room is full its invitations are hidden, and they come back if a seat is free again within the hour.
- An invitation shows neither the code nor the id of the room: with the code one can watch the game.
- `presence` is `offline` without an open socket in any server process (`Roll.online`).
- **News** (WS-NEWS in `contracts/socket.md`): a change calls `notify` with a note from `news.py` in its transaction. The note has only ids and goes over the line of `modules/play/line.py`. In each process `live.py` reads what the HTTP answer would show that person, and sends it to their sockets that were there when it changed (`at` in the note): who came later has it from HTTP. It listens to `modules/rooms/live.py` too, so a room that changes, fills up or closes updates its invitations with no code in `rooms`.

## Chat

`app/modules/chat/`: `GET` and `POST /games/{game_id}/chat`, WS-TALK-2. Its `__init__.py` imports nothing, because `moderation` and `rooms` use its table.

- **One chat for a room and its game:** both have one id, so what was said in the waiting room is still there in the game. A message names its author and not a seat, because in a room people change places and go.
- **Who:** people with a seat in the room or the game, who did not leave it for good. Also after the end of the game. Everybody else, spectators too, gets the 404 of a missing game, and so does everybody once a room is closed. `LockedRoom.forget` deletes its messages.
- **The way of a message:** the transaction that stores it also sends `chat_note` (`play/chat.py`), and every process brings it to the sockets of the readers that follow the room, or the game from a seat. That note is the one that is not for everybody: it has the text and who may read it, so that no process has to ask the database. It goes neither to spectators nor into `game_trail`. A browser that was away asks HTTP again.
- **What moderates it:** offensive words of `names.txt` become `***`, word by word (`_mask`), at most 5 messages in 10 s for each person, over all processes. Who blocked the author gets nothing from them, and nobody tells the author. A report shows the operator what the person wrote in that game.
- It locks no game (`chat_messages.game_id` is no foreign key), so talk never slows a move. Never log the text.
- Messages stay until the account of their author is deleted.

## Ratings

`app/modules/ratings/`: `elo.py` has the formula and why it is this one. The rest only reads.

- **Exactly once.** `LockedGame.append_move` changes the ratings in the transaction that ends a ranked game. So no job can miss a game or repeat it, and a new way to end a game needs nothing.
- The strength of each player is `game_seats.starting_rating`, that of the start. The change is added to the rating of now, because who left may have finished another game since.
- A seat whose `outcome` is not `finished` (the person left, or a bot had the seat at the end) loses to everybody. Guests, deleted accounts, private games and stopped games change nothing.
- `Game.rating_changes` is loaded only on a finished ranked game that is locked. `game_over` and the snapshot take `ratings` from it.
- `GET /ratings/{user_id}` and `GET /ratings/{user_id}/changes?game_id=`. Without a ranked game the rating is null.
- `GET /ratings` is the leaderboard and `GET /ratings/{user_id}/place` one person's line of it. It has who finished `LEADERBOARD_MIN_GAMES` ranked games. Equal ratings share a place. A deleted or deactivated account is not on it.
- A win is counted from the seats (place 1 and outcome `finished`), not stored: who left did not win, even if the bot did.

## Matchmaking

`app/modules/matchmaking/`. `POST /queue` and `DELETE /queue`, for accounts only. Everything else comes over the socket.

- **One place for each person:** the queue (`queue_entries`), a waiting room or a running game. Entering a room, by any way, takes them out of the queue (`RoomService._leave_all`), and joining the queue takes them out of the room (`out_of_every_room`). Both hold the user (`lock_users`) first. A new way to seat a person must do the same.
- **Every process forms groups** (`Matchmaker`, once a second and after each change). `_start` locks the users and takes them out of the queue in the transaction that starts the game, so a second process finds them gone.
- **Who is here:** each round stores who has a socket in this process. Only people seen in the last 5 s get a game. Who is away keeps the place for 60 s.
- **Who plays with whom:** `groups.py`, with its numbers at the top. A group must be within the gap that each member accepts. Four play if they can, and three once one of them has waited 30 s.
- **`queue` messages** are not announced between processes: each compares the table with what its sockets know (`Client.waits`). So a change arrives within a second, and none gets lost.
- `rooms` and `play` import `matchmaking/models.py` and `waiting.py`, so the package's `__init__.py` imports nothing.

- **Blocked people** (`groups.py`): a group without the pair comes first. Only when there is none, and both of them have waited 60 s, do they play together.
- **Who abandons ranked games** waits (`abandonment.py`). A game counts when the person left it, or when a bot had the seat at the end (`game_seats.abandoned_at`, set by `LockedGame`). Who takes the seat again in time does not count. Of the last 7 days the first one is free. The second costs 5 minutes from then on, and the next ones 30 minutes, 2 hours, 8 hours and 24 hours. `POST /queue` then answers 429 `ranked_wait`, with `detail.wait_seconds` and `Retry-After`. Private games are always open.

## Moderation

`app/modules/moderation/`. Its `__init__.py` imports nothing, because `app.user`, `friends` and `matchmaking` import parts of it.

- **Blocks:** `GET /blocks`, `PUT` and `DELETE /blocks/{user_id}`, for accounts. A block ends the friendship and the invitations.
- **The blocked person must not notice.** Their friend request looks sent and nobody sees it (`FriendRepository.requests_of`). Never answer them with an error that only a block causes. Who blocked gets 409 `person_blocked` when they ask that person.
- **A private room, also of a third person, ignores blocks.** Refusing one of the two would tell them, and would let people keep others out of rooms that are not theirs. `POST /rooms/preview` shows who is inside before one enters, and the host can take people out.
- **Reports:** `POST /reports` for everybody with a seat in a game that started, guests too. One for each person and game, 10 a day. The report keeps the name of that moment, the seat and the game id.
- **What was written:** `show` also prints the chat lines of the reported person in that game. They are gone if the account was deleted.
- **Operators** use `python -m app.modules.moderation list`, `show <id>` and `settle <id> upheld|dismissed --note "..."`. It stores the decision and does nothing to the account. There is no page and no endpoint for it.
- **Names:** `refusal_of` in `name_filter.py`, asked by `app/user/profile.py` for every way to set a name. The words are in `names.txt`, whose head explains the format. It is read at the start, and a broken line stops the server there. Names that people already have stay. When you add a word, add names that contain it to `REAL_NAMES` in `tests/e2e/test_names.py`.

## History

`app/modules/history/` only reads finished games. `GET /users/{user_id}/games` is the match history of a person.

- **Who may see a finished game** is decided only in `visible_to` (`repository.py`): everybody a ranked one, because it made a public rating; a private one only the people who had a seat in it. Others get the 404 of a game that does not exist, and no count includes it. Every new way to look at a past game must ask it.
- A game that was stopped has no result, so it is in no history, and has no statistics and no replay (409 `game_not_finished`).
- **Statistics:** `GET /games/{game_id}/statistics` (`statistics.py`) counts only public events and public views, so they are the same for everybody and name no stolen card. Nothing is stored in the database: they come from the replay. The processes of one supervisor share them (`shared.py`): the first one counts, the others wait for its file in `SHARED_FOLDER`. Only `Statistics` may go there, never a replay, which has every hand. The log line `game_played_again` says when a game was really played again.
- **Replay:** `GET /games/{game_id}/replay?from_seq=&limit=` (`replay.py`) plays the stored moves again. A step is what the socket told this reader: the `view` and `events` of their own seat, or those of a spectator for everybody else and for who left. Never another hand, the deck or entropy, also after the end (O-VIEW-7).
- **Exact or not at all.** The last state must have the bytes of the stored one. If it has not (alert `replay_differs`), or there is no library for the rules version, the answer is 409 `replay_not_available`. So keep the libraries of old rules versions in the image, or old games lose their replay.
- **It must not hold up moves.** Replays work in a thread, one at a time in each process, and hold no database connection meanwhile. What hurts is the processor and not the interpreter: beside a half-busy event loop one replay changed nothing (48, 51 and 49 ms without one, with one and with breaks), but four processes that each played the same game at its end made moves of all games 135 to 322 ms (95th percentile, 200 games, 2026-12-29). The last 8 stay in memory (about 2 MB each). Measured on 2026-12-27 on a busy machine, one process: a move took 11 to 19 ms (median) with nobody reading, 24 ms with one person who read replays without a pause, and 30 ms with four (95th percentile 54 ms). The same work on the event loop, with a break after each step, made it 36 to 44 ms. The first page of a game takes about 0.5 s and each next one of 100 steps 0.1 s, 320 to 380 KB, which gzip makes about 7 KB.

## Filters

A filter class extends `ModelFilter` (`app/core/filters.py`), which rejects an `order_by` name that is not a column. Declare `order_by` (default `["created_at"]`, `-field` = descending) and, when needed, `<field>__ilike` and `search` (case-insensitive over `search_model_fields`). Code: `../.claude/skills/project-standards/references/filters-pagination.md`.

For any other filter, declare `<field>__<op>` with op in `neq, gt, gte, lt, lte, in, not_in, isnull, not, like, ilike`. There is **no `__eq`**: equality uses the bare field name. Send `%` yourself for `like`/`ilike`.

## Auth

- Feature routes: `Depends(require_current_user_id)` from `app.user.auth`. Import from the package, not from `app.user.auth.permissions`.
- Inside `app/user/`: `AuthenticatedUser.current_user_id` / `.get_current_user`.
- Sessions are DB rows; the client sends `Authorization: Bearer <token>`. The database has only the fingerprint (SHA-256) of a session, reset or verification token: `app/user/auth/tokens.py`. `sweeper.py` deletes what expired or was used, in every process (`LOGIN_SWEEP_SECONDS`). Passwords: argon2, 8 to 128 characters (`NewPassword` in `app/user/schemas.py`). Only `app/user/passwords.py` hashes: in threads, two at once in each process, and 503 `too_many_sign_ins` when 20 wait. Give the database connection back before (`UserRepository.release`). Limits on logins and registrations: `CountedAttemptRepository.count`, over all processes and never by an email alone, or a stranger could keep its owner out. Emails are stored lowercase. `User.is_active=False` blocks login and every request.
- **Guests:** `POST /auth/guest` creates a user without email or password (`User.is_guest`) and a session of `GUEST_SESSION_DAYS`. `require_current_user_id` lets guests in. Where they are not allowed (ranked play), use `require_registered_user`: a guest gets 403. `POST /auth/guest/register` turns a guest into an account with the same id. `python -m app.user.cleanup_guests` deletes old guests that no other table (or user) refers to.
- **A session is not enough** to change the email or password or to delete the account: somebody could have stolen it. `AuthService._confirm` wants the password again, or, for an account without one, a sign-in with the provider in the last 10 minutes (403 `confirmation_required`). A guest has only the session. A new email or password ends the other sessions, in the same transaction. Take the lock of the user first (`UserRepository.lock`), then change tokens and sessions.
- **Client address:** `get_client_address(request)` from `app.core.client_address`, for the limits and the logs. Never read `X-Forwarded-For` yourself: uvicorn applies it, only from `FORWARDED_ALLOW_IPS`.
- **Who has an account:** login and password reset do not tell. Login gives one error after the same work; a reset request always takes `PASSWORD_RESET_REPLY_SECONDS`. Register, guest register and an email change (`PUT /users/me/email`) do tell (400 `duplicate_item`), on purpose: hiding it would mean that nobody plays before they open an email, and a server may send none.
- **Google sign-in** (`openid.py`: the provider and the checks of its ID token; `oauth_service.py`: who gets which account, in its docstring). `POST /auth/oauth/{provider}/start` is a form post from our own pages. It stores an `oauth_attempt` (hash of the state, nonce, PKCE verifier, guest, way back), sets a cookie for this browser and redirects to the provider. The callback takes the attempt once, within 10 minutes, only with that cookie. `GET /auth/oauth/providers` lists the providers with credentials.
  - An account whose email is not verified is never opened, linked or changed by a provider (`email_has_account`).
  - The callback ends in `{FRONTEND_URL}/oauth/callback#session=<token>&ticket=<ticket>&redirect=<path>` (after `#`, so that it is in no log) or `{FRONTEND_URL}/oauth/error?error=<code>`: an `error_code`, what the provider said (`access_denied`), `missing_code` or `unsupported_provider`.
  - The ticket is a random value of the page that started, which accepts only its own, once (`frontend/src/features/auth/oauth.ts`). Without it, a link with a stranger's session would sign the player in to that account.
  - Google's addresses are constants. `GOOGLE_TEST_SERVER` replaces them all, only with `ENVIRONMENT=test` and on 127.0.0.1.

## Emails

`app/modules/mail/`. Off without `SMTP_HOST` (`settings.sends_emails`, and `GET /auth/emails` for the pages); a request for a link is then 503 `emails_off`.

- **To send one**, call `Outbox.send_link` or, for news of a change, `Outbox.tell` in the transaction of the change. It stores a row in `outgoing_email` and nothing else, so no request waits for a mail server. A new kind is a value of `EmailKind`, a text in `texts.py`, and a case in `sender.py` if it has a token or may become useless.
- **The row has no text and no link.** The token is made in the moment of sending, so the database never has one that works. An older link works until the new one goes out.
- **Sending** (`sender.py`): every process looks, one at a time sends. The row says `handed_over` before the mail server gets the text, so after a crash or a lost answer it is not sent twice. Everything before that is tried again (`_PAUSES` in `repository.py`), for a day. `smtp.py` blocks and runs in a thread, with no database connection held.
- **Limits** (`AuthService._count_link`): per email address, per client address and per user. They count before anybody looks for an account. An address at its limit always has a link that works or can ask for one, so a stranger cannot keep the owner out. Keep `EMAIL_LIMIT_WINDOW` no longer than `PASSWORD_RESET_LIFETIME`.
- **A link needs a button on its page.** Mail programs open links by themselves, and a confirmed address lets Google open the account: who confirms a stranger's account by accident would share it with them.
- Never log a `MailError` with its traceback: its cause has what the mail server said. Its own text has no password.
- **To look at emails:** `uv run python -m tests.e2e.mail_server --folder /tmp/mail --port 2525`, with the settings in `.env.example`. To try a real server: `uv run python -m app.modules.mail test you@example.com`.

## Error contract

Every error body is `{"detail": ..., "error_code": "..."}` (`app/exceptions.py` → `ErrorResponse`). There is no `fields` or `code` key.

| Case | Status | `error_code` |
|---|---|---|
| Request validation (incl. NUL in text) | 422 | `validation_error` (`detail` = FastAPI's list of `{loc, msg, type}` issues, or a string; never the rejected input) |
| Text in a JSON body that is not valid Unicode | 422 | `validation_error` (issue type `string_unicode`) |
| Body over 64 KiB (`MAX_REQUEST_BODY_BYTES`) | 413 | `request_too_large` |
| No `Authorization` header / non-Bearer scheme | 403 | `http_error` (`Not authenticated` / `Invalid authentication credentials`) |
| Unknown or revoked session | 401 | `invalid_session` |
| Expired session | 401 | `session_expired` |
| Inactive user | 401 | `inactive_user` |
| Login: unknown or inactive user, wrong password | 401 | `authentication_error`, the same for all |
| Enter a room or the queue while playing | 409 | `already_playing` |
| Leave a game that is not running | 409 | `game_not_running` |
| Statistics or replay of the reader's own game that has not finished, or was stopped | 409 | `game_not_finished` |
| Statistics or replay that this server cannot make exactly | 409 | `replay_not_available` |
| Guest on a route for accounts, or a guest that sets an email | 403 | `registration_required` |
| Guest register by an account | 409 | `already_registered` |
| Google sign-in refused (sent to the browser as `/oauth/error?error=`) | — | `sign_in_expired`, `provider_error`, `provider_email_unverified`, `email_has_account`, `provider_has_account`, `inactive_user` |
| Too many guests from one address | 429 | `guest_limit_reached` |
| Too many emails with a link, to one address, of a user or from a client address | 429 | `email_limit_reached` |
| A link by email from a server without a mail server | 503 | `emails_off` |
| Too many chat messages in a few seconds | 429 | `chat_limit_reached` |
| Too many new rooms or wrong codes, of a user or from an address | 429 | `room_limit_reached` / `too_many_wrong_codes` |
| Joining the queue after abandoning ranked games | 429 | `ranked_wait` (`detail` = `{message, wait_seconds}`) |
| A name that is offensive, or looks like the staff or a bot | 422 | `validation_error` (issue type `display_name_not_allowed` / `display_name_reserved`) |
| A chat message that is empty, too long, or has control characters | 422 | `validation_error` (issue type `chat_text_length` / `chat_text_characters`) |
| Entering a room again after its host took the user out | 403 | `removed_from_room` |
| Watch a room without permission / one that is full of spectators | 403 / 409 | `spectators_not_allowed` / `too_many_spectators` |
| Allow spectators after the start | 409 | `spectators_too_late` |
| Not found (missing, or owned by another user) | 404 | `not_found` |
| Unique / foreign-key violation (still in use, or refers to a missing row) | 400 | `duplicate_item` / `referenced_item` |
| Router 404/405, plain `HTTPException` | — | `http_error` |
| Unhandled exception | 500 | `internal_server_error` |

- Services and repositories raise domain exceptions (subclass `HTTPExceptionMixin` with `status_code`, `detail`, `error_code`). Keep the cause: `raise X(...) from err`. Never `from None`.
- Routers do not catch exceptions (exception: the redirect-based OAuth callback).
- External I/O: catch protocol errors and wrap them in a domain exception with `from err` (example: `ExternalApiService` in `app/integrations/http_client.py`).

## Logging

`WideEventMiddleware` (`app/core/logging/middleware.py`) creates the `request_id` and writes one structured "wide event" per request. In code, add context with `log_action()`, `log_entity()`, `log_entities()`, `log_custom()` from `app.core.logging`; the auth dependency calls `log_user()`. For plain log lines use `from loguru import logger`. Values of sensitive keys (names that contain `password`, `token`, `secret`, `api_key`, `authorization`, `cookie`, ...) and the `code` and `session` query params are replaced with `[REDACTED]` (lists: `SENSITIVE_KEYS` and `SENSITIVE_QUERY_PARAMS` in `app/core/logging/sanitizer.py`). Database errors lose their `DETAIL`, which quotes rows (`remove_error_detail` in `app/database/base.py`).

## Metrics and alerts

`app/core/metrics/`: `meters.py` has every metric and the one-line hooks, `pool.py` counts who waits for a database connection, `watch.py` reads the database numbers and logs the alerts, `server.py` answers `GET /metrics`.

- **Players cannot reach them.** They are on a port of their own and never on the API port, so no proxy rule can leak them. `METRICS_PORT` is `0` by default: nothing listens. There is no password, so never publish that port to the internet. Outside Docker it is open on `METRICS_HOST` (`127.0.0.1`) only. How an operator turns it on: [../README.md](../README.md#metrics-and-alerts).
- **Several processes.** Each has its own port: `METRICS_PORT` and the next ones, by its place in the supervisor. Each is one Prometheus target, so the `instance` label names the process. The HELP text of each metric says how to add them up: `sum()` for what a process counted itself, `max()` for what it read from the database (`comarca_games_*`, `comarca_queue_people`), which is the same in all of them.
- **The time of a move** starts when its message arrives. `comarca_move_committed_seconds` ends after the commit. `comarca_move_delivered_seconds` ends when the update was handed to the socket of the last viewer in one process: `viewers="same_process"` is the one that received the move, `other_process` each other one with viewers. The network to the browser is not in it. Moves of bots and timers are not measured. Between processes it uses the clock of the machine.
- **A new metric:** no names, emails, ids or cards, and labels with few fixed values. Give a counter its zero before the first event if an alert uses `increase()`, or the first event is not seen.
- **Alerts for Prometheus** are in `app/core/metrics/alerts.rules.yml`. Check a change: `docker run --rm --entrypoint promtool -v "$PWD/app/core/metrics:/r:ro" prom/prometheus check rules /r/alerts.rules.yml`.
- **Alerts in the log** need no Prometheus and no port. Each is an ERROR line with a fixed `alert` field:

| `alert` | A person must look because |
|---|---|
| `engine_fault` | The rules engine trapped or cannot run (see "Rules engine") |
| `game_stuck` | A game cannot go on. Its id is in the line |
| `late_deadlines` | Deadlines passed over 10 s ago, three checks in a row |
| `database_not_answering` | Three checks in a row had no answer |
| `database_pool_exhausted` | Operations gave up waiting for a connection |
| `socket_message_failed` | A message of a player failed, such as a move that could not be stored |
| `mail_server_refuses` | At the start, the mail server did not let us in: nobody gets emails |
| `email_given_up` | An email could not be sent for a day |
| `server_process_replaced` | A server process ended or hung |
| `server_busy` | It refuses what is new, because it has more to do than it can |
| `bot_refused` | A bot chose a move that the rules forbid |

`late_deadlines`, `database_not_answering` and `database_pool_exhausted` are checked every `METRICS_CHECK_SECONDS`, by each process for itself. They repeat once an hour while they last, and an INFO line `<name>_ended` says that it is over.

## Speed

`python -m tests.load --help` plays hundreds of games on the real `docker-compose.yml`. Run it alone on the machine after a change to the socket, the database access or the settings. What it found, on 2026-12-28:

- **The garbage collector** (`app/core/garbage.py`) stopped each process for up to 0.7 s every ten seconds. It takes 2.4 us for each object that lives, so keep what stays in memory as text and not as nested dicts (`Audiences._recent`). `comarca_garbage_pause_seconds` shows the pauses.
- **Threads:** shorter turns (`sys.setswitchinterval`) made a small test nine times quicker and 200 games not at all, so Python's usual 5 ms stay.
- **Memory of a socket** is mostly its compressor: `play/protocol.py` halves it and frees it when the socket ends. `UVICORN_WS` names that class, wherever uvicorn is started.
- **A database connection** takes about 9 MB of Postgres. `DB_CONNECTIONS` and the memory of `db` in `docker-compose.yml` go together.
- **A full machine is a slower one:** the same work took 20% more processor time, so a little growth becomes a lot. The load test measures 30 minutes for that reason.
- **The next limit** is not the processor: Postgres commits transactions that `NOTIFY` one after another, about 230 a second on this disk. 200 games make about 100.
- **uvloop and httptools** are only in `pyproject.toml`: uvicorn takes them when they are there.
- **Sentry** wraps every request, message and query as soon as it is set up, so without `SENTRY_DSN` it is not. With one, expect 10 to 15% more processor time.
- **A move costs about 1.5 ms of engine and JSON** of the 25 to 30 ms that a server spends for each move with all else (pages, database, sockets). Look at the rest first.
- **Too much to do** (`app/core/busy.py`): `BusyMiddleware` refuses the endpoints in `_CAN_WAIT`, and the matchmaker starts no games. Add a new endpoint there if it starts something or costs much, never if somebody in a game or room needs it. `live.door` lets who comes back take at most half of the play connections.

## Testing (end-to-end only)

No unit tests, no mocks, no patches, no `dependency_overrides`, no TestClient/ASGI transport, no sqlite. The suite starts Postgres (testcontainers), runs `alembic upgrade head` and `alembic check`, starts the real `uvicorn` and sends HTTP.

- Put tests in `tests/e2e/test_<feature>.py`. Read the docstring of `tests/e2e/conftest.py` first; `tests/e2e/test_users.py` is a short example.
- Fixtures: `api`, `auth_client`, `register_user`, `new_guest` (a user without the slow password hash), `open_socket`, `make_client`, `quick_server`, `server_log`, `db` (raw SQL only for state the API cannot create).
- Guards fail the run for a mock, a test outside `tests/e2e/`, an app import in tests, a route with no successful (<400) request, a route with no response model, or a model change with no migration.

Full guide: `../.claude/skills/project-standards/references/e2e-testing.md`.
