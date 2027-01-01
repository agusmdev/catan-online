# Catan

An online medieval board game in Spanish, for private games with friends and ranked matches. FastAPI backend + React 19 frontend (TanStack Start) + PostgreSQL 18.7, run with Docker Compose.

![The game table](docs/images/table.webp)

> **Unofficial.** This is a non-commercial fan project. It is not affiliated with, endorsed by or sponsored by CATAN GmbH, Catan Studio, Asmodee or Devir. CATAN is a trademark of CATAN GmbH. The code, the art and the wording of the rules are our own. If you run a copy for others, set another name with `APP_NAME`.

| Part | Stack | Docs |
|---|---|---|
| `backend/` | Python 3.12, FastAPI, SQLAlchemy 2 (async), Alembic, Pydantic 2, uv | [backend/AGENTS.md](backend/AGENTS.md) |
| `frontend/` | React 19, TanStack Start/Router/Query, Tailwind v4, shadcn/ui, bun | [frontend/AGENTS.md](frontend/AGENTS.md) |
| `db` | PostgreSQL 18.7 (`postgres:18.7-alpine`) | `docker-compose.yml` |

Included: live games over a WebSocket, session auth (new accounts with Google, login, logout, password reset, email verification, Google OAuth), guests who play with one click and can register later with the same games, private rooms where friends meet by link or code, choose seats, colours and settings, and start the game, games of 5 and 6 on a larger island with paired turns, the expansion Mareas with ships, islands and fog for 3 to 6 people in seven scenarios (rules: [contracts/mareas.md](contracts/mareas.md)), the expansion Murallas y Estandartes about growing cities and holding them against a raid (rules: [contracts/murallas.md](contracts/murallas.md)), the expansion Caravanas y Fronteras with seven scenarios of trade and travel for 2 to 6 people and three variants (rules: [contracts/caravanas.md](contracts/caravanas.md)), the expansion "Aguas sin nombre" for 3 to 6 people, with ships that explore an unknown sea, peoples who owe favours, a fever and dens that change hands, in five scenarios (rules: [contracts/voyages.md](contracts/voyages.md)), spectators of a private game with a delay, public rooms that everybody finds in a list to join or watch, friends by code with live invitations to a room, rematches with the same people, a chat in the waiting room that goes on in its game, blocks, and reports that an operator reads, ranked games: a page that searches for opponents of a similar level, and a rating, a leaderboard and the match history of each player, a page with the numbers of each finished game and a replay of it on the board, an interactive tutorial for everybody at `/aprender`, sounds of the table and the hall that we make ourselves, a landing page, a home page with the player's games, a profile, structured request logging, and two end-to-end test suites.

**Working with an AI agent?** It starts at [AGENTS.md](AGENTS.md). Code standards for agents and people: `.claude/skills/project-standards/SKILL.md`.

## 1. Start the game

You only need Docker Engine 25 or newer, with Compose 2.20.2 or newer. In the folder of this file:

```bash
docker compose up -d --build --wait
```

Then open **http://localhost:3000** and press "Jugar sin cuenta". There is no file to edit. The first start builds everything and takes a few minutes; the next ones take seconds. The command ends when the game is ready.

Open it as `localhost`, not `127.0.0.1`: the server accepts only the address in `FRONTEND_URL`. If a port is taken, see [Change a port](#change-a-port).

| What | Without settings |
|---|---|
| Guests, private rooms, live games | Work |
| New accounts | Off until you set up [Google sign-in](#google-sign-in). Without it people play as guests, and ranked games need an account |
| Bots | They fill free seats in a room and play the whole game. One also plays for a person who is away too long |
| Google sign-in | Off, and the pages show no button. To turn it on: [Google sign-in](#google-sign-in) |
| Emails (forgotten password, confirm the address) | Off, and the pages say so: nobody can recover a password. To turn them on you need a mail server: [Emails](#emails) |
| Friends on other devices | Only this computer can connect. For your home network set `BIND_ADDRESS`, `FRONTEND_URL` and `VITE_API_BASE_URL` as [below](#root-env-variables). For a server see [Put it online](#put-it-online) |
| Error reports (Sentry) | Off until you set `SENTRY_DSN` and an `ENVIRONMENT` other than `local` |

Stop it with `docker compose down`: the games stay. `docker compose down -v` deletes them too.

To change a setting, `cp .env.example .env`, edit `.env` and run the first command again.

## 2. What runs

- Frontend: http://localhost:3000
- Backend API: http://localhost:9095 (no `/api` prefix; `GET /` is 404, check `/health`: 503 means that the rules engine cannot run)
- API docs: http://localhost:9095/docs (not with `ENVIRONMENT=production`)

**To run it for other people** (backups, updates, what to do when something breaks): [docs/RUNBOOK.md](docs/RUNBOOK.md).

The backend container runs the migrations (`alembic upgrade head`) before it starts. Logs: `make logs`. Reset the database: `make db-reset`, then `docker compose up -d` (the reset leaves only `db` running).

## 3. Develop with hot reload (optional)

This needs [uv](https://docs.astral.sh/uv/) (backend, its tests, git hooks) and [bun](https://bun.sh/) (frontend, its tests). `tools/setup-machine` installs both on Ubuntu, with the other tools. On a Mac with Apple silicon, the tests run through `tools/mac`: [docs/MAC.md](docs/MAC.md).

Run Postgres in Docker and the apps on your machine:

```bash
docker compose up -d db

# terminal 1
cd backend
cp .env.example .env          # edit DB_URL if you changed POSTGRES_* or DB_PORT in the root .env
uv sync && uv run alembic upgrade head
make run                      # http://localhost:9095

# terminal 2
cd frontend
bun install && bun run dev    # http://localhost:3000
```

The server builds the rules engine from `engine/` when it starts, if the engine changed. That needs the tools of `tools/setup-machine`, or else Docker (the first time takes minutes). `make engine` does only that.

`make setup` copies both `.env` files and installs the backend and frontend dependencies in one step.

## 4. Git hooks

After `uv sync` in `backend/` and `bun install` in `frontend/`:

```bash
make pre-commit-install       # ruff, frontend oxlint + prettier, no-mock guards
make pre-commit-run           # run them on every tracked file
```

The hooks are in `.pre-commit-config.yaml`. They are fast early warnings; the real checks are `make check` and `make test`.

## Environment

There are two sets of settings:

| File | Read by | Used for |
|---|---|---|
| `.env` (from `.env.example`) | Docker Compose | Ports, Postgres credentials, every backend setting for the container, the frontend build URL |
| `backend/.env` (from `backend/.env.example`) | the backend when you run it **outside** Docker (`make run`) | Same backend settings; `DB_URL` points at `localhost` |
| `frontend/.env` (from `frontend/.env.example`, optional) | `bun run dev` / `bun run build` outside Docker | `VITE_API_BASE_URL`, `VITE_APP_NAME` and `VITE_SOURCE_URL` (Compose sets them from `APP_NAME` and `SOURCE_URL`) |

Docker Compose does **not** read `backend/.env`. The backend container gets its settings only from `docker-compose.yml`, which takes them from the root `.env` (with defaults). All `.env` files are git-ignored; the `.env.example` files are committed.

### Root `.env` variables

| Variable | Default | Notes |
|---|---|---|
| `BACKEND_PORT`, `FRONTEND_PORT`, `DB_PORT` | `9095`, `3000`, `5432` | Host ports. `make check-ports` checks the defaults only |
| `BIND_ADDRESS` | `127.0.0.1` | Host address the backend and frontend ports are published on: only this machine can connect. `0.0.0.0` opens them to the network, for example to try the app on a phone at home. The phone then needs this computer's address in place of `localhost`: with 192.168.1.20, set `FRONTEND_URL=http://192.168.1.20:3000` and `VITE_API_BASE_URL=http://192.168.1.20:9095`, and build again. Plain `http` is right there: no authority gives a certificate for such an address, so whoever shares the network could read the traffic. On a server keep the default and use a [reverse proxy](#behind-a-reverse-proxy) |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | `app` | Used by `db`, and to build the backend `DB_URL` (host `db`) |
| `DB_URL` | built from `POSTGRES_*` | Not in `.env.example`. Set it only for an external Postgres, or when the password has `@ : / # %` (URL-encode them) |
| `SERVER_PROCESSES` | `2` | Server processes, which share the games. See [Several processes](#several-processes) |
| `BACKEND_MEMORY` | `1g` | The most memory the backend container may use: up to 300 MB for each server process when it is full, and as much again during a restart without a gap. So `1g` is for two processes, and four need `2g`. The database may use 1.5 GB and the frontend 512 MB (`docker-compose.yml`) |
| `DB_CONNECTIONS` | `120` | The most database connections of all server processes together, old and new ones during a restart. The Postgres of `docker-compose.yml` allows 200, and the rest is for migrations and operators. Another Postgres usually allows 100: set `80` there |
| `BUSY_LAG_MS` | `25` | A server process that comes this late to everything, on average over 5 seconds, refuses what is new until it is better. See [When too many people come](#when-too-many-people-come) |
| `DB_POOL_SIZE`, `DB_PLAY_POOL_SIZE` | `0`, `0` | The most database connections of one server process for HTTP requests, and for sockets: apart, so that a crowd of requests cannot hold up a move. `0`: all processes share `DB_CONNECTIONS`. Each process has one more connection, to hear the others |
| `DB_POOL_PRE_PING` | `false` | Test each connection before use |
| `DB_POOL_TIMEOUT_SECONDS` | `15` | How long an operation waits for a connection when all are busy |
| `DB_LOCK_TIMEOUT_MS` | `3000` | How long a statement waits for a lock, such as that of a game, before it fails |
| `DB_IDLE_IN_TRANSACTION_TIMEOUT_MS` | `10000` | How long a transaction may do nothing before Postgres ends it and frees its locks |
| `DB_TRANSACTION_TIMEOUT_MS` | `15000` | How long a transaction may last in all before Postgres ends it, so that a server that hangs cannot keep a game locked |
| `METRICS_PORT` | `0` | The first port of the metrics, inside the backend container. `0`: off. See [Metrics and alerts](#metrics-and-alerts) |
| `APP_NAME` | `Catan` | The name players see (page title, screens), the API title and `service` in the logs. Baked into the frontend image: rebuild after a change |
| `SOURCE_URL` | this repository | The link "Código fuente" of the pages, baked in at build time. If you run a changed version for other people, put the address of your source here: the licence asks for it |
| `ENVIRONMENT`, `DEBUG_MODE` | `local`, `false` | Online, `production` and `false`: see [Put it online](#put-it-online). Sentry is off when `ENVIRONMENT` is `local` or `test` (the test suites) |
| `LOG_LEVEL`, `LOG_FORMAT` | `INFO`, `console` | `json` = one wide event per request, for log shipping |
| `FRONTEND_URL` | `http://localhost:${FRONTEND_PORT}` | The address players open. The backend accepts pages and sockets from this address only, and the Google sign-in comes back to it |
| `GUEST_LIMIT_PER_HOUR` | `20` | Guests one client address can create per hour (an IPv6 /64 counts as one) |
| `EMAIL_SIGN_UP` | `false` | `true`: accounts can also be made with an email and a password, through the API only (`POST /auth/register`), as the test suites do. No page offers it. Who has a password signs in with it either way |
| `REGISTRATION_LIMIT_PER_HOUR` | `20` | Accounts one client address can create per hour, tries with a taken email included. |
| `WS_SOCKETS_PER_ADDRESS` | `150` | Open sockets of one client address, in all server processes together. A person has at most five. The [proxy](#behind-a-reverse-proxy) must allow more |
| `LOGIN_SWEEP_SECONDS` | `600` | How often each server process deletes ended sessions and used tokens |
| `GUEST_SESSION_DAYS` | `30` | How long a guest stays signed in. Accounts: 365 days |
| `ROOM_ABSENCE_SECONDS` | `300` | A person who is away from a waiting room for this long leaves it, so that the others can start |
| `GUEST_RETENTION_DAYS` | `30` | Age at which `docker compose exec backend python -m app.user.cleanup_guests` (outside Docker, in `backend/`: `uv run python -m app.user.cleanup_guests`) deletes guests that never played. Run it daily, for example with cron |
| `SPECTATOR_DELAY_SECONDS` | `60` | How far behind a private game its spectators are, so that nobody can tell a player something in time |
| `BOT_PAUSE_SECONDS`, `BOT_BUILD_PAUSE_SECONDS`, `BOT_ALONE_PAUSE_SECONDS` | `0.9`, `1.6`, `0.25` | Pause before a bot's move, give or take 30%: in general, where it decides what to build, and when no person can come back to the game |
| `BOT_OFFER_SECONDS` | `8` | How long a bot waits for people to answer its offer |
| `FORWARDED_ALLOW_IPS` | `127.0.0.1` | Read by uvicorn: the proxies whose `X-Forwarded-For` it believes, for the limits of an address (guests, accounts, logins, rooms, sockets) and the logs. What to set: [Behind a reverse proxy](#behind-a-reverse-proxy) |
| `PASSWORD_HASH_COST` | `standard` | Not in `.env.example`, and Compose does not pass it on. `minimal` makes password hashes that protect nothing, for the test suites. The server does not start with it unless `ENVIRONMENT=test` |
| `SENTRY_DSN`, `SENTRY_TRACES_SAMPLE_RATE`, `SENTRY_PROFILES_SAMPLE_RATE` | empty, `0.0`, `0.0` | Empty DSN = off |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | empty | Without both there is no Google button. How to get them: [Google sign-in](#google-sign-in) |
| `GOOGLE_REDIRECT_URI` | `http://localhost:${BACKEND_PORT}/auth/oauth/google/callback` | Where Google sends people back to: an address of the backend. Exactly the one registered at Google |
| `GOOGLE_TEST_SERVER` | empty | Not in `.env.example`, and Compose does not pass it on. The OpenID server that the test suites use in place of Google. The server does not start with it unless `ENVIRONMENT=test` and it is exactly `http://127.0.0.1:<port>` |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_TLS` | empty, `0`, empty, empty, `starttls` | The mail server. Empty host = no emails. Port `0` = the usual one of `SMTP_TLS`. See [Emails](#emails) |
| `MAIL_FROM`, `MAIL_FROM_NAME` | empty, `APP_NAME` | The address and the name that the emails come from |
| `EMAIL_LIMIT_PER_HOUR` | `20` | Emails with a link that one client address can ask for per hour, for whomever. Each email address also gets at most 5 of a kind per hour |
| `VERSION`, `COMMIT_HASH`, `INSTANCE_ID` | empty | Optional log context |
| `VITE_API_BASE_URL` | `http://localhost:${BACKEND_PORT}` | The address of the API for the browser. Baked into the frontend image at build time |

### Change a port

Set the new port in `.env`, for example `FRONTEND_PORT=3001`, and run `docker compose up -d --build --wait`. The addresses follow the ports, unless you set `FRONTEND_URL`, `VITE_API_BASE_URL` or `GOOGLE_REDIRECT_URI` yourself. For the database port, also change `DB_URL` in `backend/.env` (create it from `backend/.env.example`), because the host commands `make migrate*`, `make db-reset` and `make backend-dev` read it.

### Google sign-in

New accounts are made only with Google: without it people play as guests. The "Continuar con Google" button appears on its own once the server has a client id and a client secret. You create them once, for free, at Google:

1. Open the [Google Cloud console](https://console.cloud.google.com/) and create a project.
2. Go to **Google Auth Platform** and fill in the app's name, a support email and your contact email. Choose the audience **External**. The app asks only for `openid`, `email` and `profile`.
3. Under **Clients**, create a client of the type **Web application**.
4. Under **Authorized redirect URIs**, add the address of the backend plus `/auth/oauth/google/callback`. To try it on this computer: `http://localhost:9095/auth/oauth/google/callback`. On a server it must be `https`, for example `https://api.example.com/auth/oauth/google/callback`. Leave "Authorized JavaScript origins" empty.
5. Copy the client id and the client secret into `.env`. On a server, also set the same redirect address:

   ```bash
   GOOGLE_CLIENT_ID=...
   GOOGLE_CLIENT_SECRET=...
   GOOGLE_REDIRECT_URI=https://api.example.com/auth/oauth/google/callback
   ```

6. Run `docker compose up -d`. `GET /auth/oauth/providers` now answers `{"providers":["google"]}`.
7. While the app is in **Testing** at Google, only the test users you list there can sign in. **Publish** it (under **Audience**) to let everybody in.

The secret is a password: keep it out of Git. If Google says `redirect_uri_mismatch`, the address in step 4 and `GOOGLE_REDIRECT_URI` are not exactly equal.

Who gets which account:

- **A new email** gets a new account. A guest keeps their name, avatar and games.
- **An account that Google opened before** opens again, also if one of the emails changed.
- **An email that already has an account with a password** opens it only if the person confirmed that email, with the link that a new account gets ([Emails](#emails)). If not, they read that they must use their password. Otherwise anybody could register somebody else's address and wait for them to come in with Google.
- **A guest who chooses a Google account that already has a player** on the register page stays a guest and reads why: two accounts cannot become one. On the sign-in page they are warned first, and then change to the other account.

### Emails

The app sends four emails: a link to confirm the address, a link to choose another password, and two that tell of a new password and, at the old address, of a new address. You need an account at a mail provider that offers SMTP: the one of your domain, or a service for sending emails. Put its data into `.env`:

```bash
SMTP_HOST=smtp.example.com
SMTP_USER=game@example.com
SMTP_PASSWORD='...'          # single quotes, because of characters such as $
MAIL_FROM=game@example.com   # an address that you may send from, and that somebody reads
```

`SMTP_TLS` is `starttls` (port 587), which most providers use. If yours says "SSL" or port 465, set `SMTP_TLS=tls`. `none` is only for a mail server on your own network. Set `SMTP_PORT` only if the port is another one.

Then start the server and send a test email to an address of yours:

```bash
docker compose up -d --wait
docker compose exec backend python -m app.modules.mail test you@example.com
```

It says what the mail server answered. If a setting is missing, the server does not start, and `docker compose logs backend` has one line for each. If the mail server refuses the user or the password, the game works without emails, and the log says `Emails do not work` with the reason.

**At your domain.** Without these three records in its DNS, many emails end in the spam folder. Your provider tells you the values.

- **SPF** says which servers may send emails of your domain. It is one TXT record on the domain, such as `v=spf1 include:_spf.your-provider.example ~all`, and there can be only one: add your provider to the one you have.
- **DKIM** signs each email, so that nobody can forge or change it. Turn it on at your provider, and add the record that it shows you.
- **DMARC** tells other mail servers what to do with an email that fails both. Add a TXT record on `_dmarc.your-domain`, begin with `v=DMARC1; p=none; rua=mailto:you@your-domain`, and change `none` to `quarantine` when the reports look right.

What the app does with them: it stores each email first and sends it a moment later, so no page waits for the mail server and a restart loses nothing. What cannot be sent is tried again after 1, 5, 15, 60, 120 and then every 240 minutes, for a day. The links use `FRONTEND_URL`, so set that first. More, and what to do when somebody gets no email: [docs/RUNBOOK.md](docs/RUNBOOK.md#emails).

### Several processes

The backend container runs `SERVER_PROCESSES` servers on one port, and Linux spreads the connections over them. Players of one table may be in different ones: they tell each other through Postgres (`LISTEN` and `NOTIFY`), so they need no proxy with fixed targets, and must all use the same database, directly and not through a pooler in transaction mode. `2` suits a small server. More than it has processors does not help. How many games a server holds: [docs/DEPLOY.md](docs/DEPLOY.md#how-many-games-it-holds).

- **Restart without a gap:** `docker compose kill -s HUP backend`. New processes start first, and then the old ones say goodbye. Players notice one short reconnection. A new image needs `docker compose up -d --build`, which stops the old container first: they reconnect when the new one is up.
- **Health:** a supervisor replaces a process that ends, whose event loop stands still for 15 s, or that hears no other process for 15 s while the database works. `GET /health` speaks for the process that answers: `engine`, `listening` (it hears the others) and `processes` (how many it knows).
- **Outside Docker:** `make run` is one process with reload. For several: `cd backend && SERVER_PROCESSES=2 uv run python -m app.modules.play.supervisor`.

### When too many people come

Games that run go on, and what is new waits. A server process that is too busy answers 503 `server_busy` with `Retry-After: 10` to whoever wants to start something (a guest, an account, a room, a game, the ranked search, watching a game) or opens an expensive page (leaderboard, matches, statistics, replays), and the page says so in Spanish. The ranked search keeps its places and starts games again later. It logs `server_busy` when it begins and `server_busy_ended` when it is over (`app/core/busy.py`). If you see it often, the server is too small.

### Metrics and alerts

The backend can count for [Prometheus](https://prometheus.io/): failures of the rules engine, the time of a move, open sockets, running games, late deadlines, waits for a database connection, refused moves, the queue and failed logins. It is off until you set `METRICS_PORT`, for example to `9464`, in `.env`, and run `docker compose up -d`.

Each server process then answers `GET /metrics` on a port of its own: `9464`, `9465` and so on. Compose does not publish these ports, so only containers on the project's network, and this machine itself, can reach them. They have no password: **never publish them on a public address**. Players use other ports and get a 404 there.

Run Prometheus on the same network (`<project>_default`), with one target for each of the `SERVER_PROCESSES`, and load the alert rules from [backend/app/core/metrics/alerts.rules.yml](backend/app/core/metrics/alerts.rules.yml):

```yaml
rule_files: [alerts.rules.yml]
scrape_configs:
  - job_name: comarca # the rules use this name
    static_configs:
      - targets: ["backend:9464", "backend:9465"]
```

Without Prometheus, watch the backend log for ERROR lines with an `alert` field (`LOG_FORMAT=json`). They are always on. The list, and what each number means: [backend/AGENTS.md](backend/AGENTS.md#metrics-and-alerts).

### Put it online

On Coolify, follow [docs/DEPLOY.md](docs/DEPLOY.md#on-coolify). On your own server:

When `FRONTEND_URL` is an address that anybody can open, the backend starts only with safe settings. If not, it ends with one line for each setting to change: `docker compose logs backend` shows them. In `.env`:

```bash
ENVIRONMENT=production
FRONTEND_URL=https://comarca.example
VITE_API_BASE_URL=https://api.comarca.example
POSTGRES_PASSWORD=...            # not the default: openssl rand -hex 24
# DEBUG_MODE stays false. With Google sign-in, GOOGLE_REDIRECT_URI is https too.
```

If the game already ran on this server, its database keeps the old password: [change it there first](#change-the-database-credentials).

With `ENVIRONMENT=production` the API docs (`/docs`, `/openapi.json`) and the development pages (`/dev/...`, `/diseno`) answer 404.

The server does not use the database as `POSTGRES_USER`, which is a superuser and owns the tables. At each start the container makes one more user, `<POSTGRES_USER>_server`, that can only read and write rows, and runs the server as that one. There is nothing to set. Backups, migrations and `make db-shell` go on with `POSTGRES_USER`.

Nothing of this is asked on your own computer or home network: `localhost`, private addresses such as `192.168.1.20`, and names that end in `.local`.

### Behind a reverse proxy

The backend counts guests, accounts, logins, rooms and sockets, and logs requests, by client address. Behind a proxy every request comes from the proxy, so all players share one limit, and soon nobody can log in, until you set `FORWARDED_ALLOW_IPS` to the address **the backend sees** for the proxy. Then uvicorn takes the client from `X-Forwarded-For`. [docs/nginx.conf](docs/nginx.conf) is a complete example, which `tools/check-images` tests. With another proxy, make sure that it does the same:

| The proxy must | Why |
|---|---|
| Limit the time for the headers (10 s) and for the body (10 s), and the connections of one address (300 to the API: more than `WS_SOCKETS_PER_ADDRESS`, so that the server, which says why, refuses first) | A request that never ends holds a connection. The server closes only a slow body, after 10 s: it has no limit for headers |
| Refuse a body over 64 KB | The server does it too, but the proxy is cheaper |
| Overwrite `X-Forwarded-For` with the address of the player, or add it at the end | The limits of an address and the logs use it |
| Overwrite `X-Forwarded-Host` and `X-Forwarded-Proto`, and answer only to your own names | The pages use them for the address in shared links and for HSTS. Whatever a visitor writes there must not reach them |
| Pass WebSockets on for `/ws`, and wait more than 10 s for the next message | The game runs over it, and the server pings every 10 s |

| Proxy runs | `FORWARDED_ALLOW_IPS` | Normal Docker | Rootless Docker |
|---|---|---|---|
| on the host, to `127.0.0.1:9095` | the gateway of the backend's network | works | works. **Use this one** |
| in a container on the backend's network, to `backend:9095` | the proxy container's own address | works | the proxy itself does not see the players, see below |

```bash
# the gateway
docker inspect -f '{{range .NetworkSettings.Networks}}{{.Gateway}} {{end}}' "$(docker compose ps -q backend)"
# the address of a proxy container
docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}} {{end}}' <proxy container>
```

Put the value in `.env` and run `docker compose up -d`. Docker can give out other addresses when it creates the network or the proxy container again, so check it after that. To see that it works, open the app from two networks and compare `client_ip` in the backend logs.

- **Keep `BIND_ADDRESS=127.0.0.1` when you trust the gateway.** Everything that enters through a published port can come from the gateway, so on an open port anyone could write any address and skip the limits.
- **Never trust `*` or the whole Docker network** (such as `172.18.0.0/16`). If the proxy sees a player as the gateway, that address is trusted too, and uvicorn then believes the address the player wrote.
- **Rootless Docker** hides the client on published ports with its default port driver (`builtin`): a proxy container sees the gateway for every player. Run the proxy on the host, or change the daemon's port driver to one that keeps the source address ([Docker docs](https://docs.docker.com/engine/security/rootless/troubleshoot/)).

### Reports about players

Players can report somebody from their game. An operator reads and settles the reports with a command (outside Docker, in `backend/`: `uv run python -m app.modules.moderation list`):

```bash
docker compose exec backend python -m app.modules.moderation list
docker compose exec backend python -m app.modules.moderation show <report id>
docker compose exec backend python -m app.modules.moderation settle <report id> upheld --note "why"   # or dismissed
```

`rename <report id>` and `deactivate <report id>` act on the account: [docs/RUNBOOK.md](docs/RUNBOOK.md#reports-about-players). The names that players may not choose are in `backend/app/modules/moderation/names.txt`. After a change run `docker compose up -d --build`.

### Change the database credentials

An existing database keeps the credentials it was made with. To change its password without losing data: [docs/RUNBOOK.md](docs/RUNBOOK.md#change-secrets). For another user or name, change `POSTGRES_*` in `.env` and reset the database with `make db-reset` (this deletes the data), then run `docker compose up -d` (the reset starts only `db`). Change the matching `DB_URL` in `backend/.env` too.

## Tests

All tests are end to end against the real stack. There are no unit tests and no mocks.

```bash
make test             # both suites
make test-backend     # API suite: Postgres (testcontainers) + migrations + live server (needs Docker)
make test-e2e         # browser suite: Postgres + backend + Vite + Playwright (needs Docker, uv, bun, Chromium)
make check            # every static check: ruff, oxlint, prettier, tsc, build
make ci               # check + test
```

First Playwright run: `cd frontend && bunx playwright install --with-deps chromium`. `make test-backend` picks free ports. `make test-e2e` picks free ports too (set `E2E_DB_PORT`, `E2E_BACKEND_PORT`, `E2E_FRONTEND_PORT` to fix them). Neither suite touches the dev stack. The e2e frontend turns off the TanStack devtools event bus (fixed port 42069), so `bun run dev` can stay up.

### The Docker images

CI tests the code, not the images. `tools/check-images` does that: it builds both images from a clean copy of the last commit, starts them with `docker-compose.yml`, plays the first moves of a game with three guests, a short game of a guest against two bots, and one in a real browser, restarts the backend and the whole stack in the middle, and looks for root users, open ports and secrets. Run it by hand once a day and before each milestone.

```bash
tools/check-images           # HEAD, with the build cache
tools/check-images COMMIT    # another commit
tools/check-images --cold    # builds every step again
```

It needs Docker and the tools of `tools/setup-machine`. It uses its own project name (`comarca-check`) and ports, and removes only what it created, also after a failure or Ctrl-C.

`tools/check-restore` works in the same way, under the name `comarca-restore-test`: it plays a ranked game, one with a clock and one with bots, makes a backup with `tools/backup`, deletes everything, restores it and plays on. It also damages backups and makes a restore fail. It takes about 4 minutes.

Where tests go and how to write them: [AGENTS.md](AGENTS.md#tests-and-checks) and `.claude/skills/project-standards/references/e2e-testing.md`.

## Make targets

Run `make help` for the full list. The most used:

| Target | What it does |
|---|---|
| `make start` / `make down` | Start the stack in the background / stop it |
| `make logs`, `make logs-backend` | Follow logs |
| `make rebuild` | Rebuild images and start |
| `make migrate`, `make migrate-create message="..."`, `make migrate-rollback` | Alembic |
| `make db-shell`, `make db-reset` | psql in the `db` container / wipe and re-migrate (only `db` runs afterwards; then `docker compose up -d`) |
| `make lint`, `make lint-fix`, `make format`, `make typecheck` | Code quality (both apps) |
| `make backend-typecheck` | ty on the backend (advisory, not in CI) |
| `make clean` | Remove this project's containers, networks and volumes |

## Troubleshooting

| Problem | Fix |
|---|---|
| Port already in use | `make check-ports` (default ports only), then change the port in `.env` (see above) |
| Backend cannot reach the database | `docker compose ps`, `make logs-db`; after a credential change see [Change the database credentials](#change-the-database-credentials) |
| The backend restarts again and again, and its log says "The server does not start with these settings" | Change what each line names in `.env`: [Put it online](#put-it-online) |
| Frontend calls the wrong backend URL | `VITE_API_BASE_URL` is baked in at build time: `docker compose up -d --build frontend` |
| `make test-e2e` says a port is busy | You set `E2E_*_PORT` or `E2E_REUSE=1`, and another run uses that port. Unset them, so the run picks free ports |
| `bun run dev` fails with `EADDRINUSE ... 42069` | Another `bun run dev` holds the TanStack devtools port. Stop it (e2e runs do not use 42069) |

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) says how to make a change. Report a security problem in private: [SECURITY.md](SECURITY.md).

## License

Copyright (C) 2026 Agustín Marchi. [GNU Affero General Public License, version 3 only](LICENSE): if you run a changed version for other people, you must offer them its source. Set `SOURCE_URL` to its address, and the pages link to it.

Some files are the work of others and keep their own licence:

| Files | Licence |
|---|---|
| `engine/toolchain/install.sh`, from [Blood](https://github.com/anomalyco/blood) | MIT: `engine/toolchain/LICENSE` |
| `frontend/src/components/ui/`, from [shadcn/ui](https://github.com/shadcn-ui/ui) and changed | MIT: `LICENSE` in that folder |
| `.claude/skills/impeccable/` | Apache 2.0: `LICENSE` and `NOTICE.md` in that folder |
| `.claude/skills/impeccable/scripts/modern-screenshot.umd.js`, from [modern-screenshot](https://github.com/qq15725/modern-screenshot) | MIT: `modern-screenshot.LICENSE` beside it |
| `.claude/skills/animation-vocabulary/`, `choreograph/`, `emil-design-eng/`, `improve-animations/` | MIT: `LICENSE` in each folder |
| Fonts and raw material of the art | SIL OFL 1.1 and CC0: [assets/LICENSES.md](assets/LICENSES.md) |

The build of the frontend collects the notices of the npm packages that browsers get in `/licenses.txt`.
