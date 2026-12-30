"""Land this worktree's commits on main. Run it as `tools/land`.

The slow checks take turns: one lock for each machine. A landing that waits for its turn puts
its commits in a queue (`.git/landings/`). Whoever gets the lock takes all of the queue, puts the
commits one after the other on top of main, checks the result once and pushes it.

Nothing is pushed unless the checks passed on exactly that content. When they fail, the failed
part runs again on fewer of the commits until it is clear whose they are. Those get the output,
and the others are checked again without them.

The checks run in a worktree of their own next to the main checkout (`<checkout>-land`), so the
worktree of an agent does not change while it waits. They run in a process of their own, which
does not depend on the `tools/land` that started it. A landing that is killed before its commits
are in a run leaves the queue. After that the run goes on for the others and lands its commits
too. When nobody waits for a run any more, it stops, and the lock is free. The lock is the file
`land.lock`.

`tools/test-land` tests all of this on throwaway repositories.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import NoReturn

MOST_TOGETHER = 8
ATTEMPTS = 5  # times that main may move under the checks
HALF = max(1, (os.cpu_count() or 2) // 2)
UNSURE = 99  # exit code of a repeated check that could not tell

# ---- What runs for which files ------------------------------------------------------------

LOCKED = r"^(engine|backend|frontend)/"  # these have slow checks, so they take turns
# One command a line: `set -e` does not stop at a failure inside `a && b`.
BACKEND_LINT = """
cd backend
uv sync -q --locked
uv run ruff check .
uv run ruff format --check .
"""
# CI's browser suite checks this too. Here it costs nothing and keeps main green.
ERROR_TEXTS = r"""
bad=0
for code in $(grep -rhoE 'error_code(: str)? ?= ?"[a-z_]+"' backend/app | grep -oE '[a-z_]+"$' | tr -d '"' | sort -u); do
  grep -qE "^ +$code:" frontend/src/i18n/es/errors.ts || {
    echo "error code $code has no Spanish text: add it to byCode in frontend/src/i18n/es/errors.ts"; bad=1; }
done
exit $bad
"""
# name: (files that need it, files that do not need it again, command)
CHECKS = {
    "engine": (r"^engine/", None, "engine/verify.sh"),
    # The server builds the engine in its own way. The backend suite covers it when it runs too.
    "engine-library": (
        r"^engine/",
        r"^backend/",
        "cd backend\nuv sync -q --locked\nuv run python -m app.engine >/dev/null",
    ),
    "backend": (r"^backend/", None, f"{BACKEND_LINT}uv run pytest -q -n {HALF}"),
    "frontend": (
        r"^frontend/",
        None,
        "cd frontend\nbun install --frozen-lockfile >/dev/null\nbun run lint\nbun run format:check\nbun run typecheck",
    ),
    "contracts": (
        r"^(contracts/|tools/contracts|backend/app/engine/contract.py|frontend/src/lib/engine/contract.ts)",
        None,
        "tools/contracts --check",
    ),
    "art": (r"^(assets/|frontend/public/|frontend/src/lib/art\.ts)", None, "assets/pack --check"),
    "models": (
        r"^(assets/src3d/|assets/pack3d|assets/LICENSES|frontend/public/assets3d/)",
        None,
        "assets/pack3d --check",
    ),
    "sounds": (
        r"^(assets/sound/|assets/packsound|frontend/src/features/game/sound/files/)",
        None,
        "assets/packsound --check",
    ),
    "error-texts": (r"^backend/", None, ERROR_TEXTS),
}
# When main moves: a landing that touches the key ran checks that read the files in the value.
READ_BY = {
    r"^engine/": r"^(engine/|contracts/|backend/app/engine/)",
    r"^backend/": r"^(backend/|engine/|contracts/|docker-compose)",
    r"^frontend/": r"^(frontend/|engine/|contracts/|assets/)",
    r"^(contracts/|tools/contracts)": r"^(contracts/|tools/contracts|engine/|backend/|frontend/)",
    r"^assets/": r"^(assets/|frontend/)",
}


def touches(files: list[str], pattern: str) -> bool:
    return any(re.search(pattern, file) for file in files)


def checks_for(files: list[str]) -> list[str]:
    return [
        name
        for name, (needs, covered, _) in CHECKS.items()
        if touches(files, needs) and not (covered and touches(files, covered))
    ]


def affects_checks(incoming: list[str], landing: list[str]) -> bool:
    """Can the files that arrived on main change the result of the checks of this landing?"""
    return any(touches(landing, mine) and touches(incoming, reads) for mine, reads in READ_BY.items())


# ---- Git ----------------------------------------------------------------------------------

held: tuple[int, ...] = ()  # the lock. Processes that use the shared worktree hold it too.


def say(text: str) -> None:
    print(f"land: {text}", flush=True)


def die(text: str) -> NoReturn:
    sys.exit(f"land: {text}")


def git(tree: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        # No housekeeping in the background: it would keep the lock.
        ["git", "-c", "gc.auto=0", "-c", "maintenance.auto=false", "-C", str(tree), *args],
        capture_output=True, text=True, errors="replace", pass_fds=held, check=False,
    )  # fmt: skip
    if check and result.returncode != 0:
        die(f"git {' '.join(args)} failed:\n{result.stderr.strip()}")
    return result


def commit(tree: Path, name: str) -> str:
    return git(tree, "rev-parse", "--verify", f"{name}^{{commit}}").stdout.strip()


def fetch(tree: Path) -> str:
    """Fetch and return the commit of main. Use that: other agents move `origin/main` any time."""
    for attempt in range(5):
        # Two fetches at once in one repository can take the same ref from each other.
        result = git(tree, "fetch", "-q", "origin", "main", check=attempt == 4)
        if result.returncode == 0:
            break
        time.sleep(1 + attempt)
    return commit(tree, "origin/main")


def changed_files(tree: Path, base: str, tip: str) -> list[str]:
    return git(tree, "diff", "--name-only", "-z", base, tip).stdout.split("\0")[:-1]


def raw_changes(output: str) -> list[tuple[str, str, str]]:
    """(blob before, blob after, path) of each line of `--raw --no-abbrev --no-renames`."""
    found = []
    for line in output.splitlines():
        if line.startswith(":"):
            fields, path = line.split("\t", 1)
            found.append((*fields.split()[2:4], path))
    return found


def undoes_work(tree: Path, base: str, tip: str) -> str:
    """A commit built on an old tree would silently undo other people's work. Say which files."""
    raw = ("--raw", "--no-abbrev", "--no-renames")
    history = git(tree, "log", *raw, "--format=", base).stdout
    known = {(blob, path) for old, new, path in raw_changes(history) for blob in (old, new)}
    mine = raw_changes(git(tree, "diff", *raw, "--diff-filter=AM", base, tip).stdout)
    old = sorted({path for _, blob, path in mine if (blob, path) in known})
    if old:
        return f"these files go back to an old version of main: {' '.join(old)}"
    names = ("--name-only", "--no-renames")
    gone = set(git(tree, "diff", *names, "--diff-filter=D", base, tip).stdout.splitlines())
    new = set(git(tree, "log", "-30", *names, "--diff-filter=A", "--format=", base).stdout.splitlines())
    if gone & new:
        return f"this deletes files that were just added to main: {' '.join(sorted(gone & new)[:5])}"
    return ""


# ---- The queue ----------------------------------------------------------------------------


@dataclass
class Request:
    """The commits of one worktree. Its files are `<id>` and, with that name, `.news` (lines for
    who waits), `.pushing` (what is on its way to main) and `.done` (the result)."""

    file: Path
    head: str
    name: str
    old_files: bool

    @classmethod
    def add(cls, folder: Path, tree: Path) -> tuple[Request, int]:
        """Join the queue. The request counts while this process holds the lock on its file."""
        head = commit(tree, "HEAD")
        subject = git(tree, "log", "-1", "--format=%s", head).stdout.strip()
        # A name with a dot first is not in the queue yet.
        draft = folder / f".{time.time_ns()}-{os.getpid()}"
        alive = os.open(draft, os.O_CREAT | os.O_RDWR, 0o600)
        fcntl.flock(alive, fcntl.LOCK_EX)
        fields = {
            "head": head,
            "name": f"{tree.name} ({subject})",
            "old_files": bool(os.environ.get("LAND_OLD_FILES")),
        }
        os.write(alive, json.dumps(fields).encode())
        return cls(draft.rename(folder / draft.name[1:]), **fields), alive

    @classmethod
    def waiting(cls, folder: Path) -> list[Request]:
        """The queue, oldest first, without what a killed landing left."""
        found = []
        for file in sorted(folder.iterdir()):
            if file.is_file() and not file.suffix and not file.name.startswith("."):
                request = cls(file, **json.loads(file.read_text()))
                if request.alive():
                    if not request.result():
                        found.append(request)
                else:
                    request.remove()
        return found

    def sibling(self, suffix: str) -> Path:
        return self.file.with_name(self.file.name + suffix)

    def alive(self) -> bool:
        try:
            with self.file.open() as file:
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        except FileNotFoundError:
            pass
        return False

    def tell(self, text: str) -> None:
        with self.sibling(".news").open("a") as news:
            news.write(f"{text}\n")

    def news(self, seen: int) -> int:
        """Print what is new since line `seen` and return the number of lines."""
        news = self.sibling(".news")
        lines = news.read_text().splitlines() if news.exists() else []
        for line in lines[seen:]:
            say(line)
        return len(lines)

    def finish(self, landed: str = "", problem: str = "", output: str = "") -> None:
        draft = self.sibling(".new")
        draft.write_text(json.dumps({"landed": landed, "problem": problem, "output": output}))
        draft.rename(self.sibling(".done"))

    def result(self) -> dict[str, str]:
        try:
            return json.loads(self.sibling(".done").read_text())
        except FileNotFoundError:
            return {}

    def remove(self) -> None:
        for suffix in ("", ".new", ".news", ".pushing", ".done"):
            self.sibling(suffix).unlink(missing_ok=True)


@dataclass
class Part:
    """The commits of one request, in their place on top of main and of the parts before."""

    request: Request
    tip: str
    files: list[str]


def tell(parts: list[Part], text: str) -> None:
    for part in parts:
        part.request.tell(text)


# ---- Checks -------------------------------------------------------------------------------

# Each check has a process group of its own. SIGTERM asks all of it to stop, and what is still
# there after 15 s is killed. The kernel sends that signal also when the landing itself is killed.
GROUP = r"""
stop() {
  trap '' TERM
  kill -TERM 0
  for _ in $(seq 75); do kill -0 "$body" 2>/dev/null || break; sleep 0.2; done
  kill -KILL 0
}
trap stop TERM
if [ -x tools/setup-machine ]; then eval "$(tools/setup-machine --env)"; fi
bash -euo pipefail -c "$1" &
body=$!
wait "$body"
"""


@dataclass
class Checks:
    """Commands that run side by side, each with a log."""

    tree: Path
    logs: Path
    commands: dict[str, str]
    running: dict[str, subprocess.Popen[bytes]] = field(default_factory=dict)
    codes: dict[str, int] = field(default_factory=dict)

    def __enter__(self) -> Checks:
        self.logs.mkdir(parents=True, exist_ok=True)
        for name, command in self.commands.items():
            with (self.logs / name).open("wb") as log:
                self.running[name] = subprocess.Popen(
                    ["setpriv", "--pdeathsig", "TERM", "bash", "-c", GROUP, "land-check", command],
                    cwd=self.tree, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                    start_new_session=True, pass_fds=held,
                )  # fmt: skip
        return self

    def __exit__(self, *_: object) -> None:
        for process in self.running.values():
            process.terminate()
        for process in self.running.values():
            process.wait()

    def poll(self) -> bool:
        """Is something still running?"""
        for name, process in list(self.running.items()):
            code = process.poll()
            if code is not None:
                self.codes[name] = code
                del self.running[name]
        return bool(self.running)

    def failed(self) -> list[str]:
        return [name for name, code in self.codes.items() if code != 0]

    def log(self, name: str) -> str:
        return (self.logs / name).read_text(errors="replace")


def repeat_command(tree: Path, name: str, tests: list[str]) -> str:
    """A command that fails if the commits in `tree` have the failure that check `name` found.

    It decides who is told about the failure, never what lands. For the backend suite it is
    the failed tests that exist in these commits. When no test failed (two migrations with one
    parent, for example), one small test file shows if the suite starts.
    """
    if name != "backend":
        return CHECKS[name][2]
    backend = tree / "backend"
    if not tests:
        files = sorted(backend.glob("tests/e2e/test_*.py"), key=lambda file: file.stat().st_size)
        start = f"uv run pytest -q -n 1 {files[0].relative_to(backend)}" if files else ""
        return BACKEND_LINT + start
    here = []
    for test in tests:
        file, _, function = test.partition("::")
        function = function.partition("[")[0].rpartition("::")[2]
        if not (backend / file).is_file():
            continue
        # A file that cannot be imported fails as a whole, without a function.
        if not function or f"def {function}(" in (backend / file).read_text():
            here.append(test)
    if not here:
        return BACKEND_LINT
    # pytest answers 4 when a test does not exist here, for example with these parameters.
    return (
        f"{BACKEND_LINT}code=0\nuv run pytest -q -n {min(HALF, len(here))} {shlex.join(here)} || code=$?\n"
        f"if [ $code = 4 ]; then exit {UNSURE}; fi\nexit $code"
    )


# ---- Landing ------------------------------------------------------------------------------


class Landing:
    """Puts requests on main from the worktree `tree`. `folder` holds the queue and the logs."""

    def __init__(self, tree: Path, folder: Path, *, shared: bool) -> None:
        self.tree, self.folder, self.shared = tree, folder, shared
        self.most = MOST_TOGETHER

    def build(self, requests: list[Request], main: str) -> list[Part]:
        """Put the commits of each request on top of the ones before. One that cannot go is told."""
        parts: list[Part] = []
        for request in requests:
            base = parts[-1].tip if parts else main
            if self.shared:
                git(self.tree, "checkout", "-q", "--force", "--detach", request.head)
            conflict = self.rebase(base)
            if conflict and parts:
                # Main may take it, and then it is only in the way of the parts before. It waits
                # for the next turn: if they land, it is a conflict with main.
                git(self.tree, "checkout", "-q", "--force", "--detach", request.head)
                conflict = self.rebase(main)
                if not conflict:
                    continue
            if conflict:
                request.finish(problem=f"conflict with main in {conflict}: rebase by hand, then run again")
                continue
            tip = commit(self.tree, "HEAD")
            files = changed_files(self.tree, base, tip)
            if not files:
                more = git(self.tree, "rev-list", "-1", f"{main}..{request.head}").stdout
                request.finish(problem=f"nothing to land{': main has these commits already' if more else ''}")
                continue
            undone = "" if request.old_files else undoes_work(self.tree, base, tip)
            if undone:
                request.finish(problem=f"{undone} (set LAND_OLD_FILES=1 only if you mean it)")
                continue
            parts.append(Part(request, tip, files))
        return parts

    def rebase(self, base: str) -> str:
        """Rebase what is checked out. On a conflict undo it and return the files."""
        result = git(self.tree, "rebase", "-q", base, check=False)
        if result.returncode == 0:
            return ""
        files = git(self.tree, "diff", "--name-only", "--diff-filter=U", check=False).stdout.split()
        git(self.tree, "rebase", "--abort", check=False)
        return " ".join(files) or f"a commit ({result.stderr.strip()})"

    def show(self, revision: str) -> None:
        """Check out exactly this commit, without files that an earlier check left."""
        if self.shared:
            git(self.tree, "checkout", "-q", "--force", "--detach", revision)
            git(self.tree, "clean", "-fdq")
            shutil.rmtree(self.tree / "engine/dist", ignore_errors=True)  # ignored by Git

    def land(self, me: Request) -> None:
        """Work until `me` has a result or is gone. Others in the queue land with it."""
        moved = 0
        while me.alive() and not me.result():
            main = fetch(self.tree)
            requests = self.unfinished(me)
            parts = self.build(requests[: self.most], main)
            if me.result():
                return
            if not parts and any(request.result() for request in requests):
                continue
            if not parts:
                die("found nothing to check, and that should not happen: run again")
            if moved == ATTEMPTS:
                me.finish(problem="main kept moving: run again")
                return
            if self.check(parts, main) and not self.push(parts, main):
                moved += 1

    def unfinished(self, me: Request) -> list[Request]:
        if not self.shared:
            return [me]
        requests = []
        for request in Request.waiting(self.folder):
            pushing = request.sibling(".pushing")
            if pushing.exists():
                # An earlier landing was killed around its push. Did this one get to main?
                tip = pushing.read_text()
                if git(self.tree, "merge-base", "--is-ancestor", tip, "origin/main", check=False).returncode == 0:
                    request.finish(landed=tip)
                    continue
                pushing.unlink()
            requests.append(request)
        return requests

    def check(self, parts: list[Part], main: str) -> bool:
        """Run the checks once for all parts. If they fail, tell whose fault it is."""
        names = checks_for([file for part in parts for file in part.files])
        if not names:
            return True
        together = len(parts) > 1
        what = " + ".join(part.request.name for part in parts)
        logs = self.folder / "logs"
        tell(parts, f"checking {what}: {', '.join(names)} (output in {logs})")
        if self.shared and not self.wait_for_memory(parts):
            return False
        self.show(parts[-1].tip)
        failures = self.tree / "backend/.pytest_cache/v/cache/lastfailed"
        failures.unlink(missing_ok=True)
        with Checks(self.tree, logs, {name: CHECKS[name][2] for name in names}) as checks:
            while checks.poll():
                if not any(part.request.alive() for part in parts):
                    return False  # nobody waits for it
                if together and checks.failed():
                    break  # the slow checks of the others need not finish
                time.sleep(0.5)
        failed = checks.failed()
        if not failed:
            return True
        tests = sorted(json.loads(failures.read_text())) if failures.exists() else []
        if not together:
            output = "".join(f"---- {name} ----\n{checks.log(name)}" for name in failed)
            parts[0].request.finish(problem=f"checks failed ({', '.join(failed)}), nothing was pushed", output=output)
            return False
        tell(parts, f"failed together: {', '.join(failed)} {' '.join(tests[:5])}")
        found = [self.find_guilty(name, tests, parts, main) for name in failed]
        if not any(found):
            self.most = (len(parts) + 1) // 2
            tell(parts, f"it does not fail again by itself, so now at most {self.most} at a time")
        return False

    def wait_for_memory(self, parts: list[Part]) -> bool:
        """False: nobody waits for these commits any more."""
        room = shlex.quote(str(Path(__file__).with_name("room")))
        told = ""
        with Checks(self.tree, self.folder / "logs", {"room": f"ROOM_POLL=1 {room}"}) as waiting:
            while waiting.poll():
                if not any(part.request.alive() for part in parts):
                    return False
                if not told and (told := waiting.log("room").strip()):
                    tell(parts, told)
                time.sleep(0.2)
        return True

    def find_guilty(self, name: str, tests: list[str], parts: list[Part], main: str) -> bool:
        """Repeat what failed with fewer parts. Tell each part that brings a failure."""
        seen: dict[str, tuple[int, str]] = {}

        def repeat(revision: str) -> tuple[int, str]:
            if revision not in seen:
                seen[revision] = self.repeat(name, tests, revision)
            return seen[revision]

        found = False
        while parts := self.build([p.request for p in parts if not p.request.result()], main):
            codes = [repeat(parts[-1].tip)[0], repeat(main)[0]]
            if codes[0] in (0, UNSURE) or codes[1] == UNSURE:
                return found
            if codes[1] != 0:
                for part in parts:
                    if touches(part.files, CHECKS[name][0]):
                        part.request.finish(
                            problem=f"checks failed ({name}), nothing was pushed."
                            " They also fail on main without your commits: main needs a fix first",
                            output=repeat(main)[1],
                        )
                return True
            good, bad = 0, len(parts)  # with the first `good` parts it passes, with `bad` it fails
            while bad - good > 1:
                middle = (good + bad) // 2
                code = repeat(parts[middle - 1].tip)[0]
                if code == UNSURE:
                    return found
                good, bad = (middle, bad) if code == 0 else (good, middle)
            guilty = parts[bad - 1]
            tell(parts, f"{name} fails because of {guilty.request.name}")
            before = f" (on top of {parts[bad - 2].request.name})" if bad > 1 else ""
            guilty.request.finish(
                problem=f"checks failed ({name}){before}, nothing was pushed", output=repeat(guilty.tip)[1]
            )
            found = True
        return found

    def repeat(self, name: str, tests: list[str], revision: str) -> tuple[int, str]:
        self.show(revision)
        command = repeat_command(self.tree, name, tests)
        with Checks(self.tree, self.folder / "logs/repeated", {name: command}) as checks:
            while checks.poll():
                time.sleep(0.2)
        return checks.codes[name], checks.log(name)

    def push(self, parts: list[Part], main: str) -> bool:
        """Push. False: main moved in a way that needs new checks, or nobody waits any more."""
        checked = main
        landing = [file for part in parts for file in part.files]
        for attempt in range(8):
            if not any(part.request.alive() for part in parts):
                return False
            for part in parts:
                part.request.sibling(".pushing").write_text(part.tip)
            result = git(self.tree, "push", "-q", "origin", f"{parts[-1].tip}:refs/heads/main", check=False)
            if result.returncode == 0:
                for part in parts:
                    part.request.finish(landed=part.tip)
                return True
            now = fetch(self.tree)
            if now == main:
                if attempt == 7:
                    die(f"cannot push:\n{result.stderr.strip()}")
                time.sleep(attempt)
                continue
            # Commits that cannot change the result of the checks need no second run.
            if affects_checks(changed_files(self.tree, checked, now), landing):
                return False
            main = now
            before = [part.request for part in parts]
            parts = self.build(before, main)
            if [part.request for part in parts] != before:
                return False
        return False


def shared_tree(common: Path, tree: Path) -> Path:
    """The worktree for the checks, clean, whatever a killed landing left in it. Needs the lock."""
    shared = common.parent.with_name(common.parent.name + "-land")
    if (shared / ".git").is_file():
        own = git(shared, "rev-parse", "--absolute-git-dir", check=False).stdout.strip()
        if own:
            Path(own, "index.lock").unlink(missing_ok=True)
            for state in ("rebase-merge", "rebase-apply"):
                shutil.rmtree(Path(own, state), ignore_errors=True)
            if git(shared, "reset", "-q", "--hard", check=False).returncode == 0:
                git(shared, "clean", "-fdq")
                return shared
        shutil.rmtree(shared)
    elif shared.exists():
        die(f"{shared} is not a worktree of this repository, and landings need that place")
    git(tree, "worktree", "prune")
    git(tree, "worktree", "add", "-q", "--detach", str(shared), "origin/main")
    return shared


def run(tree: Path, common: Path, name: str, lock: int) -> None:
    """The process that checks and pushes for the queue. It got the lock from request `name`."""
    global held
    held = (lock,)
    folder = common / "landings"
    me = next((request for request in Request.waiting(folder) if request.file.name == name), None)
    if me:
        Landing(shared_tree(common, tree), folder, shared=True).land(me)


class Turn:
    """A place in the line for the lock. The kernel gives it in order to those who wait."""

    def __init__(self, common: Path) -> None:
        self.lock = os.open(common / "land.lock", os.O_CREAT | os.O_RDWR, 0o664)
        self.come = threading.Event()
        threading.Thread(target=self.wait, daemon=True).start()

    def wait(self) -> None:
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        self.come.set()

    def start_run(self, tree: Path, common: Path, me: Request, errors: Path) -> subprocess.Popen[bytes]:
        """Give the lock to a process of its own, which frees it when it ends."""
        with errors.open("wb") as log:
            started = subprocess.Popen(
                [sys.executable, "-I", __file__, str(tree), str(common), me.file.name, str(self.lock)],
                cwd="/", stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                start_new_session=True, pass_fds=(self.lock,),
            )  # fmt: skip
        os.close(self.lock)
        return started


def take_turns(tree: Path, common: Path) -> dict[str, str]:
    """Wait until a run took these commits along. Start it when it is our turn."""
    folder = common / "landings"
    errors = folder / "logs/run"
    errors.parent.mkdir(parents=True, exist_ok=True)
    me, _alive = Request.add(folder, tree)
    turn = Turn(common)
    started: subprocess.Popen[bytes] | None = None
    seen = 0
    try:
        if not turn.come.wait(1):
            say("another landing runs its checks. Yours goes with the next one, with all that wait")
        while not me.result():
            seen = me.news(seen)
            if not me.file.exists():
                die(f"the request {me.file} is gone, so nothing was pushed: run again")
            if started is None and turn.come.is_set():
                started = turn.start_run(tree, common, me, errors)
            elif started and (code := started.poll()) is not None and not me.result():
                if code >= 0:
                    die(f"the run stopped without a result:\n{errors.read_text().strip()}")
                turn, started = Turn(common), None  # it was killed: again, from the end of the line
            time.sleep(0.5)
        me.news(seen)
        return me.result()
    finally:
        me.remove()


def main() -> None:
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=False)
    if top.returncode != 0:
        die("run this inside a worktree")
    if os.nice(0) > 0:
        die("run this without `nice` and without tools/slot: others wait for its checks")
    tree = Path(top.stdout.strip())
    os.chdir(tree)
    if git(tree, "status", "--porcelain").stdout:
        die("commit or discard your changes first")
    common = Path(git(tree, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip())
    own = Path(git(tree, "rev-parse", "--absolute-git-dir").stdout.strip())
    # In the main checkout this is next to the queue. (It once was the queue, and cleared it.)
    own /= "land-alone"
    shutil.rmtree(own, ignore_errors=True)
    own.mkdir()

    # First here, alone: a conflict or a wrong commit is known at once, without a turn.
    alone = Landing(tree, own, shared=False)
    me, _alive = Request.add(own, tree)
    try:
        parts = alone.build([me], fetch(tree))
        if parts and not touches(parts[0].files, LOCKED):
            alone.land(me)
            me.news(0)
        result = me.result()
    finally:
        me.remove()
    if not result:
        head = commit(tree, "HEAD")
        result = take_turns(tree, common)
        # Show the landed commits here, unless this worktree has newer work.
        landed = result["landed"]
        if landed and commit(tree, "HEAD") == head:
            git(tree, "reset", "-q", "--keep", landed, check=False)
        if landed and commit(tree, "HEAD") != landed:
            say("this worktree changed while it waited: run `git rebase origin/main` in it")
    if result["output"]:
        print(result["output"], flush=True)
    if result["problem"]:
        die(result["problem"])
    say(f"{git(tree, 'rev-parse', '--short', result['landed']).stdout.strip()} is on main")


if __name__ == "__main__":
    if len(sys.argv) == 5:
        run(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
    else:
        main()
