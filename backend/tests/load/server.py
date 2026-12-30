"""The whole game as in production: ``docker-compose.yml`` with the settings that
``docs/DEPLOY.md`` gives, as a project of its own on free ports of this machine.

So the limits of memory, the two server processes, the Postgres that waits for its disk
and the way through Docker's network are those of the real server.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import subprocess
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from tests.e2e.stack import BACKEND_DIR, _free_port
from tests.load.machine import children_of

PROJECT = "comarca-load"
SERVICES = ("backend", "db", "frontend")
# What the pages of this server are called. Nothing is asked of that address.
ORIGIN = "https://comarca.example"
# Nothing else of this shell may change what compose starts.
_KEPT = ("PATH", "HOME", "USER", "LANG", "XDG_RUNTIME_DIR", "DOCKER_HOST")
_METRICS_PORT = 9464
_PLAIN = re.compile(r"(\S+ \S+) \| (WARNING|ERROR|CRITICAL) +\| .* - (.*)")
_METRICS = "import sys, urllib.request as r; sys.stdout.write(r.urlopen('http://127.0.0.1:%d/metrics', timeout=5).read().decode())"


class Stack:
    """``tree``: another checkout to take the game from, to compare two versions.
    ``settings``: what to change in its ``.env``."""

    def __init__(
        self, folder: Path, settings: dict[str, str], tree: Path | None
    ) -> None:
        self._folder = folder
        self._tree = tree or BACKEND_DIR.parent
        self._env_file = folder / "server.env"
        self._settings = settings
        self._password = secrets.token_hex(24)
        self._ports = {
            name: _free_port() for name in ("BACKEND_PORT", "FRONTEND_PORT", "DB_PORT")
        }
        self.base_url = f"http://127.0.0.1:{self._ports['BACKEND_PORT']}"
        self.pages_url = f"http://127.0.0.1:{self._ports['FRONTEND_PORT']}"
        self.db_url = (
            f"postgresql://app:{self._password}@127.0.0.1:{self._ports['DB_PORT']}/app"
        )
        self._logged_until = time.time()

    def compose(self, *arguments: str, check: bool = True) -> str:
        done = subprocess.run(
            ["docker", "compose", "-p", PROJECT, "--env-file", str(self._env_file)]
            + ["-f", str(self._tree / "docker-compose.yml"), *arguments],
            env={name: os.environ[name] for name in _KEPT if name in os.environ},
            capture_output=True,
            text=True,
        )
        if check and done.returncode:
            raise RuntimeError(f"docker compose {arguments[0]}: {done.stderr[-2000:]}")
        return done.stdout

    def start(self) -> None:
        self._write_settings({})
        if self.compose("ps", "-aq").strip():
            raise RuntimeError(
                f"Another load test runs, or one was cut off: docker compose -p {PROJECT} ps"
            )
        self._logged_until = time.time()
        self.compose("up", "-d", "--build", "--wait")
        # As in docs/DEPLOY.md: the proxy is seen under this address. Here the load
        # makers are the proxy, and say which person each connection belongs to.
        gateways = "{{range .NetworkSettings.Networks}}{{.Gateway}}{{end}}"
        gateway = self._inspect("backend", gateways)
        self._write_settings({"FORWARDED_ALLOW_IPS": gateway})
        self.compose("up", "-d", "--wait")

    def _write_settings(self, more: dict[str, str]) -> None:
        settings = {
            "ENVIRONMENT": "production",
            "LOG_FORMAT": "json",
            "EMAIL_SIGN_UP": "true",
            "FRONTEND_URL": ORIGIN,
            "VITE_API_BASE_URL": "https://api.comarca.example",
            "POSTGRES_PASSWORD": self._password,
            "METRICS_PORT": str(_METRICS_PORT),
            **{name: str(port) for name, port in self._ports.items()},
            **self._settings,
            **more,
        }
        self._env_file.touch(mode=0o600)
        lines = [f"{name}={value}\n" for name, value in settings.items()]
        self._env_file.write_text("".join(lines))

    def _inspect(self, service: str, what: str) -> str:
        container = self.compose("ps", "-q", service).strip()
        return subprocess.run(
            ["docker", "inspect", "-f", what, container],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    def pid(self, service: str) -> int:
        """The first process of a container, as this machine numbers it."""
        return int(self._inspect(service, "{{.State.Pid}}"))

    def server_pids(self) -> list[int]:
        """The processes that players talk to, without their supervisor."""
        return children_of(self.pid("backend"))

    # --- What can happen to it ----------------------------------------------

    def lose_one_process(self) -> None:
        """One server process ends without a word, as when Linux needs its memory."""
        status = Path(f"/proc/{self.server_pids()[0]}/status").read_text()
        inside = re.findall(r"^NSpid:.*\s(\d+)$", status, re.MULTILINE)[0]
        self.compose("exec", "-T", "backend", "sh", "-c", f"kill -9 {inside}")

    def restart(self) -> None:
        """Stop the server and start it again, as an update does."""
        self.compose("restart", "backend")

    def renew(self) -> None:
        """Replace the processes one generation at a time (docs/RUNBOOK.md)."""
        self.compose("kill", "-s", "HUP", "backend")

    # --- What it says -------------------------------------------------------

    def metrics(self) -> dict[str, str]:
        """What each process counts about itself, as Prometheus reads it."""
        return {
            f"server {number + 1}": self.compose(
                *("exec", "-T", "backend", "python", "-c"),
                _METRICS % (_METRICS_PORT + number),
                check=False,
            )
            for number in range(int(self._settings.get("SERVER_PROCESSES", "2")))
        }

    def save_log(self) -> None:
        """Add what is new in the log of the server to our copy. Docker keeps 50 MB."""
        since, self._logged_until = self._logged_until, time.time()
        between = ("--since", f"{since:.3f}", "--until", f"{self._logged_until:.3f}")
        text = self.compose("logs", "--no-log-prefix", *between, "backend", check=False)
        with (self._folder / "server.log").open("a") as file:
            file.write(text)

    def remove(self) -> None:
        """Remove the containers, the data and the network of this project only."""
        self.compose("down", "-v", "--remove-orphans", "--timeout", "15", check=False)
        self._env_file.unlink(missing_ok=True)


def complaints(log: Path) -> list[tuple[float, str]]:
    """When the server logged a warning or worse, and what."""
    found = []
    for line in log.read_text().splitlines() if log.exists() else []:
        if plain := _PLAIN.match(line):  # The supervisor writes it like this.
            moment = datetime.fromisoformat(plain[1]).replace(tzinfo=UTC)
            found.append((moment.timestamp(), f"{plain[2]} {plain[3]}"))
        if not line.startswith("{"):
            continue
        record = json.loads(line)["record"]
        if record["level"]["no"] >= 30:
            text = f"{record['level']['name']} {record['message']}"[:200]
            status = record["extra"].get("status_code")
            found.append(
                (record["time"]["timestamp"], f"{text} {status or ''}".strip())
            )
    return found


def count(items: list[str]) -> dict[str, int]:
    return dict(Counter(items).most_common())
