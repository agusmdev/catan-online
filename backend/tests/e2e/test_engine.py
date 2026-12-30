"""The library of the rules engine when its file is damaged, missing or not writable.

The server must run without it and say so. The working engine is reached through the
games (test_play*.py) and GET /health (test_platform.py).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import httpx
import pytest

from tests.e2e.helpers import DEFAULT_PASSWORD, unique_email
from tests.e2e.stack import BACKEND_DIR, LiveServer, server_environment

if TYPE_CHECKING:
    from tests.e2e.stack import Database


def build(cache: Path | None = None) -> Path:
    """Run ``python -m app.engine``, in a cache of its own, and return its folder."""
    env = dict(os.environ)
    if cache:
        # Blood keeps its own cache, or it would compile everything again.
        usual = Path(env.get("XDG_CACHE_HOME") or Path.home() / ".cache")
        env.setdefault("BLOOD_CACHE_DIR", str(usual / "blood"))
        env["XDG_CACHE_HOME"] = str(cache)
    done = subprocess.run(
        [sys.executable, "-m", "app.engine"],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return Path(done.stdout.strip())


@pytest.fixture
def built(tmp_path: Path) -> Path:
    """Return a copy of the build in a cache of its own: ``<cache>/<hash>``."""
    original = build()
    return shutil.copytree(
        original, tmp_path / "cache/comarca-libengine" / original.name
    )


def cut_in_half(library: Path) -> bytes:
    """Damage a library as a full disk or a stopped copy does. Return the good one."""
    good = library.read_bytes()
    library.write_bytes(good[: len(good) // 2])
    return good


def test_server_with_half_a_library_says_so_once_and_keeps_accounts(
    database: Database, built: Path
) -> None:
    # The loader of the system would stop the whole process with a bus error.
    good = cut_in_half(built / "1/libengine.so")
    server = LiveServer(
        {**server_environment(database.url), "ENGINE_LIBRARY_DIR": str(built)}
    )
    server.start(ready_status=503)
    try:
        for _ in range(5):
            health = httpx.get(f"{server.base_url}/health")
            assert health.status_code == 503
            assert health.json()["engine"] == {
                "status": "unavailable",
                "rules_version": 1,
                "traps": 0,
            }
        # Asked every few seconds, so these are not errors: the alert below is.
        asked = [e for e in server.log.events() if e.get("path") == "/health"]
        assert {e["level"] for e in asked} == {"WARNING"}

        registered = httpx.post(
            f"{server.base_url}/auth/register",
            json={
                "email": unique_email(),
                "raw_password": DEFAULT_PASSWORD,
                "display_name": "E2E User",
            },
        )
        assert registered.status_code == 201, registered.text

        # A repaired file works at once, with no restart.
        (built / "1/libengine.so").write_bytes(good)
        assert httpx.get(f"{server.base_url}/health").status_code == 200
        server.log.wait_for(lambda event: event.get("alert") == "engine_recovered")
        # One alert for all the time it was broken, not one for each question.
        alerts = [e for e in server.log.events() if e.get("alert") == "engine_fault"]
        assert [(a["level"], a["fault"]) for a in alerts] == [
            ("ERROR", "broken_library")
        ]
    finally:
        server.stop()


def test_a_library_without_its_checksum_is_not_loaded(
    database: Database, built: Path
) -> None:
    (built / "1/libengine.so.sha256").unlink()
    server = LiveServer(
        {**server_environment(database.url), "ENGINE_LIBRARY_DIR": str(built)}
    )
    server.start(ready_status=503)
    server.stop()


def test_a_damaged_build_is_made_again_and_leftovers_go(built: Path) -> None:
    cache = built.parent
    good = cut_in_half(built / "1/libengine.so")
    (cache / "new-killed/source").mkdir(parents=True)

    assert build(cache.parent) == built

    assert len((built / "1/libengine.so").read_bytes()) == len(good)
    checked = subprocess.run(
        ["sha256sum", "--check", "libengine.so.sha256"], cwd=built / "1", check=False
    )
    assert checked.returncode == 0
    assert sorted(path.name for path in cache.iterdir()) == sorted([built.name, "lock"])


def test_a_read_only_cache_with_the_build_is_enough(built: Path) -> None:
    cache = built.parent
    cache.chmod(0o555)
    try:
        assert build(cache.parent) == built
    finally:
        cache.chmod(0o755)
