"""Build ``libengine.so`` from this checkout's ``engine/``, for work outside Docker.

``python -m app.engine`` prints the folder that holds it. The server does the
same at start-up when ``ENGINE_LIBRARY_DIR`` is empty, so nobody builds by hand.

A build is kept in ``~/.cache/comarca-libengine`` under a hash of everything it was
made from. A changed source is another hash, so a stale library is never found, and
checkouts with the same engine share one build. Docker images do not use this
module: ``backend/Dockerfile`` builds the library in a stage of its own.

Every build writes the checksum of the library next to it, as ``sha256sum`` does.
Only a library that matches it is loaded or kept: see ``damage``.
"""

import contextlib
import fcntl
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import get_args

from app.engine.contract import RulesVersion

LIBRARY = "libengine.so"
CHECKSUM = f"{LIBRARY}.sha256"
CURRENT_RULES_VERSION: int = get_args(RulesVersion)[0]
ENGINE_SOURCE = Path(__file__).resolve().parents[3] / "engine"
_KEEP_BUILDS = 20
_COMMAND = ["blood", "build", "engine", "--release", "--emit", "cdylib", "-o", LIBRARY]


class BuildError(Exception):
    """The library could not be built. The message says why."""


def damage(folder: Path) -> str | None:
    """Return what is wrong with the library in ``folder``, or None.

    The system's loader believes any file: half a library stops the whole process
    with a bus error. So nothing is loaded before this says None.
    """
    try:
        expected = (folder / CHECKSUM).read_text().split()[:1]
        found = hashlib.sha256((folder / LIBRARY).read_bytes()).hexdigest()
    except (OSError, ValueError) as exc:
        return f"{type(exc).__name__}: {exc}"
    return None if expected == [found] else f"{folder / LIBRARY} fails its checksum"


def source_files() -> list[Path]:
    """Return what the library is made from, relative to ``engine/``. No tests."""
    files = [
        file
        for path in ENGINE_SOURCE.rglob("*.blood")
        if not path.name.endswith("_tests.blood")
        and (file := path.relative_to(ENGINE_SOURCE)).parts[0] != "dist"
    ]
    return sorted([*files, Path("toolchain/Dockerfile")])


def copy_sources(target: Path) -> None:
    for file in source_files():
        (target / file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ENGINE_SOURCE / file, target / file)


def compile_library(folder: Path) -> Path:
    """Build the sources in ``folder`` with the pinned Blood, or with its image."""
    version = _pinned_blood()
    tools = (
        os.environ.get("COMARCA_TOOLS") or Path.home() / ".local/share/comarca-tools"
    )
    path = f"{os.environ.get('PATH', '')}{os.pathsep}{Path(tools) / 'bin'}"
    if _has_tools(version, path):
        env = {**os.environ, "PATH": path, "BLOOD_CPU": "generic"}
        _run(_COMMAND, cwd=folder, env=env)
    elif shutil.which("docker"):
        # The same image and cache as engine/verify.sh.
        image = f"comarca-engine:{version}"
        cache = Path.home() / ".cache/comarca-engine"
        cache.mkdir(parents=True, exist_ok=True)
        _run(["docker", "build", "-q", "-t", image, str(ENGINE_SOURCE / "toolchain")])
        user = f"{os.getuid()}:{os.getgid()}"
        mounts = ["-v", f"{cache}:/cache", "-v", f"{folder}:/src", "-w", "/src"]
        run = ["docker", "run", "--rm", "--user", user, "-e", "HOME=/cache", *mounts]
        _run([*run, image, *_COMMAND])
    else:
        raise BuildError(
            f"Building the rules engine needs Blood {version} and clang "
            "(run tools/setup-machine), or Docker"
        )
    return folder / LIBRARY


def built_library_dir() -> Path:
    """Return a folder laid out as ``ENGINE_LIBRARY_DIR``, building it if needed."""
    if not ENGINE_SOURCE.is_dir():
        raise BuildError(
            f"ENGINE_LIBRARY_DIR is not set and {ENGINE_SOURCE} is missing"
        )
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    cache /= "comarca-libengine"
    # First without writing anything: the cache may be read-only.
    found = cache / _source_hash(ENGINE_SOURCE)
    if _is_good(found):
        return found
    cache.mkdir(parents=True, exist_ok=True)
    # One build at a time: test workers start together and want the same one.
    with (cache / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # Whoever made these is dead, or it would hold the lock.
        for abandoned in cache.glob("new-*"):
            shutil.rmtree(abandoned, ignore_errors=True)
        with tempfile.TemporaryDirectory(dir=cache, prefix="new-") as temporary:
            source, result = Path(temporary, "source"), Path(temporary, "result")
            # Hash the copy that is built: someone may be editing the originals.
            copy_sources(source)
            found = cache / _source_hash(source)
            if _is_good(found):
                return found
            library = compile_library(source)
            versioned = result / str(CURRENT_RULES_VERSION)
            versioned.mkdir(parents=True)
            shutil.move(library, versioned / LIBRARY)
            digest = hashlib.sha256((versioned / LIBRARY).read_bytes()).hexdigest()
            (versioned / CHECKSUM).write_text(f"{digest}  {LIBRARY}\n")
            if found.exists():
                # Moved, not written over: a running server may have it in memory.
                found.rename(Path(temporary, "damaged"))
            result.rename(found)
        builds = [path for path in cache.iterdir() if path.is_dir()]
        builds.sort(key=lambda path: path.stat().st_mtime, reverse=True)
        for old in builds[_KEEP_BUILDS:]:
            shutil.rmtree(old, ignore_errors=True)
        return found


def _is_good(build: Path) -> bool:
    if damage(build / str(CURRENT_RULES_VERSION)) is not None:
        return False
    with contextlib.suppress(OSError):  # a read-only cache deletes nothing either
        os.utime(build)  # the newest builds are kept
    return True


def _source_hash(folder: Path) -> str:
    digest = hashlib.sha256(Path(__file__).read_bytes())
    for file in source_files():
        content = (folder / file).read_bytes()
        digest.update(f"{file} {len(content)}\n".encode() + content)
    return digest.hexdigest()[:32]


def _pinned_blood() -> str:
    dockerfile = (ENGINE_SOURCE / "toolchain/Dockerfile").read_text()
    match = re.search(r"--version (\d+\.\d+\.\d+)", dockerfile)
    if match is None:
        raise BuildError("engine/toolchain/Dockerfile pins no Blood version")
    return match.group(1)


def _has_tools(version: str, path: str) -> bool:
    blood = shutil.which("blood", path=path)
    if blood is None or shutil.which("clang", path=path) is None:
        return False
    found = subprocess.run(
        [blood, "--version"], capture_output=True, text=True, check=False
    )
    return found.stdout.split()[1:2] == [version]


def _run(
    command: list[str], cwd: Path | None = None, env: dict[str, str] | None = None
) -> None:
    done = subprocess.run(
        command, cwd=cwd, env=env, capture_output=True, text=True, check=False
    )
    if done.returncode != 0:
        output = (done.stdout + done.stderr).strip()
        raise BuildError(f"`{' '.join(command)}` failed:\n{output}")
