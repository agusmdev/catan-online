# Runbook

For the person who keeps the game running. You need a shell on the server and Docker, and no knowledge of the code. Settings and the reverse proxy are explained in the [README](../README.md).

**Run every command in the folder of the game**, the one with `docker-compose.yml`, and always in the same folder: Docker names the containers and the data after it. If another folder has its own copy, it is another game with another database.

| Something is wrong | Go to |
|---|---|
| I do not know what | [Is it healthy?](#is-it-healthy) |
| Pages open, but nobody can sign in or play | [The database is down](#the-database-is-down) |
| `/health` answers 503, or the log says `engine_fault` | [The rules engine fails](#the-rules-engine-fails) |
| One game does not go on, the others do | [One game is stuck](#one-game-is-stuck) |
| "No space left on device" | [The disk is full](#the-disk-is-full) |
| The data is lost or wrong | [Restore](#restore) |
| An update made it worse | [Go back](#go-back) |
| A password, a key or a backup leaked | [Change secrets](#change-secrets) |
| Players report somebody | [Reports about players](#reports-about-players) |

## The three parts

| Name | What it does | Without it |
|---|---|---|
| `db` | Postgres. Holds everything: accounts, rooms, games, ratings | Nobody can sign in or play |
| `backend` | The server of the game | Pages open, but show errors |
| `frontend` | The pages | The site does not open. Games in open tabs go on |

All data is in one Docker volume, named after the folder: `docker volume ls` shows it as `<folder>_postgres_data`. **`docker compose down -v`, `make down-v`, `make clean`, `make db-reset` and `make dev-fresh` delete it.** Never use them on a server that people play on.

## Start and stop

```bash
docker compose up -d --wait           # start, and wait until all is healthy
docker compose down                   # stop. The data stays
docker compose kill -s HUP backend    # restart the server; players notice one short reconnection
```

The first start builds the images and takes some minutes. After a restart of the machine Docker starts the game by itself, unless you stopped it.

**A stop takes a few seconds.** The servers say goodbye to the players and finish the email that they are sending. Docker gives them 30 s for it (`stop_grace_period`), so let it finish.

**Games survive a stop.** While no server runs, all clocks stand still, however long it takes. When it is back, the browsers reconnect by themselves and each player has the time they had left.

After a change in `.env`, run `docker compose up -d --build --wait`.

## Is it healthy?

```bash
docker compose ps                         # all three must say "healthy"
curl -s http://localhost:9095/health      # with your BACKEND_PORT
docker stats --no-stream                  # memory and processor
df -h .                                   # space on the disk
tools/backup list                         # is the newest backup as new as it should be?
```

A good answer of `/health`:

```json
{"engine":{"status":"ok","rules_version":1,"traps":0},"listening":true,"processes":2}
```

| Field | Good | Otherwise |
|---|---|---|
| `engine.status` | `ok` | `unavailable`, with the code 503: [the rules engine fails](#the-rules-engine-fails). `degraded`: it works, but restart the server soon, with `docker compose kill -s HUP backend` |
| `listening` | `true` | This process has no connection to the database: [the database is down](#the-database-is-down) |
| `processes` | your `SERVER_PROCESSES`: 2 by default, 4 as in [DEPLOY.md](DEPLOY.md) | Fewer for longer than a minute: read the log |

`/health` does not check the whole database. That is what `docker compose ps` says about `db`.

## Read the logs

```bash
docker compose logs --since 10m backend                      # the last 10 minutes
docker compose logs -f backend                               # follow. Ctrl-C ends it
docker compose logs --since 24h backend | grep -E 'ERROR|WARNING'
docker compose logs --since 24h db
```

On a server, set `LOG_FORMAT=json` in `.env`. Only then do the lines carry details such as the id of the game.

| In the log of the backend | Meaning |
|---|---|
| `games_continued` | It came back after an outage and gave the players their time back. Good |
| `process_was_silent` | The machine stood still for a while, for example without memory |
| `server_process_replaced` | A server process hung or died, and a new one took over. Often: look at the memory |
| `server_busy`, `server_busy_ended` | So many people play that the server refuses new games and some pages, and the end of it. Running games go on. Often: the server is too small ([how many games it holds](DEPLOY.md#how-many-games-it-holds)) |
| `restart_failed` | The new servers did not start, so the old ones go on |
| `engine_fault` | [The rules engine fails](#the-rules-engine-fails) |
| `game_stuck` | [One game is stuck](#one-game-is-stuck) |
| `line_not_open`, `line_broken`, `process_check_failed` | [The database is down](#the-database-is-down) |

The logs hold the addresses of players, but no passwords, tokens or cards. Treat them as private.

## Back up

```bash
tools/backup
```

It does not stop the game. It writes one file to `comarca-backups` in your home folder, reads it from start to end to be sure that it is good, and then deletes old ones. It keeps the newest 24, and the newest of each of the last 14 days that have one. If anything fails, it says so, ends with an error, and deletes nothing.

```bash
tools/backup list                # what there is
tools/backup check FILE          # is this file good? One changed byte is enough to refuse it. Needs this folder and Docker, not the game
```

To use other values: `BACKUP_DIR=/mnt/other/disk BACKUP_KEEP=48 BACKUP_KEEP_DAYS=30 tools/backup`.

### Every hour

Nothing does this for you until you set it up. Run `crontab -e` and add this line, with your folder:

```
17 * * * * cd /srv/comarca && tools/backup >>"$HOME/backup.log" 2>&1
```

With rootless Docker, run `docker context use rootless` once as the same user: cron does not know your `DOCKER_HOST`, and without this every backup fails with "permission denied". After the next hour, `tools/backup list` must show a new file.

**How much play can be lost?** With this line, up to an hour, when the data is damaged but the disk is good. When the whole machine is lost, everything since the last copy [in another place](#copy-backups-to-another-place): with one copy a day, up to a day. To lose less, copy more often. Nobody tells you when it fails: look at `tools/backup list` often.

### Copy backups to another place

A backup on the same disk does not help when the disk breaks. But the file holds **emails, password hashes, sign-in tokens that work, and the hidden cards of running games**. On this machine only its owner can read it. Encrypt it before it goes anywhere else.

Write a long passphrase into a file once, and keep a copy of it **away from this machine**, for example in a password manager. Without it the backups are worthless.

```bash
(umask 077; openssl rand -base64 32 > ~/.comarca-backup-key)
```

Encrypt, then copy only the `.gpg` file:

```bash
(umask 077; gpg --batch --pinentry-mode loopback --passphrase-file ~/.comarca-backup-key --symmetric --cipher-algo AES256 FILE)
```

Get it back:

```bash
(umask 077; gpg --batch --pinentry-mode loopback --passphrase-file ~/.comarca-backup-key --output FILE --decrypt FILE.gpg)
```

### What a backup does not cover

- **What happened after it.** Moves, accounts and ratings since then are gone.
- **`.env`**, with your settings and secrets. Keep a copy in a password manager.
- **The code and the images.** They come from Git. Note the version with each off-site copy: `git rev-parse --short HEAD`.
- **The logs**, the settings of the reverse proxy and its certificates, and your crontab.
- **A database outside Docker.** If `DB_URL` in `.env` points elsewhere, `tools/backup` refuses: back that one up where it runs.

## Restore

1. If the machine is new: get the code of the same version as the backup, or a newer one, and put `.env` back. Do not start the game yet.
2. Restore:

   ```bash
   tools/backup restore FILE
   ```

   It checks the file, starts the database and fills it. If the database already holds data, it refuses and changes nothing. If you are sure that you want to **replace everything in it**:

   ```bash
   tools/backup restore FILE --overwrite
   ```

   That stops the server, makes a backup of what is there now, and then replaces it. If a step fails, the old data stays.
3. Start the game:

   ```bash
   docker compose up -d --build --wait
   ```

**How long does it take?** Measured on a busy server with 6 processors:

| | New game, almost empty | 5,000 finished games, 1.5 million moves (484 MB) |
|---|---|---|
| Backup | 3 s | 60 s, a file of 192 MB |
| Restore into an empty database | 12 s | 72 s |
| Start the game after it | 20 to 30 s | not measured |

With `--overwrite`, add the time of one backup. On a new machine, add the first build of the images: 2 minutes with most of it in the cache, and more without. The game is away for all of this, and clocks stand still.

Players stay signed in, and running games go on from the moment of the backup, with the time each player had left then. Somebody who already saw later moves sees the game jump back. A ranked game that ended after the backup is running again, and its rating change is undone.

If the database is too broken to start, there is nothing left to overwrite. Copy the volume first if you want an expert to look at it. Then `docker compose down -v` **deletes the data for good**, and step 2 restores into a new one.

**Practise.** `tools/check-restore` does all this on a copy of its own: it plays games, backs them up, deletes everything, restores it and plays on. It does not touch your game. It needs the developer tools (`tools/setup-machine`), so run it on a developer's machine, once a month and after an update of Postgres.

## Update to a new version

```bash
git rev-parse --short HEAD                               # write this down: the way back
BACKUP_DIR=~/comarca-before-update tools/backup          # and the name of this file
git pull
docker compose build                                     # the game still runs
docker compose up -d --wait                              # players reconnect, usually within a minute
```

The backup has a folder of its own because the hourly ones are deleted: after a day, the one from before the update could be gone.

Then look at [Is it healthy?](#is-it-healthy) and open the page. The server updates the database by itself when it starts.

### Go back

First ask whether the old version can read the database as it is now. With the version you wrote down in place of `OLD`:

```bash
ID=$(docker compose exec -T db sh -c 'psql -At -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT version_num FROM alembic_version"')
echo "The database is at $ID"
git ls-tree --name-only OLD backend/app/migrations/versions/ | grep "$ID"
```

**It prints a file name after the first line.** The old version works with the data as it is, and nothing is lost. This is also so when the update failed while it changed the database (`docker compose up` says that `backend` is unhealthy, and its log has an error of a migration): each change is made whole or not at all.

```bash
git checkout OLD
docker compose up -d --build --wait
```

**It prints only the first line.** The old version cannot read the new database: it does not start, and the log says `Can't locate revision`. If the new version works more or less, it is often better to wait for a fix.

Otherwise let the new version take its changes to the database back, while you still have it. Only it knows how, so the order matters: stop, go back with the new version, start the old one. What the new version added is lost, such as its new tables, and the games go on. The second line finds the newest change that `OLD` knows:

```bash
docker compose stop backend
TO=$(git ls-tree --name-only OLD backend/app/migrations/versions/ | sort | tail -1 | sed 's/.*-\([0-9a-f]*\)_.*/\1/')
docker compose run --rm --no-deps backend alembic downgrade "$TO"
git checkout OLD
docker compose up -d --build --wait
```

If that fails, you need the backup from before the update, and **everything since then is lost**. `FILE` is the one in `~/comarca-before-update`:

```bash
git checkout OLD
docker compose build
tools/backup restore FILE --overwrite
docker compose up -d --wait
```

Later, when there is a fix, run `git checkout main` first and then the steps of the update. Without it `git pull` fails with "You are not currently on a branch".

## When something breaks

### The database is down

Signs: `docker compose ps` does not show `db` as healthy, `/health` says `"listening":false`, players see errors. The clocks of the games stand still meanwhile.

```bash
docker compose logs --tail 50 db
docker compose up -d --wait db
```

- "No space left on device": [the disk is full](#the-disk-is-full).
- "password authentication failed", in the log of `db`: `POSTGRES_PASSWORD` in `.env` is not the one in the database. See [Change secrets](#change-secrets).
- It starts and stops again and again, with "invalid checkpoint" or "could not read": the data is damaged. [Restore](#restore).

The server finds the database again by itself. There is no need to restart it.

### The disk is full

Postgres stops when it cannot write. Nothing stored is lost. **Never delete files in a Docker volume.** Find out what is big:

```bash
df -h .
docker system df
du -sh ~/comarca-backups
```

Free space, the safest first:

```bash
docker builder prune -f --filter until=168h      # what builds left, older than a week. For all projects of this machine
docker compose up -d --force-recreate --wait     # starts new containers, so it deletes the logs of the game
BACKUP_KEEP=3 BACKUP_KEEP_DAYS=3 tools/backup    # only when there is space again: makes one, then deletes old ones
```

Then `docker compose up -d --wait`.

Docker keeps logs without a limit. To avoid the next time, put this into `/etc/docker/daemon.json`, restart Docker, and run the second command above:

```json
{ "log-driver": "json-file", "log-opts": { "max-size": "50m", "max-file": "5" } }
```

### The rules engine fails

The engine is the part that knows the rules. Accounts and pages work without it, and no wrong move is ever stored.

```bash
curl -s http://localhost:9095/health
docker compose logs --since 1h backend | grep engine_fault
```

- **`/health` says `unavailable`**, and the log `broken_library` or `unknown_version`: nobody can play. The file of the engine is damaged or missing. Make the container again from the image, and if that does not help, the image too:

  ```bash
  docker compose up -d --force-recreate --wait backend
  docker compose build --no-cache backend && docker compose up -d --wait backend
  ```

- **`/health` says `ok`, but there are lines with `trap`, `bad_output` or `invalid_input`**: the engine failed in one position of one game. That move was not stored, and the others play on. It is a bug: keep the lines, make a backup (it holds the position) and give both to a developer, the backup [encrypted](#copy-backups-to-another-place). If it began with an update, [go back](#go-back). If a game cannot go on, see below.

### One game is stuck

First ask the player to reload the page. A game with no clock may wait for a person for as long as they like: that is not stuck. This lists games in which the server should have done something and did not:

```bash
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
SELECT id, kind, seq AS moves, now() - deadline AS late, started_at
FROM games WHERE status = 'running' AND deadline < now() - interval '30 seconds';
SQL
```

If there are any, the log has `game_stuck` with the reason, every few seconds:

```bash
docker compose logs --since 10m backend | grep -A 30 game_stuck
```

1. Restart the server: `docker compose kill -s HUP backend`. Wait a minute and list them again.
2. Still there: make a backup for the developers.
3. Stop the game, with its id. **It ends with no winner and no rating change, and cannot be started again.** Its players are free to join another one.

   ```bash
   docker compose exec -T backend python - GAME_ID <<'PYTHON'
   import asyncio, sys, uuid
   from app.modules.play.dependencies import game_service

   async def main():
       async with game_service() as games:
           print((await games.abort_game(uuid.UUID(sys.argv[1]))).status)

   asyncio.run(main())
   PYTHON
   docker compose kill -s HUP backend
   ```

   It prints `aborted`. The restart shows it to the players who are still at the table.

## Reports about players

Players report each other from a game. The page promises them that somebody reads every report, and nobody tells you when one comes: look every day.

```bash
docker compose exec backend python -m app.modules.moderation list
docker compose exec backend python -m app.modules.moderation show REPORT
```

`show` says who, why, in which game, and how many reports there were about that person before. Then choose one. `--note "why"` is for you and other operators; players never see it.

| Command (after `python -m app.modules.moderation`) | What it does |
|---|---|
| `settle REPORT dismissed` | Closes the report. Nothing happens to anybody |
| `settle REPORT upheld` | Closes the report as right, with no more than that |
| `rename REPORT` | Gives the person a neutral name, such as "Jugador 4821" |
| `deactivate REPORT` | Shuts the account |

`rename` and `deactivate` also settle an open report as upheld. You can use both on one report, also after `settle REPORT upheld`, but not after `dismissed`. The report keeps the date of each, and `show` prints it. Nobody tells the person why.

**`rename`** changes the name at once. Tables and rooms that are open show the old one until the page loads them again. The person can choose another name, even the same one, unless the filter refuses it: add the word to `backend/app/modules/moderation/names.txt` and run `docker compose up -d --build`.

**`deactivate`** ends all sessions, and open pages go to the sign-in within seconds. The person leaves the queue and their room. In a running game a bot plays on for them to the end, and a ranked game counts as a loss. The account can no longer sign in, but its name stays in old games. Run it while the server is up: right after a time without any server, the game must get its time back first. If the command says that the game was busy, run it again. **A guest can come back as a new guest with one click**, and anybody can make another account with another email.

To undo a deactivation, with the id that the command printed:

```bash
docker compose exec -T db sh -c 'psql -v id=USER_ID -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
UPDATE "user" SET is_active = true WHERE id = :'id';
SQL
```

They sign in again. The lost game stays lost, the report keeps its date, and **a guest does not get back in**: their only key was the session.

## Emails

How to turn them on: [README.md](../README.md#emails). **They do not arrive?** First send one yourself. It says what the mail server answers:

```bash
docker compose exec backend python -m app.modules.mail test you@example.com
```

| It says | Do this |
|---|---|
| "This server sends no emails" | `SMTP_HOST` is empty in `.env`, or you have not run `docker compose up -d --wait` since |
| A number that begins with 5, such as `535` | The mail server refuses: usually the user or the password. Some providers want a password made for apps |
| `Connection refused`, `timed out` | The host, the port or `SMTP_TLS` is wrong, or your hosting company blocks these ports. Many block 25, and some 465 and 587 |
| "The mail server took it" | Ours is done. Look in the spam folder, and check SPF, DKIM and DMARC |

What happened to the last ones (`NULL` with a time: it waits for its next try):

```bash
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
SELECT created_at, recipient, kind, attempts, outcome, next_try_at
FROM outgoing_email ORDER BY created_at DESC LIMIT 20;
SQL
```

| `outcome` | Meaning |
|---|---|
| `sent` | The mail server took it |
| `refused` | It refused this email for good, such as an address that does not exist |
| `handed_over` | The connection broke before the answer. It may have arrived, so nobody sends it again |
| `not_needed` | The address was confirmed or changed before it went out |
| `given_up` | It could not be sent for a day. The log has a line with `email_given_up` |

The log has the reason of each failure, with the id of the email: `docker compose logs backend | grep -i email`. Rows are deleted after 30 days.

**Somebody writes that a stranger changed the address of their account.** That email asks them to answer, so read the mailbox of `MAIL_FROM`. Find the account by the old address, which the outbox keeps for 30 days:

```bash
docker compose exec -T db sh -c 'psql -v old=OLD_ADDRESS -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
SELECT u.id, u.display_name, u.email AS address_now, o.created_at AS changed_at
FROM outgoing_email o JOIN "user" u ON u.id = o.user_id
WHERE o.recipient = :'old' AND o.kind = 'address_changed' ORDER BY o.created_at;
SQL
```

Make sure that the message comes from the old address: answer it, and wait for a reply, because a sender is easy to forge. Then give the address back, sign everybody out of the account, and end the links that the stranger may have:

```bash
docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -v id=USER_ID -v old=OLD_ADDRESS -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
BEGIN;
UPDATE "user" SET email = lower(:'old'), email_verified_at = NULL,
  password = regexp_replace(password, '[^$]{32}([^$]{4})$', md5(random()::text) || '\1')
  WHERE id = :'id';
DELETE FROM session WHERE user_id = :'id';
DELETE FROM password_reset_token WHERE user_id = :'id';
DELETE FROM email_verification_token WHERE user_id = :'id';
DELETE FROM oauth_identity WHERE user_id = :'id';
COMMIT;
SQL
```

The old password works no more, because the stranger knew it. Tell the person to press "¿Olvidaste tu contraseña?" at the sign-in. If the account never had a password (`password` is empty) they use Google again, but only after you run `UPDATE "user" SET email_verified_at = now() WHERE id = 'USER_ID';`.

## Change secrets

| What leaked | What to change |
|---|---|
| `.env` | The database password, the Google secret and the password of the mail server |
| A backup that was not encrypted | Sign everybody out. Tell the players: it holds their emails and password hashes |
| The key of the backups | Make a new one, encrypt the copies again and delete the old copies |

**The database password.** Choose one with only letters and digits: `openssl rand -hex 24`. Put it into `.env` as `POSTGRES_PASSWORD`, and then:

```bash
docker compose up -d --wait db
docker compose exec -T db sh -c 'psql -v new="$POSTGRES_PASSWORD" -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
ALTER ROLE CURRENT_USER PASSWORD :'new';
SQL
docker compose up -d --wait
```

The data stays. Do not change `POSTGRES_USER` or `POSTGRES_DB`: they only count when the database is created.

**The Google secret.** Make a new one in the Google console, put it into `.env` as `GOOGLE_CLIENT_SECRET`, and run `docker compose up -d --wait`. Then delete the old one at Google.

**The password of the mail server.** Make a new one at your provider, put it into `.env` as `SMTP_PASSWORD`, run `docker compose up -d --wait`, and [send a test email](#emails).

**Sign everybody out.** Accounts sign in again. **Guests have no password: they lose their player and their games for ever.**

```bash
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
DELETE FROM session;
SQL
```

To keep the guests, sign out only the accounts: `DELETE FROM session USING "user" WHERE "user".id = user_id AND email IS NOT NULL;`

## What has been tried

On 27 December 2026, on copies of the game made for it. Whoever tries one of the open ones moves it up.

**Ran, and did what this page says:** start; restart with `HUP`; health; logs; `tools/backup` with `list`, `check` and other values for how many to keep; encrypt and decrypt; restore into an empty database, the refusal of one with data, and `--overwrite`; the update, with a change of the database; the database down and back; a damaged engine file and the new container that repairs it; finding and stopping a stuck game; new containers to delete the logs; the new database password.

**On 28 December 2026** `tools/check-restore` passed: running games went on after a restore with their cards, clocks and bots, and accounts, ratings and sessions were there. Damaged and half-written backups were refused before the game stopped, a restore that failed changed nothing, and old backups were deleted.

The same day somebody followed "Back up", "Restore", "Update" and "Go back" step by step on a copy, with a game that went on after each: a restore over data; a new folder with nothing but the code, `.env` and a backup; an old backup in a newer version; an update without a change of the database, with one, and with one that failed halfway; and the way back from each. The line for cron ran by hand, with the empty environment that cron gives.

**Has not run yet:**

- A restore on a really different machine, and a first build there without any cache.
- `docker builder prune`, `docker compose build --no-cache backend`, a full disk, `daemon.json`, and cron itself.
- A real `trap` of the engine, and damaged database files.
- Signing everybody out, and a new Google secret.
- Everything under [Emails](#emails) with a real mail provider, and giving an address back.
- Undoing a deactivation. `rename` and `deactivate` ran on a developer's machine, not in the container.
