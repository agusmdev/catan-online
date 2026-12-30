# Going online

There are two ways: [on Coolify](#on-coolify), or [on a server of your own](#on-a-server-of-your-own) without it. `comarca.example` stands for the address you choose, and `PUBLIC_IP` for the server's public address.

## On Coolify

Make a project with two resources, which share a Docker network of their own:

| Resource | What it is |
|---|---|
| `comarca-db` | Postgres 18.7. No public port. It is not part of the app, so a deploy or a deleted app does not touch the data |
| `comarca` | The app: `backend` and `frontend` from [docker-compose.coolify.yml](../docker-compose.coolify.yml), built from `main` |

Give the pages and the API an address each, such as `https://comarca.example` and `https://api.comarca.example`. The proxy of Coolify (Traefik) gets the certificates. If a name goes through the proxy of Cloudflare, Cloudflare can read that traffic.

To change an address, change it in Domains and in the variable below, and deploy again.

**Settings of the app** (Environment Variables):

| Variable | Value |
|---|---|
| `DB_URL` | The internal address that Coolify shows on the page of `comarca-db`, as it is. It holds the password: copy it there by hand, never through a chat or Git |
| `FRONTEND_URL` | The address of the pages |
| `VITE_API_BASE_URL` | The address of the API. Baked into the pages: after a change, deploy again |
| `SOURCE_URL` | The address of your source, if you changed the game: [README](../README.md#license) |
| `GOOGLE_*`, `SMTP_*`, `MAIL_*`, `SENTRY_DSN` | Optional, as in the [README](../README.md#root-env-variables). Without `SMTP_HOST` nobody can recover a password |

The app needs "Connect to predefined network", or it cannot reach the database. The database needs `max_connections = 200` and `log_error_verbosity = terse` in its Postgres configuration, as in `docker-compose.yml`.

**For many games**, as measured on another server ([how many it holds](#how-many-games-it-holds)):

| Where | Setting |
|---|---|
| `comarca-db`, memory limit | 1.5 GB. Each connection takes about 9 MB, and the rest keeps the tables at hand |
| App, `DB_CONNECTIONS` | `120`, as in the file: that much memory is for 120. Always below `max_connections` |
| App, `SERVER_PROCESSES` | `4` (the default there) from 6 processors on. With fewer, `2`: more processes than processors do not help |

**After the first deploy, check the address of the players.** Send a false one, and look for it in the log of the backend:

```bash
curl -s -H 'X-Forwarded-For: 203.0.113.7' https://api.comarca.example/health
```

`client_ip` must be your own address. If it is `203.0.113.7`, anybody can skip the limits: the proxy trusts what visitors write. If it is a private address, all players share one limit.

**Not the same as in the rest of the docs:**

- **There are no backups** until somebody adds a schedule in Coolify (the database, Backups). `tools/backup` works only with the `db` of `docker-compose.yml`.
- Traefik does not have the limits of [nginx.conf](nginx.conf) for slow requests and for connections of one address.
- The commands of the [runbook](RUNBOOK.md) that start with `docker compose` do not work there. Use the buttons, the logs and the terminal of Coolify.

## On a server of your own

The game runs in an account of its own with rootless Docker, and nginx lets players in over https. The internet sees ports 80 and 443. The pages, the API and the database listen on `127.0.0.1` only. You need administrator rights for some steps, a domain, a mail server if you want emails, and a Google client if people should be able to make accounts ([README](../README.md#google-sign-in)).

Type passwords only into the file `.env` on the server (step 2). The limits below are for a server with 6 processors and 12 GB of memory. The game takes at most 4 GB (database 1.5, server 2, pages 0.5), and its account gets 5, because updates are built there.

### Limits of this setup

- **One machine.** If it breaks, the game is away until somebody restores it elsewhere, and everything since the last copy on the second machine is lost: up to a day with the daily copy below. When only the data is damaged, it is up to an hour. An hourly copy (`40 * * * *`, and a second machine that fetches as often) makes both an hour.
- **Restarts.** During a restart or an update the game is away for a short time. Clocks stand still and games go on after it.
- **Other programs.** A separate account keeps them from the players' data, but they share one system: a hole in Linux would reach both. A small server only for the game is safer.
- **Load.** Count on [150 games at once](#how-many-games-it-holds). An attack that floods the line is not stopped by nginx.
- **People.** Somebody must read the reports about players every day, and install updates ([runbook](RUNBOOK.md)).

### How many games it holds

Measured on 28 and 29 December 2026 with `python -m tests.load` on a virtual server with 6 processors, alone, with a copy of the whole game. The limit: 95% of the moves reach the last player at the table within 0.15 s.

| Games at once | 4 processes | 2 processes |
|---|---|---|
| 100 | 0.03 s in a short run | 0.09 s in a short run |
| 150 | **0.05 s over 15 minutes** | 0.18 s, too slow |
| 200 | **0.16 s over 30 minutes, a little too slow** | 0.12 s, only 40 s measured |

- **Count on 150 games with 4 processes and 100 with 2.** The 100 rest on 40 to 90 seconds. That server was sometimes slower by itself for some minutes, and then even 150 games took 0.17 s for one minute.
- **For 200:** a server with processors of its own, or more of them. After that, fewer replays: each process still plays a finished game again for whoever opens its replay.
- **After a restart** with 200 games everybody was back within 34 s, and no move was lost.
- **With more** it takes no new games and tells people to try again in a moment. Those who play go on, but wait up to a second for a move.
- **Settings:** 4 processes need `BACKEND_MEMORY=2g`. A small server (2 to 4 processors) takes the defaults: 2 processes and 1 GB. The numbers for 2 processes are from that server too, so with fewer processors expect fewer games.
- **Not measured:** the internet, the proxy, other servers, and other programs working at the same time. With them it holds fewer games.

### The steps

**Nobody has tried steps 1 to 6, or "Undo", as a whole on a real server.** On copies, the start of the game, `tools/backup` and the encryption have worked. The changed nginx file passed only nginx's own check, in version 1.24, which Ubuntu installs. "Admin" is your account with `sudo`.

**1. The account and the limits** (admin)

```bash
sudo adduser --disabled-password --gecos "" comarca
sudo loginctl enable-linger comarca                    # its programs start with the machine
sudo systemctl set-property user-$(id -u comarca).slice MemoryMax=5G CPUWeight=300
sudo -iu comarca                                       # you are now "comarca", for step 2
```

**2. The game** (comarca). Use the address of this repository, or of your fork.

```bash
echo 'export XDG_RUNTIME_DIR=/run/user/$(id -u)' >> ~/.profile && . ~/.profile
dockerd-rootless-setuptool.sh install && docker context use rootless
git clone REPOSITORY_ADDRESS ~/comarca && cd ~/comarca
(umask 077; cp .env.example .env); openssl rand -hex 24    # prints a database password
nano .env
```

Change these lines in `.env`, and those for emails and Google if you use them:

```bash
ENVIRONMENT=production
LOG_FORMAT=json
FRONTEND_URL=https://comarca.example
VITE_API_BASE_URL=https://api.comarca.example
POSTGRES_PASSWORD=the one that was printed
SERVER_PROCESSES=4
BACKEND_MEMORY=2g
BACKEND_PORT=19095
FRONTEND_PORT=13000
DB_PORT=15432
```

```bash
docker compose up -d --build --wait
docker inspect -f '{{range .NetworkSettings.Networks}}{{.Gateway}}{{end}}' "$(docker compose ps -q backend)"
nano .env                                              # FORWARDED_ALLOW_IPS= the address it printed
docker compose up -d --wait && curl -s http://localhost:19095/health
```

**3. The name.** At your domain provider, add two A records, `comarca.example` and `api.comarca.example`, both to `PUBLIC_IP`. No AAAA record.

**4. The way in** (admin). Put your values in the first line. From here on the game is public.

```bash
D=comarca.example IP=PUBLIC_IP MAIL=you@example.com
sudo ufw allow 80/tcp && sudo ufw allow 443/tcp
sudo apt install nginx certbot python3-certbot-nginx
sudo certbot certonly --nginx -d $D -d api.$D -m $MAIL --agree-tos --deploy-hook "systemctl reload nginx"
sudo cat /home/comarca/comarca/docs/nginx.conf | sed -E -e '/^ *http2 on;/d' \
  -e "s/listen 443 ssl( default_server)?;/listen $IP:443 ssl http2\1;/" \
  -e "s/listen 80( default_server)?;/listen $IP:80\1;/" \
  -e "s/127.0.0.1:3000/127.0.0.1:13000/; s/127.0.0.1:9095/127.0.0.1:19095/; s/comarca\.example/$D/g" \
  | sudo tee /etc/nginx/conf.d/comarca.conf >/dev/null
sudo rm /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl restart nginx && sudo certbot renew --dry-run
```

**5. Backups** (comarca). Make the key as in the [runbook](RUNBOOK.md#copy-backups-to-another-place) and keep a copy of it elsewhere. Then `crontab -e`:

```
17 * * * * cd ~/comarca && tools/backup >>~/backup.log 2>&1 && curl -fsS -m 10 PING_URL >/dev/null
40 3 * * * umask 077; mkdir -p ~/offsite; gpg --batch --yes --pinentry-mode loopback --passphrase-file ~/.comarca-backup-key -o ~/offsite/latest.gpg --symmetric --cipher-algo AES256 "$(ls -t ~/comarca-backups/*.dump.gz | head -1)"
```

That is one backup an hour: 24 are kept, and one a day for 14 days. **A second machine of yours must fetch `offsite/latest.gpg` every day** over a private connection, and keep several. That part is not set up here.

**6. Alerts.** `PING_URL` comes from a service that writes to you when the hourly call stops, such as healthchecks.io. A second one, such as UptimeRobot, watches `https://comarca.example` and `https://api.comarca.example/health`. Set alerts for memory and disk too.

### Does it work?

- `ss -ltn` shows 80 and 443 only on `PUBLIC_IP`, and 13000, 19095 and 15432 only on `127.0.0.1`.
- From a phone without Wi-Fi: the page opens with a lock, and a guest finishes a game against bots while a friend plays from another network.
- `docker compose logs backend | grep client_ip` shows two different addresses for the two of you. If not, `FORWARDED_ALLOW_IPS` is wrong.
- `tools/backup list` shows a new file each hour. Once, restore one on another machine ([runbook](RUNBOOK.md#restore)).

### Undo

To close the game at once and keep everything: `sudo systemctl disable --now nginx`. To remove it all, from the last step to the first:

| Step | Undo |
|---|---|
| 6, 5 | Delete the watchers. As comarca `crontab -r`. **Copy the last backup away first if you want to keep the games** |
| 4 | `sudo certbot delete --cert-name comarca.example`, `sudo apt purge nginx nginx-common certbot python3-certbot-nginx && sudo apt autoremove`, `sudo ufw delete allow 80/tcp`, `sudo ufw delete allow 443/tcp` |
| 3 | Delete the two records |
| 2 | As comarca: `cd ~/comarca && docker compose down -v` (**deletes all games and accounts**), `dockerd-rootless-setuptool.sh uninstall`, `rootlesskit rm -rf ~/.local/share/docker` |
| 1 | `sudo systemctl revert user-$(id -u comarca).slice`, `sudo loginctl disable-linger comarca`, `sudo loginctl terminate-user comarca`, `sudo deluser --remove-home comarca` |
