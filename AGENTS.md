# AGENTS.md — start here

Catan is an online medieval board game in Spanish: a FastAPI backend, a React 19 frontend (TanStack Start) and PostgreSQL 18.7, run together with Docker Compose. Session auth (register, login, OAuth with Google) is included. There is no example feature to copy: the recipes in the project-standards skill carry the code patterns. Needs Docker (Compose v2), [uv](https://docs.astral.sh/uv/) and [bun](https://bun.sh/).

## Rule 0: read the standards first

**Before writing or changing code, read `.claude/skills/project-standards/SKILL.md` and follow it.** The path is relative to the project root (the folder of this file). Its `references/` folder has the full recipes.

Then read the `AGENTS.md` of the part you change:

- [backend/AGENTS.md](backend/AGENTS.md) — FastAPI, SQLAlchemy, Alembic, uv
- [frontend/AGENTS.md](frontend/AGENTS.md) — React 19, TanStack Start/Router/Query, Tailwind v4, shadcn/ui, bun

## Definition of Done

A change is done when the checklist in `.claude/skills/project-standards/SKILL.md` section 5 is true. In short: `make check` and `make test` pass, new behaviour has e2e tests, a model change has a reviewed migration, and the docs match the code.

## Tests and checks

Every test drives the real system. The backend suite sends HTTP to a live `uvicorn` on a real Postgres (testcontainers), after `alembic upgrade head` and `alembic check`. The frontend suite runs Playwright against the production build of the frontend, the real backend and Postgres. Guards fail the run on a mock, a test outside the e2e folders, a backend route with no successful request, a page or API endpoint that no spec uses, or a model change with no migration. How to write tests: `.claude/skills/project-standards/references/e2e-testing.md`.

| Command (project root) | What it runs |
|---|---|
| `make check` | Every static check, no file changes: ruff, oxlint, prettier, `tsc`, build |
| `make test` | Both suites: backend, then full stack |
| `make test-backend` | Backend suite (`cd backend && uv run pytest`). Needs Docker |
| `make test-e2e` | Full-stack suite (`cd frontend && bun run test:e2e`). Needs Docker, uv, bun, Chromium (`cd frontend && bunx playwright install --with-deps chromium`) |
| `make ci` | `make check` + `make test` |
| `tools/check-images` | Builds the Docker images from a clean copy of `HEAD` and plays a game on them. Not in CI: run it by hand once a day and before each milestone (`--cold` builds without the cache). Needs Docker and the tools of `tools/setup-machine` |
| `tools/check-restore` | Loses a running game on a copy of its own and gets it back with `tools/backup`. It takes about 4 minutes. Not in CI: run it after a change to the tables, the clocks or Postgres. Same needs |
| `tools/whole-game` | People in real browsers play one game to the win, of the base game or of an expansion (`--expansion murallas`, `--expansion caravanas:lanterns:chronicles`), with bad lines or server restarts if you ask. 10 to 25 minutes. Not in CI: run it after a change to the game screen, the socket or the clocks. Run it without `tools/slot`: it takes its own turns |
| `make format`, `make lint-fix` | Fix formatting and lint (both apps) |

## Ports and env

- **Dev stack ports** are `BACKEND_PORT`, `FRONTEND_PORT` and `DB_PORT` in the root `.env` (defaults 9095, 3000, 5432). `FRONTEND_URL`, `VITE_API_BASE_URL` and `GOOGLE_REDIRECT_URI` follow them unless you set them. After a change run `docker compose up -d --build`, because the frontend bakes `VITE_API_BASE_URL` in at build time.
- **App name.** `APP_NAME` in the root `.env` (default `Catan`) is the only place for the name players see. Compose passes it to the backend (API title, `service` in logs) and to the frontend build as `VITE_APP_NAME` (page title, screens). In code read `settings.APP_NAME` or `getConfig().appName`; never write the name in a page. After a change run `docker compose up -d --build`. Package, folder and database names do not follow it.
- **Host commands** (`make migrate*`, `make db-reset`, `make backend-dev`) read `DB_URL` from `backend/.env`, or else the `config.py` default `postgresql://app:app@localhost:5432/app`. With a new `DB_PORT` or `POSTGRES_*`, run `cp backend/.env.example backend/.env` and edit its `DB_URL`.
- **Test ports.** Both suites pick free ports, and each run has its own container and build folder, so they do not clash with the dev stack or another run. You do not need to set any test port.

All variables: [README.md](README.md#environment).

## First run (Docker)

```bash
docker compose up -d --build --wait  # every setting has a default; `make start` = `docker compose up -d` (no rebuild)
```

The backend container runs `alembic upgrade head` before it starts. Frontend: http://localhost:3000. API: http://localhost:9095 (no `/api` prefix; `GET /` is 404, so check `/health` or `/docs`).

Stop: `docker compose down`. Reset the database: `make db-reset`. It deletes the data, runs the migrations from the host, and leaves only `db` running, so then run `docker compose up -d`.

Hot reload outside Docker, and the git hooks: [README.md](README.md) sections 3 and 4.

## Files that are not obvious

| Path | What it is |
|---|---|
| `.env.example` | Template for the root `.env`. Docker Compose reads only the root `.env`, never `backend/.env` |
| `backend/app/migrations/env.py` | Imports every model module. A model that is not imported here gets no autogenerated migration |
| `docker-compose.coolify.yml` | The game on Coolify, with the database outside. A setting added to `docker-compose.yml` may belong here too: `docs/DEPLOY.md` |
| `.pre-commit-config.yaml` | The one git-hook config for the whole project (`make pre-commit-install`) |
| `.github/workflows/ci.yml` | The only CI workflow. A pull request and a push to `main` run `lint`, `checks` when the rules or the art changed, and the tests that `tools/select-tests` chooses. The whole suite runs every night and by hand. It uses only GitHub's machines: never add a self-hosted runner |
| `tools/select-tests` | Which tests a change needs: `AREAS` maps files to specs and backend tests. A new spec, test file or feature folder needs an entry there, or `--check` fails |
| `engine/` | The rules in Blood. `engine/verify.sh` tests it, builds the server library and the browser module, and proves they agree |
| `assets/packsound` | The sounds of the game, made by a program: `assets/sound/README.md` |
| `tools/land` | For maintainers: rebases, runs the checks for what changed and pushes to `main`. Everybody else opens a pull request (`CONTRIBUTING.md`). Landings that wait go together (`tools/landing.py`). After a change to it run `tools/test-land` |
| `tools/backup` | Backs up and restores the database of the running game. Needs only Docker and a shell |
| `backend/app/modules/mail/` | The emails, the outbox and the mail server. `python -m app.modules.mail test ADDRESS` tries it |
| `tools/mac`, `docs/MAC.md` | **On a Mac, run every check through `tools/mac`**: a Linux machine with the pinned tools, for all worktrees |
| `docs/RUNBOOK.md` | For operators: start, update, back up, restore, repair |
| `docs/ARCHITECTURE.md` | The parts, the five exports of the engine and the way of a move |
| `Makefile`, `backend/Makefile` | All dev commands. Run `make help` |
